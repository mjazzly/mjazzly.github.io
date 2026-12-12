/* mjazzly.github.io, the night: the arrival band on every night page except the home page (which has its own field, home.js).
   Plain JavaScript, no libraries. Loaded after site.js.

   The band holds a quiet field of marks already in order, crossed by one gold seam that rises from lower left
   to upper right. The seam's path is seeded from the page's own name (data-seam, the file name without .html),
   so a page always draws the same seam and no two pages share one: one family, each its own. The pointer lifts
   the cells near it; nothing moves while nobody touches it, and with reduced motion the field is drawn once and
   holds still. The seam is drawn as an SVG line (svg.arrival-seam) so it can carry from page to page in a
   view transition. Without the script the band shows its gradient and its words; nothing is hidden. */
// The brushstroke (30 Nov 2026): every gold line on a night page is drawn with it. A line is a filled shape that
// begins like a brushstroke, narrowing to nothing and fading over its first stretch, then holds its width; a rising
// seam also grows brighter along its length (ramp) and ends lit, in Night.light. No cap, no outline, no ring.
// Night.brush(parent, points, {width, taper, start, end, ramp}) draws it into an SVG element from a list of [x, y]
// points; end:true tapers the far end too (a short dash), ramp:[a, b] runs its ink from opacity a to b.
// Night.light(parent, x, y, {width, reach, halo}) is the lit end of a rising seam: a plain gold dot 2.5 times the line's
// width, over a soft warm halo that fades to nothing at reach times the dot's radius (7 on a phone, 9 on a wider
// screen, so a thin seam carries the same light as the home hero's) and breathes slowly (night.css); halo caps it;
// the halo pauses when its drawing is off screen or the tab is hidden, and rests at full strength with reduced motion.
(function () {
  var NS = "http://www.w3.org/2000/svg", uid = 0;
  // the seam's ink and its light come from the page's sky (night.css): gold on the night, a deeper amber on a light sky
  function sky(name, fallback) {
    var v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }
  function stop(gr, at, op, colour) {
    var st = document.createElementNS(NS, "stop");
    st.setAttribute("offset", at); st.setAttribute("stop-color", colour || sky("--sky-mark", "#E2A93B")); st.setAttribute("stop-opacity", op);
    gr.appendChild(st);
  }
  function brush(parent, pts, o) {
    o = o || {};
    var n = pts.length;
    if (n < 2) return null;
    var w = o.width || 2.6, S = o.start !== false, E = o.end === true, ramp = o.ramp || [1, 1];
    var L = [0];
    for (var i = 1; i < n; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    var tot = L[n - 1], t = Math.min(tot * 0.22, o.taper || 110);
    function op(s) { return +(ramp[0] + (ramp[1] - ramp[0]) * s / tot).toFixed(3); }
    function half(s) {
      var k = Math.min(S ? s / t : 1, E ? (tot - s) / t : 1, 1);
      k = Math.max(0, k);
      return w * k * k * (3 - 2 * k) / 2;   // eased to nothing at the tip
    }
    var nx = [], ny = [];
    for (var j = 0; j < n; j++) {
      var a = pts[Math.max(0, j - 1)], b = pts[Math.min(n - 1, j + 1)], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1;
      nx.push(-dy / d); ny.push(dx / d);
    }
    function shape(i0, i1) {
      var left = [], right = [];
      for (var k = i0; k <= i1; k++) {
        var h = half(L[k]);
        left.push((pts[k][0] + nx[k] * h).toFixed(1) + " " + (pts[k][1] + ny[k] * h).toFixed(1));
        right.unshift((pts[k][0] - nx[k] * h).toFixed(1) + " " + (pts[k][1] - ny[k] * h).toFixed(1));
      }
      return "M" + left.concat(right).join(" L") + " Z";
    }
    function fade(p, q, from, to) {   // the ink along one stretch, measured in the drawing's own units
      var gr = document.createElementNS(NS, "linearGradient");
      gr.setAttribute("id", "brush-" + (++uid)); gr.setAttribute("gradientUnits", "userSpaceOnUse");
      gr.setAttribute("x1", p[0]); gr.setAttribute("y1", p[1]); gr.setAttribute("x2", q[0]); gr.setAttribute("y2", q[1]);
      stop(gr, 0, from); stop(gr, 1, to);
      return gr;
    }
    var iA = 0, iB = n - 1;
    if (S) while (iA < n - 1 && L[iA] < t) iA++;
    if (E) while (iB > 0 && tot - L[iB] < t) iB--;
    if (iB < iA) iA = iB = Math.floor(n / 2);
    // The ink is one shape in full gold, so the stroke has no join; how bright it is along its length is a mask made of
    // the stretches, each with the same fade as before, painted as opaque greys (grey is the ink's strength). Where two
    // stretches overlap, the later one covers the earlier in the mask instead of adding to it, so the join shows no brighter
    // spot, and since nothing abuts, no notch or gap (12 Dec 2026). Each stretch in the mask reaches 2 units past the
    // ink on every side, so the ink keeps its own edge.
    var g = document.createElementNS(NS, "g"), defs = document.createElementNS(NS, "defs"), mask = document.createElementNS(NS, "mask");
    g.setAttribute("class", "brush"); g.appendChild(defs);
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    pts.forEach(function (p) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); });
    mask.setAttribute("id", "brush-" + (++uid)); mask.setAttribute("maskUnits", "userSpaceOnUse"); mask.setAttribute("maskContentUnits", "userSpaceOnUse");
    mask.setAttribute("x", x0 - w - 8); mask.setAttribute("y", y0 - w - 8); mask.setAttribute("width", x1 - x0 + 2 * w + 16); mask.setAttribute("height", y1 - y0 + 2 * w + 16);
    mask.setAttribute("color-interpolation", "sRGB"); mask.style.maskType = "luminance";
    defs.appendChild(mask);
    function grey(v) { var c = (v * 100).toFixed(2) + "%"; return "rgb(" + c + "," + c + "," + c + ")"; }
    function piece(i0, i1, from, to) {
      var p = document.createElementNS(NS, "path"), fill;
      if (from === to) fill = grey(from);
      else {
        var gr = fade(pts[i0], pts[i1], 1, 1); defs.appendChild(gr);
        gr.children[0].setAttribute("stop-color", grey(from)); gr.children[1].setAttribute("stop-color", grey(to));
        fill = "url(#" + gr.id + ")";
      }
      // its paint as its own style: the draw-in masks' rules in night.css (".arrival-seam mask path" and the like)
      // would otherwise reach these paths too and paint them wide and white
      p.setAttribute("d", shape(i0, i1));
      p.style.cssText = "fill:" + fill + ";stroke:" + fill + ";stroke-width:4px;stroke-linejoin:round;stroke-linecap:butt;stroke-dasharray:none;stroke-dashoffset:0;opacity:1";
      mask.appendChild(p);
    }
    // the body first and the tapered ends over it, so each tapered end keeps its own fade right up to the join (the
    // body's 2 units past its own ends lie under them); past the join a tapered end's 2 units carry its last value,
    // which is the body's own there
    var m0 = Math.max(0, iA - 1), m1 = Math.min(n - 1, iB + 1);
    piece(m0, m1, op(L[m0]), op(L[m1]));
    if (S && iA > 0) piece(0, iA, 0, op(L[iA]));
    if (E && iB < n - 1) piece(iB, n - 1, op(L[iB]), 0);
    var ink = document.createElementNS(NS, "path");
    ink.setAttribute("d", shape(0, n - 1)); ink.setAttribute("fill", sky("--sky-mark", "#E2A93B")); ink.setAttribute("mask", "url(#" + mask.id + ")");
    g.appendChild(ink);
    parent.appendChild(g);
    return g;
  }
  // the lit end of a rising seam: a plain gold dot over a soft halo that fades to nothing
  function light(parent, x, y, o) {
    o = o || {};
    var r = 1.25 * (o.width || 2.6), R = Math.max(r * 2, Math.min((o.reach || 7) * r, o.halo || Infinity));
    var g = document.createElementNS(NS, "g"), defs = document.createElementNS(NS, "defs");
    var gr = document.createElementNS(NS, "radialGradient");
    gr.setAttribute("id", "light-" + (++uid));
    var halo = sky("--sky-halo", "#E2A93B"), peak = parseFloat(sky("--sky-halo-peak", ".35")) || 0.35;
    stop(gr, 0, peak, halo); stop(gr, 0.3, +(peak * 0.69).toFixed(3), halo); stop(gr, 0.62, +(peak * 0.29).toFixed(3), halo); stop(gr, 1, 0, halo);
    defs.appendChild(gr); g.appendChild(defs);
    g.setAttribute("class", "seam-light");
    var halo = document.createElementNS(NS, "circle"), dot = document.createElementNS(NS, "circle");
    halo.setAttribute("class", "seam-halo"); halo.setAttribute("cx", x.toFixed(1)); halo.setAttribute("cy", y.toFixed(1)); halo.setAttribute("r", R.toFixed(1)); halo.setAttribute("fill", "url(#" + gr.id + ")");
    dot.setAttribute("class", "seam-dot"); dot.setAttribute("cx", x.toFixed(1)); dot.setAttribute("cy", y.toFixed(1)); dot.setAttribute("r", r.toFixed(2));
    g.appendChild(halo); g.appendChild(dot);
    parent.appendChild(g);
    watch(parent.ownerSVGElement || parent);
    return g;
  }
  // a halo breathes only while its drawing is on screen and the tab is shown
  var watched = [];
  function watch(svg) {
    if (!svg || watched.indexOf(svg) >= 0 || !("IntersectionObserver" in window)) return;
    watched.push(svg);
    new IntersectionObserver(function (es) { svg.classList.toggle("is-away", !es[0].isIntersecting); }).observe(svg);
  }
  document.documentElement.classList.toggle("is-hidden", document.hidden);
  document.addEventListener("visibilitychange", function () { document.documentElement.classList.toggle("is-hidden", document.hidden); });
  // the lit end of the ending's seam is drawn by scripts/nav.py; it pauses the same way
  Array.prototype.forEach.call(document.querySelectorAll(".next-seam svg"), watch);
  // points along any SVG path, every few units: so a curve drawn as a path can be inked as a brushstroke
  function along(d, every) {
    var tmp = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "path");
    tmp.setAttribute("width", "0"); tmp.setAttribute("height", "0"); tmp.style.position = "absolute";
    p.setAttribute("d", d); tmp.appendChild(p); document.body.appendChild(tmp);
    var len = p.getTotalLength(), out = [], step = every || 3;
    for (var s = 0; s < len; s += step) { var q = p.getPointAtLength(s); out.push([q.x, q.y]); }
    var e = p.getPointAtLength(len); out.push([e.x, e.y]);
    document.body.removeChild(tmp);
    return out;
  }
  window.Night = { brush: brush, light: light, along: along };
})();

