#!/usr/bin/env python3
"""The site's navigation: three shelves (Craft, Compass, Bookshelf), each
opening a panel with one line under every page, written into every page in
place of the <nav class="top"> block. Edit GROUPS here, run it, never hand-edit
a page's nav.

It also writes each night page's ending (30 Nov 2026), "Next along the seam", between
<!--NEXT--> markers: one link to the next page in READING_ORDER, drawn as a short gold
seam that rises to it, with the page's line from GROUPS under its name.

It also writes the one place of its own (Tayori Terminal, 11 Dec 2026), last after the shelves: a plain link with no
menu, a small gold paper plane before its words (the one gold pictogram on the site), on the name's row on phones. A
place is on no shelf and out of READING_ORDER, so its page carries no ending and no page's ending points at it.

Run from the repo root:  python3 scripts/nav.py
"""
import pathlib, re, math

GROUPS = [
    ("craft", "Craft", "wrench", "What I have made, and the record behind each piece", [
        ("aiwork.html",    "AI Work",    "cpu",    "Ten AI systems, each with its test record"),
        ("dashboards.html", "Dashboards", "chart", "Two dashboards, two decisions, every number checked"),
        ("casefiles.html", "Case Files", "folder", "Four cases from delivery work, told end to end"),
        ("built.html",     "Built",      "puzzle", "Everything built with Claude, from prompt to app"),
        ("systems.html",   "Systems",    "layers", "The systems behind the work, and my stack"),
        ("routes.html",    "Routes",     "route",  "Industry terms, one stop at a time"),
    ]),
    ("compass", "Compass", "compass", "How I think, decide and work", [
        ("operator.html", "Operator", "user",   "How I work, read through three assessments"),
        ("models.html",   "Models",   "repeat", "The five models I build by"),
        ("clarity.html",  "Clarity",  "zap",    "Four short games on working with AI"),
        ("frames.html",   "Frames",   "frame",  "Four frameworks for AI at work"),
        ("deconstruct.html", "Deconstruct", "unstack", "Three outputs taken apart, one question at a time"),
    ]),
    ("bookshelf", "Bookshelf", "book", "Ideas I keep, from other people and my own", [
        ("knowledge.html", "Knowledge", "bookmark", "Ideas worth keeping, learned from other people"),
        ("chapters.html",  "Chapters",  "sprout",   "Lessons from the road, in my own words"),
    ]),
]

# places of their own beside the shelves: a plain link each, written after the last shelf (11 Dec 2026)
PLACES = [("tayori-terminal.html", "Tayori Terminal")]
PLACE_PAGES = [href for href, _ in PLACES]
# the terminal's paper plane, heading up and to the right, in the nav's gold (--sky-mark); its right wing shaded
PLANE = ('<svg class="pp" viewBox="0 0 24 24" aria-hidden="true"><g transform="rotate(45 12 12) translate(0 1)">'
         '<path fill="currentColor" d="M12 2.2 21 19.8 12 17 3 19.8Z"/><path fill="#0F2436" fill-opacity=".26" d="M12 2.2 21 19.8 12 17Z"/></g></svg>')

# which page each file counts as (pages that live under an entry point at it)
HERE = {
    "scorecard.html": "aiwork.html", "output-01.html": "aiwork.html", "output-01-board.html": "aiwork.html",
    "output-02.html": "aiwork.html", "output-03.html": "aiwork.html", "output-04.html": "aiwork.html",
    "output-06.html": "aiwork.html",
}

PAGES = ["index.html", "systems.html", "routes.html", "built.html", "aiwork.html", "dashboards.html", "clarity.html", "frames.html", "deconstruct.html", "scorecard.html", "output-01.html", "output-01-board.html", "output-02.html", "output-03.html", "output-04.html", "output-06.html", "casefiles.html", "operator.html", "models.html", "knowledge.html", "chapters.html", "tayori-terminal.html"]

# the seam's route through the site (the night brief): each page's ending links the next, and Chapters returns home
READING_ORDER = ["index.html", "aiwork.html", "dashboards.html", "casefiles.html", "built.html", "systems.html", "routes.html", "frames.html",
                 "clarity.html", "deconstruct.html", "models.html", "operator.html", "knowledge.html", "chapters.html"]
HOME_LINE = "Where the four threads start"

def next_of(page):
    """The page the ending points at: the next in READING_ORDER; a page that hangs from another (Scorecard, the output pages) points back to it."""
    if page in READING_ORDER:
        return READING_ORDER[(READING_ORDER.index(page) + 1) % len(READING_ORDER)]
    return HERE.get(page, "index.html")

