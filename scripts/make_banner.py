"""Draw the profile banner: the headline, three cards for the work I owned, then a terminal of my code running.

Writes assets/banner-light.svg and assets/banner-dark.svg. Run: uv run scripts/make_banner.py
Pure SVG + CSS animation (GitHub shows SVGs as images: no JavaScript, no web fonts). The cards and
the terminal all play at once and hold after about 5 seconds. With reduced motion the finished
banner shows at once. After changing it, bump the ?v= number on the banner links in README.md.

Content rules: every card title and caption restates my résumé; no employer names; the only figure
there is "42 business units" (on the résumé), and the bars are shapes, not data. The terminal shows
real commands from my public repos with their real output, trimmed (re-run them before changing it).
"""

import base64
import html
import random
import re
import subprocess
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = (
    Path(__file__).resolve().parent / "fonts" / "SchibstedGrotesk.ttf"
)  # SIL OFL 1.1 (fonts/OFL.txt)

# Colours from my site (mprathi.com, its light and dark theme tokens), converted from OKLCH to hex.
THEMES = {
    "light": {
        "ink": "#0d1624",  # --foreground
        "muted": "#535e6f",  # --muted-foreground
        "brand": "#156cdd",  # --primary
        "card": "#ffffff",  # --card
        "line": "#d1d8e2",  # --border
        "faint": "#eaeff7",  # --muted
        "box": "#c3ccd8",
        "term": "#0d1624",  # the terminal is always dark: my site's ink colour
    },
    "dark": {
        "ink": "#e4ecf5",
        "muted": "#8c9aab",
        "brand": "#52a9fe",
        "card": "#121b28",
        "line": "#2e3744",  # --border is 14% of #c5cfdb over the card
        "faint": "#1a222e",
        "box": "#36404e",
        "term": "#09101a",  # --background
    },
}

SANS = '"Schibsted Grotesk", -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'
MONO = 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'

CARD_W, CARD_H, GAP = 378, 236, 30
# Seconds: the headline rises alone, then the subheader, then the cards and terminal appear and play.
HEAD_DONE, CARDS_IN, START = 1.3, 2.0, 2.5
X = [1, 1 + CARD_W + GAP, 1 + 2 * (CARD_W + GAP)]  # left edge of each card


def card(
    x: int, delay: float, label: str, title: str, art: str, caption: str, cap_at: float
) -> str:
    return f'''
  <g class="rise" style="animation-delay:{delay:.2f}s">
    <rect x="{x}" y="1" width="{CARD_W}" height="{CARD_H}" rx="16" class="card"/>
    <text x="{x + 24}" y="34" class="label">{label}</text>
    <text x="{x + 24}" y="62" class="title">{title}</text>{art}
    <g class="show" style="animation-delay:{cap_at:.2f}s">{caption}</g>
  </g>'''


def spend(x: int, t: float) -> tuple[str, str, float]:
    """Planned (outline) and actual (filled) bars for four teams; one team's actual runs over plan."""
    planned, actual = [70, 52, 92, 64], [62, 60, 84, 50]
    base, out = 196, []
    for i, (p, a) in enumerate(zip(planned, actual, strict=True)):
        bx = x + 28 + i * 86
        d = t + i * 0.22
        out.append(f'''
    <rect x="{bx}" y="{base - p}" width="26" height="{p}" rx="3" class="planned grow" style="animation-delay:{d:.2f}s"/>
    <rect x="{bx + 30}" y="{base - a}" width="26" height="{a}" rx="3" class="actual grow" style="animation-delay:{d + 0.12:.2f}s"/>''')
    done = t + 3 * 0.22 + 0.7
    caption = f'''
      <rect x="{x + 24}" y="210" width="11" height="11" rx="2" class="planned"/>
      <text x="{x + 41}" y="220" class="caption">planned</text>
      <rect x="{x + 104}" y="210" width="11" height="11" rx="2" class="actual"/>
      <text x="{x + 121}" y="220" class="caption">actual, by owning team</text>'''
    return "".join(out), caption, done


