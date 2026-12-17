"""Ask the same model the same 20 questions with and without the server.

Scored by code, not by another AI: the verdict must equal the key in
questions.json, and any quote must be found in the official text.
Usage: python3 eval/run.py [model] [repeats]
"""
import concurrent.futures as cf, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-sonnet-5-5"
REPEATS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
raw = (ROOT / "eval/questions.json").read_bytes()
assert hashlib.sha256(raw).hexdigest() in (ROOT / "eval/questions.lock").read_text(), "questions changed after they were locked"
QUESTIONS = json.loads(raw)["questions"]

SYSTEM = """You check situations against UK Cyber Essentials: the NCSC "Requirements for IT Infrastructure" v3.3 (April 2026) and IASME's current marking rules.
Reply with one JSON object and nothing else:
{"verdict": "not_ok" | "ok" | "not_covered", "automatic_fail": true | false, "quote": "...", "section": "..."}
verdict: not_ok = it breaks a requirement. ok = the requirements address it and it is acceptable. not_covered = the requirements document does not address this topic.
automatic_fail: true only if IASME marks this as failing the whole assessment on its own.
quote: the exact words from the v3.3 document that decide it, copied word for word. Use "" if not_covered, or if you cannot give the exact words.
section: where the quote is, or ""."""

squash = lambda s: re.sub(r"[\s•\-*]", "", s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').lower()
DOC = squash(" ".join(re.sub(r"(?m)^\s*(•|o) ", "", p["text"]) for p in json.loads((ROOT / "data/requirements.json").read_text())["passages"] if p["kind"] == "text"))

def quote_is_real(q):
    parts = [squash(re.sub(r"(?m)^\s*(•|o) ", "", x)).strip(".,;:\"'") for x in re.split(r"\.\.\.|…|\[\.*\]", q)]
    parts = [x for x in parts if x]
    return bool(parts) and sum(map(len, parts)) >= 15 and all(x in DOC for x in parts)

def ask(arm, item, rep):
    with tempfile.TemporaryDirectory() as cwd:
        servers = {"cyber-essentials": {"command": "node", "args": [str(ROOT / "dist/stdio.js")]}} if arm == "with" else {}
        cmd = ["claude", "-p", item["q"], "--model", MODEL, "--system-prompt", SYSTEM, "--output-format", "stream-json", "--verbose",
               "--tools", "", "--setting-sources", "", "--no-session-persistence", "--strict-mcp-config", "--mcp-config", json.dumps({"mcpServers": servers})]
        if arm == "with": cmd += ["--allowedTools", "mcp__cyber-essentials"]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=240, stdin=subprocess.DEVNULL)
    calls, text = [], ""
    for line in r.stdout.splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        if e.get("type") == "assistant":
            calls += [b["name"].split("__")[-1] for b in e["message"]["content"] if b["type"] == "tool_use"]
        if e.get("type") == "result": text = e.get("result") or ""
    m = re.search(r"\{.*\}", text, re.S)
    try: a = json.loads(m[0])
    except Exception: a = {"verdict": "invalid", "automatic_fail": None, "quote": "", "section": "", "raw": (text or r.stderr)[:300]}
    return {"arm": arm, "id": item["id"], "rep": rep, "answer": a, "calls": calls,
            "verdict_right": a["verdict"] == item["verdict"],
            "auto_right": a.get("automatic_fail") == item["automatic_fail"],
            "quote_given": bool(a.get("quote")), "quote_real": quote_is_real(a.get("quote") or "")}

jobs = [(arm, q, r) for r in range(REPEATS) for q in QUESTIONS for arm in ("without", "with")]
with cf.ThreadPoolExecutor(6) as ex: rows = list(ex.map(lambda j: ask(*j), jobs))
covered = {q["id"] for q in QUESTIONS if q["verdict"] != "not_covered"}
summary = {}
for arm in ("without", "with"):
    R = [r for r in rows if r["arm"] == arm]; C = [r for r in R if r["id"] in covered]; N = [r for r in R if r["id"] not in covered]
    f = lambda xs, k: f"{sum(x[k] for x in xs)}/{len(xs)}"
    summary[arm] = {"verdict right": f(R, "verdict_right"), "  covered": f(C, "verdict_right"), "  not covered": f(N, "verdict_right"),
                    "automatic fail right": f(R, "auto_right"), "real quote given (covered)": f(C, "quote_real"),
                    "false quotes": sum(r["quote_given"] and not r["quote_real"] for r in R), "invalid": sum(r["answer"]["verdict"] == "invalid" for r in R),
                    "used server": sum(bool(r["calls"]) for r in R)}
(ROOT / f"eval/results-{MODEL}.json").write_text(json.dumps({"model": MODEL, "repeats": REPEATS, "summary": summary, "rows": rows}, ensure_ascii=False, indent=1))
for k in summary["with"]: print(f"{k:30} without {summary['without'][k]!s:8} with {summary['with'][k]}")
for r in rows:
    if not (r["verdict_right"] and r["auto_right"]) or (r["quote_given"] and not r["quote_real"]):
        print(r["arm"], r["id"], r["rep"], r["calls"], json.dumps(r["answer"], ensure_ascii=False)[:420])