# a page that hangs from AI Work ends on the entry it hangs from (1 Dec 2026), whose fold opens on arrival, so a reader
# who pressed "See the output" comes back to where they were, never to the top of the page
ENTRY = {
    "scorecard.html": "work-05", "output-01.html": "work-01", "output-01-board.html": "work-01",
    "output-02.html": "work-02", "output-03.html": "work-03", "output-04.html": "work-04", "output-06.html": "work-06",
}

def next_href(page):
    """Where the ending's link lands: the next page, at its entry when the page hangs from one."""
    return next_of(page) + ("#" + ENTRY[page] if page in ENTRY else "")

def _bez(p0, p1, p2, p3, n):
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))
            for t in (i / n for i in range(n + 1))]

def _brush(pts, width=2.4, frac=0.3):
    """The same brushstroke as Night.brush in night.js: it begins thin and faint at its start (the lower left),
    holds its width and grows brighter as it rises, from 70 per cent to full gold, and arrives lit, as Night.light
    does: a plain gold dot 2.5 times the line's width over a soft halo that fades to nothing at 7 times the dot's
    radius. Gold marks are plain lines and plain dots, never outlined or ringed."""
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = L[-1]; t = tot * frac; n = len(pts)
    op = lambda x: round(0.7 + 0.3 * x / tot, 3)
    def half(x):
        k = max(0.0, min(x / t, 1.0)); return width * k * k * (3 - 2 * k) / 2
    nrm = []
    for j in range(n):
        a, b = pts[max(0, j - 1)], pts[min(n - 1, j + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
        nrm.append((-dy / d, dx / d))
    def shape(i0, i1):
        left = [f"{pts[k][0] + nrm[k][0] * half(L[k]):.1f} {pts[k][1] + nrm[k][1] * half(L[k]):.1f}" for k in range(i0, i1 + 1)]
        right = [f"{pts[k][0] - nrm[k][0] * half(L[k]):.1f} {pts[k][1] - nrm[k][1] * half(L[k]):.1f}" for k in range(i1, i0 - 1, -1)]
        return "M" + " L".join(left + right) + " Z"
    iA = next(i for i in range(n) if L[i] >= t)
    # The ink is one shape in full gold, and its strength (0 to 70 per cent along the taper, then 70 to 100) is a
    # luminance mask made of the same two pieces as opaque greys, the line first and the taper over it, so where they
    # meet one covers the other and nothing doubles: no brighter spot at the join (12 Dec 2026, as Night.brush). Each
    # mask piece is stroked 2 units past the ink so the ink keeps its own edge. Their paint is their own style, since
    # night.css sets every gradient stop in the ending to the sky's gold.
    def grey(v): c = f"{v * 100:.1f}%"; return f"rgb({c},{c},{c})"
    def grad(gid, p, q, a, b):
        return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}">'
                f'<stop offset="0" style="stop-color:{grey(a)}"/><stop offset="1" style="stop-color:{grey(b)}"/></linearGradient>')
    def piece(gid, i0, i1):
        return (f'<path style="fill:url(#{gid});stroke:url(#{gid});stroke-width:4;stroke-linejoin:round" d="{shape(i0, i1)}"/>')
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; m = width + 4
    mask = (f'<mask id="next-m" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="{min(xs) - m:.1f}" y="{min(ys) - m:.1f}" '
            f'width="{max(xs) - min(xs) + 2 * m:.1f}" height="{max(ys) - min(ys) + 2 * m:.1f}" color-interpolation="sRGB" style="mask-type:luminance">'
            + piece("next-b", iA - 1, n - 1) + piece("next-a", 0, iA) + '</mask>')
    x, y = pts[-1]; r = 1.25 * width; R = 7 * r
    halo = ('<radialGradient id="next-h"><stop offset="0" stop-color="#E2A93B" stop-opacity="0.35"/><stop offset="0.3" stop-color="#E2A93B" stop-opacity="0.24"/>'
            '<stop offset="0.62" stop-color="#E2A93B" stop-opacity="0.1"/><stop offset="1" stop-color="#E2A93B" stop-opacity="0"/></radialGradient>')
    return ('<svg viewBox="0 0 120 72" aria-hidden="true"><defs>' + grad("next-a", pts[0], pts[iA], 0, op(L[iA])) + grad("next-b", pts[iA - 1], pts[-1], op(L[iA - 1]), 1) + mask + halo + '</defs>'
            f'<path fill="#E2A93B" mask="url(#next-m)" d="{shape(0, n - 1)}"/>'
            f'<g class="seam-light"><circle class="seam-halo" cx="{x:.1f}" cy="{y:.1f}" r="{R:.1f}" fill="url(#next-h)"/><circle class="seam-dot" cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}"/></g></svg>')

