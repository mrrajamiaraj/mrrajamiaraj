"""Draws the static artwork in assets/: the banner, introduction, divider and footer.

GitHub shows README images without scripts, web fonts or outside files, so all lettering is
converted to outlines and all motion is plain CSS. Each file stops moving when the visitor asks
for reduced motion, and its first frame carries the full message.

    pip install fonttools brotli uharfbuzz
    npm install @fontsource/bricolage-grotesque @fontsource/jetbrains-mono
    python tools/build_assets.py node_modules/@fontsource
"""

import json
import random
import sys
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parents[1] / "assets"
FONTS = Path(sys.argv[1] if len(sys.argv) > 1 else "node_modules/@fontsource")

THEMES = {
    "dark": {
        "bg0": "#070B18", "bg1": "#0E1836", "line": "#2C3E73", "cell": "#131E40",
        "ink": "#F4F7FF", "muted": "#9AA8CC", "blue": "#4C8DFF", "cyan": "#3FD6F2",
        "violet": "#A99BFF", "glow": 0.34,
    },
    "light": {
        "bg0": "#F7F9FF", "bg1": "#E4EBFD", "line": "#C3D0F0", "cell": "#D5DFF8",
        "ink": "#0B1330", "muted": "#4D5B82", "blue": "#1F5FE0", "cyan": "#0A87A8",
        "violet": "#6A55D8", "glow": 0.16,
    },
}


class Face:
    def __init__(self, family, weight):
        path = FONTS / family / "files" / f"{family}-latin-{weight}-normal.woff2"
        self.tt = TTFont(path)
        self.tt.flavor = None
        raw = BytesIO()
        self.tt.save(raw)
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.font = hb.Font(hb.Face(raw.getvalue()))
        self.upm = self.tt["head"].unitsPerEm

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": False, "calt": False})
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text, size, tracking=0.0):
        return sum(p.x_advance for _, p in self.shape(text)) * size / self.upm + tracking * len(text)

    def path(self, text, size, x, y, tracking=0.0):
        k = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for info, pos in self.shape(text):
            glyph = self.glyphs[self.order[info.codepoint]]
            glyph.draw(TransformPen(pen, (k, 0, 0, -k, x + pos.x_offset * k, y - pos.y_offset * k)))
            x += pos.x_advance * k + tracking
        return pen.getCommands()


DISPLAY = Face("bricolage-grotesque", 700)
TEXT = Face("bricolage-grotesque", 500)
MONO = Face("jetbrains-mono", 500)

STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(width, height, title, desc, css, body, defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" role="img" aria-labelledby="t d"><title id="t">{title}</title>'
        f'<desc id="d">{desc}</desc><style>{css}{STILL}</style><defs>{defs}</defs>{body}</svg>\n'
    )


