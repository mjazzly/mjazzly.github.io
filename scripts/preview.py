#!/usr/bin/env python3
"""Render the 1200 x 630 images a link shows on LinkedIn, WhatsApp, Slack or email.
Usage: python3 scripts/preview.py            (writes preview.png, preview-frames.png, preview-knowledge.png, preview-chapters.png, preview-routes.png and preview-tayori.png at the site root)
       python3 scripts/preview.py frames     (writes only the ones named: site, frames, knowledge, chapters, routes or tayori-terminal)
       python3 scripts/preview.py frames --to some/folder   (writes there, for a look before it replaces the live one)
Rerun if the name line, the four frames, a page's arrival band, Routes' description, a sky or the palette changes.

preview.png (the night): drawn by the site's own arrival band, night.css and night.js, settled and
seeded as the home page, so it is the night and never a picture of it: the grid in order with the gold seam rising
to its lit end, and beside it the home hero's own words: the eyebrow, the name between its silver and gold seams,
the role line and the address. Every word is read from index.html.

preview-frames.png (frames.html, in the Compass sky): one white card on the early morning, the title Frames and the
four frames as cells on the navy film strip, read from the index cards in frames.html, with their pictograms from
its icon sprite. The inks are the sky's blues, never black.

preview-<page>.png (page mode: knowledge, chapters and routes): the page itself is opened, so its arrival band
(header.arrival) is the picture, on the page's own sky: its kicker, its h1 and its arrival line, with the field and the
gold seam settled (reduced motion: fully drawn, the light lit, nothing forming), and the nav and the thread knots hidden.
One foot line sits at the bottom left, 72px from the left and 52px from the bottom: an 11px silver square (--silver),
the name in Manrope 800 at 22px, an 11px gold square (--gold), then the page's address in IBM Plex Mono at 19px. Every
word and the address are read from the page (Routes' title and line from its description, which names no route; the brand in its nav and its og:url), and the render fails if the foot line's
right edge comes within 24px of the field's left edge. To add a page, add it to PAGE_PREVIEWS. Frames keeps its film strip card
(above) and is not a page-mode image.

preview-tayori.png (place mode: tayori-terminal): a place of its own has no arrival band, so the picture is
the page's own first screen, opened at 1200 x 630 with reduced motion: the dusk, the still, the seam with the plane at
rest on its lit end, the card closed, and the nav with the name and the entry lit as the current page. No foot line: the
nav already carries the name and the place the reader is clicking into. The render fails when the title's or the lead's
words touch the still's opaque pixels (more than 10 per cent), when the call is cut by the picture's edge, or when the band
runs taller than the picture. To add a place, add it to PLACE_PREVIEWS.
"""
import functools, http.server, json, pathlib, re, socketserver, sys, threading
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
args = sys.argv[1:]
out_dir = root
if "--to" in args:
    out_dir = pathlib.Path(args[args.index("--to") + 1]).expanduser(); out_dir.mkdir(parents=True, exist_ok=True)
    del args[args.index("--to"):args.index("--to") + 2]

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">')

# the site's card: the home hero's own words
home = (root / "index.html").read_text(encoding="utf-8")
eyebrow = [p.strip() for p in re.sub(r"<[^>]+>", "|", re.search(r'<div class="eyebrow">(.*?)</div>', home, re.S).group(1)).split("|") if p.strip() and p.strip() != "·"]
name = re.search(r"<h1>(.*?)</h1>", home, re.S).group(1).strip()
role = re.search(r'<p class="role">(.*?)</p>', home, re.S).group(1).strip()
assert len(eyebrow) == 3 and name and role, "expected the home hero's eyebrow, name and role line in index.html"
site = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">""" + FONTS + """
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="motion.css"><link rel="stylesheet" href="night.css">
<style>
  html,body{margin:0;width:1200px;height:630px;overflow:hidden}
  header.arrival{width:1200px;height:630px;min-height:0}
  header.arrival::after{display:none}
  .arrival-in{padding:0 0 0 84px;justify-content:center;max-width:none}
  .arrival-in > *{max-width:640px}
  .pv-eyebrow{font-family:'IBM Plex Mono',monospace;font-size:21px;color:#9FBCD0}
  .pv-eyebrow span{color:#E2A93B;margin:0 10px}
  .pv-name{display:flex;align-items:baseline;gap:18px;font-weight:800;font-size:84px;letter-spacing:-.035em;line-height:1;color:#fff;margin:26px 0 28px}
  .pv-seam{display:inline-block;width:20px;height:20px;border-radius:5px;transform:translateY(-7px);flex:none}
  .pv-seam.silver{background:#7FB0CF}.pv-seam.gold{background:#E2A93B}
  .pv-role{font-weight:600;font-size:27px;line-height:1.38;color:#C9DCE8;letter-spacing:-.01em;max-width:500px}
  .pv-url{position:absolute;left:84px;bottom:56px;font-family:'IBM Plex Mono',monospace;font-size:21px;color:#9DB8CB;z-index:3}
</style></head><body>
<header class="arrival" data-seam="index">
  <canvas class="arrival-field" aria-hidden="true"></canvas>
  <svg class="arrival-seam" aria-hidden="true"></svg>
  <div class="arrival-in">
    <div class="pv-eyebrow">""" + "<span>·</span>".join(eyebrow) + """</div>
    <div class="pv-name"><i class="pv-seam silver"></i>""" + name + """<i class="pv-seam gold"></i></div>
    <div class="pv-role">""" + role + """</div>
  </div>
  <div class="pv-url">mjazzly.github.io</div>
</header>
<script src="night.js"></script>
</body></html>"""

