#!/usr/bin/env python3
"""The standing check on the band and the shelf menus, in Chromium and in Playwright's WebKit.
Usage: python3 scripts/bands.py                 (every page, every size, both engines)
       python3 scripts/bands.py --quick         (every page at 390x844, 744x1133, 820x1180 and 1280x800, both engines)
       python3 scripts/bands.py index.html chapters.html --size 744x1133 --engine webkit
       python3 scripts/bands.py routes.html           (every route in scripts/routes/routes.json; "routes.html#banking" for one)

On every page, at every size:
- each of the three menus, opened by touch: every item is fully on screen inside its card and is the element under a
  tap at its centre (a menu taller than the screen scrolls inside itself until the item shows); the menu is above
  everything else on the page; the page behind does not move; it closes on a tap outside and on Escape;
- no word in the band shares ground with a cell of the field, the seam or its light: where each cell starts, where
  it settles, and on home once the order is found;
- every icon in a menu is 3:1 or better against its badge, on all four skies;
- no sideways scroll;
- the place of its own (Tayori Terminal), last in the nav: fully on screen and the element under a tap at
  its centre; on the shelves' row after Bookshelf where the row fits, and where it does not, on the name's row (its
  words centred on the name's within 2px, at least 12px clear of the name, its right end within 1px of the shelf bar's)
  with the bar under both;
- on a place page (no arrival band): every word in the band 4.5:1 or better against what lies under it (the sky's
  gradient where the word sits, and any panel or pill between), so no word sits on a middle tone; no word over the
  still's opaque pixels or crossed by the seam, its light or the plane; the still fully dissolved into the sky at its top
  and its foot (no hard edge); "What it teaches" opening by a tap, closing by a second tap and by Escape; and at 200 per
  cent text (every font size and px line height doubled), at every size 390 wide and up and at 1232x748,
  card closed and open: the call's words inside the gold pill, no word of the band off the screen, no word on the
  still, the seam or the plane (so the page has taken its stacked arrangement where it must), and every word in the
  band 4.5:1 or better against what lies under it (the night, with the dusk behind the still).
- the nav at 200 per cent text, on every page at every size up to 430 wide (320, 360, 390, 402, 430): the
  three shelf names whole and on screen, none sharing ground, each 44px tall or more and under a tap; the place whole, on
  screen, under a tap and clear of the name and the bar; nothing in the nav past the screen; each menu opened by touch
  and held as above, and closed by Escape. Only the nav: the rest of a page at that size is not held here.
- on home, the terminal block's fade probe (round 2): each strip where its still must have faded to nothing (the top,
  the foot, and on wide screens the right end, or the screen's edge where that cuts the still first) matches what lies
  under it to within 8, the strip taken with the still shown and again with it hidden.
Every step has a time limit: a step that sends no word for STEP_LIMIT seconds is hung, so its browser is
stopped, the view fails naming the step, and the rest of the run goes on in a fresh browser; any one browser action
fails after ACTION_LIMIT seconds. Each view is logged as it finishes, so a log always shows how far a run got.
Exit code 1 on any failure. scripts/check.py runs the quick form when the band's or the menu's files have changed.
"""
import re, sys, os, time, signal, queue, subprocess, multiprocessing, pathlib, threading, functools, http.server, socketserver, json, zlib, struct

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
from nav import PLACE_PAGES   # places of their own: no arrival band, checked on their own terms
from routes import addresses   # Routes holds one route per file in scripts/routes: each is a view of its own
ROUTES = dict(addresses())
# the sizes every round is tested at; 744x1133 (an iPad mini upright) and 820x1180 (an iPad upright) among them
SIZES = [(320, 568), (360, 740), (390, 844), (430, 932), (844, 390), (600, 960), (700, 900), (744, 1133), (768, 1024),
         (820, 1180), (834, 1194), (1024, 1366), (1133, 744), (1180, 820), (1280, 800), (1470, 900),
         (640, 960), (680, 900),   # 640 and 680: either side of where the nav's row stops fitting with the place in it
         (402, 874)]               # 402: a phone width the nav is also held at 200 per cent text at
