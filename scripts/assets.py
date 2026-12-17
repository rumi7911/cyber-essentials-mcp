"""Draw the README images. The chart reads eval/results-*.json, so it can't drift from the data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/assets"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
THEMES = {
    "light": dict(ink="#191919", soft="#59636e", plain="#8c959f", accent="#257de0", line="#d1d9e0", paper="#ffffff"),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", plain="#767e88", accent="#338ced", line="#3d444d", paper="#0d1117"),
}
MODELS = [("claude-haiku-5-5", "Haiku 5.5, the smaller model"), ("claude-sonnet-5-5", "Sonnet 5.5, the larger model")]
ROWS = [("verdict right", "Right verdict"), ("automatic fail right", "Automatic fail judged correctly"), ("real quote given (covered)", "Gave a real quote")]
DATA = {m: json.loads((ROOT / f"eval/results-{m}.json").read_text())["summary"] for m, _ in MODELS}

def bar(x, y, w, h, fill):
    if w < 1: return f'<rect x="{x}" y="{y}" width="2" height="{h}" fill="{fill}"/>'
    r = min(4, w)
    return f'<path d="M{x} {y}h{w-r:.1f}a{r} {r} 0 0 1 {r} {r}v{h-2*r}a{r} {r} 0 0 1 -{r} {r}h-{w-r:.1f}z" fill="{fill}"/>'

def chart(t):
    W, LEFT, FULL, s = 480, 16, 400, []
    text = lambda x, y, v, size=15, weight=400, fill=t["ink"]: s.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{v}</text>')
    s.append(f'<rect x="{LEFT}" y="14" width="12" height="12" rx="2" fill="{t["plain"]}"/>'); text(LEFT + 18, 25, "Without the server", 14, fill=t["soft"])
    s.append(f'<rect x="{LEFT+158}" y="14" width="12" height="12" rx="2" fill="{t["accent"]}"/>'); text(LEFT + 176, 25, "With the server", 14, fill=t["soft"])
    y = 62
    for model, label in MODELS:
        text(LEFT, y, label, 17, 600); y += 28
        top = y - 8
        for key, name in ROWS:
            (a, n), (b, _) = (map(int, DATA[model][arm][key].split("/")) for arm in ("without", "with"))
            text(LEFT, y + 4, f'{name} <tspan fill="{t["soft"]}">(out of {n})</tspan>', 14); y += 12
            for v, c in ((a, t["plain"]), (b, t["accent"])):
                w = FULL * v / n
                s.append(bar(LEFT, y, w, 14, c)); text(LEFT + max(w, 2) + 8, y + 12, v, 14, 600); y += 16
            y += 20
        y += 16
    H = y - 24
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}" role="img"><title>Results with and without the server</title>{"".join(s)}</svg>\n'

def logo(t):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 88" width="440" height="88" font-family="{FONT}" role="img"><title>cyber-essentials-mcp</title>
<rect x="4" y="8" width="60" height="72" rx="8" fill="none" stroke="{t["ink"]}" stroke-width="4"/>
<path d="M18 26h32M18 62h20" stroke="{t["ink"]}" stroke-width="4" stroke-linecap="round"/>
<rect x="14" y="36" width="40" height="16" rx="3" fill="{t["accent"]}"/>
<text x="84" y="46" font-size="30" font-weight="650" fill="{t["ink"]}">cyber-essentials-mcp</text>
<text x="85" y="71" font-size="17" fill="{t["soft"]}">The exact line, from the official document</text></svg>
'''

def diagram(t):
    s = []
    def box(x, y, w, title, sub, strong=False):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="62" rx="8" fill="none" stroke="{t["accent"] if strong else t["plain"]}" stroke-width="{2.5 if strong else 1.5}"/>')
        s.append(f'<text x="{x+w/2}" y="{y+27}" font-size="16" font-weight="600" text-anchor="middle" fill="{t["ink"]}">{title}</text>')
        s.append(f'<text x="{x+w/2}" y="{y+47}" font-size="14" text-anchor="middle" fill="{t["soft"]}">{sub}</text>')
    def arrow(x, y1, y2, label="", side=1):
        d = 1 if y2 > y1 else -1
        s.append(f'<path d="M{x} {y1}V{y2}M{x-5} {y2-6*d}L{x} {y2}L{x+5} {y2-6*d}" fill="none" stroke="{t["plain"]}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>')
        if label: s.append(f'<text x="{x+12*side}" y="{(y1+y2)/2+5}" font-size="14" text-anchor="{"start" if side > 0 else "end"}" fill="{t["soft"]}">{label}</text>')
    box(130, 8, 220, "You", "ask a question")
    arrow(220, 76, 112, "question", -1); arrow(260, 112, 76, "answer with the quote")
    box(130, 118, 220, "AI assistant", "decides which tool to call")
    arrow(220, 186, 222, "tool call", -1); arrow(260, 222, 186, "exact text and source")
    box(130, 228, 220, "This server", "3 read-only tools", True)
    arrow(170, 332, 296); arrow(310, 332, 296)
    box(16, 338, 216, "NCSC requirements", "121 passages with pages")
    box(248, 338, 216, "IASME marking rules", "4 automatic fail rules")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 408" width="480" height="408" font-family="{FONT}" role="img"><title>How it works</title>{"".join(s)}</svg>\n'

for name, t in THEMES.items():
    (OUT / f"how-it-works-{name}.svg").write_text(diagram(t))
    (OUT / f"results-{name}.svg").write_text(chart(t))
    (OUT / f"logo-{name}.svg").write_text(logo(t))
