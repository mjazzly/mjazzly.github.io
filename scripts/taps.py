#!/usr/bin/env python3
"""The tap targets on the Chapters timeline (1 Dec 2026).

A dot on the timeline is small, and on a phone the whole drawing is drawn at about half size, so a dot's own
round target is about 11px across: too small for a finger. This script gives every dot one invisible rectangle,
<rect class="tap">, written as the first child of its link in chapters.html. night.css shows the rectangles to
a finger only (pointer: coarse); a mouse keeps the small round target, so a name never shows from far away.

Each rectangle reaches REACH units from its dot in every direction (24px across on a 390px phone), and stops
half way to a neighbour: the next dot in the same stack above or below, and the nearest column of dots to the
left or right. So stacked dots share one column, no rectangle covers another dot, and none overlaps another.

Run it after adding or moving a dot:   python3 scripts/taps.py
check.py runs it with --check and fails when the page is behind its dots.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "chapters.html"
REACH = 21.8   # half of 24px at the scale a 390px phone draws the timeline (560 units across about 308px)

src = PAGE.read_text(encoding="utf-8")
svg = re.search(r'<svg class="[^"]*\btimeline\b[^"]*".*?</svg>', src, re.S)
if not svg: sys.exit("chapters.html: no timeline drawing found")
links = list(re.finditer(r'(<a [^>]*>)(?:<rect class="tap"[^>]*/>)?(.*?</a>)', svg.group(0), re.S))
dots = []
for m in links:
    c = re.search(r'<circle class="note[^"]*" cx="([\d.]+)" cy="([\d.]+)"', m.group(2))
    if not c: sys.exit("chapters.html: a timeline link without its dot: " + m.group(1))
    dots.append((float(c.group(1)), float(c.group(2))))
columns = sorted({x for x, _ in dots})

def cell(x, y):
    left = max([x - REACH] + [(x + c) / 2 for c in columns if c < x][-1:])
    right = min([x + REACH] + [(x + c) / 2 for c in columns if c > x][:1])
    above = [(y + oy) / 2 for ox, oy in dots if ox == x and oy < y]
    below = [(y + oy) / 2 for ox, oy in dots if ox == x and oy > y]
    top = max([y - REACH] + ([max(above)] if above else []))
    bottom = min([y + REACH] + ([min(below)] if below else []))
    return left, top, right - left, bottom - top

n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
out, at = [], 0
body = svg.group(0)
for m, (x, y) in zip(links, dots):
    l, t, w, h = cell(x, y)
    out.append(body[at:m.start()] + m.group(1) + f'<rect class="tap" x="{n(l)}" y="{n(t)}" width="{n(w)}" height="{n(h)}"/>' + m.group(2))
    at = m.end()
new = src[:svg.start()] + "".join(out) + body[at:] + src[svg.end():]

if "--check" in sys.argv:
    if new != src: sys.exit("chapters.html: the timeline's tap targets are behind its dots")
    print(f"taps: {len(dots)} targets match the timeline's dots")
else:
    PAGE.write_text(new, encoding="utf-8")
    print(f"chapters.html: {len(dots)} tap targets written")
