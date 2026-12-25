#!/usr/bin/env python3
"""Render each page to a PNG with headless Chromium, for review before a commit.
Usage: python3 scripts/shot.py out_dir [page ...]   (defaults to every page)
       python3 scripts/shot.py out_dir --tour       (every stop of both walks, as a reader lands on it)
       python3 scripts/shot.py out_dir --tour data  (one walk only: ai or data)
       python3 scripts/shot.py out_dir --calm [page ...]   (as a reader who reduces motion sees it; files end -calm)
       python3 scripts/shot.py out_dir --nojs [page ...]   (without JavaScript; files end -nojs)
       python3 scripts/shot.py out_dir --size 640x960,680x900 [page ...]   (those sizes in place of the usual four; files end -640x960)
A page with "What it teaches" (Tayori Terminal) is also shot with it open (files end -open).
Drawings and reveals are played by scrolling the page to the bottom first.
The site is served over local http while it renders (30 Nov 2026): view transitions and some browser features
need a real origin, which a file address is not.
"""
import sys, re, json, pathlib, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
from routes import addresses
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
CALM, NOJS = "--calm" in sys.argv, "--nojs" in sys.argv
SUFFIX = ("-calm" if CALM else "") + ("-nojs" if NOJS else "")
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
server.daemon_threads = True
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_address[1]}/"
def opts(**kw):
    if CALM: kw["reduced_motion"] = "reduce"
    if NOJS: kw["java_script_enabled"] = False
    return kw
if "--tour" in sys.argv:
    # each stop that is on, of each walk (or only the one named after --tour: ai or data), opened at its own address,
    # the window as the reader sees it on arrival; a stop marked foot is shot again on a phone after Show me,
    # to see the tour card and the page's own question card clear of each other
    src = (root / "tour.js").read_text()
    pick = sys.argv[sys.argv.index("--tour") + 1:sys.argv.index("--tour") + 2]
    walks = [(name, pre, mark) for name, pre, mark in (("ai", "", "STOPS"), ("data", "data-", "STOPS:data")) if not pick or pick[0] == name]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, pre, mark in walks:
            stops = [x for x in json.loads(re.search(r"/\*" + re.escape(mark) + r"\*/(.*?)/\*/" + re.escape(mark) + r"\*/", src, re.S).group(1)) if x["on"]]
            for k, st in enumerate(stops, 1):
                for width, height, tag in ((1180, 900, "desktop"), (390, 844, "phone")):
                    pg = b.new_page(viewport={"width": width, "height": height})
                    pg.goto(BASE + st["page"] + f"?tour={pre}{k}#{st['anchor']}"); pg.wait_for_timeout(3000)
                    pg.screenshot(path=str(out / f"tour-{name}-{k}-{tag}.png"))
                    if st.get("foot") and tag == "phone":
                        pg.locator(f"#{st['anchor']} button", has_text="Show me").first.click(); pg.wait_for_timeout(1500)
                        pg.screenshot(path=str(out / f"tour-{name}-{k}-{tag}-shown.png"))
                    pg.close()
        b.close()
    print("done"); sys.exit()
SIZES = ((1180, 900, "desktop"), (390, 900, "phone"), (744, 1133, "tablet-744"), (820, 1180, "tablet-820"))
if "--size" in sys.argv:
    SIZES = tuple((int(w), int(h), f"{w}x{h}") for w, h in (x.split("x") for x in sys.argv.pop(sys.argv.index("--size") + 1).split(",")))
pages = [a for a in sys.argv[2:] if not a.startswith("--")] or ["index.html", "systems.html", "routes.html", "built.html", "aiwork.html", "dashboards.html", "clarity.html", "frames.html", "deconstruct.html", "scorecard.html", "output-01.html", "output-01-board.html", "output-02.html", "output-03.html", "output-04.html", "output-06.html", "casefiles.html", "operator.html", "models.html", "knowledge.html", "chapters.html", "tayori-terminal.html"]
pages = [v for a in pages for v in ([x for x, _ in addresses()] if a == "routes.html" else [a])]   # routes.html is every route on it (files routes-..., routes-banking-...)
with sync_playwright() as p:
    b = p.chromium.launch()
    for page in pages:
        stem = page.replace(".html", "").replace("#", "-")
        # 744 (an iPad mini upright) and 820 (an iPad upright) joined on 1 Dec 2026: every round is looked at there too
        for width, height, tag in SIZES:
            pg = b.new_page(**opts(viewport={"width": width, "height": height}))
            pg.goto(BASE + page); pg.wait_for_timeout(600)
            # scroll through so every section reveals and every drawing plays, then settle
            h = pg.evaluate("document.body.scrollHeight")
            for y in range(0, h, 500):
                pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(120)
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(2800)
            pg.screenshot(path=str(out / f"{stem}-{tag}{SUFFIX}.png"), full_page=True)
            if not NOJS and pg.locator(".tt-ask").count():   # the page again with its card open
                pg.locator(".tt-ask").click(); pg.wait_for_timeout(500); pg.mouse.move(1, 1)
                pg.screenshot(path=str(out / f"{stem}-{tag}{SUFFIX}-open.png"), full_page=True)
            pg.close()
    b.close()
print("done")