(function () {
  var band = document.querySelector("header.arrival[data-seam]");
  if (!band) return;
  var cv = band.querySelector("canvas.arrival-field");
  var svg = band.querySelector("svg.arrival-seam");
  if (!cv || !cv.getContext || !svg) return;
  var g = cv.getContext("2d");
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var NS = "http://www.w3.org/2000/svg";

  // The seed: FNV-1a over the page's name, into a small seeded generator (mulberry32)
  function fnv(s) {
    var h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return h >>> 0;
  }
  function mulberry(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  var r = mulberry(fnv(band.getAttribute("data-seam")));
  // one family: always from the lower left of the field to its upper right, each page with its own start, end and wiggle
  var SEAM = { start: 0.10 + r() * 0.15, end: 0.75 + r() * 0.17, amp: 1.2 + r() * 1.2, freq: 5 + r() * 6, phase: r() * 6.283, lean: r(),
               amp2: 0.4 + r() * 0.6, freq2: 13 + r() * 8 };

  var W = 0, H = 0, DPR = 1, cells = [], seam = [], s = 20, box = null;
  var words = band.querySelector(".arrival-in");
  function side() { return token("--band-side", "1") !== "0"; }
  function from() { return parseFloat(getComputedStyle(band).getPropertyValue("--field-from")) || 0.54; }
  var P = { x: -999, y: -999, on: false }, running = false;
  // The grid forms on arrival, on every page: the cells gather into order from a small scatter, rising from the lower left
  // as the seam does, over about 1.8s; the seam draws itself through them from 0.7s and its light comes up as it arrives.
  // It starts once, when the fonts are in (so a reflow never restarts it); with reduced motion the band is simply settled.
  var FORM = 900, SEAM_AT = 700, SEAM_FOR = 1200;
  var forming = !calm.matches, formT0 = 0, formEnd = 0;
  // the field's cells in the sky's colours: ice on the night, marine at low strength on a light sky
  function token(name, fallback) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback; }
  var ICE = token("--sky-cell", "201,220,232"), WHITE = token("--sky-cell-lift", "255,255,255"), STRENGTH = parseFloat(token("--sky-cell-strength", "1")) || 1;

  function layout() {
    var b = band.getBoundingClientRect();
    DPR = Math.min(2, window.devicePixelRatio || 1);
    W = b.width; H = b.height;
    cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
    g.setTransform(DPR, 0, 0, DPR, 0, 0);
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    // the field sits on the open side: beside the words on a wide screen, in the strip under them when the band is
    // stacked. Which of the two, where the field starts and how tall the strip is are all read from night.css
    // (--band-side, --field-from, the words' bottom padding), so the stylesheet and this script share one breakpoint.
    var phone = !side(), wide = W >= 700, reach = (wide ? 9 : 7) * 1.25 * 2.6 + 6;   // the halo's reach: 7 times the dot's radius, 9 from 700px, and a little air
    var b0 = band.getBoundingClientRect(), wordsR = 0, wordsB = 0;
    Array.prototype.forEach.call(words ? words.children : [], function (el) {
      var q = el.getBoundingClientRect(); if (!q.width) return;
      wordsR = Math.max(wordsR, q.right - b0.left); wordsB = Math.max(wordsB, q.bottom - b0.top);
    });
    var gap = parseFloat(token("--band-gap", "16")) || 16;
    var pad = words ? parseFloat(getComputedStyle(words).paddingBottom) || 150 : 150;
    // the words and the field never share ground: beside them the field starts no nearer than --band-gap from their boxes,
    // under them no nearer than the halo's reach from their last line
    var x0 = phone ? W * 0.05 : Math.max(W * from(), wordsR + gap), x1 = W * 0.95;
    var y0 = phone ? Math.max(H - pad + Math.max(28, reach), wordsB + reach) : H * 0.2, y1 = phone ? H - 16 : H * 0.88;
    s = phone ? Math.max(15, Math.min(20, W / 40)) : Math.max(16, Math.min(24, (x1 - x0) / 22));
    var cols = Math.max(6, Math.floor((x1 - x0) / s)), rows = Math.max(4, Math.floor((y1 - y0) / s));
    var gx = x0 + ((x1 - x0) - cols * s) / 2, gy = y0 + ((y1 - y0) - rows * s) / 2;
    // the seam, sampled along its length
    seam = [];
    for (var i = 0; i <= 140; i++) {
      var u = i / 140;
      var x = gx + cols * s * (SEAM.start + (SEAM.end - SEAM.start) * u) + Math.sin(u * SEAM.freq + SEAM.phase) * s * SEAM.amp + Math.sin(u * SEAM.freq2) * s * SEAM.amp2;
      var y = gy + rows * s * (1 - u) + Math.sin(u * 3.1 + SEAM.lean * 6) * s * 0.4 * u * (1 - u) * 4;
      seam.push([x, y]);
    }
    // the lit end stays one halo's reach (7 times the dot's radius, and a little air) inside the band
    var last = seam[seam.length - 1];
    // and, beside the words, its light stays clear of the header's own words above it (a short band brings the two close)
    var navB = 0;
    if (!phone) Array.prototype.forEach.call(band.querySelectorAll("nav.top .brand, nav.top .shelf summary"), function (el) {
      var q = el.getBoundingClientRect(); if (q.width) navB = Math.max(navB, q.bottom - b0.top - (parseFloat(getComputedStyle(el).paddingBottom) || 0));
    });
    var sx = Math.min(0, W - reach - last[0]), sy = Math.max(0, reach - last[1], navB ? navB + reach - 4 - last[1] : 0);
    if (sx || sy) seam = seam.map(function (p) { return [p[0] + sx, p[1] + sy]; });
    var tip = seam[seam.length - 1];
    // the cells: a calm grid shaded like a table of values, with the seam's crack left open
    cells = [];
    for (var rr = 0; rr < rows; rr++) for (var c = 0; c < cols; c++) {
      var cx = gx + c * s + s / 2, cy = gy + rr * s + s / 2;
      if (near(cx, cy) < s * 0.62) continue;
      var v = 0.5 + 0.5 * Math.sin(c * 0.55 + rr * 0.18 + SEAM.phase) * Math.cos(rr * 0.42 - c * 0.12);
      // the windows near the light: the cells nearest the seam's lit end are a little brighter, fading out over about four cells
      var lit = Math.max(0, 1 - Math.hypot(cx - tip[0], cy - tip[1]) / (4 * s));
      cells.push({ x: cx, y: cy, a: (0.12 + v * 0.42) * (1 + 0.15 * lit), glow: 0,
        d: (c + (rows - 1 - rr)) / (cols + rows) * FORM,                                   // rising from the lower left
        ox: (Math.random() - 0.5) * s * 5, oy: (Math.random() - 0.3) * s * 5 });           // a small scatter, mostly below
      // a cell never starts over the words or the header: its scatter stays inside the field's own left and top edges
      var m = cells[cells.length - 1];
      if (!phone) m.ox = Math.max(m.ox, x0 + s / 2 - cx);
      m.oy = Math.max(m.oy, y0 + s / 2 - cy);
    }
    box = { side: !phone, x0: x0, y0: y0, x1: x1, y1: y1, s: s, reach: reach };
    drawSeam(forming);
  }
  function near(x, y) {
    var d = Infinity;
    for (var i = 1; i < seam.length; i++) {
      var a = seam[i - 1], b = seam[i], dx = b[0] - a[0], dy = b[1] - a[1];
      var t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1)));
      d = Math.min(d, Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t));
    }
    return d;
  }
  // the seam: one brushstroke that begins thin at the lower left, grows brighter as it rises and arrives lit; while the grid
  // forms it is hidden under a mask that draws it in, and its light waits for the line to arrive
  var seamMask = null, seamLight = null;
  function drawSeam(hidden) {
    svg.innerHTML = "";
    var defs = document.createElementNS(NS, "defs"), mask = document.createElementNS(NS, "mask"), mp = document.createElementNS(NS, "path");
    mask.setAttribute("id", "arrival-draw"); mask.setAttribute("maskUnits", "userSpaceOnUse");
    mp.setAttribute("d", "M" + seam.map(function (p) { return p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" L"));
    mp.setAttribute("pathLength", "1"); mp.style.strokeDashoffset = hidden ? 1 : 0;
    mask.appendChild(mp); defs.appendChild(mask); svg.appendChild(defs);
    var ink = document.createElementNS(NS, "g"); ink.setAttribute("mask", "url(#arrival-draw)"); svg.appendChild(ink);
    window.Night.brush(ink, seam, { width: 2.6, taper: 120, ramp: [0.7, 1] });
    var end = seam[seam.length - 1];
    seamLight = window.Night.light(svg, end[0], end[1], { width: 2.6, reach: W >= 700 ? 9 : 7 });
    if (hidden) seamLight.classList.add("is-waiting");
    seamMask = mp;
  }
  function form() {
    if (!forming || formT0) return;
    formT0 = performance.now(); formEnd = formT0 + FORM * 2 + 80;
    var mp = seamMask, light = seamLight;
    setTimeout(function () {
      if (!mp) return;
      mp.style.transition = "stroke-dashoffset " + SEAM_FOR + "ms cubic-bezier(.35,.6,.2,1)";
      mp.style.strokeDashoffset = 0;
    }, SEAM_AT);
    setTimeout(function () { if (light) light.classList.remove("is-waiting"); forming = false; }, SEAM_AT + SEAM_FOR);
    wake();
  }
  function draw() {
    g.clearRect(0, 0, W, H);
    var R = 120, now = performance.now(), live = formT0 > 0 && now < formEnd;
    for (var i = 0; i < cells.length; i++) {
      var m = cells[i];
      // forming: k runs 0 to 1 for this cell after its delay; before the grid starts, the cells are not yet there
      var k = !forming && !formT0 ? 1 : formT0 ? Math.max(0, Math.min(1, (now - formT0 - m.d) / FORM)) : 0, e = 1 - Math.pow(1 - k, 3);
      if (P.on && !calm.matches) {
        var d = Math.hypot(m.x - P.x, m.y - P.y);
        if (d < R) m.glow = Math.max(m.glow, 1 - d / R);
      }
      m.glow *= 0.93;
      if (m.glow > 0.01) live = true; else m.glow = 0;
      if (e <= 0) continue;
      var size = s * 0.58 * (1 + m.glow * 0.45) * (0.55 + 0.45 * e), h = size / 2, rad = size * 0.24;
      var px = m.x + m.ox * (1 - e), py = m.y + m.oy * (1 - e);
      g.fillStyle = "rgba(" + (m.glow > 0.2 ? WHITE : ICE) + "," + (Math.min(1, m.a + m.glow * 0.5) * STRENGTH * e).toFixed(3) + ")";
      g.beginPath();
      if (g.roundRect) g.roundRect(px - h, py - h, size, size, rad); else g.rect(px - h, py - h, size, size);
      g.fill();
    }
    return live;
  }
  // draws only while the pointer moves and the lifted cells settle; no loop runs while nobody touches the band
  function tick() {
    var live = draw();
    if (live || P.on) requestAnimationFrame(tick); else running = false;
  }
  function wake() { if (!running) { running = true; requestAnimationFrame(tick); } }

  band.addEventListener("pointermove", function (e) {
    if (calm.matches) return;
    var b = band.getBoundingClientRect();
    P.x = e.clientX - b.left; P.y = e.clientY - b.top; P.on = true;
    wake();
  }, { passive: true });
  band.addEventListener("pointerleave", function () { P.on = false; });
  band.addEventListener("pointerup", function (e) { if (e.pointerType !== "mouse") P.on = false; });

  var resizing;
  window.addEventListener("resize", function () {
    clearTimeout(resizing);
    resizing = setTimeout(function () { var was = forming; forming = forming && !formT0; layout(); forming = was; draw(); }, 80);
  });
  // what the band drew, for scripts/bands.py (the standing check that no word shares ground with the field)
  window.Night.band = function () { return { box: box, seam: seam, forming: forming, cells: cells.map(function (m) { return { x: m.x, y: m.y, ox: m.ox, oy: m.oy }; }) }; };
  layout(); draw();
  // the words can reflow once the fonts arrive, and the band's height with them; then the grid forms, once
  var started = false;
  function go() { if (started) return; started = true; layout(); draw(); form(); }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(go);
  setTimeout(go, 700);   // never wait longer than this for the fonts
})();
