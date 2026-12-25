/* Routes (routes.html only, after site.js and night.js). Plain JavaScript, no libraries.
   Every word is in the page: each stop is an article written by scripts/routes.py from the route's data. This script
   reads those articles, draws the line with its stations and stops, and fills the panel. Nothing here knows how many
   stations or stops a route has: spacing, counts, layout and addresses all come from the page. */
(function () {
  var stage = document.querySelector(".rt-stage"), routes = [].slice.call(document.querySelectorAll(".rt-route"));
  if (!stage || !routes.length) return;
  var NS = "http://www.w3.org/2000/svg", root = document.documentElement;
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  function $(q) { return stage.querySelector(q); }
  var map = $(".rt-map"), svg = $(".rt-svg"), panel = $(".rt-panel"), inner = $(".rt-panel-in"), body = $(".rt-body"),
      title = $(".rt-panel h2"), fill = $(".rt-fill"), nav = $(".rt-nav"), back = $(".rt-back"), say = $(".rt-say"), pick = $(".rt-switch"),
      tools = $(".rt-find"), ask = $(".rt-q"), got = $(".rt-got"), lens = $(".rt-lens");

  /* ---- the data, read from the page ---- */
  var R = routes.map(function (sec) {
    var r = { id: sec.id, name: sec.getAttribute("data-name"), fn: sec.getAttribute("data-functions").split("|").filter(Boolean), head: sec.querySelector("template"), st: [], t: [] };
    [].forEach.call(sec.querySelectorAll(".rt-station"), function (s, i) {
      r.st.push({ name: s.querySelector("h3").textContent, lines: s.getAttribute("data-lines").split("|"), n: 0 });
      [].forEach.call(s.querySelectorAll(".rt-entry"), function (a) {
        r.st[i].n++;
        r.t.push({ id: a.id, s: i, name: a.querySelector("h4").textContent, label: a.getAttribute("data-label"), el: a,
          fn: a.getAttribute("data-fn").split("|"), in: a.getAttribute("data-groups").split(" "), plain: a.querySelector(".rt-plain").textContent.toLowerCase(),
          kin: [].map.call(a.querySelectorAll(".rt-rel a"), function (x) { return x.getAttribute("href").slice(1); }) });
      });
    });
    return r;
  });
  var route = R[0], T = route.t, ST = route.st, cur = -1;
  // the groups the routes share, for the view by function; `by` is the group on show, or null while a route is
  var words = document.querySelector(".rt-by-words"), by = null;
  var G = words ? [].map.call(words.content.querySelectorAll("li"), function (x) { return { id: x.getAttribute("data-group"), name: x.textContent }; }) : [];

  /* ---- the drawing ---- */
  // the wide line, across a box of 1200 by 330, and the line that runs down, 360 wide and as long as its stops need
  var WIDE = { box: [0, 150, 1200, 330], d: "M 50 322 C 170 322, 210 276, 330 276 S 520 336, 640 336 S 850 272, 960 280 S 1100 316, 1150 310" };
  // the reader's own text size, 1 at the ordinary one: a box set 100px across grows with it (as on Tayori Terminal)
  var probe = document.createElement("span"), size = 1;
  probe.className = "rt-probe"; probe.setAttribute("aria-hidden", "true"); stage.appendChild(probe);
  function measure() {
    var k = parseFloat(getComputedStyle(probe).fontSize) / 100 || 1; size = k < 1.05 ? 1 : k;
    svg.style.setProperty("--k", size); stage.classList.toggle("is-large", size > 1);
    return size;
  }
  function down(n) {
    var h = (n - 1) * 38 * Math.max(1, size * 0.85) + 72, k = h / 1130, xy = 0;
    var d = "M 92 36 C 160 120, 46 210, 92 300 S 160 480, 92 600 S 40 800, 92 900 S 150 1040, 96 1094".replace(/\d+/g, function (v) { return xy++ % 2 ? (v * k).toFixed(1) : v; });
    return { box: [0, 0, 360, h], d: d };
  }
  var layout = "", M, L = 1, line, done, ties, cuts, whole, cam, glide = 0, lights = [], drawn = false, top = 0, seen = true, running = false, last = 0;
  function el(n, a, p) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
  function act(g, fn) {
    g.addEventListener("click", function () { fn(false); });
    g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fn(true); } });
  }
  function slots() {
    var q = [];
    ST.forEach(function (s, i) { q.push({ st: i }); T.forEach(function (t, k) { if (t.s === i) q.push({ t: k }); }); });
    return q;
  }
  function place(path, q) {
    var len = path.getTotalLength();
    q.forEach(function (o, k) { o.len = len * (0.03 + 0.94 * k / Math.max(1, q.length - 1)); o.p = path.getPointAtLength(o.len); });
    return len;
  }
  // the line runs across only where neighbouring names, at 45 degrees and 12px, keep clear of each other
  function fits(q) {
    var p = el("path", { d: WIDE.d }, svg), gap = Infinity;
    place(p, q); svg.removeChild(p);
    for (var i = 1; i < q.length; i++) if (q[i].t !== undefined && q[i - 1].t !== undefined)
      gap = Math.min(gap, Math.abs(q[i].p.x - q[i - 1].p.x + q[i].p.y - q[i - 1].p.y) / Math.SQRT2);
    return gap * stage.clientWidth / WIDE.box[2] >= 14.5 * size;
  }
  function choose(q) {
    var w = stage.clientWidth / measure(), now = fits(q) ? "is-wide" : w >= 700 ? "is-side" : "is-sheet";
    if (now === layout) return;
    if (layout) stage.classList.remove(layout);
    stage.classList.add(layout = now);
    (now === "is-wide" ? map : inner).appendChild(nav);   // under the route on a laptop, at the foot of the panel elsewhere
  }
  function build() {
    if (by) { measure(); return; }
    var q = slots(), n = q.length;
    cancelAnimationFrame(glide); svg.textContent = ""; svg.setAttribute("viewBox", "0 0 10 10");
    choose(q);
    var wide = layout === "is-wide", quiet = calm.matches;
    M = wide ? WIDE : down(n);
    var defs = el("defs", {}, svg), gr = el("radialGradient", { id: "rt-halo" }, defs);
    [[0, 0.5], [0.3, 0.34], [0.62, 0.14], [1, 0]].forEach(function (s) { el("stop", { offset: s[0], "stop-color": "var(--sky-halo)", "stop-opacity": s[1] }, gr); });
    line = el("path", { "class": "rt-line", d: M.d }, svg);
    done = el("path", { "class": "rt-done", d: M.d }, svg);
    L = place(line, q);
    done.style.strokeDasharray = L; done.style.strokeDashoffset = L;
    // the lines to related stops, under every dot; a mask parts them round the stations' names
    var mk = el("mask", { id: "rt-cut", maskUnits: "userSpaceOnUse", x: -600, y: -600, width: 2600, height: M.box[3] + 1400 }, defs);
    el("rect", { x: -600, y: -600, width: 2600, height: M.box[3] + 1400, fill: "white" }, mk); cuts = el("g", { fill: "black" }, mk);
    ties = el("g", { "class": "rt-ties", mask: "url(#rt-cut)", "aria-hidden": "true" }, svg);
    var gA = el("g", {}, svg), gL = el("g", { "aria-hidden": "true" }, svg);
    if (wide) { whole = M.box.slice(); frame(whole); }
    q.forEach(function (o) {
      var p = o.p, g, tx;
      if (o.st !== undefined) {
        var s = ST[o.st];
        g = el("g", { "class": "rt-stn", role: "button", tabindex: 0, "aria-label": "Station " + (o.st + 1) + ", " + s.name + ", " + s.n + (s.n === 1 ? " stop" : " stops") }, gA);
        el("circle", { "class": "rt-hit", cx: p.x, cy: p.y, r: 17 }, g);
        el("circle", { "class": "c", cx: p.x, cy: p.y, r: 9 }, g); el("circle", { "class": "rt-focus", cx: p.x, cy: p.y, r: 15 }, g);
        if (wide) {
          tx = el("text", { x: p.x, y: p.y + 38, "text-anchor": "middle" }, g);
          s.lines.forEach(function (w, j) { el("tspan", { x: p.x, dy: j ? "1.2em" : 0 }, tx).textContent = w; });
          el("tspan", { "class": "cnt", x: p.x, dy: "1.6em" }, tx).textContent = s.n + (s.n === 1 ? " stop" : " stops");
        } else el("text", { x: p.x + 20, y: p.y + 5.5 }, g).textContent = s.name;
        act(g, function (key) { open(T.findIndex(function (t) { return t.s === o.st; }), { key: key }); });
      } else {
        var t = T[o.t];
        g = el("g", { "class": "rt-stop", role: "button", tabindex: -1, "aria-label": t.name }, gA);
        el("circle", { "class": "rt-hit", cx: p.x, cy: p.y, r: 16 }, g);
        if (!wide) el("rect", { "class": "rt-hit", x: p.x, y: p.y - 16, width: Math.max(40, 350 - p.x), height: 32 }, g);
        el("circle", { "class": "rt-halo", cx: p.x, cy: p.y, r: 24, fill: "url(#rt-halo)" }, g);
        el("circle", { "class": "d", cx: p.x, cy: p.y, r: 4.5 }, g); el("circle", { "class": "rt-focus", cx: p.x, cy: p.y, r: 14 }, g);
        tx = el("text", wide ? { x: p.x + 5, y: p.y - 13, transform: "rotate(-45 " + (p.x + 5) + " " + (p.y - 13) + ")" } : { x: p.x + 20, y: p.y + 5 }, g);
        tx.textContent = t.label;
        t.g = g; t.len = o.len; t.p = p;
        act(g, function (key) { open(o.t, { key: key }); });
      }
    });
    // the view holds every name, however long a route's last names are
    for (var pass = 0; pass < (wide ? 2 : 1); pass++) {
      var b = gA.getBBox(), m = 10, x0 = Math.min(M.box[0], b.x - m), x1 = Math.max(M.box[0] + M.box[2], b.x + b.width + m),
          y0 = wide ? Math.min(M.box[1], b.y - m) : M.box[1], y1 = Math.max(M.box[1] + M.box[3], b.y + b.height + m);
      whole = [x0, y0, x1 - x0, y1 - y0]; frame(whole);
    }
    if (wide) {   // and every name starts below the search and the functions
      var low = tools.offsetHeight ? tools.offsetTop + tools.offsetHeight + 8 : 0, high = Infinity;
      T.forEach(function (t) { high = Math.min(high, t.g.querySelector("text").getBoundingClientRect().top - map.getBoundingClientRect().top); });
      if (low > high) { whole[1] -= (low - high) * whole[2] / map.clientWidth; whole[3] = Math.max(whole[3], 1); frame(whole); }
    }
    light();
    roam();
    lights = [];
    if (!quiet) for (var i = 0; i < 4; i++) {
      var g = el("g", { "class": "rt-light" }, gL); el("circle", { "class": "glow", r: 9 }, g); el("circle", { "class": "core", r: 3.5 }, g);
      var lt = { g: g, s: L * i / 4, v: 58 + i * 9, wait: 0, to: -1 }; aim(lt); lights.push(lt);
    }
    // the route draws itself once, on arrival
    if (!drawn && !quiet && cur < 0 && line.animate) {
      line.style.strokeDasharray = L;
      line.animate([{ strokeDashoffset: L }, { strokeDashoffset: 0 }], { duration: 1500, easing: "cubic-bezier(.3,.6,.2,1)" }).onfinish = function () { line.style.strokeDasharray = ""; };
      [].forEach.call(gA.children, function (g, k) { g.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 450, delay: 150 + 1300 * k / n, fill: "backwards" }); });
      gL.animate([{ opacity: 0 }, { opacity: 0, offset: 0.8 }, { opacity: 1 }], { duration: 1900 });
    }
    drawn = true;
    if (cur >= 0) show(true);
    wake();
  }

  /* ---- the lights: each travels the line and halts at a stop, which answers with its gold mark ---- */
  function aim(o) {
    var k = T.findIndex(function (t) { return t.len > o.s + 4; });
    if (k < 0) { o.to = -1; return; }
    k += 1 + Math.floor(Math.random() * 4); o.to = k < T.length ? k : -1;
  }
  function tick(now) {
    if (document.hidden || !seen || calm.matches || !lights.length) { running = false; return; }
    var dt = Math.min(0.05, (now - last) / 1000 || 0); last = now;
    lights.forEach(function (o) {
      if (o.wait > 0) { o.wait -= dt; return; }
      o.s += o.v * dt;
      if (o.to >= 0 && o.s >= T[o.to].len) {
        var g = T[o.to].g; o.s = T[o.to].len; o.wait = 0.75;
        g.classList.remove("is-catch"); g.getBoundingClientRect(); g.classList.add("is-catch"); aim(o);
      }
      if (o.s >= L) { o.s = 0; aim(o); }
      var p = line.getPointAtLength(o.s); o.g.setAttribute("transform", "translate(" + p.x.toFixed(1) + " " + p.y.toFixed(1) + ")");
    });
    requestAnimationFrame(tick);
  }
  function wake() { if (!running && lights.length) { running = true; last = performance.now(); requestAnimationFrame(tick); } }
  document.addEventListener("visibilitychange", wake);
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; if (seen) wake(); }).observe(map);

  /* ---- the view ---- */
  function frame(b) {
    cam = b; svg.setAttribute("viewBox", b.map(function (v) { return +v.toFixed(1); }).join(" "));
    var s = layout === "is-wide" ? Math.min(map.clientWidth / b[2], map.clientHeight / b[3]) : 1;
    svg.style.setProperty("--u", (1 / (s || 1)).toFixed(3)); svg.style.setProperty("--w", Math.round(b[2]) + "px");
  }
  function look(to, still) {
    cancelAnimationFrame(glide);
    if (still || calm.matches) { frame(to); return; }
    var from = cam.slice(), t0 = performance.now(), ms = 950;
    (function step(now) {
      var k = Math.min(1, Math.max(0, now - t0) / ms), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      frame(from.map(function (v, i) { return v + (to[i] - v) * e; }));
      if (k < 1) glide = requestAnimationFrame(step);
    })(t0);
  }
  function near(t) {
    var w = 680, room = Math.max(320, stage.clientWidth - parseFloat(getComputedStyle(inner).width)), h = w * map.clientHeight / room;
    return [t.p.x - w * 0.38, t.p.y - h * 0.62, w, h];
  }
  // the band folds while a stop is open; where the stage will start is measured first, so nothing corrects itself later
  var roll;
  function fold(on) {
    var was = root.classList.contains("rt-fold"), h1 = document.querySelector(".arrival h1"), tall = h1.offsetHeight, now;
    if (roll) roll.cancel();
    root.classList.add("rt-still");
    root.classList.toggle("rt-fold", on); root.classList.toggle("rt-open", on);
    top = Math.round(stage.getBoundingClientRect().top + window.pageYOffset);
    stage.style.setProperty("--rt-top", top + "px");
    if (was !== on) { root.classList.toggle("rt-fold", was); document.body.getBoundingClientRect(); }
    root.classList.remove("rt-still"); document.body.getBoundingClientRect();
    root.classList.toggle("rt-fold", on);
    // a long title goes from two lines to one as a stop opens: its height glides with the band
    now = h1.offsetHeight;
    if (was !== on && now !== tall && !calm.matches && h1.animate) roll = h1.animate([{ height: tall + "px", overflow: "hidden" }, { height: now + "px", overflow: "hidden" }], { duration: 450, easing: "cubic-bezier(.2,.7,.2,1)" });
    if (was && !on) { root.classList.add("rt-redraw"); clearTimeout(settling); settling = setTimeout(redraw, 520); }
  }
  // night.js draws the band's grid and seam for the height the band has at that moment. The band folds and unfolds here,
  // a phone's address bar slides while it is folded, and the fonts can arrive late, so once the band is still the drawing
  // is held against it, and laid out again when the two differ. After a fold it fades back only when it fits.
  var band = document.querySelector("header.arrival"), seam = band && band.querySelector(".arrival-seam"), settling;
  function redraw() {
    clearTimeout(settling);
    if (!seam || root.classList.contains("rt-fold")) return;
    var b = band.getBoundingClientRect(), v = seam.viewBox.baseVal;
    if (Math.abs(v.height - b.height) < 1 && Math.abs(v.width - b.width) < 1) { root.classList.remove("rt-redraw"); return; }
    window.dispatchEvent(new Event("resize")); settling = setTimeout(redraw, 130);
  }
  if (window.ResizeObserver && band) new ResizeObserver(function () { clearTimeout(settling); settling = setTimeout(redraw, 130); }).observe(band);
  function roam() {   // the stops are one Tab stop: the chosen one, or the first
    T.forEach(function (t, k) { t.g.setAttribute("tabindex", k === Math.max(0, cur) ? 0 : -1); });
  }

  /* ---- the open stop ---- */
  function hand() {
    var s = el("svg", { "class": "rt-hand", viewBox: "0 0 360 44", "aria-hidden": "true" });
    el("line", { x1: 14, y1: 22, x2: 162, y2: 22 }, s);
    var gold = el("line", { "class": "gold", x1: 180, y1: 22, x2: 346, y2: 22 }, s);   // it leaves the stop point as the silver line reaches its dot
    var halo = el("circle", { "class": "rt-halo", cx: 180, cy: 22, r: 21, fill: "url(#rt-halo)" }, s);
    el("circle", { "class": "dot", cx: 180, cy: 22, r: 5.5 }, s);
    var go = el("circle", { "class": "go", cx: 162, cy: 22, r: 5.5 }, s);
    s.play = function () {
      if (calm.matches || !go.animate) return;
      go.animate([{ transform: "translateX(-148px)" }, { transform: "translateX(0)" }], { duration: 900, easing: "cubic-bezier(.2,.7,.2,1)", fill: "backwards" });
      halo.animate([{ transform: "scale(1)" }, { transform: "scale(1.45)" }, { transform: "scale(1)" }], { duration: 500, delay: 850 });
      gold.animate([{ strokeDashoffset: 166 }, { strokeDashoffset: 166, offset: 0.6 }, { strokeDashoffset: 0 }], { duration: 1500 });
    };
    return s;
  }
  function write(i) {
    var t = T[i], n = T.length;
    $(".rt-where").textContent = ST[t.s].name;
    $(".rt-count b").textContent = i + 1; $(".rt-count span").textContent = n;
    title.textContent = t.name; fill.textContent = "";
    [].slice.call(t.el.children, 1).forEach(function (c) {
      fill.appendChild(c.cloneNode(true));
      if (c.classList.contains("rt-src")) fill.appendChild(hand());
    });
    $(".rt-prev span").textContent = T[(i + n - 1) % n].label; $(".rt-next span").textContent = T[(i + 1) % n].label;
    body.scrollTop = 0; more();
  }
  function more() {
    var over = body.scrollHeight - body.clientHeight;
    body.classList.toggle("is-more", over - body.scrollTop > 2);
    if (over > 2) body.setAttribute("tabindex", 0); else body.removeAttribute("tabindex");
  }
  body.addEventListener("scroll", more, { passive: true });
  function show(still) {   // the route and the page brought to the open stop
    var t = T[cur], jump = still || calm.matches;
    T.forEach(function (x, k) { x.g.classList.toggle("is-on", k === cur); });
    done.style.strokeDashoffset = L - t.len; roam(); more(); tie(still);
    var to = null;
    if (layout === "is-wide") {
      look(near(t), still);
      if (window.pageYOffset > 0) to = 0;
    } else {
      // where the stop will be once the band has folded, so the page glides straight to it
      var box = svg.getBoundingClientRect(), v = svg.viewBox.baseVal, pad = parseFloat(getComputedStyle(svg).paddingTop) || 0;
      var y = top + box.top - stage.getBoundingClientRect().top + pad + (t.p.y - v.y) * (box.height - pad) / v.height;
      var room = layout === "is-sheet" ? window.innerHeight - inner.offsetHeight : window.innerHeight;
      root.style.setProperty("--rt-sheet", inner.offsetHeight + "px");
      to = y - room * (layout === "is-sheet" ? 0.5 : 0.4);
      if (layout === "is-side" && top + inner.offsetHeight > window.innerHeight) to = Math.max(to, top);   // a low screen: the panel's foot comes in whole
      if (layout === "is-side") to = Math.min(to, Math.max(top, top + stage.offsetHeight - Math.min(window.innerHeight, inner.offsetHeight)));   // the last stops: the panel's head stays in view
    }
    if (to !== null) window.scrollTo({ top: Math.max(0, to), behavior: jump ? "instant" : "smooth" });
  }
  // the related stops, each joined to the open one by a thin line on the side the names leave free
  function tie(still) {
    ties.textContent = ""; cuts.textContent = "";
    var t = T[cur], wide = layout === "is-wide";
    T.forEach(function (x) { x.g.classList.toggle("is-kin", !!t && t.kin.indexOf(x.id) >= 0); });
    if (!t || !t.kin.length) return;
    var deep = 92;
    if (wide) {
      [].forEach.call(svg.querySelectorAll(".rt-stn tspan"), function (x) {   // the gap is as wide as each line of words
        var w = x.getComputedTextLength(), at = x.getStartPositionOfChar(0), f = parseFloat(getComputedStyle(x).fontSize);
        el("rect", { x: at.x - 7, y: at.y - f, width: w + 14, height: f * 1.7, rx: 6 }, cuts);
      });
      var v = near(t), px = map.clientHeight / v[3];   // and no line reaches Previous and Next
      deep = Math.min(deep, (map.clientHeight - 88) / px - v[3] * 0.62);
    }
    T.filter(function (x) { return t.kin.indexOf(x.id) >= 0; }).forEach(function (x, j) {
      var a = t.p, b = x.p, d, k;
      if (wide) {
        k = Math.max(16, Math.min(deep - Math.max(0, b.y - a.y), 20 + Math.abs(b.x - a.x) * 0.24)) * 1.33;
        d = [a.x + (b.x - a.x) * 0.22, a.y + k, b.x - (b.x - a.x) * 0.22, b.y + k];
      } else {
        var left = Infinity, n = 24;   // it passes outside the route, however the route bends between the two
        for (var i = 0; i <= n; i++) left = Math.min(left, line.getPointAtLength(t.len + (x.len - t.len) * i / n).x);
        k = Math.max(8, left - 18 - j * 9); k = (k - (a.x + b.x) / 8) / 0.75;
        d = [k, a.y + (b.y - a.y) * 0.1, k, b.y - (b.y - a.y) * 0.1];
      }
      var p = el("path", { d: "M " + a.x + " " + a.y + " C " + d.map(function (v) { return v.toFixed(1); }).join(" ") + " " + b.x + " " + b.y }, ties);
      if (!still && !calm.matches && p.animate) {
        var len = p.getTotalLength(); p.style.strokeDasharray = len;
        p.animate([{ strokeDashoffset: len }, { strokeDashoffset: 0 }], { duration: 800, delay: 450, easing: "cubic-bezier(.3,.6,.2,1)", fill: "backwards" }).onfinish = function () { p.style.strokeDasharray = ""; };
      }
    });
  }

  /* ---- finding a stop: a search, and a lens for one function. Either lights its stops; the rest step back, readable ---- */
  var on = "", hits = [], at1 = 0;
  function seek(q) {   // the stops whose name, short name or plain words hold every word typed, the names first
    var w = q.toLowerCase().split(/\s+/).filter(Boolean);
    return T.map(function (t, k) {
      var n = (t.name + " " + t.label).toLowerCase(), all = w.every(function (x) { return n.indexOf(x) >= 0; });
      var s = all ? ((" " + n).indexOf(" " + w[0]) >= 0 ? 0 : 1) : w.every(function (x) { return (n + " " + t.plain).indexOf(x) >= 0; }) ? 2 : 3;
      return [s, k];
    }).filter(function (x) { return x[0] < 3; }).sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; }).map(function (x) { return x[1]; });
  }
  function count(n) { return n + (n === 1 ? " stop" : " stops"); }
  function light() {
    var q = ask.value.trim(), some = !!(q || on);
    hits = q ? seek(q) : on ? T.map(function (t, k) { return k; }).filter(function (k) { return T[k].fn.indexOf(on) >= 0; }) : [];
    at1 = Math.min(at1, Math.max(0, hits.length - 1));
    stage.classList.toggle("is-lit", some);
    T.forEach(function (t, k) { t.g.classList.toggle("is-hit", hits.indexOf(k) >= 0); t.g.classList.toggle("is-pick", !!q && hits[at1] === k); });
    [].forEach.call(lens.children, function (b) { b.setAttribute("aria-pressed", b.value === on); });
    got.hidden = !q; lens.hidden = !!q;
    if (q) {
      got.firstChild.hidden = !hits.length;
      got.firstChild.textContent = hits.length ? "Open " + T[hits[at1]].label : "";
      got.lastChild.textContent = hits.length ? (at1 + 1) + " of " + count(hits.length) : "No stop matches";
    }
  }
  function tell() { say.textContent = ask.value.trim() ? (hits.length ? count(hits.length) + " found, Enter opens " + T[hits[at1]].name : "No stop matches") : on ? on + ", " + count(hits.length) : "Every stop"; }
  function clear() { on = ""; ask.value = ""; at1 = 0; light(); }
  function pickHit(key) { if (!hits.length) return; var k = hits[at1]; clear(); open(k, { key: key }); }
  function shelve() {   // one button per function of this route
    lens.textContent = ""; lens.setAttribute("aria-label", "Light the stops of one function");
    route.fn.forEach(function (f, i) {
      var b = document.createElement("button"), n = T.filter(function (t) { return t.fn.indexOf(f) >= 0; }).length;
      b.type = "button"; b.className = "rt-pill"; b.value = f; b.tabIndex = i ? -1 : 0; b.textContent = f;
      b.appendChild(document.createElement("span")).textContent = n; b.setAttribute("aria-label", f + ", " + count(n));
      b.addEventListener("click", function () { on = on === f ? "" : f; ask.value = ""; rove(b); light(); tell(); });
      lens.appendChild(b);
    });
  }
  function rove(b) { [].forEach.call(lens.children, function (x) { x.tabIndex = x === b ? 0 : -1; }); }
  ask.addEventListener("input", function () { on = ""; at1 = 0; light(); tell(); });
  ask.addEventListener("keydown", function (e) {
    if (e.isComposing) return;
    if (e.key === "Enter") { e.preventDefault(); pickHit(true); }
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && hits.length) { e.preventDefault(); at1 = (at1 + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length; light(); tell(); }
    else if (e.key === "Escape") { if (ask.value) { e.preventDefault(); clear(); tell(); } else close(); }
  });
  got.firstChild.addEventListener("click", function () { pickHit(true); });
  // a related stop named in the panel is travelled to, as Next is, and adds no step to the history
  fill.addEventListener("click", function (e) {
    var a = e.target.closest(".rt-rel a"), k = a ? T.findIndex(function (t) { return "#" + t.id === a.getAttribute("href"); }) : -1;
    if (k < 0 || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); open(k, { key: true });
  });

  function open(i, o) {
    o = o || {};
    var first = cur < 0, inRoute = svg.contains(document.activeElement);
    cur = i;
    if (first) { stage.classList.add("is-open"); panel.inert = false; nav.hidden = back.hidden = false; fold(true); }
    write(i); show(o.still);
    if (!o.still || o.play) fill.querySelector(".rt-hand").play();
    say.textContent = (i + 1) + " of " + T.length + ", " + T[i].name + ", " + ST[T[i].s].name;
    if (o.key) title.focus({ preventScroll: true });
    else if (inRoute && !first) T[i].g.focus({ preventScroll: true });
    // the first stop opened adds one step to the history, so Back returns to the whole route; travelling adds none
    if (!o.fromAddress) history[first ? "pushState" : "replaceState"](first ? (o.far ? null : { rt: 1 }) : history.state, "", location.pathname + location.search + "#" + T[i].id);
  }
  function shut() {
    if (cur < 0) return;
    var was = T[cur].g, inPanel = panel.contains(document.activeElement) || nav.contains(document.activeElement) || document.activeElement === back;
    done.style.strokeDashoffset = L; was.classList.remove("is-on");
    stage.classList.remove("is-open"); panel.inert = true; nav.hidden = back.hidden = true; fold(false);
    if (layout === "is-wide") look(whole);
    say.textContent = "The whole route"; 
    if (inPanel) was.focus({ preventScroll: true });
    cur = -1; tie(true);
  }
  function close() {
    if (cur < 0) return;
    if (history.state && history.state.rt) history.back();   // the address follows, and shut() with it
    else { history.replaceState(OWN, "", here(route)); shut(); }
  }
  function step(d) { open(cur < 0 ? 0 : (cur + d + T.length) % T.length); }

  /* ---- the visit counter: one event for each route or group a visitor chooses or arrives at by its address, once a
     visit, and one for the view by function itself. What the page opens by itself sends none, and nor does a stop, a
     search or a link ---- */
  var told = {};
  function tally(name, words) {
    function send() {
      if (told[name] || !window.goatcounter || !window.goatcounter.count) return;
      told[name] = true;
      try { if (sessionStorage.getItem(name)) return; sessionStorage.setItem(name, "1"); } catch (e) {}
      window.goatcounter.count({ path: name, title: words, event: true });
    }
    if (window.goatcounter && window.goatcounter.count) send(); else window.addEventListener("load", send);
  }
  function chose(r) { tally("routes-" + r.id, "Routes: " + r.name); }
  function choseView() { tally("routes-by-function", "Routes: by function"); }
  function choseGroup(g) { choseView(); tally("routes-by-" + g.id, "Routes by function: " + g.name); }
  // an address the page wrote by itself carries a state, and was not asked for by name
  var OWN = { own: 1 };
  function arrive() {
    if (history.state) return;
    var id = decodeURIComponent(location.hash.slice(1)), g = group(id), r = R.filter(function (x) { return x.id === id; })[0];
    if (g) choseGroup(g); else if (r) chose(r);
  }

  /* ---- which route, and the address ---- */
  // a route's own address: the first is the page itself, the others carry their name, so a reload or a shared link stays on them
  function here(r) { return location.pathname + location.search + (r === R[0] ? "" : "#" + r.id); }
  function dress(tpl) {   // the band's title and line
    var h = tpl.content.cloneNode(true), at = document.querySelector(".arrival-in");
    at.querySelector("h1").replaceWith(h.querySelector("h1")); at.querySelector(".arrival-line").replaceWith(h.querySelector(".arrival-line"));
  }
  function use(r) {
    if (r === route && !by) return;
    shut(); by = null; stage.classList.remove("is-by"); route = r; T = r.t; ST = r.st; on = ""; ask.value = ""; shelve();
    dress(r.head); press(); fold(false); build();   // the band takes the height of its new words first, so the room under it is known when the route is drawn
    say.textContent = route.name + " route, " + count(T.length);
  }
  function press() {
    [].forEach.call(pick.children, function (b, k) { b.setAttribute("aria-pressed", !by && R[k] === route); });
    if (all) all.setAttribute("aria-pressed", !!by);
  }
  if (R.length > 1) {
    R.forEach(function (r) {
      var b = document.createElement("button"); b.type = "button"; b.className = "rt-pill"; b.textContent = r.name;
      b.addEventListener("click", function () { if (r !== route || by) { drawn = false; use(r); history.replaceState(null, "", here(r)); } chose(r); });
      pick.appendChild(b);
    });
    pick.hidden = false; press();
  }

  /* ---- the view by function: one group's stops from every route, each list under its own route's name ---- */
  var NUM = "no one two three four five six seven eight nine ten".split(" "), all, sum, lists;
  if (G.length) {
    all = document.createElement("button"); all.type = "button"; all.className = "rt-pill rt-by"; all.textContent = words.getAttribute("data-name"); all.setAttribute("aria-pressed", "false");
    all.addEventListener("click", function () { if (!by) turn(G[0], OWN); choseView(); });
    sum = document.createElement("span"); sum.className = "rt-sum";
    pick.after(all, sum);
    lists = document.createElement("div"); lists.className = "rt-lists"; tools.after(lists);
    // a stop opens on its own route. The place in the lists is kept in the history, so Back returns to it
    lists.addEventListener("click", function (e) {
      var a = e.target.closest("a"), at = a && find(a.getAttribute("href").slice(1));
      if (!at || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); history.replaceState({ y: window.pageYOffset, id: at.r.t[at.k].id }, "", "#" + by.id);
      drawn = true; use(at.r); open(at.k, { still: true, play: true, key: true, far: true });
    });
  }
  function turn(g, own) { gather(g); history.replaceState(own || null, "", "#" + g.id); }
  function gather(g) {
    if (g === by) return;
    if (!by) {
      shut(); cancelAnimationFrame(glide); lights = []; on = ""; ask.value = ""; got.hidden = true; lens.hidden = false;
      if (layout) stage.classList.remove(layout);
      layout = ""; stage.classList.remove("is-lit"); stage.classList.add("is-by"); dress(words);
      lens.textContent = ""; lens.setAttribute("aria-label", "Choose a function");
      G.forEach(function (x) {
        var b = document.createElement("button"); b.type = "button"; b.className = "rt-pill"; b.value = x.id; b.textContent = x.name;
        b.addEventListener("click", function () { rove(b); turn(x); choseGroup(x); });
        lens.appendChild(b);
      });
    }
    var first = !by, n = 0, of = 0; by = g; press(); lists.textContent = "";
    [].forEach.call(lens.children, function (b) { b.setAttribute("aria-pressed", b.value === g.id); if (b.value === g.id) rove(b); });
    R.forEach(function (r) {
      var its = r.t.filter(function (t) { return t.in.indexOf(g.id) >= 0; });
      if (!its.length) return;   // a route with no stop in the group is left out
      n += its.length; of++;
      var s = document.createElement("section"), h = document.createElement("h2"), u = document.createElement("ul");
      s.setAttribute("aria-label", r.name); h.textContent = r.name; h.appendChild(document.createElement("span")).textContent = count(its.length);
      its.forEach(function (t) { var a = u.appendChild(document.createElement("li")).appendChild(document.createElement("a")); a.href = "#" + t.id; a.textContent = t.name; });
      s.append(h, u); lists.appendChild(s);
    });
    lists.appendChild(document.createElement("p")).textContent = words.getAttribute("data-note");
    sum.textContent = count(n) + " on " + (NUM[of] || of) + (of === 1 ? " route" : " routes");
    say.textContent = g.name + ", " + sum.textContent;
    if (first) { measure(); fold(false); }
  }
  function group(id) { return G.filter(function (g) { return g.id === id; })[0]; }
  function find(id) {
    for (var i = 0; i < R.length; i++) {
      if (R[i].id === id) return { r: R[i], k: -1 };
      var k = R[i].t.findIndex(function (t) { return t.id === id; });
      if (k >= 0) return { r: R[i], k: k };
    }
    return null;
  }
  function follow(still) {
    var id = decodeURIComponent(location.hash.slice(1)), g = group(id), was = history.state;
    if (g) {
      gather(g);
      if (!still && was && was.id) {   // back from a stop: the lists stand where they were left
        window.scrollTo({ top: was.y, behavior: "instant" });
        var a = lists.querySelector('a[href="#' + was.id + '"]'); if (a) a.focus({ preventScroll: true });
      }
      return;
    }
    var at = id ? find(id) : { r: R[0], k: -1 }, other = at && (by || at.r !== route);
    if (!at) return;   // an address that is no stop, such as the skip link's
    if (at.k >= 0) drawn = true;
    use(at.r);
    if (at.k < 0) shut(); else if (at.k !== cur) open(at.k, { still: still, play: true, fromAddress: true });
    if (other && cur >= 0) say.textContent = route.name + ", " + say.textContent;
  }

  /* ---- hands on ---- */
  $(".rt-prev").addEventListener("click", function () { step(-1); });
  $(".rt-next").addEventListener("click", function () { step(1); });
  $(".rt-x").addEventListener("click", close); back.addEventListener("click", close);
  // heard before the page's own listeners, so Escape with a menu open closes the menu and leaves the stop
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || document.querySelector(".shelf.is-open")) return;
    if (e.target.closest && e.target.closest("input,textarea,select,[contenteditable]")) return;
    var b = stage.getBoundingClientRect();
    if (e.key === "Escape") { if (by) return; if (cur < 0 && on) { on = ""; light(); tell(); } else close(); return; }
    var pill = e.target.closest && e.target.closest(".rt-lens button"), way = { ArrowRight: 1, ArrowLeft: -1, Home: "first", End: "last" }[e.key];
    if (pill && way) {   // the functions are one Tab stop: the arrows move along them
      e.preventDefault(); var all = lens.children, k = [].indexOf.call(all, pill);
      k = way === "first" ? 0 : way === "last" ? all.length - 1 : (k + way + all.length) % all.length;
      rove(all[k]); all[k].focus(); return;
    }
    if (by || b.bottom < 0 || b.top > window.innerHeight) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); step(e.key === "ArrowRight" ? 1 : -1); }
    else if ((e.key === "Home" || e.key === "End") && svg.contains(e.target)) { e.preventDefault(); open(e.key === "Home" ? 0 : T.length - 1); }
  }, true);
  window.addEventListener("popstate", function () { follow(false); arrive(); });
  window.addEventListener("hashchange", function () { follow(false); arrive(); });
  // a phone's address bar sliding away is a change of height only: nothing is redrawn for it
  var w = stage.clientWidth, h = window.innerHeight, wait;
  window.addEventListener("resize", function () {
    clearTimeout(wait);
    wait = setTimeout(function () {
      if (stage.clientWidth === w && (layout !== "is-wide" || window.innerHeight === h)) return;
      w = stage.clientWidth; h = window.innerHeight; fold(cur >= 0); build();
    }, 180);
  });
  if (window.ResizeObserver) new ResizeObserver(function () { var was = size; if (measure() !== was) { fold(cur >= 0); build(); } }).observe(probe);
  if (calm.addEventListener) calm.addEventListener("change", build);

  stage.classList.add("rt-ready");
  shelve(); choose(slots()); fold(false);
  var at = location.hash && find(decodeURIComponent(location.hash.slice(1)));
  if (at && at.k >= 0) drawn = true;   // it opens on the stop it was asked for, already in place
  var asked = group(decodeURIComponent(location.hash.slice(1)));
  if (asked) gather(asked); else if (at && at.r !== route) use(at.r); else build();
  if (at) follow(true);
  arrive();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { fold(cur >= 0); if (layout === "is-wide" && cur < 0) frame(whole); more(); });
  // for the checks: what the page drew
  window.Routes = { state: function () { return { layout: layout, cur: cur, n: T.length, id: cur < 0 ? null : T[cur].id, route: (by || route).id, running: running, lights: lights.length }; } };
})();