def hero(t):
    """Left: who. Right: a small network that reads from and writes to a grid of memory cells."""
    w, h = 1200, 380
    rng = random.Random(7)
    parts = []

    layers = [[(676, y) for y in (118, 190, 262)],
              [(772, y) for y in (82, 154, 226, 298)],
              [(868, y) for y in (118, 190, 262)]]
    grid_x, grid_y, cell, gap = 950, 82, 30, 8
    cells = [(grid_x + c * (cell + gap), grid_y + r * (cell + gap)) for r in range(6) for c in range(5)]

    edges = [(a, b) for left, right in zip(layers, layers[1:]) for a in left for b in right]
    reads = [(layers[2][i], (grid_x - 2, grid_y + cell / 2 + r * (cell + gap)))
             for i, r in ((0, 0), (0, 1), (1, 2), (1, 3), (2, 4), (2, 5))]

    def curve(a, b):
        mid = (a[0] + b[0]) / 2
        return f"M{a[0]} {a[1]}C{mid} {a[1]} {mid} {b[1]} {b[0]} {b[1]}"

    parts.append(f'<g fill="none" stroke="{t["line"]}" stroke-width="1.5">'
                 + "".join(f'<path d="{curve(*e)}"/>' for e in edges + reads) + "</g>")

    # Pulses: a short dash that slides along the same curves.
    chosen = rng.sample(edges, 9)
    pulses = []
    for i, e in enumerate(chosen):
        colour = (t["blue"], t["cyan"], t["violet"])[i % 3]
        pulses.append(f'<path class="p" pathLength="100" d="{curve(*e)}" stroke="{colour}" '
                      f'style="animation-delay:{-i * 0.8:.1f}s"/>')
    for i, e in enumerate(reads):
        pulses.append(f'<path class="p" pathLength="100" d="{curve(*e)}" stroke="{t["cyan"]}" '
                      f'style="animation-delay:{-i * 1.2 - 0.4:.1f}s"/>')
    parts.append('<g fill="none" stroke-width="2.6" stroke-linecap="round">' + "".join(pulses) + "</g>")

    nodes = [n for layer in layers for n in layer]
    parts.append("".join(
        f'<circle cx="{x}" cy="{y}" r="7" fill="{t["bg0"]}" stroke="{t["blue"]}" stroke-width="2"/>'
        f'<circle class="n" cx="{x}" cy="{y}" r="3.2" fill="{t["cyan"]}" style="animation-delay:{-i * 0.7:.1f}s"/>'
        for i, (x, y) in enumerate(nodes)))

    # Memory cells: a fixed pattern is always lit, the rest are written and fade.
    lit = {2, 6, 8, 11, 13, 17, 19, 22, 25, 28}
    for i, (x, y) in enumerate(cells):
        parts.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="6" fill="{t["cell"]}"/>')
        colour = (t["blue"], t["violet"], t["cyan"])[(i * 7) % 3]
        rest = 0.9 if i in lit else 0
        parts.append(f'<rect class="m" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="6" fill="{colour}" '
                     f'style="opacity:{rest};animation-delay:{-rng.uniform(0, 9):.1f}s"/>')

    left = 64
    prompt = "raj@nsu:~$ "
    parts.append(f'<path fill="{t["muted"]}" d="{MONO.path(prompt, 19, left, 104)}"/>')
    px = left + MONO.width(prompt, 19)
    parts.append(f'<path fill="{t["cyan"]}" d="{MONO.path("whoami", 19, px, 104)}"/>')
    cx = px + MONO.width("whoami", 19) + 7
    parts.append(f'<rect class="c" x="{cx:.0f}" y="88" width="10" height="20" rx="1.5" fill="{t["cyan"]}"/>')
    parts.append(f'<path fill="{t["ink"]}" d="{DISPLAY.path("Md. Raja Mia Raj", 71, left - 4, 188, -1.2)}"/>')
    parts.append(f'<path fill="{t["ink"]}" d="{TEXT.path("Research Assistant and software engineer", 27, left, 240)}"/>')
    parts.append(f'<path fill="{t["muted"]}" d="{TEXT.path("Language models with memory, healthcare AI,", 22, left, 284)}"/>')
    parts.append(f'<path fill="{t["muted"]}" d="{TEXT.path("and web products that people use", 22, left, 313)}"/>')

    css = (
        ".p{stroke-dasharray:14 186;stroke-dashoffset:14;animation:p 7.2s linear infinite}"
        "@keyframes p{0%{stroke-dashoffset:14}45%,100%{stroke-dashoffset:-100}}"
        ".n{animation:n 6.3s ease-in-out infinite}@keyframes n{0%,100%{opacity:.35}50%{opacity:1}}"
        ".m{animation:m 9s ease-in-out infinite}@keyframes m{0%,100%{opacity:.06}12%,38%{opacity:.92}62%{opacity:.06}}"
        ".c{animation:c 1.6s steps(1) infinite}@keyframes c{60%{opacity:0}}"
        ".g{animation:g 16s ease-in-out infinite alternate}@keyframes g{to{transform:translate(-120px,50px)}}"
    )
    defs = (
        f'<linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{t["bg0"]}"/>'
        f'<stop offset="1" stop-color="{t["bg1"]}"/></linearGradient>'
        f'<radialGradient id="r"><stop stop-color="{t["blue"]}" stop-opacity="{t["glow"]}"/>'
        f'<stop offset="1" stop-color="{t["blue"]}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="k"><rect width="{w}" height="{h}" rx="20"/></clipPath>'
    )
    body = (f'<g clip-path="url(#k)"><rect width="{w}" height="{h}" fill="url(#b)"/>'
            f'<ellipse class="g" cx="960" cy="150" rx="430" ry="300" fill="url(#r)"/>{"".join(parts)}</g>')
    return svg(w, h, "Md. Raja Mia Raj, Research Assistant and software engineer",
               "Pulses travel through a small neural network and light up cells in a memory grid.", css, body, defs)


LINES = [
    "CSE student at North South University",
    "Research Assistant in healthcare",
    "Studying how language models remember",
    "Building with Next.js, Python and Postgres",
    "Open to research and internships",
]


