#!/usr/bin/env python3
"""The standing check on the band and the shelf menus (1 Dec 2026), in Chromium and in Playwright's WebKit.
Usage: python3 scripts/bands.py                 (every page, every size, both engines)
       python3 scripts/bands.py --quick         (every page at 390x844, 744x1133, 820x1180 and 1280x800, both engines)
       python3 scripts/bands.py index.html chapters.html --size 744x1133 --engine webkit

On every page, at every size:
- each of the three menus, opened by touch: every item is fully on screen inside its card and is the element under a
  tap at its centre (a menu taller than the screen scrolls inside itself until the item shows); the menu is above
  everything else on the page; the page behind does not move; it closes on a tap outside and on Escape;
- no word in the band shares ground with a cell of the field, the seam or its light: where each cell starts, where
  it settles, and on home once the order is found;
- every icon in a menu is 3:1 or better against its badge, on all four skies;
- no sideways scroll.
Exit code 1 on any failure. scripts/check.py runs the quick form when the band's or the menu's files have changed.
"""
import sys, pathlib, threading, functools, http.server, socketserver, json
from concurrent.futures import ProcessPoolExecutor

root = pathlib.Path(__file__).resolve().parent.parent
# the sizes every round is tested at; 744x1133 (an iPad mini upright) and 820x1180 (an iPad upright) joined on 1 Dec 2026
SIZES = [(320, 568), (360, 740), (390, 844), (430, 932), (844, 390), (600, 960), (700, 900), (744, 1133), (768, 1024),
         (820, 1180), (834, 1194), (1024, 1366), (1133, 744), (1180, 820), (1280, 800), (1470, 900)]
QUICK = [(390, 844), (744, 1133), (820, 1180), (1280, 800)]
ENGINES = ["chromium", "webkit"]

# every word drawn in the band (the header, the nav's name and shelves, the title, the line, the knots), as boxes
WORDS_JS = r"""() => {
  var band = document.querySelector('header.arrival, header.field'), b = band.getBoundingClientRect(), out = [];
  var w = document.createTreeWalker(band, NodeFilter.SHOW_TEXT), n;
  while ((n = w.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    var el = n.parentElement, cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || el.closest('.menu, .skip, template')) continue;
    var r = document.createRange(); r.selectNodeContents(n);
    [].forEach.call(r.getClientRects(), function (q) {
      if (q.width < 1 || q.height < 1) return;
      out.push({ t: n.nodeValue.trim().slice(0, 28), l: q.left - b.left, t0: q.top - b.top, r: q.right - b.left, b: q.bottom - b.top });
    });
  }
  return { words: out, w: b.width, h: b.height };
}"""