# Frames: the four index cards from the page itself, so the image never says what the page does not
page = (root / "frames.html").read_text(encoding="utf-8")
sprite = re.search(r"<!--ICONS-->(.*?)<!--/ICONS-->", page, re.S).group(1)
cells = "".join(
    '<div class="cell"><span class="badge"><svg class="ic"><use href="#ic-%s"/></svg></span>'
    '<span class="id">%s</span><span class="what">%s</span></div>' % m
    for m in re.findall(r'<a class="tile entry"[^>]*><span class="badge"><svg class="ic" aria-hidden="true"><use href="#ic-([a-z-]+)"/></svg></span>'
                        r'<span class="sys-id">([^<]+)</span><div class="what">([^<]+)</div>', page))
assert cells.count('class="cell"') == 4, "expected the four FRAME index cards in frames.html"
frames_line = next(line for line in re.findall(r'<span class="go-line">([^<]+)</span>', page) if "frameworks" in line)   # the nav's own line for Frames
frames = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">""" + FONTS + """
<style>
  html,body{margin:0;width:1200px;height:630px;font-family:'Manrope',system-ui,sans-serif;color:#0F3A5F;font-variant-ligatures:no-common-ligatures;
            background:radial-gradient(120% 90% at 78% 30%,#F4F9FD 0%,#DCEAF5 42%,#CBDDED 100%)}
  .panel{position:absolute;left:60px;top:60px;right:60px;bottom:60px;background:#fff;border-radius:28px;padding:0 64px;box-sizing:border-box;
         display:flex;flex-direction:column;justify-content:center;box-shadow:0 1px 2px rgba(15,36,54,.06),0 12px 32px rgba(15,36,54,.1)}
  .eyebrow{font-family:'IBM Plex Mono',monospace;font-size:22px;color:#456B88;letter-spacing:.01em;margin-bottom:18px}
  .top{display:flex;align-items:baseline;justify-content:space-between}
  .name{font-weight:800;font-size:88px;letter-spacing:-.03em;line-height:1;color:#0F3A5F}
  .url{font-family:'IBM Plex Mono',monospace;font-size:22px;color:#456B88}
  .strip{position:relative;margin-top:34px;display:grid;grid-template-columns:repeat(4,1fr);gap:12px;background:#214A62;border-radius:14px;padding:32px 16px}
  .strip::before,.strip::after{content:"";position:absolute;left:20px;right:20px;height:10px;background:linear-gradient(90deg,rgba(220,232,241,.92) 0 13px,transparent 13px) 0 0/28px 10px repeat-x;border-radius:2px}
  .strip::before{top:11px}.strip::after{bottom:11px}
  .cell{background:#fff;border-radius:8px;padding:22px 20px 26px;display:grid;grid-template-columns:auto 1fr;align-items:center;column-gap:12px;row-gap:12px;align-content:start}
  .badge{display:flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:12px;background:rgba(44,95,124,.1);color:#2C5F7C}
  .ic{width:24px;height:24px}
  .id{font-family:'IBM Plex Mono',monospace;font-size:17px;color:#456B88}
  .what{grid-column:1 / -1;font-weight:800;font-size:22px;line-height:1.25;letter-spacing:-.01em;color:#0F3A5F}
</style></head><body>""" + sprite + """
<div class="panel">
  <div class="eyebrow">""" + frames_line + """</div>
  <div class="top"><div class="name">Frames</div><div class="url">mjazzly.github.io/frames.html</div></div>
  <div class="strip">""" + cells + """</div>
</div>
</body></html>"""