QUICK = [(390, 844), (744, 1133), (820, 1180), (1280, 800)]
ENGINES = ["chromium", "webkit"]
STEP_LIMIT = 90     # seconds a step may go without a word before it is called hung (a view takes about 6)
ACTION_LIMIT = 15   # seconds any one browser action (a tap, a wait for a selector) may take before it fails with a message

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
    if (h && !h.closest('.menu-card') && !h.closest('summary') && !h.closest('.place')) { out = p; return true; }
  });
  return { bad: bad, scrolls: scrolls, out: out, sw: document.documentElement.scrollWidth, vw: vw, mid: [(c.left + c.right) / 2, (c.top + c.bottom) / 2] };
}"""

# the place in the nav, on every page: on screen, under a tap, and in one of its two arrangements
PLACE_JS = r"""() => {
  var a = document.querySelector('nav.top .place'), bad = [];
  if (!a) return { bad: ['no place in the nav'] };
  var vw = document.documentElement.clientWidth, vh = window.innerHeight, q = a.getBoundingClientRect();
  var brand = document.querySelector('nav.top .brand'), name = brand.querySelector('.brand-name'), sh = document.querySelector('nav.top .shelves');
  if (q.left < -0.5 || q.top < -0.5 || q.right > vw + 0.5 || q.bottom > vh + 0.5) bad.push('the place is not fully on screen (' + [q.left, q.top, q.right, q.bottom].map(Math.round) + ')');
  var hit = document.elementFromPoint((q.left + q.right) / 2, (q.top + q.bottom) / 2);
  if (!hit || !a.contains(hit)) bad.push('a tap at the place\'s centre lands on ' + (hit ? hit.tagName.toLowerCase() + '.' + String(hit.className.baseVal === undefined ? hit.className : hit.className.baseVal) : 'nothing'));
  var tn = [].filter.call(a.childNodes, function (n) { return n.nodeType === 3 && n.nodeValue.trim(); })[0], r = document.createRange(); r.selectNodeContents(tn);
  var w = r.getBoundingClientRect(), n = name.getBoundingClientRect(), b = brand.getBoundingClientRect(), s = sh.getBoundingClientRect();
  var cy = function (x) { return (x.top + x.bottom) / 2; };
  var bar = getComputedStyle(sh).display === 'grid';
  if (bar) {
    if (Math.abs(cy(w) - cy(n)) > 2) bad.push('on the name\'s row its words sit ' + (cy(w) - cy(n)).toFixed(1) + 'px off the name\'s centre');
    if (q.left - b.right < 12) bad.push('only ' + Math.round(q.left - b.right) + 'px clear of the name');
    if (Math.abs(w.right - s.right) > 1) bad.push('its right end is ' + (w.right - s.right).toFixed(1) + 'px from the bar\'s');
    if (s.top < Math.max(q.bottom, b.bottom) - 0.5) bad.push('the shelf bar is not under the name\'s row');
  } else {
    var wrap = a.parentElement, cs = getComputedStyle(wrap), right = wrap.getBoundingClientRect().right - parseFloat(cs.paddingRight);
    if (Math.abs(cy(q) - cy(s)) > 2) bad.push('it is not on the shelves\' row');
    if (q.left < s.right) bad.push('it does not follow Bookshelf');
    if (q.right > right + 0.5 || b.right > s.left) bad.push('the row does not fit (it needs ' + Math.round(b.width + s.width + q.width + 30 + parseFloat(cs.paddingLeft) * 2) + 'px): move the nav\'s breakpoint');
  }
  return { bad: bad, bar: bar };
}"""

# a place page's band: the words against what lies under them, the still, the seam and the plane
TT_JS = r"""() => {
  var tt = document.querySelector('.tt'), T = tt.getBoundingClientRect(), bad = [];
  function rgba(c) { var m = (c.match(/[\d.]+/g) || [0, 0, 0, 0]).map(Number); return [m[0], m[1], m[2], m.length > 3 ? m[3] : 1]; }
  var stops = [], bg = getComputedStyle(tt).backgroundImage, re = /rgba?\([^)]*\)\s*([\d.]+)%/g, m;
  while ((m = re.exec(bg))) stops.push([parseFloat(m[1]) / 100, rgba(m[0])]);
  if (stops.length < 2) { var flat = rgba(getComputedStyle(tt).backgroundColor); stops = [[0, flat], [1, flat]]; }   // larger text: the band is the plain night
  function sky(y) {   // the band's gradient at a height on the screen
    var t = Math.min(1, Math.max(0, (y - T.top) / T.height)), i = 1;
    while (i < stops.length - 1 && stops[i][0] < t) i++;
    var a = stops[i - 1], b = stops[i], k = b[0] > a[0] ? Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))) : 0;
    return a[1].slice(0, 3).map(function (v, j) { return v + (b[1][j] - v) * k; });
  }
  function lum(c) { var v = c.map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function ground(el, y) {
    var layers = [];
    for (var e = el; e && e !== tt; e = e.parentElement) { var c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    var out = sky(y), opaque = layers.length && layers[layers.length - 1][3] >= 1;
    if (opaque) out = [255, 255, 255];
    layers.reverse().forEach(function (c) { out = out.map(function (v, i) { return c[i] * c[3] + v * (1 - c[3]); }); });
    return out;
  }
  var words = [], walk = document.createTreeWalker(tt, NodeFilter.SHOW_TEXT), n;
  while ((n = walk.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    var el = n.parentElement, cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || el.closest('.menu, .skip, template, svg') || !el.getClientRects().length) continue;
    var r = document.createRange(), sep = el.matches('.tt-flights i'); r.selectNodeContents(n);   // the dots between gate names are separators
    [].forEach.call(r.getClientRects(), function (q) {
      if (q.width < 1 || q.height < 1 || sep) return;
      var fg = rgba(cs.color), worst = 99;
      [q.top + 1, (q.top + q.bottom) / 2, q.bottom - 1].forEach(function (y) {
        var g = ground(el, y), c = fg.slice(0, 3).map(function (v, i) { return v * fg[3] + g[i] * (1 - fg[3]); });
        worst = Math.min(worst, ratio(c, g));
      });
      var t = n.nodeValue.trim().slice(0, 28);
      if (worst < 4.5) bad.push('"' + t + '" is ' + worst.toFixed(2) + ':1 against what lies under it (4.5:1 or better)');
      words.push({ t: t, l: q.left, t0: q.top, r: q.right, b: q.bottom });
    });
  }
  // the still: no word over a pixel of it that is more than 10 per cent opaque (inside its layer's clip)
  var img = document.querySelector('.tt-terminal'), I = img.getBoundingClientRect(), clip = img.closest('.tt-sky').getBoundingClientRect();
  var cv = document.createElement('canvas'); cv.width = img.naturalWidth; cv.height = img.naturalHeight;
  var g2 = cv.getContext('2d'); g2.drawImage(img, 0, 0); var px = g2.getImageData(0, 0, cv.width, cv.height).data;
  words.forEach(function (w) {
    for (var y = Math.max(w.t0, I.top, clip.top); y < Math.min(w.b, I.bottom, clip.bottom); y += 3)
      for (var x = Math.max(w.l, I.left, clip.left); x < Math.min(w.r, I.right, clip.right); x += 3) {
        var ix = Math.floor((x - I.left) / I.width * cv.width), iy = Math.floor((y - I.top) / I.height * cv.height);
        if (px[(iy * cv.width + ix) * 4 + 3] > 26) { bad.push('"' + w.t + '" sits over the still'); return; }
      }
  });
  // the seam, its light and the plane, where they are shown
  var seam = document.querySelector('.tt-seam'), shown = seam && getComputedStyle(seam).display !== 'none', near = function () { return 1e9; };
  if (shown) {
    var route = seam.querySelector('.route'), M = route.getScreenCTM(), L = route.getTotalLength(), pts = [];
    for (var s = 0; s <= L; s += 4) { var p = route.getPointAtLength(s); pts.push([M.a * p.x + M.c * p.y + M.e, M.b * p.x + M.d * p.y + M.f]); }
    var halo = seam.querySelector('.seam-halo'), hr = halo ? halo.getBoundingClientRect() : null, plane = seam.querySelector('.tt-plane').getBoundingClientRect();
    words.forEach(function (w) {
      function dist(x, y) { var dx = Math.max(w.l - x, 0, x - w.r), dy = Math.max(w.t0 - y, 0, y - w.b); return Math.hypot(dx, dy); }
      if (pts.some(function (p) { return dist(p[0], p[1]) < 1.5; })) bad.push('"' + w.t + '" is crossed by the seam');
      if (hr && dist((hr.left + hr.right) / 2, (hr.top + hr.bottom) / 2) < hr.width / 2 - 6) bad.push('"' + w.t + '" is inside the seam\'s light');
      if (w.l < plane.right && w.r > plane.left && w.t0 < plane.bottom && w.b > plane.top) bad.push('"' + w.t + '" is under the plane');
    });
  }
  // where the still must have dissolved into the sky: its top and foot rows, inside its layer's clip and the page
  if (!img.complete || !img.naturalWidth) bad.push('the still did not load');
  var sy = window.scrollY, edges = (I.top >= clip.top ? [I.top + 0.5] : []).concat(I.bottom <= clip.bottom + 0.5 ? [I.bottom - 0.5] : []), rows = edges.map(function (y) { return { y: y + sy, sky: sky(y).map(Math.round) }; });
  return { bad: bad, rows: rows, x0: Math.max(I.left, clip.left, 0), x1: Math.min(I.right, clip.right, document.documentElement.clientWidth), seam: shown };
}"""

# larger text (Tayori Terminal): every font size, and every line height set in px, doubled, as a browser's
# text zoom at 200 per cent does; then the call's words must stay inside the gold pill and no word of the band may run
# off the screen. TT_JS is run again after it, so no word sits on the still or the seam and every word keeps 4.5:1.
DOUBLE_JS = r"""() => {
  var els = [].filter.call(document.querySelectorAll('body *'), function (e) { return !e.closest('svg, template, script, style'); });
  var cs = els.map(function (e) { var c = getComputedStyle(e); return [parseFloat(c.fontSize), c.lineHeight]; });
  els.forEach(function (e, i) {
    e.style.setProperty('font-size', (cs[i][0] * 2) + 'px', 'important');
    if (/px$/.test(cs[i][1])) e.style.setProperty('line-height', (parseFloat(cs[i][1]) * 2) + 'px', 'important');
  });
}"""
TT_BIG_JS = r"""() => {
  var bad = [], vw = document.documentElement.clientWidth, go = document.querySelector('.tt-go'), G = go.getBoundingClientRect();
  function rects(root, f) {
    var walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = walk.nextNode())) {
      if (!n.nodeValue.trim() || n.parentElement.closest('svg, template') || !n.parentElement.getClientRects().length) continue;
      var r = document.createRange(); r.selectNodeContents(n);
      [].forEach.call(r.getClientRects(), function (q) { if (q.width >= 1 && q.height >= 1) f(n.nodeValue.trim().slice(0, 28), q); });
    }
  }
  rects(go, function (t, q) { if (q.left < G.left - 0.5 || q.right > G.right + 0.5 || q.top < G.top - 0.5 || q.bottom > G.bottom + 0.5) bad.push('"' + t + '" runs out of the gold pill'); });
  rects(document.querySelector('.tt-main'), function (t, q) { if (q.left < -0.5 || q.right > vw + 0.5) bad.push('"' + t + '" runs off the screen sideways'); });
  return { bad: bad };
}"""
BIG_EXTRA = [(1232, 748)]   # a laptop the larger-text check is also held at, beside every size 390 wide and up

# the nav at 200 per cent text on a phone, on every page, at every size up to 430 wide: the three shelf
# names whole inside their own boxes and on the screen, no two sharing ground, each at least 44px tall and under a tap at
# its centre; the place whole, on the screen, under a tap and clear of the name and the bar; nothing in the nav runs past
# the screen. Each menu is then opened by touch and held to MENU_JS. Only the nav is held here: the rest of a page at 200
# per cent is not.
BIG_NAV_W = 430
NAV_BIG_JS = r"""() => {
  var bad = [], vw = document.documentElement.clientWidth, nav = document.querySelector('nav.top');
  function words(root, skip, f) {
    var walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = walk.nextNode())) {
      if (!n.nodeValue.trim() || n.parentElement.closest('svg, template' + (skip ? ', ' + skip : '')) || !n.parentElement.getClientRects().length) continue;
      var r = document.createRange(); r.selectNodeContents(n);
      [].forEach.call(r.getClientRects(), function (q) { if (q.width >= 1 && q.height >= 1) f(n.nodeValue.trim().slice(0, 28), q); });
    }
  }
  function box(r) { return [r.left, r.top, r.right, r.bottom].map(Math.round).join(','); }
  function meet(a, b) { return a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5; }
  function under(el, r) { var h = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return h && el.contains(h); }
  words(nav, '.menu, .skip', function (t, q) { if (q.left < -0.5 || q.right > vw + 0.5) bad.push('"' + t + '" runs past the screen (' + box(q) + ' in ' + vw + ')'); });
  var sums = [].slice.call(nav.querySelectorAll('.shelf summary')), rs = sums.map(function (s) { return s.getBoundingClientRect(); });
  sums.forEach(function (s, i) {
    var r = rs[i], name = s.textContent.trim();
    if (r.left < -0.5 || r.right > vw + 0.5) bad.push(name + ': its box runs past the screen (' + box(r) + ')');
    if (s.scrollWidth > s.clientWidth + 1) bad.push(name + ': its words are wider than its box');
    words(s, '', function (t, q) { if (q.left < r.left - 0.5 || q.right > r.right + 0.5 || q.top < r.top - 0.5 || q.bottom > r.bottom + 0.5) bad.push(name + ': its name is cut by its box'); });
    if (r.height < 44) bad.push(name + ': ' + r.height.toFixed(1) + 'px tall, under 44');
    if (!under(s, r)) bad.push(name + ': a tap at its centre misses it');
    for (var j = i + 1; j < sums.length; j++) if (meet(r, rs[j])) bad.push(name + ' and ' + sums[j].textContent.trim() + ' share ground');
  });
  var a = nav.querySelector('.place'), q = a.getBoundingClientRect(), b = nav.querySelector('.brand').getBoundingClientRect(), sh = nav.querySelector('.shelves').getBoundingClientRect();
  if (q.left < -0.5 || q.right > vw + 0.5) bad.push('the place runs past the screen (' + box(q) + ')');
  words(a, '', function (t, w) { if (w.left < q.left - 0.5 || w.right > q.right + 0.5) bad.push('the place\'s words are cut by its box'); });
  if (meet(q, b)) bad.push('the place shares ground with the name');
  if (meet(q, sh)) bad.push('the place shares ground with the shelf bar');
  if (!under(a, q)) bad.push('a tap at the place\'s centre misses it');
  return { bad: bad };
}"""

# home's terminal block (Tayori Terminal, round 2): where its still must have faded to nothing, in page coordinates. The
# picture fades at its top (to 2 per cent of its height) and its foot (from 92 per cent, 96 below 980px), and on wide
# screens its holder fades towards the right (from 94 per cent of its width); the section clips it sideways.
HOME_TT_JS = r"""() => {
  var sec = document.querySelector('#terminal'), hold = sec.querySelector('.tt-home-pic'), img = hold.querySelector('img');
  var I = img.getBoundingClientRect(), P = hold.getBoundingClientRect(), S = sec.getBoundingClientRect(), sx = window.scrollX, sy = window.scrollY;
  var vw = document.documentElement.clientWidth, wide = getComputedStyle(hold).position === 'absolute';
  var x0 = Math.max(I.left, S.left, 0), x1 = Math.min(I.right, S.right, vw), foot = wide ? 0.92 : 0.96, strips = [];
  if (x1 - x0 >= 4) {
    strips.push({ edge: 'top', x: x0 + sx, y: I.top + sy, width: x1 - x0, height: Math.max(1, I.height * 0.02 - 0.5) });
    var f = I.top + I.height * foot + 0.5;
    strips.push({ edge: 'foot', x: x0 + sx, y: f + sy, width: x1 - x0, height: Math.max(1, I.bottom - f) });
  }
  if (wide) {
    var r0 = P.left + P.width * 0.94 + 0.5, r1 = Math.min(P.right, S.right, vw);
    if (r1 - r0 >= 1) strips.push({ edge: 'right end', x: r0 + sx, y: I.top + sy, width: r1 - r0, height: I.height });
    else strips.push({ edge: 'right edge of the screen', x: r1 - 1 + sx, y: I.top + sy, width: 1, height: I.height });   // the screen cuts it before it has faded
  }
  return { loaded: img.complete && img.naturalWidth > 0, strips: strips };
}"""

def png_rows(data):
    """A screenshot's pixels as rows of (r, g, b): enough of a PNG reader for what Playwright writes (8 bit, RGB or RGBA)."""
    pos, chunks, w = 8, b"", 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if kind == b"IHDR": w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"IDAT": chunks += body
    bpp = 4 if ctype == 6 else 3; raw = zlib.decompress(chunks); stride = w * bpp; out, prev = [], bytearray(stride); i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out.append([tuple(line[k:k + 3]) for k in range(0, stride, bpp)]); prev = line
    return out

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