def audit(x: int, t: float) -> tuple[str, str, float]:
    """42 squares, one per business unit, filling in a scattered order as each gets an owner."""
    cols, size, step = 14, 18, 23.6
    order = list(range(42))
    random.Random(7).shuffle(order)
    out = []
    for n in range(42):
        cx, cy = x + 25 + (n % cols) * step, 96 + (n // cols) * step
        d = t + order.index(n) * 0.028
        out.append(
            f'\n    <rect x="{cx:.1f}" y="{cy:.1f}" width="{size}" height="{size}" rx="3" class="unit"/>'
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{size}" height="{size}" rx="3" class="owned" style="animation-delay:{d:.2f}s"/>'
        )
    done = t + 42 * 0.028 + 0.3
    caption = f'\n      <text x="{x + 24}" y="220" class="caption">✓ every gap has a remediation owner</text>'
    return "".join(out), caption, done


def reconcile(x: int, t: float) -> tuple[str, str, float]:
    """A ledger column and a report column; each row links to its match."""
    out = [
        f'\n    <text x="{x + 24}" y="90" class="col">ledger</text>',
        f'\n    <text x="{x + 236}" y="90" class="col">report</text>',
    ]
    widths = [96, 72, 104, 84]
    for i, w in enumerate(widths):
        y = 102 + i * 24
        d = t + i * 0.3
        out.append(f'''
    <rect x="{x + 24}" y="{y}" width="120" height="16" rx="4" class="row"/><rect x="{x + 32}" y="{y + 6}" width="{w - 24}" height="4" rx="2" class="text"/>
    <rect x="{x + 236}" y="{y}" width="120" height="16" rx="4" class="row"/><rect x="{x + 244}" y="{y + 6}" width="{w - 24}" height="4" rx="2" class="text"/>
    <path d="M{x + 146} {y + 8} H {x + 234}" class="tie" style="animation-delay:{d:.2f}s"/>
    <circle cx="{x + 190}" cy="{y + 8}" r="3.5" class="knot" style="animation-delay:{d + 0.3:.2f}s"/>''')
    done = t + 4 * 0.3 + 0.3
    caption = f'\n      <text x="{x + 24}" y="220" class="caption">✓ ties to source, evidence filed</text>'
    return "".join(out), caption, done


# The terminal: two panes of real commands and their real output (Dec 2026), trimmed where marked "…".
# Each line is ("cmd", text) or ("out", text, style); style is one of hi, ok, plain, dim.
PANES = [
    (
        "~/payment-reconciliation · Python · Polars · DuckDB · synthetic sample data",
        [
            ("cmd", "uv run payment-reconciliation reconcile"),
            ("out", "As of 2026-12-08: 96.0% of records matched", "hi"),
            ("out", "21 open issues worth $5,067.76; oldest 36 days", "plain"),
            ("out", "", "plain"),
            ("out", "cause                 issues  value_cents", "dim"),
            ("out", "missing_in_ledger          3       106882", "plain"),
            ("out", "duplicate                  3       105367", "plain"),
            ("out", "… 5 more causes, then issues by age", "dim"),
            ("cmd", "uv run pytest -q"),
            ("out", "61 passed in 0.90s", "ok"),
        ],
    ),
    (
        "~/s3-cost-governance · TypeScript · Bun · TanStack Start · synthetic data",
        [
            ("cmd", "bun test"),
            ("out", " 62 pass", "ok"),
            ("out", " 0 fail", "plain"),
            ("cmd", "PORT=8080 bun run dev"),
            ("out", "  VITE v8.4.1  ready in 3465 ms", "ok"),
            ("out", "  ➜  Local:   http://localhost:8080/", "plain"),
            ("cmd", "curl -s localhost:8080/api/teams | jq '.[0]|{team,spend,status}'"),
            ("out", "{", "plain"),
            ("out", '  "team": "Platform Ops",', "plain"),
            ("out", '  "spend": 187500,', "plain"),
            ("out", '  "status": "over budget"', "plain"),
            ("out", "}", "plain"),
        ],
    ),
]
TERM_Y, TERM_H, LINE, CHAR = (
    384,
    330,
    19,
    8.4,
)  # CHAR: width of one 14px monospace character


def terminal(t: float) -> tuple[str, str, float]:
    """Both panes play at once: each command types in, then its output appears line by line."""
    body, keyframes, end = [], [], t
    for p, (header, lines) in enumerate(PANES):
        x = 24 + p * 600
        body.append(
            f'\n    <text x="{x}" y="{TERM_Y + 70}" class="phead">{html.escape(header)}</text>'
        )
        clock = t + p * 0.4
        for i, line in enumerate(lines):
            y = TERM_Y + 100 + i * LINE
            if line[0] == "cmd":
                text = line[1]
                n = len(text) + 2
                typing = 0.018 * n
                w = CHAR * (n + 1) + 6
                k = f"type{p}_{i}"
                keyframes.append(
                    f"@keyframes {k} {{ to {{ transform: translateX({w:.0f}px); }} }}"
                )
                body.append(
                    f'\n    <text x="{x}" y="{y}" class="cmd"><tspan class="prompt">$</tspan> {html.escape(text)}</text>'
                    f'<rect x="{x - 2}" y="{y - 14}" width="{w:.0f}" height="19" class="cover" '
                    f'style="animation: {k} {typing:.2f}s steps({n}) {clock:.2f}s forwards"/>'
                )
                clock += typing + 0.18
            else:
                body.append(
                    f'\n    <text x="{x}" y="{y}" class="out {line[2]}" style="animation-delay:{clock:.2f}s" xml:space="preserve">{html.escape(line[1])}</text>'
                )
                clock += 0.06
            if i + 1 < len(lines) and lines[i + 1][0] == "cmd":
                clock += 0.2
        end = max(end, clock)
    return "".join(body), "\n    ".join(keyframes), end


def font_face(svg: str) -> str:
    """Schibsted Grotesk cut down to the characters this banner uses, inlined (an SVG shown as an image can't load web fonts)."""
    chars = "".join(
        sorted(set(html.unescape(re.sub(r"<[^>]+>", "", svg.split("</style>", 1)[1]))))
    )
    out = FONT.with_name("subset.woff2")
    subprocess.run(
        [
            "uvx",
            "--from",
            "fonttools",
            "--with",
            "brotli",
            "pyftsubset",
            str(FONT),
            f"--text={chars}",
            "--flavor=woff2",
            f"--output-file={out}",
        ],
        check=True,
    )
    data = base64.b64encode(out.read_bytes()).decode()
    out.unlink()
    return f"@font-face {{ font-family: \"Schibsted Grotesk\"; font-weight: 400 900; src: url(data:font/woff2;base64,{data}) format('woff2'); }}"


def banner(c: dict[str, str]) -> str:
    a1, c1, t1 = spend(X[0], START)
    a2, c2, t2 = audit(X[1], START)
    a3, c3, t3 = reconcile(X[2], START)
    cards = (
        card(
            X[0],
            CARDS_IN,
            "2025–26 · CLOUD COST",
            "Every dollar of spend has an owner",
            a1,
            c1,
            t1,
        )
        + card(
            X[1],
            CARDS_IN + 0.1,
            "2024 · CONTROLS &amp; AUDIT",
            "Security controls, 42 business units",
            a2,
            c2,
            t2,
        )
        + card(
            X[2],
            CARDS_IN + 0.2,
            "2020–23 · FINANCE DATA",
            "Month-end close, reconciled to source",
            a3,
            c3,
            t3,
        )
    )
    term, term_keys, t4 = terminal(START)
    t4 = max(t1, t2, t3, t4)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 716" width="1200" height="716" role="img" aria-labelledby="t d">
  <title id="t">Technical product manager who codes</title>
  <desc id="d">Below the headline, three cards, one per role: 2025 to 2026, cloud cost, every dollar of spend has an owner, drawn as planned and actual bars by team; 2024, controls and audit, security controls across 42 business units, drawn as 42 squares that fill as each gap gets a remediation owner; 2020 to 2023, finance data, month-end close reconciled to source, drawn as ledger rows tied to report rows. Then a terminal runs my public projects: a payment reconciliation in Python, Polars and DuckDB reports 96.0 percent of records matched and 21 open issues on synthetic data, broken down by cause; and 61 Python tests pass; beside it, a TypeScript app's 62 tests pass, its dev server starts and its teams API returns JSON: Platform Ops, spend 187,500, over budget.</desc>
  <style>
    /*FONT*/
    text {{ font-family: {SANS}; }}
    .card {{ fill: {c["card"]}; stroke: {c["line"]}; stroke-width: 1.5; }}
    .label {{ font-family: {MONO}; font-size: 12px; letter-spacing: 1px; fill: {c["brand"]}; }}
    .title {{ font-size: 17px; font-weight: 600; fill: {c["ink"]}; }}
    .caption {{ font-size: 13px; fill: {c["muted"]}; }}
    .col {{ font-family: {MONO}; font-size: 12px; fill: {c["muted"]}; }}
    .planned {{ fill: none; stroke: {c["muted"]}; stroke-width: 1.5; }}
    .actual {{ fill: {c["brand"]}; }}
    .grow {{ transform-box: fill-box; transform-origin: bottom; transform: scaleY(0);
             animation: grow .6s cubic-bezier(.22,1,.36,1) forwards; }}
    .unit {{ fill: {c["faint"]}; stroke: {c["box"]}; stroke-width: 1; }}
    .owned {{ fill: {c["brand"]}; opacity: 0; animation: show .25s ease forwards; }}
    .row {{ fill: {c["faint"]}; stroke: {c["box"]}; stroke-width: 1; }}
    .text {{ fill: {c["box"]}; }}
    .tie {{ fill: none; stroke: {c["brand"]}; stroke-width: 1.75; stroke-dasharray: 88; stroke-dashoffset: 88;
            animation: draw .35s ease-out forwards; }}
    .knot {{ fill: {c["brand"]}; opacity: 0; animation: show .2s ease forwards; }}
    .show {{ opacity: 0; animation: show .4s ease forwards; }}
    .eyebrow {{ font-size: 15px; font-weight: 700; letter-spacing: 2.4px; fill: {c["brand"]}; }}
    .headline {{ font-size: 46px; font-weight: 600; letter-spacing: -1px; fill: {c["ink"]}; }}
    .brand {{ fill: {c["brand"]}; }}
    .rise {{ opacity: 0; animation: rise .7s cubic-bezier(.22,1,.36,1) forwards; }}
    .slow {{ animation-duration: 1.2s; }}
    .term {{ fill: {c["term"]}; stroke: {c["line"]}; stroke-width: 1.5; }}
    .phead {{ font-family: {MONO}; font-size: 12px; fill: #8c9aab; }}
    .cmd, .out {{ font-family: {MONO}; font-size: 14px; }}
    .cmd {{ fill: #e4ecf5; }}
    .prompt {{ fill: #52a9fe; }}
    .cover {{ fill: {c["term"]}; }}
    .out {{ opacity: 0; animation: show .15s ease forwards; }}
    .hi {{ fill: #e4ecf5; font-weight: 700; }}
    .ok {{ fill: #4ac26b; }}
    .plain {{ fill: #c3cedb; }}
    .dim {{ fill: #8c9aab; }}
    {term_keys}
    @keyframes show {{ to {{ opacity: 1; }} }}
    @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes grow {{ to {{ transform: scaleY(1); }} }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .owned, .knot, .show, .rise, .out {{ opacity: 1; }}
      .cover {{ display: none; }}
      .grow {{ transform: none; }}
      .tie {{ stroke-dashoffset: 0; }}
    }}
  </style>
  <g class="rise slow" style="animation-delay:.2s">
    <text x="0" y="48" class="headline">Technical product manager who <tspan class="brand">codes</tspan>.</text>
  </g>
  <g class="rise" style="animation-delay:{HEAD_DONE:.2f}s">
    <text x="2" y="92" class="eyebrow">DATA PLATFORMS · CLOUD COST · CONTROLS &amp; AUDIT · FINANCE DATA</text>
  </g>
  <g transform="translate(0 124)">{cards}
  </g>

  <g class="rise" style="animation-delay:{CARDS_IN + 0.2:.2f}s">
    <rect x="1" y="{TERM_Y}" width="1198" height="{TERM_H}" rx="16" class="term"/>
    <circle cx="26" cy="{TERM_Y + 21}" r="5.5" fill="#ff5f57"/><circle cx="46" cy="{TERM_Y + 21}" r="5.5" fill="#febc2e"/><circle cx="66" cy="{TERM_Y + 21}" r="5.5" fill="#28c840"/>
    <path d="M1 {TERM_Y + 42} H 1199 M600 {TERM_Y + 42} V {TERM_Y + TERM_H}" stroke="#2e3744" stroke-width="1"/>
  </g>
  <clipPath id="screen"><rect x="2" y="{TERM_Y + 43}" width="1196" height="{TERM_H - 45}" rx="14"/></clipPath>
  <g class="rise" style="animation-delay:{CARDS_IN + 0.2:.2f}s">
  <g clip-path="url(#screen)">{term}
  </g>
  </g>
</svg>
<!-- finishes at about {t4:.1f}s -->
"""


if __name__ == "__main__":
    for name, colours in THEMES.items():
        svg = banner(colours)
        (ASSETS / f"banner-{name}.svg").write_text(
            svg.replace("/*FONT*/", font_face(svg))
        )
        print("wrote", ASSETS / f"banner-{name}.svg")
