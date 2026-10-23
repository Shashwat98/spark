"""Generate the Spark app icon set (mark A · Literal).

Usage: python3 make_icons.py <out_dir> <fraunces_instance.ttf>
Writes SVG masters, then PNG/ICO rasters (rendered with headless Chromium via Playwright).
"""
import io
import os
import sys

OUT = sys.argv[1]
FONT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

INK, PAPER, ACC, MUT = "#2B1F12", "#EAD5AC", "#244E86", "#6B5638"
DINK, DPAPER, DACC, DMUT = "#EEE0C4", "#21180E", "#8EB1E3", "#B39C7A"

DIAMOND = "M50 6 L94 50 L50 94 L6 50 Z"
SQUARE = "M30 30 H70 V70 H30 Z"
STAR = "M50 12 Q53.5 46.5 88 50 Q53.5 53.5 50 88 Q46.5 53.5 12 50 Q46.5 46.5 50 12 Z"


def mark(ink, mut, acc, weight=1.0, square=True):
    """The mark as SVG elements in a 0 0 100 100 box. weight scales the strokes."""
    parts = [f'<path d="{DIAMOND}" fill="none" stroke="{ink}" stroke-width="{3 * weight:g}" stroke-linejoin="round"/>']
    if square:
        parts.append(f'<path d="{SQUARE}" fill="none" stroke="{mut}" stroke-width="{2 * weight:g}" stroke-linejoin="round"/>')
    parts.append(f'<path d="{STAR}" fill="{acc}"/>')
    return "\n  ".join(parts)


def svg(body, vb="0 0 100 100", extra=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"{extra}>\n  {body}\n</svg>\n'


def placed(body, scale, size=100):
    """Centre a 100-unit mark at `scale` (0..1) of a `size` box."""
    s = size * scale / 100
    off = (size - 100 * s) / 2
    return f'<g transform="translate({off:g} {off:g}) scale({s:g})">{body}</g>'


files = {}

# 1. Masters (transparent)
files["spark-mark.svg"] = svg(mark(INK, MUT, ACC))
files["spark-mark-dark.svg"] = svg(mark(DINK, DMUT, DACC))
files["spark-mark-mono.svg"] = svg(mark("currentColor", "currentColor", "currentColor"))

# 2. Favicon: simplified (no inner square, heavy strokes), follows the browser theme
fav_light = mark(INK, MUT, ACC, weight=2.3, square=False)
files["favicon.svg"] = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">\n'
    "  <style>.d{stroke:#2B1F12}.s{fill:#244E86}@media (prefers-color-scheme: dark){.d{stroke:#EEE0C4}.s{fill:#8EB1E3}}</style>\n"
    f'  <path class="d" d="{DIAMOND}" fill="none" stroke-width="6.9" stroke-linejoin="round"/>\n'
    f'  <path class="s" d="{STAR}"/>\n'
    "</svg>\n"
)

# 3. App icons (paper ground). Strokes x1.8 so they hold up on a home screen.
tile = mark(INK, MUT, ACC, weight=1.8)
files["icon-any.svg"] = svg(f'<rect width="100" height="100" rx="22" fill="{PAPER}"/>\n  ' + placed(tile, 0.78))
files["icon-maskable.svg"] = svg(f'<rect width="100" height="100" fill="{PAPER}"/>\n  ' + placed(tile, 0.70))
files["icon-monochrome.svg"] = svg(placed(mark("#000", "#000", "#000", weight=1.8, square=False), 0.70))
files["apple-touch-icon.svg"] = svg(f'<rect width="100" height="100" fill="{PAPER}"/>\n  ' + placed(tile, 0.72))
files["icon-dark.svg"] = svg(f'<rect width="100" height="100" rx="22" fill="{DPAPER}"/>\n  ' + placed(mark(DINK, DMUT, DACC, weight=1.8), 0.78))

# 4. Wordmark lockups: "Spark" in Fraunces (SOFT 100, WONK 1, opsz 144, wght 400) as outlines
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

blob = hb.Blob.from_file_path(FONT)
face = hb.Face(blob)
font = hb.Font(face)
buf = hb.Buffer()
buf.add_str("Spark")
buf.guess_segment_properties()
hb.shape(font, buf, {"kern": True, "liga": True})
tt = TTFont(FONT)
gs = tt.getGlyphSet()
upem = tt["head"].unitsPerEm
order = tt.getGlyphOrder()
cap = tt["OS/2"].sCapHeight or int(upem * 0.7)

target_cap = 50  # cap height in lockup units (mark is 100 tall)
k = target_cap / cap
x = 0
paths = []
for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
    name = order[info.codepoint]
    pen = SVGPathPen(gs)
    tp = TransformPen(pen, (k, 0, 0, -k, (x + pos.x_offset) * k, 0))
    gs[name].draw(tp)
    paths.append(pen.getCommands())
    x += pos.x_advance
word_w = x * k
gap = 26
baseline = 50 + target_cap / 2
word = " ".join(paths)


def lockup(ink, mut, acc, wordcolor):
    w = 100 + gap + word_w
    body = mark(ink, mut, acc) + f'\n  <path transform="translate({100 + gap:g} {baseline:g})" fill="{wordcolor}" d="{word}"/>'
    return svg(body, vb=f"0 0 {w:.1f} 100")


files["spark-lockup.svg"] = lockup(INK, MUT, ACC, INK)
files["spark-lockup-dark.svg"] = lockup(DINK, DMUT, DACC, DINK)

for name, content in files.items():
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(content)

# 5. Rasters
from playwright.sync_api import sync_playwright

rasters = [
    ("favicon.svg", "favicon-16.png", 16),
    ("favicon.svg", "favicon-32.png", 32),
    ("favicon.svg", "favicon-48.png", 48),
    ("icon-any.svg", "icon-192.png", 192),
    ("icon-any.svg", "icon-512.png", 512),
    ("icon-maskable.svg", "icon-maskable-192.png", 192),
    ("icon-maskable.svg", "icon-maskable-512.png", 512),
    ("icon-monochrome.svg", "icon-monochrome-512.png", 512),
    ("apple-touch-icon.svg", "apple-touch-icon.png", 180),
    ("icon-dark.svg", "icon-dark-512.png", 512),
]
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for src, dst, size in rasters:
        page = browser.new_page(viewport={"width": size, "height": size}, color_scheme="light")
        markup = open(os.path.join(OUT, src)).read().replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)
        page.set_content(f'<html><body style="margin:0;background:transparent">{markup}</body></html>')
        page.screenshot(path=os.path.join(OUT, dst), omit_background=True, clip={"x": 0, "y": 0, "width": size, "height": size})
        page.close()
    browser.close()

from PIL import Image

imgs = [Image.open(os.path.join(OUT, f"favicon-{s}.png")).convert("RGBA") for s in (16, 32, 48)]
imgs[2].save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)], append_images=imgs[:2])
print("wrote", len(files), "svgs and", len(rasters) + 1, "rasters; wordmark width", round(word_w, 1))