# the short seam that rises to the next page: the curve M4 68 C34 66 52 54 70 38 S100 10 114 8, inked as a brushstroke
BRUSH = _brush(_bez((4, 68), (34, 66), (52, 54), (70, 38), 30)[:-1] + _bez((70, 38), (88, 22), (100, 10), (114, 8), 30))

# the horizon between skies (1 Dec 2026): on the last page of a shelf in the reading order the ending glimpses the
# next shelf's sky (night.css draws it from data-next-sky); Chapters' next sky is home's night. Home is on no shelf,
# so it never carries one, and a page that hangs from another never does either.
SHELF = {href: gid for gid, _, _, _, items in GROUPS for href, *_ in items}

def next_sky(page):
    if page not in READING_ORDER or page == "index.html": return None
    here, there = SHELF.get(page), SHELF.get(next_of(page))
    return None if here == there else (there or "night")

def ending(page):
    to = next_of(page)
    sky = next_sky(page)
    if to == "index.html":
        name, line = "Home", HOME_LINE
    else:
        name, line = next((n, d) for _, _, _, _, items in GROUPS for href, n, _, d in items if href == to)
    return ('<nav class="next-seam"' + (f' data-next-sky="{sky}"' if sky else '') + ' aria-label="Next along the seam"><a href="' + next_href(page) + '">' + BRUSH +
            '<span class="next-k">Next along the seam</span><span class="next-name">' + name + '</span><span class="next-line">' + line + '</span></a></nav>')

def ic(name, cls="ic"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#ic-{name}"/></svg>'

def nav(page):
    here = HERE.get(page, page)
    home = page == "index.html"
    out = [f'<nav class="top{" is-home" if home else ""}" aria-label="Site"><a class="skip" href="#main">Skip to the content</a><div class="wrap">',
           '  <a class="brand" href="index.html"><span class="seam silver" aria-hidden="true"></span><span class="brand-name">Megat Jazly</span><span class="seam" aria-hidden="true"></span></a>',
           '  <div class="shelves">']
    for gid, label, icon, line, items in GROUPS:
        mine = any(href == here for href, *_ in items) and not home
        out.append(f'    <details class="shelf{" active" if mine else ""}" data-shelf="{gid}">')
        out.append(f'      <summary aria-controls="menu-{gid}">{label}{ic("chevron", "ic chev")}</summary>')
        out.append(f'      <div class="menu" id="menu-{gid}"><div class="wrap"><div class="menu-card">')
        out.append(f'        <div class="menu-head"><span class="badge badge-s">{ic(icon)}</span><span><b>{label}</b><span class="menu-line">{line}</span></span></div>')
        out.append('        <div class="menu-items">')
        for href, name, pic, desc in items:
            cur = ' aria-current="page"' if href == here else ""
            out.append(f'          <a class="go" href="{href}"{cur}><span class="badge badge-s">{ic(pic)}</span><span><b>{name}</b><span class="go-line">{desc}</span></span></a>')
        out.append('        </div>')
        out.append('      </div></div></div>')
        out.append('    </details>')
    out.append('  </div>')
    for href, label in PLACES:
        cur = ' active" aria-current="page' if href == page else ""
        out.append(f'  <a class="place{cur}" href="{href}">{PLANE}{label}</a>')
    out.append('</div></nav>')
    return "\n".join(out)

if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    for page in PAGES:
        p = root / page
        if not p.exists(): continue
        s = p.read_text(encoding="utf-8")
        s, n = re.subn(r'<nav class="top[^"]*"[^>]*>.*?</nav>', lambda m: nav(page), s, count=1, flags=re.S)
        # the skip link lands on the first wrap after the nav (5 Nov 2026): a keyboard reader jumps the menus in one key
        if 'id="main"' not in s:
            s = re.sub(r'(</nav>\s*)<div class="wrap"(?! id=)>', r'\1<div class="wrap" id="main" tabindex="-1">', s, count=1)
        # the ending, on a page that carries its markers
        s = re.sub(r"<!--NEXT-->.*?<!--/NEXT-->", lambda m: "<!--NEXT-->\n" + ending(page) + "\n<!--/NEXT-->", s, flags=re.S)
        p.write_text(s, encoding="utf-8")
        print(page, "nav written" if n else "NO NAV FOUND")