MENU_JS = r"""(shelf) => {
  var d = document.querySelector('nav.top .shelf[data-shelf="' + shelf + '"]'), card = d.querySelector('.menu-card');
  var vw = document.documentElement.clientWidth, vh = window.innerHeight, c = card.getBoundingClientRect(), bad = [];
  if (!d.classList.contains('is-open')) return { bad: ['did not open'] };
  if (c.left < -0.5 || c.right > vw + 0.5) bad.push('card runs off the side: ' + Math.round(c.left) + ' to ' + Math.round(c.right));
  var scrolls = card.scrollHeight > card.clientHeight + 1;
  if (!scrolls && (c.top < -0.5 || c.bottom > vh + 0.5)) bad.push('card is cut by the screen and does not scroll: ' + Math.round(c.top) + ' to ' + Math.round(c.bottom) + ' of ' + vh);
  var items = [].slice.call(d.querySelectorAll('.go'));
  items.forEach(function (a, i) {
    if (scrolls) card.scrollTop = Math.max(0, a.offsetTop - 8 - (card.clientHeight - a.offsetHeight) / 2);
    var q = a.getBoundingClientRect(), cc = card.getBoundingClientRect(), name = a.querySelector('b').textContent + (i === items.length - 1 ? ' (last)' : '');
    if (q.left < -0.5 || q.top < -0.5 || q.right > vw + 0.5 || q.bottom > vh + 0.5) bad.push(name + ': not fully on screen (' + [q.left, q.top, q.right, q.bottom].map(Math.round) + ' in ' + vw + 'x' + vh + ')');
    if (q.left < cc.left - 0.5 || q.top < cc.top - 0.5 || q.right > cc.right + 0.5 || q.bottom > cc.bottom + 0.5) bad.push(name + ': cut by its card');
    var hit = document.elementFromPoint((q.left + q.right) / 2, (q.top + q.bottom) / 2);
    if (!hit || !a.contains(hit)) bad.push(name + ': a tap at its centre lands on ' + (hit ? hit.tagName.toLowerCase() + '.' + String(hit.className.baseVal === undefined ? hit.className : hit.className.baseVal).split(' ').join('.') : 'nothing'));
    // every corner of an item is the menu's too: nothing on the page paints over it
    [[q.left + 3, q.top + 3], [q.right - 3, q.top + 3], [q.left + 3, q.bottom - 3], [q.right - 3, q.bottom - 3]].forEach(function (p) {
      var h2 = document.elementFromPoint(p[0], p[1]);
      if (!h2 || !card.contains(h2)) bad.push(name + ': covered at a corner by ' + (h2 ? h2.tagName.toLowerCase() : 'nothing'));
    });
  });
  if (scrolls) card.scrollTop = 0;
  // every pictogram in the menu reads against its badge: 3:1 or better, on every sky
  function rgba(c) { var m = c.match(/[\d.]+/g).map(Number); return [m[0], m[1], m[2], m.length > 3 ? m[3] : 1]; }
  function ground(el) {   // the colour behind an element, each layer laid over the one under it, down to the white card
    var layers = [];
    for (var e = el; e && e !== card.parentElement; e = e.parentElement) { var c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    var out = [255, 255, 255];
    layers.reverse().forEach(function (c) { out = out.map(function (v, i) { return c[i] * c[3] + v * (1 - c[3]); }); });
    return out;
  }
  function lum(c) { var v = c.slice(0, 3).map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  [].forEach.call(card.querySelectorAll('.badge'), function (bd) {
    var ic = bd.querySelector('.ic'); if (!ic) { bad.push('a badge without its icon'); return; }
    var bg = ground(bd), fg = rgba(getComputedStyle(ic).color), mix = bg.map(function (v, i) { return fg[i] * fg[3] + v * (1 - fg[3]); });
    var a = lum(mix), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    var name = (bd.parentElement.querySelector('b') || {}).textContent || 'a badge';
    if (ratio < 3) bad.push(name + ': its icon is ' + ratio.toFixed(2) + ':1 against its badge (3:1 or better)');
  });
  // a place outside the menu to tap
  var out = null;
  [[vw / 2, vh - 5], [5, vh - 5], [vw - 5, vh - 5], [5, vh / 2], [vw / 2, 4]].some(function (p) {
    var h = document.elementFromPoint(p[0], p[1]);
    if (h && !h.closest('.menu-card') && !h.closest('summary')) { out = p; return true; }
  });
  return { bad: bad, scrolls: scrolls, out: out, sw: document.documentElement.scrollWidth, vw: vw, mid: [(c.left + c.right) / 2, (c.top + c.bottom) / 2] };
}"""

def overlaps(word, x, y, half):
    return word["l"] < x + half and word["r"] > x - half and word["t0"] < y + half and word["b"] > y - half

def near_seg(word, a, b):
    # distance from a box to a segment, by sampling the segment
    best = 1e9
    for k in range(9):
        t = k / 8; x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        dx = max(word["l"] - x, 0, x - word["r"]); dy = max(word["t0"] - y, 0, y - word["b"])
        best = min(best, (dx * dx + dy * dy) ** 0.5)
    return best

def band_faults(words, data, home):
    bad = []; box = data["box"]; s = box["s"]
    for w in words:
        for c in data["cells"]:
            half = (c.get("size", s * 0.58)) / 2
            spots = [("settled", c["x"], c["y"])] + ([] if home else [("on arrival", c["x"] + c["ox"], c["y"] + c["oy"])])
            hit = [name for name, x, y in spots if overlaps(w, x, y, half)]
            if hit: bad.append(f'"{w["t"]}" is under a cell of the field ({hit[0]})'); break
        seam = data["seam"]
        if any(near_seg(w, seam[i - 1], seam[i]) < 1.5 for i in range(1, len(seam))): bad.append(f'"{w["t"]}" is crossed by the seam')
        end = seam[-1]; halo = box["reach"] - 6
        if near_seg(w, end, end) < halo: bad.append(f'"{w["t"]}" is inside the seam\'s light')
    return sorted(set(bad))