def views_of(pages, sizes):
    return [(p, w, h) for p in pages for (w, h) in sizes + ([s for s in BIG_EXTRA if s not in sizes] if p in PLACE_PAGES else [])]

def run(job, say=lambda *m: None):
    engine, pages, sizes, skip = job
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
            for w, h in sizes + ([s for s in BIG_EXTRA if s not in sizes] if page in PLACE_PAGES else []):
                if (page, w, h) in skip: continue
                where = f"{page} {w}x{h} {engine}"
                say("view", where, (page, w, h))
                def fail(msg):
                    if f"{where}: {msg}" not in faults: faults.append(f"{where}: {msg}"); say("fault", f"{where}: {msg}")
                ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=True)
                pg = ctx.new_page(); pg.set_default_timeout(ACTION_LIMIT * 1000); pg.set_default_navigation_timeout(ACTION_LIMIT * 2000)
                try:
                    say("step", "load"); pg.goto(base + page); pg.wait_for_function("document.fonts.status === 'loaded'", timeout=8000); pg.wait_for_timeout(900)
                    if page in ROUTES and (shown := pg.evaluate("Routes.state().route")) != ROUTES[page]: fail(f"it shows the route {shown}")
                    # ---- sideways scroll
                    say("step", "sideways scroll")
                    sw = pg.evaluate("(() => { window.scrollTo(200, 0); var x = window.scrollX; window.scrollTo(0, 0); return [document.documentElement.scrollWidth, document.documentElement.clientWidth, x]; })()")
                    if sw[0] > sw[1] + 1 or sw[2]: fail(f"scrolls sideways ({sw[0]} wide in {sw[1]}, moved {sw[2]})")
                    # ---- the band (a place page has none: its own band is checked below)
                    place = page in PLACE_PAGES
                    say("step", "the band")
                    if place:
                        pg.wait_for_timeout(1900)   # the plane's flight (0.35s wait, 1.5s) and the light coming up
                        tt = pg.evaluate(TT_JS)
                        for msg in tt["bad"]: fail(msg)
                        pg.evaluate("document.querySelector('.tt-in').style.visibility = 'hidden'")   # only the still over the sky
                        for row in tt["rows"]:   # the still dissolved into the sky: its edge rows are the sky's own colour
                            if tt["x1"] - tt["x0"] < 4: break
                            shot = png_rows(pg.screenshot(full_page=True, clip={"x": tt["x0"], "y": max(0, row["y"] - 0.5), "width": tt["x1"] - tt["x0"], "height": 1}))
                            worst = max(max(abs(a - b) for a, b in zip(px, row["sky"])) for px in shot[0])
                            if worst > 8: fail(f"the still has a hard edge at y {round(row['y'])} (a pixel {worst} off the sky's colour)")
                        pg.evaluate("document.querySelector('.tt-in').style.visibility = ''")
                        ask = pg.locator(".tt-ask")
                        ask.tap(); pg.wait_for_timeout(350)
                        if not pg.evaluate("document.querySelector('.tt-card').getClientRects().length > 0 && document.querySelector('.tt-ask').getAttribute('aria-expanded') === 'true'"): fail("\"What it teaches\" did not open by a tap")
                        ask.tap(); pg.wait_for_timeout(200)
                        if pg.evaluate("document.querySelector('.tt-card').getClientRects().length > 0"): fail("\"What it teaches\" did not close by a second tap")
                        ask.tap(); pg.wait_for_timeout(200); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
                        if pg.evaluate("document.querySelector('.tt-card').getClientRects().length > 0 || document.activeElement !== document.querySelector('.tt-ask')"): fail("Escape did not close \"What it teaches\" and return to the press")
                        pg.evaluate("document.activeElement.blur(); window.scrollTo({ top: 0, left: 0, behavior: 'instant' })"); pg.wait_for_timeout(150)
                    elif home:
                        pg.locator("#orderBtn").tap(); pg.wait_for_timeout(350)
                        data = pg.evaluate("window.Night && window.Night.home ? window.Night.home() : null")
                    else:
                        data = pg.evaluate("window.Night && window.Night.band ? window.Night.band() : null")
                    got = pg.evaluate(WORDS_JS) if not place else None
                    if place: pass
                    elif not data or not data["cells"]: fail("the band drew no field")
                    else:
                        side = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--band-side').trim() !== '0'")
                        if side != data["box"]["side"]: fail("the script and the stylesheet disagree on the layout")
                        for msg in band_faults(got["words"], data, home): fail(msg)
                        if data["box"]["x1"] > got["w"] + 0.5 or data["box"]["y1"] > got["h"] + 0.5: fail("the field runs out of the band")
                        if data["box"]["x1"] - data["box"]["x0"] < 120 or data["box"]["y1"] - data["box"]["y0"] < 56: fail(f'the field has too little room ({round(data["box"]["x1"] - data["box"]["x0"])} by {round(data["box"]["y1"] - data["box"]["y0"])})')
                    if home: pg.locator("#orderBtn").tap(); pg.wait_for_timeout(100)
                    # ---- home's terminal block: the fade probe. Each strip where the still must have faded to nothing is
                    # taken with the still shown and again with it hidden; a pixel more than 8 apart is a hard edge
                    if home:
                        say("step", "home's terminal block")
                        pg.evaluate("document.querySelector('#terminal').scrollIntoView({ block: 'center', behavior: 'instant' })")
                        try: pg.wait_for_function("(() => { var i = document.querySelector('#terminal .tt-home-pic img'); return i.complete && i.naturalWidth > 0; })()", timeout=8000)
                        except Exception: pass
                        pg.wait_for_timeout(250)
                        tb = pg.evaluate(HOME_TT_JS)
                        if not tb["loaded"]: fail("the terminal block's still did not load")
                        for st in tb["strips"]:
                            clip = {k: st[k] for k in ("x", "y", "width", "height")}
                            on = png_rows(pg.screenshot(full_page=True, clip=clip))
                            pg.evaluate("document.querySelector('#terminal .tt-home-pic').style.visibility = 'hidden'")
                            off = png_rows(pg.screenshot(full_page=True, clip=clip))
                            pg.evaluate("document.querySelector('#terminal .tt-home-pic').style.visibility = ''")
                            worst = max((max(abs(a - b) for a, b in zip(pa, pb)) for ra, rb in zip(on, off) for pa, pb in zip(ra, rb)), default=0)
                            if worst > 8: fail(f"the terminal block's still has a hard edge at its {st['edge']} (a pixel {worst} off what lies under it)")
                    # ---- the place in the nav, measured with the page at its top (a tap above may have scrolled it, and smoothly)
                    say("step", "the nav's place")
                    pg.evaluate("window.scrollTo({ top: 0, left: 0, behavior: 'instant' })"); pg.wait_for_timeout(100)
                    for msg in pg.evaluate(PLACE_JS)["bad"]: fail(f"the nav's place: {msg}")
                    # ---- the three menus, by touch
                    for shelf in ("craft", "compass", "bookshelf"):
                        say("step", f"the {shelf} menu")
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
                    # ---- a place page at 200 per cent text, closed and open: the call's words in the pill,
                    # no word of the band off the screen, on the still or the seam, and every word at 4.5:1 or better
                    # (the band is the night under the words there, the dusk behind the still). Last, since it changes
                    # the page. Below 390 wide the words are not held at this size.
                    big_nav = w <= BIG_NAV_W
                    if big_nav or (place and w >= 390):
                        pg.evaluate("window.scrollTo({ top: 0, left: 0, behavior: 'instant' })")
                        pg.evaluate(DOUBLE_JS); pg.wait_for_timeout(400)
                    # ---- the nav at 200 per cent text on a phone: the bar, the place, then each menu by touch
                    if big_nav:
                        say("step", "the nav at 200 per cent text")
                        for msg in pg.evaluate(NAV_BIG_JS)["bad"]: fail(f"at 200 per cent text, the nav: {msg}")
                        for shelf in ("craft", "compass", "bookshelf"):
                            say("step", f"the {shelf} menu at 200 per cent text")
                            summ = pg.locator(f'nav.top .shelf[data-shelf="{shelf}"] summary')
                            summ.tap(); pg.wait_for_timeout(520)
                            for msg in pg.evaluate(MENU_JS, shelf)["bad"]: fail(f"at 200 per cent text, {shelf} menu: {msg}")
                            pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
                            if pg.evaluate("!!document.querySelector('nav.top .shelf.is-open, .shelf-dim.is-on')"): fail(f"at 200 per cent text, {shelf} menu: Escape did not close it")
                        pg.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo({ top: 0, left: 0, behavior: 'instant' })"); pg.wait_for_timeout(150)
                    if place and w >= 390:
                        say("step", "the place's band at 200 per cent text")
                        for state in ("closed", "open"):
                            if state == "open":
                                pg.evaluate("document.querySelector('.tt-ask').click()"); pg.wait_for_timeout(350)
                                pg.evaluate("window.scrollTo({ top: 0, left: 0, behavior: 'instant' })"); pg.wait_for_timeout(100)
                            for msg in pg.evaluate(TT_BIG_JS)["bad"] + pg.evaluate(TT_JS)["bad"]: fail(f"at 200 per cent text, card {state}: {msg}")
                except Exception as e:
                    fail("could not be tested: " + str(e).splitlines()[0][:160])
                say("step", "closing the view"); ctx.close(); done += 1; say("done", where)
        b.close()
    server.shutdown()
    return faults, done

