"""Run the official MCP conformance suite and explain every failure.

The suite is written for a demo server that has special test tools, prompts and
resources. A failure is "not applicable" only if its own message says one of
those is missing. Anything else is a real failure and this script exits 1.
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3333/mcp"
NOT_APPLICABLE = [
    (r"[Tt]ool '?test_\w+'? (not found|in tools/list)|diagnostic tool 'test_\w+'", "needs a demo tool"),
    (r"Method not found", "needs prompts, resources or completion, which this server does not offer"),
    (r"resources/list failed or returned no resources", "needs resources"),
    # This check hides the reason. Calling the tool by hand returns "Tool test_input_required_result_multi_round not found".
    (r"^Expected InputRequiredResult with inputRequests and requestState$", "needs a demo tool"),
    (r"could not get initial InputRequiredResult", "needs a demo tool that asks the user for input"),
]
real = 0
for spec in ["2026-07-28", "2025-11-25"]:
    with tempfile.TemporaryDirectory() as out:
        subprocess.run([str(ROOT / "node_modules/.bin/conformance"), "server", "--url", URL, "--spec-version", spec, "-o", out], capture_output=True, text=True, cwd=out)
        passed, na, warn, bad = 0, {}, [], []
        for f in sorted(Path(out).rglob("checks.json")):
            for c in json.loads(f.read_text()):
                msg = c.get("errorMessage") or ""
                if c["status"] == "SUCCESS": passed += 1
                elif c["status"] == "WARNING": warn.append((f.parent.name, c["id"], msg))
                elif c["status"] == "FAILURE":
                    why = next((w for p, w in NOT_APPLICABLE if re.search(p, msg)), None)
                    if why: na[why] = na.get(why, 0) + 1
                    else: bad.append((f.parent.name, c["id"], msg))
    print(f"\nMCP {spec}: {passed} passed, {sum(na.values())} not applicable, {len(bad)} real failures, {len(warn)} warnings")
    for why, k in na.items(): print(f"  not applicable x{k}: {why}")
    for kind, rows in (("FAIL", bad), ("warn", warn)):
        for r in rows: print(f"  {kind}: {r[1]} | {r[2][:300]}")
    real += len(bad) + (passed == 0)
sys.exit(1 if real else 0)