# Page mode: the page's own arrival band, read from the page itself (see the docstring)
PAGE_PREVIEWS = {"knowledge": "preview-knowledge.png", "chapters": "preview-chapters.png", "routes": "preview-routes.png"}
PAGE_CSS = """
html,body{margin:0 !important;overflow:hidden !important}
header.arrival{height:630px !important;min-height:0 !important;max-height:630px !important}
header.arrival::after,header.arrival nav.top,ul.thread-knots{display:none !important}
"""
# a page whose own band is short sets its words at the picture's size
PAGE_EXTRA = {"routes": ".arrival h1{font-size:60px !important;margin:16px 0 18px !important}.arrival-in > .arrival-line{font-size:22px !important;max-width:540px !important}"}
def words_from_description(body):
    """The page's band says the first route's words, so its picture says the page's own description instead: the part before
    the colon is the title and the part after it the line. It counts the routes and names none."""
    d = re.search(r'<meta name="description" content="([^"]+)"', body).group(1)
    title, line = d.split(": ", 1)
    assert title.count("one stop") == 1, "the description's first part should hold 'one stop' once"
    body = re.sub(r"(<header class=\"arrival\".*?<h1[^>]*>).*?(</h1>.*?<p class=\"arrival-line\"[^>]*>).*?(</p>)",
                  lambda m: m[1] + title.replace("one stop", "<em>one stop</em>") + m[2] + line[0].upper() + line[1:] + m[3], body, count=1, flags=re.S)
    return re.sub(r'<script src="routes\.js[^>]*></script>', "", body)   # it would write the first route's words back
PAGE_WORDS = {"routes": words_from_description}
FOOT_LEFT, FOOT_BOTTOM, FOOT_CLEAR = 72, 52, 24   # px: where the foot line sits, and how far it must stay from the field
# the foot line is built in the page, from the page's own brand, tokens and address; it returns what the check needs
PAGE_FOOT = """([left, bottom]) => {
  const band = document.querySelector('header.arrival'), brand = document.querySelector('nav.top .brand');
  const name = brand.querySelector('.brand-name'), kick = band.querySelector('.kicker');
  const url = document.querySelector('meta[property="og:url"]').content.replace(/^https?:\\/\\//, '');
  const root = getComputedStyle(document.documentElement), cs = (el, p) => getComputedStyle(el)[p];
  const foot = document.createElement('div');
  foot.style.cssText = 'position:absolute;z-index:3;left:' + left + 'px;bottom:' + bottom + 'px;display:flex;align-items:center;gap:9px;white-space:nowrap;line-height:1.6';
  const sq = c => { const i = document.createElement('i'); i.style.cssText = 'display:block;width:11px;height:11px;border-radius:3px;flex:none;background:' + c; return i; };
  const nm = document.createElement('span'); nm.textContent = name.textContent.trim();
  nm.style.cssText = 'font-weight:800;font-size:22px;font-family:' + cs(name, 'fontFamily') + ';color:' + cs(h1(), 'color');
  const ad = document.createElement('span'); ad.textContent = url;
  ad.style.cssText = 'margin-left:7px;font-weight:400;font-size:19px;font-family:' + cs(kick, 'fontFamily') + ';color:' + (root.getPropertyValue('--sky-card-ident').trim() || cs(kick, 'color'));
  function h1() { return band.querySelector('h1'); }
  foot.append(sq(root.getPropertyValue('--silver').trim()), nm, sq(root.getPropertyValue('--gold').trim()), ad);
  band.appendChild(foot);
  const b0 = band.getBoundingClientRect(), f = foot.getBoundingClientRect(), nb = Night.band();
  // the field's left edge: its leftmost cell's left edge (a cell is 0.58 of the grid step wide)
  const edge = Math.min(...nb.cells.map(c => c.x)) - nb.box.s * 0.29;
  return { url: url, footRight: f.right - b0.left, fieldLeft: edge, footLeft: f.left - b0.left, footBottom: b0.bottom - f.bottom, name: nm.textContent };
}"""

