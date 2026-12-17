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

for name, t in THEMES.items():
    (OUT / f"results-{name}.svg").write_text(chart(t))
    (OUT / f"logo-{name}.svg").write_text(logo(t))
