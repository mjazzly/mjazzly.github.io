#!/usr/bin/env python3
"""Render the 1200 x 630 images a link shows on LinkedIn, WhatsApp, Slack or email.
Usage: python3 scripts/preview.py            (writes preview.png and preview-frames.png at the site root)
       python3 scripts/preview.py frames     (writes only the one named: site or frames)
       python3 scripts/preview.py frames --to some/folder   (writes there, for a look before it replaces the live one)
Rerun if the name line, the four frames or the palette changes.

preview.png (1 Dec 2026, the night): drawn by the site's own arrival band, night.css and night.js, settled and
seeded as the home page, so it is the night and never a picture of it: the grid in order with the gold seam rising
to its lit end, and beside it the home hero's own words: the eyebrow, the name between its silver and gold seams,
the role line and the address. Every word is read from index.html.

preview-frames.png (frames.html, in the Compass sky): one white card on the early morning, the title Frames and the
four frames as cells on the navy film strip, read from the index cards in frames.html, with their pictograms from
its icon sprite. The inks are the sky's blues, never black.
"""
import functools, http.server, pathlib, re, socketserver, sys, threading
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

pages = {"site": (site, "preview.png"), "frames": (frames, "preview-frames.png")}
chosen = args or list(pages)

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
        pg.route(BASE + "__preview.html", lambda route, request, src=src: route.fulfill(content_type="text/html; charset=utf-8", body=src))   # a page that exists only for this picture
        pg.goto(BASE + "__preview.html"); pg.wait_for_timeout(2500)
        pg.screenshot(path=str(out_dir / out))
        pg.unroute(BASE + "__preview.html")
        print("wrote " + str(out_dir / out))
    b.close()