def tree(pid):
    """pid and every process under it (the worker, Playwright's driver, the browser and its helpers)"""
    kids = {}
    for line in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        a, b = map(int, line.split()); kids.setdefault(b, []).append(a)
    found, todo = [], [pid]
    while todo:
        q = todo.pop(); found.append(q); todo += kids.get(q, [])
    return found

def stop(pid):
    for q in reversed(tree(pid)):
        try: os.kill(q, signal.SIGKILL)
        except OSError: pass

def worker(job, q):
    try: run(job, lambda *m: q.put(m))
    except Exception as e: q.put(("fault", f"{job[0]}: the worker failed: " + str(e).splitlines()[0][:160]))
    q.put(("end",))

def main():
    args = sys.argv[1:]
    sizes = QUICK if "--quick" in args else SIZES
    if "--size" in args:
        sizes = [tuple(int(v) for v in a.split("x")) for a in args[args.index("--size") + 1].split(",")]
    engines = [args[args.index("--engine") + 1]] if "--engine" in args else ENGINES
    pages = [a for a in args if re.search(r"\.html(#[\w-]+)?$", a)] or sorted(p.name for p in root.glob("*.html"))
    pages = [v for p in pages for v in (list(ROUTES) if p == "routes.html" else [p])]   # routes.html is every route on it
    workers = 4
    jobs = [(e, pages[k::workers], sizes, frozenset()) for e in engines for k in range(workers) if pages[k::workers]]
    total = sum(len(views_of(j[1], j[2])) for j in jobs)
    mp = multiprocessing.get_context("spawn")
    faults = []; done = 0; live = []; t0 = time.time()
    def start(job):
        q = mp.Queue(); pr = mp.Process(target=worker, args=(job, q), daemon=True); pr.start()
        live.append({"job": job, "q": q, "pr": pr, "seen": set(job[3]), "where": None, "key": None, "step": "starting", "last": time.time(), "ended": False})
    for j in jobs: start(j)
    try:
        while live:
            for L in list(live):
                alive = L["pr"].is_alive()
                try:
                    while True:
                        m = L["q"].get_nowait(); L["last"] = time.time()
                        if m[0] == "view": L["where"], L["key"], L["step"] = m[1], m[2], "load"
                        elif m[0] == "step": L["step"] = m[1]
                        elif m[0] == "fault":
                            if m[1] not in faults: faults.append(m[1])
                        elif m[0] == "done":
                            L["seen"].add(L["key"]); L["where"] = L["key"] = None; done += 1
                            print(f"[{done}/{total} {time.time() - t0:.0f}s] {m[1]}", file=sys.stderr, flush=True)
                        elif m[0] == "end": L["ended"] = True
                except queue.Empty: pass
                if L["ended"]:
                    L["pr"].join(10); stop(L["pr"].pid); live.remove(L); continue
                hung = time.time() - L["last"] > STEP_LIMIT
                if not (hung or not alive): continue
                stop(L["pr"].pid); live.remove(L)
                what = f"hung for {STEP_LIMIT}s at the step: {L['step']}" if hung else f"its browser ended at the step: {L['step']}"
                if L["key"]:
                    faults.append(f"{L['where']}: could not be tested: {what}; stopped, and the run went on")
                    L["seen"].add(L["key"]); done += 1
                    print(f"[{done}/{total} {time.time() - t0:.0f}s] {L['where']} STOPPED ({what})", file=sys.stderr, flush=True)
                else: faults.append(f"{L['job'][0]}: a worker {what}")
                e, pgs, szs, _ = L["job"]
                if len(L["seen"]) < len(views_of(pgs, szs)): start((e, pgs, szs, frozenset(L["seen"])))
            time.sleep(0.2)
    finally:
        for L in live: stop(L["pr"].pid)
    for f in sorted(faults): print("FAIL", f)
    print(f"bands: {done} page views ({len(pages)} pages, {len(sizes)} sizes, {' and '.join(engines)}), {len(faults)} failures")
    sys.exit(1 if faults else 0)

if __name__ == "__main__":
    main()