def run(job):
    engine, pages, sizes = job
    from playwright.sync_api import sync_playwright
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    faults = []; done = 0
    with sync_playwright() as p:
        b = getattr(p, engine).launch()
        for page in pages:
            home = page == "index.html"
            for w, h in sizes:
                where = f"{page} {w}x{h} {engine}"
                def fail(msg):
                    if f"{where}: {msg}" not in faults: faults.append(f"{where}: {msg}")
                ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=True)
                pg = ctx.new_page()
                try:
                    pg.goto(base + page); pg.wait_for_function("document.fonts.status === 'loaded'", timeout=8000); pg.wait_for_timeout(900)
                    # ---- sideways scroll
                    sw = pg.evaluate("(() => { window.scrollTo(200, 0); var x = window.scrollX; window.scrollTo(0, 0); return [document.documentElement.scrollWidth, document.documentElement.clientWidth, x]; })()")
                    if sw[0] > sw[1] + 1 or sw[2]: fail(f"scrolls sideways ({sw[0]} wide in {sw[1]}, moved {sw[2]})")
                    # ---- the band
                    if home:
                        pg.locator("#orderBtn").tap(); pg.wait_for_timeout(350)
                        data = pg.evaluate("window.Night && window.Night.home ? window.Night.home() : null")
                    else:
                        data = pg.evaluate("window.Night && window.Night.band ? window.Night.band() : null")
                    got = pg.evaluate(WORDS_JS)
                    if not data or not data["cells"]: fail("the band drew no field")
                    else:
                        side = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--band-side').trim() !== '0'")
                        if side != data["box"]["side"]: fail("the script and the stylesheet disagree on the layout")
                        for msg in band_faults(got["words"], data, home): fail(msg)
                        if data["box"]["x1"] > got["w"] + 0.5 or data["box"]["y1"] > got["h"] + 0.5: fail("the field runs out of the band")
                        if data["box"]["x1"] - data["box"]["x0"] < 120 or data["box"]["y1"] - data["box"]["y0"] < 56: fail(f'the field has too little room ({round(data["box"]["x1"] - data["box"]["x0"])} by {round(data["box"]["y1"] - data["box"]["y0"])})')
                    if home: pg.locator("#orderBtn").tap(); pg.wait_for_timeout(100)
                    # ---- the three menus, by touch
                    for shelf in ("craft", "compass", "bookshelf"):
                        summ = pg.locator(f'nav.top .shelf[data-shelf="{shelf}"] summary')
                        summ.tap(); pg.wait_for_timeout(520)
                        m = pg.evaluate(MENU_JS, shelf)
                        for msg in m["bad"]: fail(f"{shelf} menu: {msg}")
                        if "out" not in m: continue
                        if m["sw"] > m["vw"] + 1: fail(f"{shelf} menu: the page scrolls sideways while it is open")
                        # the page behind holds still under a wheel, over the dim and over the card
                        y0 = pg.evaluate("window.scrollY")
                        try:
                            for pt in ([m["out"]] if m["out"] else []) + [m["mid"]]:
                                pg.mouse.move(pt[0], pt[1]); pg.mouse.wheel(0, 240); pg.wait_for_timeout(120)
                            if pg.evaluate("window.scrollY") != y0: fail(f"{shelf} menu: the page behind moved")
                        except Exception: pass   # an engine without a wheel
                        if not m["out"]: fail(f"{shelf} menu: nowhere outside it to tap")
                        else:
                            pg.touchscreen.tap(m["out"][0], m["out"][1]); pg.wait_for_timeout(260)
                            if pg.evaluate("!!document.querySelector('nav.top .shelf.is-open, .shelf-dim.is-on')"): fail(f"{shelf} menu: a tap outside did not close it")
                        summ.tap(); pg.wait_for_timeout(120); pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
                        if pg.evaluate("!!document.querySelector('nav.top .shelf.is-open, .shelf-dim.is-on')"): fail(f"{shelf} menu: Escape did not close it")
                except Exception as e:
                    fail("could not be tested: " + str(e).splitlines()[0][:160])
                ctx.close(); done += 1
        b.close()
    server.shutdown()
    return faults, done

def main():
    args = sys.argv[1:]
    sizes = QUICK if "--quick" in args else SIZES
    if "--size" in args:
        sizes = [tuple(int(v) for v in a.split("x")) for a in args[args.index("--size") + 1].split(",")]
    engines = [args[args.index("--engine") + 1]] if "--engine" in args else ENGINES
    pages = [a for a in args if a.endswith(".html")] or sorted(p.name for p in root.glob("*.html"))
    workers = 4
    jobs = [(e, pages[k::workers], sizes) for e in engines for k in range(workers) if pages[k::workers]]
    faults = []; done = 0
    with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        for f, n in ex.map(run, jobs): faults += f; done += n
    for f in sorted(faults): print("FAIL", f)
    print(f"bands: {done} page views ({len(pages)} pages, {len(sizes)} sizes, {' and '.join(engines)}), {len(faults)} failures")
    sys.exit(1 if faults else 0)

if __name__ == "__main__":
    main()