# Place mode: the place's own first screen (see the docstring)
PLACE_PREVIEWS = {"tayori-terminal": "preview-tayori.png"}
PLACE_CHECK = r"""() => {
  const bad = [], tt = document.querySelector('.tt'), T = tt.getBoundingClientRect(), vw = innerWidth, vh = innerHeight;
  if (T.height > vh + 0.5) bad.push('the band is ' + Math.round(T.height) + 'px tall, taller than the picture');
  const img = document.querySelector('.tt-terminal'), I = img.getBoundingClientRect(), clip = img.closest('.tt-sky').getBoundingClientRect();
  if (!img.complete || !img.naturalWidth) bad.push('the still did not load');
  const cv = document.createElement('canvas'); cv.width = img.naturalWidth; cv.height = img.naturalHeight;
  const g = cv.getContext('2d'); g.drawImage(img, 0, 0); const px = g.getImageData(0, 0, cv.width, cv.height).data;
  [['the title', 'h1'], ['the lead', '.tt-lead']].forEach(([what, sel]) => {
    const r = document.createRange(); r.selectNodeContents(document.querySelector('.tt ' + sel));
    for (const q of r.getClientRects())
      for (let y = Math.max(q.top, I.top, clip.top); y < Math.min(q.bottom, I.bottom, clip.bottom); y += 2)
        for (let x = Math.max(q.left, I.left, clip.left); x < Math.min(q.right, I.right, clip.right); x += 2) {
          const ix = Math.floor((x - I.left) / I.width * cv.width), iy = Math.floor((y - I.top) / I.height * cv.height);
          if (px[(iy * cv.width + ix) * 4 + 3] > 26) { bad.push(what + ' touches the still at ' + Math.round(x) + ', ' + Math.round(y)); return; }
        }
  });
  const go = document.querySelector('.tt-go').getBoundingClientRect();
  if (go.left < 0 || go.top < 0 || go.right > vw || go.bottom > vh) bad.push('the call is cut by the picture\'s edge');
  const card = document.querySelector('.tt-card');
  if (card && card.getClientRects().length) bad.push('the card is open');
  return bad;
}"""

pages = {"site": (site, "preview.png"), "frames": (frames, "preview-frames.png"), **{k: (None, v) for k, v in PAGE_PREVIEWS.items()},
         **{k: ("place", v) for k, v in PLACE_PREVIEWS.items()}}
chosen = args or list(pages)
assert all(c in pages for c in chosen), "unknown image: " + ", ".join(c for c in chosen if c not in pages)

# served over local http, as shot.py does: the site's card loads the site's own stylesheets and night.js
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
server.daemon_threads = True
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_address[1]}/"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1, reduced_motion="reduce")   # the band settled, nothing mid-draw
    for name_ in chosen:
        src, out = pages[name_]
        if src == "place":   # place mode: the page's own first screen, as it is served
            pp = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1, reduced_motion="reduce")
            pp.goto(BASE + name_ + ".html"); pp.evaluate("document.fonts.ready")
            pp.wait_for_function("(() => { const i = document.querySelector('.tt-terminal'); return i && i.complete && i.naturalWidth > 0; })()", timeout=10000)
            pp.wait_for_timeout(2500)   # the plane at rest on the lit end
            bad = pp.evaluate(PLACE_CHECK)
            if bad: sys.exit("FAIL %s: %s" % (name_, "; ".join(bad)))
            pp.screenshot(path=str(out_dir / out)); pp.close()
            print("wrote " + str(out_dir / out)); continue
        if src is None:   # page mode: the real page, its own sky, its band stretched to the picture
            pp = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1, reduced_motion="reduce")
            def stretch(route, request, extra=PAGE_EXTRA.get(name_, ""), words=PAGE_WORDS.get(name_, str)):   # the page as served, with the picture's rules in its head before night.js lays the band out
                r = route.fetch(); route.fulfill(response=r, body=words(r.text()).replace("</head>", "<style>" + PAGE_CSS + extra + "</style></head>", 1))
            pp.route(BASE + name_ + ".html", stretch)
            pp.goto(BASE + name_ + ".html"); pp.evaluate("document.fonts.ready"); pp.wait_for_timeout(1500)
            m = pp.evaluate(PAGE_FOOT, [FOOT_LEFT, FOOT_BOTTOM])
            room = m["fieldLeft"] - m["footRight"]
            print("  %s: address %s, foot line %.0f to %.0f px, field starts at %.0f px, %.0f px clear" % (name_, m["url"], m["footLeft"], m["footRight"], m["fieldLeft"], room))
            if room < FOOT_CLEAR:
                sys.exit("FAIL %s: the foot line ends %.0f px from the field's left edge; it must stay %d px clear" % (name_, room, FOOT_CLEAR))
            pp.wait_for_timeout(300); pp.screenshot(path=str(out_dir / out)); pp.close()
            print("wrote " + str(out_dir / out)); continue
        pg.route(BASE + "__preview.html", lambda route, request, src=src: route.fulfill(content_type="text/html; charset=utf-8", body=src))   # a page that exists only for this picture
        pg.goto(BASE + "__preview.html"); pg.wait_for_timeout(2500)
        pg.screenshot(path=str(out_dir / out))
        pg.unroute(BASE + "__preview.html")
        print("wrote " + str(out_dir / out))
    b.close()