def typing(t):
    """One line is typed at a time. Without motion, the first line simply stays."""
    w, h, size, base = 760, 56, 25, 37  # narrow, so it stays readable on a phone
    each, n = 5.0, len(LINES)
    total = each * n
    char = MONO.width("0", size)
    css, parts = [], []
    prompt_x = (w - (max(map(len, LINES)) + 2) * char) / 2
    x0 = prompt_x + 2 * char
    parts.append(f'<path fill="{t["cyan"]}" d="{MONO.path(">", size, prompt_x, base)}"/>')
    for i, line in enumerate(LINES):
        count = len(line)
        width = count * char
        start, typed, end = 100 * i / n, 100 * (i + 0.34) / n, 100 * (i + 0.97) / n
        css.append(
            f"#l{i}{{animation:v{i} {total}s linear infinite}}"
            f"@keyframes v{i}{{0%{{opacity:{int(i == 0)}}}"
            + (f"{start:.2f}%{{opacity:0}}" if i else "")
            + f"{start + 0.01:.2f}%,{end:.2f}%{{opacity:1}}{end + 0.01:.2f}%,100%{{opacity:0}}}}"
            f"#c{i}{{animation:w{i} {total}s infinite}}"
            f"@keyframes w{i}{{0%,{start:.2f}%{{transform:translateX(0);animation-timing-function:steps({count})}}"
            f"{typed:.2f}%,100%{{transform:translateX({width:.1f}px)}}}}"
        )
        # A wide clip rectangle slides right one character at a time to reveal the line.
        parts.append(
            f'<clipPath id="k{i}"><rect id="c{i}" x="{x0 - w:.1f}" y="0" width="{w}" height="{h}" '
            f'style="transform:translateX({width:.1f}px)"/></clipPath>'
            f'<g id="l{i}" style="opacity:{int(i == 0)}"><g clip-path="url(#k{i})">'
            f'<path fill="{t["ink"]}" d="{MONO.path(line, size, x0, base)}"/></g>'
            f'<rect x="{x0 + 5:.1f}" y="{base - 21}" width="3" height="27" rx="1.5" fill="{t["cyan"]}" '
            f'style="transform:translateX({width:.1f}px);animation:w{i} {total}s infinite"/></g>')
    return svg(w, h, "About me in five lines", ". ".join(LINES) + ".", "".join(css), "".join(parts))


def strip(t, footer=False):
    """The memory grid again, one or three rows high, with a light passing through it."""
    w, cell, gap = 1200, 10, 5
    rows = 3 if footer else 1
    cols = (w + gap) // (cell + gap)
    offset = (w - cols * (cell + gap) + gap) / 2
    rng = random.Random(3)
    parts = []
    for r in range(rows):
        for c in range(cols):
            x, y = offset + c * (cell + gap), 5 + r * (cell + gap)
            parts.append(f'<rect x="{x:g}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{t["cell"]}"/>')
            if rng.random() < (0.55 if footer else 0.8):
                colour = (t["blue"], t["cyan"], t["violet"])[rng.randrange(3)]
                parts.append(f'<rect class="s" x="{x:g}" y="{y}" width="{cell}" height="{cell}" rx="2.5" '
                             f'fill="{colour}" style="animation-delay:{c * 0.055 - 12:.2f}s"/>')
    css = ".s{opacity:.12;animation:s 12s ease-out infinite}@keyframes s{0%{opacity:.12}3%{opacity:1}22%,100%{opacity:.12}}"
    height = 10 + rows * (cell + gap) - gap
    if footer:
        line = "Thanks for reading. If the work interests you, let's talk."
        size = 24
        x = (w - TEXT.width(line, size)) / 2
        parts.append(f'<path fill="{t["muted"]}" d="{TEXT.path(line, size, x, height + 38)}"/>')
        height += 56
    title = "Thanks for reading. If the work interests you, let's talk." if footer else "Divider"
    return svg(w, height, title, "A light passes along a row of memory cells.", css, "".join(parts))


def glyph_table(face):
    """Outlines for plain ASCII, so generate.py can letter its cards without any font."""
    table = {}
    for char in map(chr, range(32, 127)):
        info, pos = face.shape(char)[0]
        pen = SVGPathPen(face.glyphs, ntos=lambda v: str(round(v)))
        k = 1000 / face.upm
        face.glyphs[face.order[info.codepoint]].draw(TransformPen(pen, (k, 0, 0, -k, 0, 0)))
        table[char] = [round(pos.x_advance * k), pen.getCommands()]
    return table


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    glyphs = {"display": glyph_table(DISPLAY), "text": glyph_table(TEXT)}
    Path(__file__).with_name("glyphs.json").write_text(json.dumps(glyphs, separators=(",", ":")))
    for name, theme in THEMES.items():
        files = {"hero": hero(theme), "typing": typing(theme), "divider": strip(theme),
                 "footer": strip(theme, footer=True)}
        for kind, text in files.items():
            path = OUT / f"{kind}-{name}.svg"
            path.write_text(text, encoding="utf-8")
            print(f"{path.name:20} {len(text) / 1024:6.1f} KB")
