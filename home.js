/* mjazzly.github.io, the home page: the field, the four threads and the nine works. Plain JavaScript, no libraries.
   Loaded after site.js on index.html only.

   1. The field: marks drift in a slow flow and dance around the pointer; "Find the order" sets them into a calm
      grid crossed by one gold seam, and the saying turns with it.
   2. The loom: one seam comes in at the lower left and splits into four threads; choosing a thread lights it,
      a small light runs along it, and its quote shows beside it.
   3. The works: the chosen thread comes down from above the first row, travels through the works in reading
      order in the gaps between them, ties once round each work it holds and ends lit at the last one. It
      draws with the reader: its leading end advances as the works scroll through the screen.
   Every loop (the field's drift, the light on the thread, the plane's bob and the live dot) pauses when it is
   off screen or the tab is hidden, and with reduced motion nothing moves: the field is drawn once and the
   threads and the works thread appear complete. An address ending #thread-sys (and the other three) opens that thread. */
(function () {
  var RM = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var root = document.documentElement;
  var hidden = document.hidden;
  document.addEventListener("visibilitychange", function () {
    hidden = document.hidden;
    if (!hidden) { wakeField(); wakeSpark(); }
  });
  // one observer per loop: a loop runs only while its part of the page is on screen
  function watch(el, cb) {
    if (!("IntersectionObserver" in window)) { cb(true); return; }
    new IntersectionObserver(function (es) { cb(es[0].isIntersecting); }, { threshold: 0 }).observe(el);
  }

  /* ===================== the field ===================== */
  var field = document.getElementById("field"), cv = document.getElementById("fc");
  if (!field || !cv || !cv.getContext) return;
  var g = cv.getContext("2d");
  var W = 0, H = 0, DPR = 1, marks = [], ordered = false, orderT = 0, t0 = performance.now();
  var P = { x: -999, y: -999, vx: 0, vy: 0, on: false, last: 0 };
  var ICE = [201, 220, 232], WHITE = [255, 255, 255], GOLD = [226, 169, 59];
  var fieldSeen = true, fieldRunning = false, seamEnd = null, seamDone = 0, seamW = 2.6, seamLine = null, seamDraw = 0, lightTimer = 0;
  var fieldLight = document.getElementById("fieldLight"), copy = field.querySelector(".hero-copy");
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function layoutTargets() {
    // the order: a calm grid of cells on the open side, its shading like a table of values, crossed by one gold seam
    // beside the words on a wide screen, in the strip under them when the hero is stacked: which of the two and where the
    // field starts are read from night.css (--band-side, --field-from), the one place the breakpoint lives; and the grid
    // never shares ground with the words, wherever they end (measured, so it holds at every width and text size)
    var css = getComputedStyle(field), phone = getComputedStyle(document.documentElement).getPropertyValue("--band-side").trim() === "0",
        from = parseFloat(css.getPropertyValue("--field-from")) || 0.55, fr = field.getBoundingClientRect(), cr = copy ? copy.getBoundingClientRect() : fr;
    var gap = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--band-gap")) || 16;
    var copyR = copy ? cr.right - fr.left : 0, copyB = copy ? cr.bottom - fr.top : 0;
    var x0 = phone ? W * 0.06 : Math.max(W * from, copyR + gap), x1 = phone ? W * 0.94 : W * 0.93,
        y0 = phone ? Math.max(H * 0.72, copyB + 36) : H * 0.2, y1 = phone ? Math.max(H * 0.95, y0 + 60) : H * 0.84;
    y1 = Math.min(y1, H - 12);
    var cells = marks.filter(function (m) { return !m.gold; }), n = cells.length, aw = x1 - x0, ah = y1 - y0;
    var s = Math.sqrt(aw * ah / n), cols = Math.max(4, Math.floor(aw / s)), rows = Math.ceil(n / cols); s = Math.min(aw / cols, ah / rows);
    var gx = x0 + (aw - cols * s) / 2, gy = y0 + (ah - rows * s) / 2;
    // the seam: it rises from the grid's lower left to its upper right
    var gold = marks.filter(function (m) { return m.gold; }), k = gold.length, pts = [], sx = gx + cols * s * 0.18, ex = gx + cols * s * 0.86;
    for (var i = 0; i <= 8; i++) { var u = i / 8; pts.push([sx + (ex - sx) * u + Math.sin(u * 9) * s * 1.1, gy + rows * s * (1 - u)]); }
    // its lit end stays one halo's reach inside the field, so the whole halo shows
    var reach = (W >= 700 ? 9 : 7) * 1.25 * 2.6 + 6, end = pts[8];
    var shx = Math.min(0, W - reach - end[0]), shy = Math.max(0, reach - end[1]);
    if (shx || shy) pts = pts.map(function (p) { return [p[0] + shx, p[1] + shy]; });
    end = pts[8];
    cells.forEach(function (m, i) {
      var c = i % cols, r = Math.floor(i / cols);
      var v = 0.5 + 0.5 * Math.sin(c * 0.55 + r * 0.18) * Math.cos(r * 0.42 - c * 0.12);
      m.tx = gx + c * s + s / 2; m.ty = gy + r * s + s / 2; m.ta = 0; m.tsz = s * 0.62; m.tshape = 0; m.delay = (c + r) * 18;
      // the windows near the light: the cells nearest the seam's lit end are a little brighter, fading out over about four cells
      var near = Math.max(0, 1 - Math.hypot(m.tx - end[0], m.ty - end[1]) / (4 * s));
      m.talpha = Math.min(1, (0.22 + v * 0.7) * (1 + 0.15 * near));
    });
    var segL = 0; for (var j = 1; j < pts.length; j++) segL += Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]);
    // the gold marks fly to the seam and dissolve as they land, while the seam draws itself behind them as one brushstroke
    gold.forEach(function (m, i) {
      var u = (i + 0.5) / k * 8, a = Math.floor(u), f = u - a, p = pts[a], q = pts[Math.min(8, a + 1)];
      m.tx = p[0] + (q[0] - p[0]) * f; m.ty = p[1] + (q[1] - p[1]) * f; m.ta = Math.atan2(q[1] - p[1], q[0] - p[0]);
      m.tsz = segL / k / 0.9 * 1.15; m.talpha = 0; m.tshape = 2; m.delay = 300 + i * 14;
    });
    // one smooth curve through the seam's points: Catmull-Rom, written as cubic beziers, so it has no kinks
    var d = "M" + pts[0][0].toFixed(1) + " " + pts[0][1].toFixed(1);
    for (var q2 = 0; q2 < pts.length - 1; q2++) {
      var P0 = pts[Math.max(0, q2 - 1)], P1 = pts[q2], P2 = pts[q2 + 1], P3 = pts[Math.min(pts.length - 1, q2 + 2)];
      d += " C" + (P1[0] + (P2[0] - P0[0]) / 6).toFixed(1) + " " + (P1[1] + (P2[1] - P0[1]) / 6).toFixed(1) + " " +
           (P2[0] - (P3[0] - P1[0]) / 6).toFixed(1) + " " + (P2[1] - (P3[1] - P1[1]) / 6).toFixed(1) + " " + P2[0].toFixed(1) + " " + P2[1].toFixed(1);
    }
    seamLine = d; seamEnd = end; seamW = 2.6;
    // what the hero drew, for scripts/bands.py (the standing check that no word shares ground with the grid)
    if (window.Night) window.Night.home = function () { return { box: { side: !phone, x0: x0, y0: y0, x1: x1, y1: y1, s: s, reach: reach }, seam: pts,
      cells: cells.map(function (m) { return { x: m.tx, y: m.ty, size: m.tsz }; }) }; };
    seamDraw = k * 14 + 700; seamDone = 300 + seamDraw;   // the line draws as the marks land; its light comes up when it arrives
  }
  function size() {
    var r = field.getBoundingClientRect(); DPR = Math.min(2, window.devicePixelRatio || 1);
    W = r.width; H = r.height; cv.width = W * DPR; cv.height = H * DPR; g.setTransform(DPR, 0, 0, DPR, 0, 0);
  }
  function build() {
    size();
    var n = Math.min(640, Math.round(W * H / 1900));
    if (marks.length !== n) {
      marks = [];
      for (var i = 0; i < n; i++) {
        var gold = i % 13 === 0, z = rnd(0.35, 1);
        marks.push({ x: rnd(0, W), y: rnd(0, H), z: z, a: rnd(0, 6.28), va: rnd(-0.002, 0.002), vx: 0, vy: 0, gold: gold,
          shape: gold ? 2 : (Math.random() < 0.55 ? 0 : Math.random() < 0.6 ? 1 : 2), sz: rnd(3, 9) * (0.5 + z), alpha: rnd(0.3, 0.85) * z, glow: 0, o: 0 });
      }
    }
    layoutTargets();
  }
  function drawMark(m, sz, shape, alpha) {
    var c = m.gold ? GOLD : (m.glow > 0.2 ? WHITE : ICE), a = Math.min(1, alpha + m.glow * 0.5);
    g.save(); g.translate(m.x, m.y); g.rotate(m.a); g.fillStyle = "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a.toFixed(3) + ")";
    if (shape === 0) { var h = sz / 2, rr = Math.min(h, sz * 0.24); g.beginPath(); g.moveTo(-h + rr, -h); g.arcTo(h, -h, h, h, rr); g.arcTo(h, h, -h, h, rr); g.arcTo(-h, h, -h, -h, rr); g.arcTo(-h, -h, h, -h, rr); g.fill(); }
    else if (shape === 1) { g.beginPath(); g.arc(0, 0, sz * 0.32, 0, 6.283); g.fill(); }
    else { var L = sz * 0.9, T = Math.max(1.6, sz * 0.2); g.beginPath(); g.moveTo(-L / 2 + T / 2, -T / 2); g.arcTo(L / 2, -T / 2, L / 2, T / 2, T / 2); g.arcTo(L / 2, T / 2, -L / 2, T / 2, T / 2); g.arcTo(-L / 2, T / 2, -L / 2, -T / 2, T / 2); g.arcTo(-L / 2, -T / 2, L / 2, -T / 2, T / 2); g.fill(); }
    g.restore();
  }
  function step(now) {
    if (!fieldSeen || hidden) { fieldRunning = false; return; }   // paused off screen or in a hidden tab
    var t = now - t0, dt = 16;
    g.clearRect(0, 0, W, H);
    var pAct = P.on && now - P.last < 1600, R = Math.min(220, W * 0.2);
    for (var i = 0; i < marks.length; i++) {
      var m = marks[i];
      if (ordered) {
        var k = (now - orderT - m.delay) > 0 ? 0.075 : 0;
        m.vx += (m.tx - m.x) * k * 0.6; m.vy += (m.ty - m.y) * k * 0.6; m.vx *= 0.78; m.vy *= 0.78;
        m.a += ((m.ta - m.a + Math.PI * 3) % (Math.PI * 2) - Math.PI) * k;
        m.o += ((k ? 1 : 0) - m.o) * 0.06;
      } else {
        var ang = Math.sin(m.x * 0.0042 + t * 0.00018) * Math.cos(m.y * 0.0051 - t * 0.00013) * Math.PI * 2.2, sp = 0.32 * m.z;
        m.vx += (Math.cos(ang) * sp - m.vx) * 0.04; m.vy += (Math.sin(ang) * sp - m.vy) * 0.04; m.a += m.va * dt; m.o += (0 - m.o) * 0.05;
      }
      if (pAct) {
        var dx = m.x - P.x, dy = m.y - P.y, d = Math.sqrt(dx * dx + dy * dy);
        if (d < R) {
          var f = 1 - d / R;
          if (!ordered) {   // a dance: marks circle the pointer and turn to follow it
            var tx = -dy / (d + 1), ty = dx / (d + 1);
            m.vx += tx * f * 1.4 + P.vx * f * 0.05; m.vy += ty * f * 1.4 + P.vy * f * 0.05; m.a += ((Math.atan2(ty, tx) - m.a + Math.PI * 3) % (Math.PI * 2) - Math.PI) * f * 0.2;
          }
          m.glow = Math.max(m.glow, f);
        }
      }
      m.glow *= 0.95;
      m.x += m.vx; m.y += m.vy;
      if (!ordered) { if (m.x < -20) m.x = W + 20; if (m.x > W + 20) m.x = -20; if (m.y < -20) m.y = H + 20; if (m.y > H + 20) m.y = -20; }
      var sz = m.sz + (m.tsz - m.sz) * m.o, al = m.alpha + (m.talpha - m.alpha) * m.o, lift = ordered ? 1 + m.glow * 0.45 : 1;
      drawMark(m, sz * lift, m.o > 0.5 ? m.tshape : m.shape, al);
    }
    P.vx *= 0.9; P.vy *= 0.9;
    requestAnimationFrame(step);
  }
  function wakeField() {
    if (RM || fieldRunning || !fieldSeen || hidden) return;
    fieldRunning = true; requestAnimationFrame(step);
  }
  function settleNow() { marks.forEach(function (m) { m.x = m.tx; m.y = m.ty; m.a = m.ta; m.o = 1; m.vx = m.vy = 0; }); }
  function drawStill() { g.clearRect(0, 0, W, H); marks.forEach(function (m) { drawMark(m, m.o ? m.tsz : m.sz, m.o ? m.tshape : m.shape, m.o ? m.talpha : m.alpha); }); }
  field.addEventListener("pointermove", function (e) { var r = field.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; P.vx = x - P.x; P.vy = y - P.y; P.x = x; P.y = y; P.on = true; P.last = performance.now(); }, { passive: true });
  field.addEventListener("pointerleave", function () { P.on = false; });
  var btn = document.getElementById("orderBtn"), say = document.getElementById("sayLine"), hint = document.getElementById("hint");
  // the settled seam arrives lit: a plain gold dot with a soft halo, coming up as the last gold mark lands
  function placeLight(wait) {
    if (!fieldLight || !window.Night) return;
    clearTimeout(lightTimer);
    fieldLight.setAttribute("viewBox", "0 0 " + W + " " + H);
    fieldLight.innerHTML = "";
    if (!ordered || !seamEnd) return;
    if (seamLine) {
      // the continuous seam, revealed from its start as the marks land (a wide white path in a mask)
      var NSv = 'http://www.w3.org/2000/svg', defs = document.createElementNS(NSv, 'defs'), mask = document.createElementNS(NSv, 'mask'), mp = document.createElementNS(NSv, 'path'), inkG = document.createElementNS(NSv, 'g');
      mask.setAttribute('id', 'fieldMask'); mask.setAttribute('maskUnits', 'userSpaceOnUse'); mp.setAttribute('d', seamLine); mp.setAttribute('pathLength', '1');
      mask.appendChild(mp); defs.appendChild(mask); fieldLight.appendChild(defs);
      inkG.setAttribute('mask', 'url(#fieldMask)'); fieldLight.appendChild(inkG);
      window.Night.brush(inkG, window.Night.along(seamLine), { width: 2.6, taper: 70, ramp: [0.7, 1] });
      if (wait && !RM) {
        mp.style.strokeDashoffset = 1; mp.getBoundingClientRect();
        mp.style.transition = 'stroke-dashoffset ' + seamDraw + 'ms cubic-bezier(.35,.6,.2,1) 300ms'; mp.style.strokeDashoffset = 0;
      }
    }
    var g = window.Night.light(fieldLight, seamEnd[0], seamEnd[1], { width: seamW, reach: W >= 700 ? 9 : 7 });
    if (wait && !RM) { g.classList.add("is-waiting"); lightTimer = setTimeout(function () { g.classList.remove("is-waiting"); }, seamDone); }
  }
  function setOrder(on) {
    ordered = on; orderT = performance.now(); btn.setAttribute("aria-pressed", on ? "true" : "false");
    btn.querySelector("span").textContent = on ? "Dance again" : "Find the order";
    say.innerHTML = on ? "Once you do, you will be <em>all the more content.</em>" : "Learn how to <em>dance with chaos.</em>";
    hint.textContent = on ? "The order holds, with one seam of gold." : "Move through the field. It answers.";
    // the saying and the hint have just changed, and on a narrow screen they can take another line: the grid is laid
    // again from where the words now end, so it never sits under them
    if (Math.abs(field.getBoundingClientRect().height - H) > 0.5) size();
    layoutTargets();
    if (on && RM) settleNow();
    if (!on) marks.forEach(function (m) { m.vx = rnd(-2, 2); m.vy = rnd(-2, 2); m.o = RM ? 0 : m.o; });
    if (RM) drawStill();
    placeLight(true);
  }
  btn.addEventListener("click", function () { setOrder(!ordered); });
  build();
  window.addEventListener("resize", function () { build(); placeLight(false); if (RM) { if (ordered) settleNow(); drawStill(); } });
  watch(field, function (on) { fieldSeen = on; wakeField(); });
  if (RM) drawStill(); else wakeField();

  /* ===================== the threads and the seam ===================== */
  var spools = [].slice.call(document.querySelectorAll(".spool")), works = [].slice.call(document.querySelectorAll(".piece")),
      grid = document.getElementById("workGrid"), wrapEl = document.getElementById("worksWrap"), seam = document.getElementById("seam"),
      path = document.getElementById("seamPath"), ink = document.getElementById("seamInk"), joints = document.getElementById("joints"), lit = document.getElementById("seamLight"), glow = document.getElementById("seamGlow"), runG = document.getElementById("seamRun"),
      strandsEl = document.getElementById("strands"), svgS = document.getElementById("strandSvg"),
      rn = document.getElementById("rn"), rq = document.getElementById("rq"), rs = document.getElementById("rs"), rr = document.getElementById("rr");
  var ICON = { hood: "ic-search", sys: "ic-repeat", chaos: "ic-shield", pilot: "ic-plane" };
  var NAME = { hood: "Under the hood", sys: "Thinking in systems", chaos: "Introduce chaos", pilot: "Pilot and copilot" };
  var ORDER = ["hood", "sys", "chaos", "pilot"];
  // each quote word for word from its page, the second half in gold
  var READ = {
    hood: { q: "Know how the engine works <em>before you trust the car.</em>", s: 'From Naval Ravikant, on <a href="knowledge.html#hood">Knowledge</a>' },
    sys: { q: "Change the structure <em>and the behaviour changes with it.</em>", s: 'From Donella Meadows, on <a href="knowledge.html#systems">Knowledge</a>' },
    chaos: { q: "I stress-test a process by attacking it <em>before a deadline does.</em>", s: 'My own model, on <a href="models.html#chaos">Models</a>' },
    pilot: { q: "You stay the pilot and the AI is the copilot, <em>and the copilot will always look to the pilot for direction.</em>", s: 'My own chapter, on <a href="chapters.html#jaeger">Chapters</a>' }
  };
  var has = function (w, k) { return w.getAttribute("data-t").split(" ").indexOf(k) >= 0; };
  var NS = "http://www.w3.org/2000/svg";
  var WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
  works.forEach(function (w) {
    var ties = w.querySelector(".ties");
    w.getAttribute("data-t").split(" ").forEach(function (k) { ties.insertAdjacentHTML("beforeend", '<span class="tie" data-k="' + k + '" title="' + NAME[k] + '"><svg class="ic" aria-hidden="true"><use href="#' + ICON[k] + '"/></svg></span>'); });
    w.addEventListener("mouseenter", function () { spools.forEach(function (s) { s.classList.toggle("lit", has(w, s.getAttribute("data-t"))); }); });
    w.addEventListener("mouseleave", function () { spools.forEach(function (s) { s.classList.remove("lit"); }); w.style.removeProperty("--rx"); w.style.removeProperty("--ry"); });
    if (!RM) w.addEventListener("pointermove", function (e) { if (e.pointerType === "touch") return; var r = w.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5; w.style.setProperty("--rx", (-y * 5).toFixed(2) + "deg"); w.style.setProperty("--ry", (x * 6).toFixed(2) + "deg"); });
  });
  spools.forEach(function (s) {
    var n = works.filter(function (w) { return has(w, s.getAttribute("data-t")); }).length;
    s.setAttribute("aria-label", NAME[s.getAttribute("data-t")] + ". Runs through " + WORDS[n] + " of the " + WORDS[works.length] + " works.");
    s.addEventListener("click", function () { pick(s.getAttribute("data-t"), true); });
  });

  /* The loom: one seam enters at the lower left, as the hero's rises, and splits into four threads that climb to their names. */
  var strandPaths = {}, knots = {}, spark = null, cur = null;
  function drawLoom() {
    var R = strandsEl.getBoundingClientRect(); svgS.setAttribute("viewBox", "0 0 " + R.width + " " + R.height); svgS.innerHTML = "";
    var ends = {};
    spools.forEach(function (s) { var b = s.getBoundingClientRect(); ends[s.getAttribute("data-t")] = [b.left - R.left + 8, b.top - R.top + b.height * 0.38]; });
    var x0 = 0, y0 = R.height - 4, sx = R.width * 0.2, sy = R.height * 0.78;
    var trunk = document.createElementNS(NS, "path");
    trunk.setAttribute("d", "M" + x0 + " " + y0 + " C" + (sx * 0.5) + " " + y0 + " " + (sx * 0.6) + " " + sy + " " + sx + " " + sy); trunk.setAttribute("class", "trunk"); svgS.appendChild(trunk);
    if (window.Night) window.Night.brush(svgS, window.Night.along(trunk.getAttribute("d")), { width: 2.6, taper: 70, end: false });
    ORDER.forEach(function (k) {
      var e = ends[k], c1x = sx + (e[0] - sx) * 0.45, c2x = sx + (e[0] - sx) * 0.55;
      var pth = document.createElementNS(NS, "path");
      pth.setAttribute("d", "M" + sx + " " + sy + " C" + c1x + " " + sy + " " + c2x + " " + e[1] + " " + e[0] + " " + e[1]);
      pth.setAttribute("class", "str" + (k === cur ? " on" : "")); svgS.appendChild(pth); strandPaths[k] = pth;
      var kn = document.createElementNS(NS, "circle"); kn.setAttribute("cx", e[0]); kn.setAttribute("cy", e[1]); kn.setAttribute("r", 5);
      kn.setAttribute("class", "knot" + (k === cur ? " on" : "")); svgS.appendChild(kn); knots[k] = kn;
    });
    var j = document.createElementNS(NS, "circle"); j.setAttribute("cx", sx); j.setAttribute("cy", sy); j.setAttribute("r", 4); j.setAttribute("class", "join"); svgS.appendChild(j);
    // a small light travels the chosen thread, from the seam to its name
    if (!RM) { spark = document.createElementNS(NS, "circle"); spark.setAttribute("r", 3.2); spark.setAttribute("class", "spark"); spark.setAttribute("opacity", "0"); svgS.appendChild(spark); }
  }
  var loomSeen = true, sparkRunning = false;
  function sparkStep(now) {
    if (!loomSeen || hidden) { sparkRunning = false; return; }   // paused off screen or in a hidden tab
    if (spark && cur && strandPaths[cur]) {
      var trunkP = svgS.querySelector(".trunk"), a = trunkP.getTotalLength(), b = strandPaths[cur].getTotalLength(), L = a + b;
      var u = ((now / 4200) % 1) * L, pt = u < a ? trunkP.getPointAtLength(u) : strandPaths[cur].getPointAtLength(u - a);
      spark.setAttribute("cx", pt.x.toFixed(1)); spark.setAttribute("cy", pt.y.toFixed(1));
      var f = u / L; spark.setAttribute("opacity", (f < 0.08 ? f / 0.08 : f > 0.92 ? (1 - f) / 0.08 : 1).toFixed(2));
    }
    requestAnimationFrame(sparkStep);
  }
  function wakeSpark() {
    if (RM || sparkRunning || !loomSeen || hidden) return;
    sparkRunning = true; requestAnimationFrame(sparkStep);
  }

  function pick(k, anim) {
    var changed = cur !== k; cur = k;
    spools.forEach(function (s) { s.setAttribute("aria-pressed", s.getAttribute("data-t") === k ? "true" : "false"); });
    ORDER.forEach(function (x) { if (strandPaths[x]) { strandPaths[x].classList.toggle("on", x === k); knots[x].classList.toggle("on", x === k); } });
    if (anim && !RM && strandPaths[k]) { var sp = strandPaths[k], L = sp.getTotalLength(); sp.style.transition = "none"; sp.style.strokeDasharray = L; sp.style.strokeDashoffset = L; sp.getBoundingClientRect(); sp.style.transition = "stroke-dashoffset .9s cubic-bezier(.35,.6,.2,1)"; sp.style.strokeDashoffset = 0; }
    var n = works.filter(function (w) { return has(w, k); }).length;
    rn.textContent = "Thread " + ("0" + (ORDER.indexOf(k) + 1)) + " of 04 · " + NAME[k];
    rq.innerHTML = READ[k].q; rs.innerHTML = READ[k].s; rr.textContent = "Follow it through " + n + " works";
    if (changed && !RM) { rq.classList.remove("q-in"); rq.getBoundingClientRect(); rq.classList.add("q-in"); }
    // lit or stepped back is set here, when the thread is chosen, and never on scroll: only the gold line moves
    grid.classList.add("filtering");
    works.forEach(function (w) { var on = has(w, k); w.classList.toggle("on", on); w.querySelectorAll(".tie").forEach(function (x) { x.classList.toggle("on", on && x.getAttribute("data-k") === k); }); });
    var kept = T.total ? high / T.total : 0;
    layThread();
    if (RM) { drawn = high = T.total; paint(); }
    else if (anim) { stopChase(); drawn = high = 0; paint(); follow(); }   // a new thread redraws from the top
    else { high = Math.max(aim(), changed ? 0 : kept * T.total); drawn = high; paint(); }   // a resize, or the page opening: in place
  }

  /* The works thread. It enters at the left margin above the first row, thin and faint as every seam starts, and
     travels in reading order, top to bottom. Between works it runs only in the gaps: down the lane beside a column,
     along the gap above a row. It meets each work it holds at a knot on the card's edge, and from that knot the
     thread's own line runs once round the card's rounded edge and back to the knot (a path inside the card, never a
     border, so on a phone the whole card is wrapped and nothing reads as a side bar). It leaves the card from its
     edge towards the next work it holds: straight across the gap to a neighbour, or by a lane and a gap. A dot marks
     only where the thread meets a work it holds, and the lit end: where it turns in a gap it is a plain rounded
     corner. It ends lit at the last held work's knot. Works it does not hold are never touched. */
  var OFF = 40, EDGE = 2.3, REACH = 0.72, DONE = 0.85;   // a knot sits 40px from a corner; the wrap's line is centred 2.3px inside the card
  var T = { segs: [], marks: [], wins: [], total: 0, light: null, halo: null }, drawn = 0, high = 0, chaseRaf = 0, chaseLast = 0, held = false, holdTimer = 0;
  var wraps = works.map(function (w) {
    var sv = document.createElementNS(NS, "svg"), wp = document.createElementNS(NS, "path");
    sv.setAttribute("class", "tied"); sv.setAttribute("aria-hidden", "true"); wp.setAttribute("pathLength", "1"); sv.appendChild(wp); w.appendChild(sv);
    return wp;
  });
  function rounded(Q) {   // a polyline with its corners eased
    var d = "M" + Q[0][0].toFixed(1) + " " + Q[0][1].toFixed(1);
    for (var i = 1; i < Q.length; i++) {
      var a = Q[i - 1], b = Q[i], c = Q[i + 1];
      if (!c) { d += " L" + b[0].toFixed(1) + " " + b[1].toFixed(1); break; }
      var l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]), r = Math.min(10, l1 / 2, l2 / 2);
      var p1 = [b[0] - (b[0] - a[0]) / l1 * r, b[1] - (b[1] - a[1]) / l1 * r], p2 = [b[0] + (c[0] - b[0]) / l2 * r, b[1] + (c[1] - b[1]) / l2 * r];
      d += " L" + p1[0].toFixed(1) + " " + p1[1].toFixed(1) + " Q" + b[0].toFixed(1) + " " + b[1].toFixed(1) + " " + p2[0].toFixed(1) + " " + p2[1].toFixed(1);
    }
    return d;
  }
  function layThread() {
    var W = wrapEl.clientWidth, Hh = wrapEl.clientHeight, gl = grid.offsetLeft, gt = grid.offsetTop;
    seam.setAttribute("viewBox", "0 0 " + W + " " + Hh);
    var mask = path.parentNode; mask.setAttribute("x", -200); mask.setAttribute("y", -200); mask.setAttribute("width", W + 400); mask.setAttribute("height", Hh + 400);
    // where the cards sit, read from the layout (never from the screen, so a tilted card does not move its thread)
    var R = works.map(function (w) { var l = gl + w.offsetLeft, t = gt + w.offsetTop; return { l: l, t: t, r: l + w.offsetWidth, b: t + w.offsetHeight, w: w.offsetWidth, h: w.offsetHeight }; });
    var uniq = function (a) { return a.filter(function (v, i) { return a.findIndex(function (u) { return Math.abs(u - v) < 2; }) === i; }).sort(function (x, y) { return x - y; }); };
    var near = function (list, v) { return list.findIndex(function (u) { return Math.abs(u - v) < 2; }); };
    var lefts = uniq(R.map(function (r) { return r.l; })), tops = uniq(R.map(function (r) { return r.t; }));
    R.forEach(function (r) { r.c = near(lefts, r.l); r.row = near(tops, r.t); });
    var inCol0 = R.filter(function (r) { return r.c === 0; })[0], inRow0 = R.filter(function (r) { return r.row === 0; });
    var gx = lefts.length > 1 ? lefts[1] - inCol0.r : (inCol0.l >= 8 ? inCol0.l : 22);
    var gy = tops.length > 1 ? tops[1] - Math.max.apply(null, inRow0.map(function (r) { return r.b; })) : 22;
    // the lanes: X beside each column (the first in the left margin), Y above each row
    var X = lefts.map(function (l) { return l - gx / 2; }); X.push(Math.max.apply(null, R.map(function (r) { return r.r; })) + gx / 2);
    var Y = tops.map(function (t) { return t - gy / 2; }); Y.push(Math.max.apply(null, R.map(function (r) { return r.b; })) + gy / 2);
    var startY = X[0] < 0 ? Y[0] - 84 : -24;   // beside the words above on a wide screen; in the space under them on a phone
    var usedH = [];   // stretches of a gap that already carry the thread, so it never runs over itself
    var free = function (y, x1, x2) { return !usedH.some(function (u) { return Math.abs(u[0] - y) < 1 && Math.min(u[2], x2) - Math.max(u[1], x1) > -1; }); };
    var use = function (y, xa, xb) { usedH.push([y, Math.min(xa, xb), Math.max(xa, xb)]); };
    var H = []; works.forEach(function (w, i) { if (has(w, cur)) H.push(i); });
    // clear the last thread
    ink.innerHTML = ""; runG.innerHTML = ""; joints.innerHTML = ""; lit.innerHTML = ""; if (glow) glow.innerHTML = ""; path.setAttribute("d", "");
    wraps.forEach(function (wp) { wp.setAttribute("d", ""); wp.style.strokeDashoffset = 1; wp.style.visibility = "hidden"; });
    T = { segs: [], marks: [], wins: [], total: 0, light: null, halo: null };
    if (!H.length) return;
    var s = 0, A = null, prevEnd = startY - 10, rowWin = null;
    var mark = function (x, y, at) { var c = document.createElementNS(NS, "circle"); c.setAttribute("r", 3.5); c.setAttribute("cx", x.toFixed(1)); c.setAttribute("cy", y.toFixed(1)); joints.appendChild(c); T.marks.push({ el: c, at: at }); };
    H.forEach(function (i, n) {
      var N = R[i], pts; N.ky = N.t + OFF;
      if (!A) {
        pts = [[X[0], startY]];
        if (N.c > 0) { pts.push([X[0], Y[N.row]], [X[N.c], Y[N.row]]); use(Y[N.row], X[0], X[N.c]); }
        pts.push([X[N.c], N.ky], [N.l + EDGE, N.ky]);
      } else if (N.row === A.row) {
        if (N.c === A.c + 1) pts = [[A.r - EDGE, A.t + OFF], [N.l + EDGE, N.ky]];   // a neighbour: straight across the gap
        else {   // past a work it does not hold: over it by the gap above, or under it when that gap already carries the thread
          var up = free(Y[A.row], X[A.c + 1], X[N.c]), ya = up ? A.t + OFF : A.b - OFF, yg = up ? Y[A.row] : Y[A.row + 1];
          if (!up) N.ky = N.b - OFF;
          pts = [[A.r - EDGE, ya], [X[A.c + 1], ya], [X[A.c + 1], yg], [X[N.c], yg], [X[N.c], N.ky], [N.l + EDGE, N.ky]]; use(yg, X[A.c + 1], X[N.c]);
        }
      } else {   // a lower row: out near the card's foot, on the side the next work lies, down a lane, along the gap above that row
        var side = N.c <= A.c ? A.c : A.c + 1;
        pts = [[N.c <= A.c ? A.l + EDGE : A.r - EDGE, A.b - OFF], [X[side], A.b - OFF]];
        if (N.c !== side) { pts.push([X[side], Y[N.row]], [X[N.c], Y[N.row]]); use(Y[N.row], X[side], X[N.c]); }
        pts.push([X[N.c], N.ky], [N.l + EDGE, N.ky]);
      }
      // the stretch to this work
      var d = rounded(pts), len = 0;
      for (var j = 1; j < pts.length; j++) len += Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]);
      var el;
      if (!A) {   // the first stretch is the brushstroke: thin and faint at its start, full gold where it meets the first work
        path.setAttribute("d", d); el = path;
        if (window.Night) window.Night.brush(ink, window.Night.along(d), { width: 2.6, taper: 90, ramp: [0.7, 1] });
      } else { el = document.createElementNS(NS, "path"); el.setAttribute("class", "run"); el.setAttribute("pathLength", "1"); el.setAttribute("d", d); runG.appendChild(el); }
      var run = { el: el, s0: s, len: len };
      // the wrap: from the knot, up and round the card's edge, back to the knot
      var ww = N.w - 2, wh = N.h - 2, e = 1.3, rr = 13.7, k = N.ky - N.t - 1;
      wraps[i].setAttribute("d", "M" + e + " " + k + " L" + e + " " + (e + rr) + " A" + rr + " " + rr + " 0 0 1 " + (e + rr) + " " + e + " L" + (ww - e - rr) + " " + e + " A" + rr + " " + rr + " 0 0 1 " + (ww - e) + " " + (e + rr) +
        " L" + (ww - e) + " " + (wh - e - rr) + " A" + rr + " " + rr + " 0 0 1 " + (ww - e - rr) + " " + (wh - e) + " L" + (e + rr) + " " + (wh - e) + " A" + rr + " " + rr + " 0 0 1 " + e + " " + (wh - e - rr) + " L" + e + " " + k);
      var wrap = { el: wraps[i], s0: s + len, len: 2 * (ww + wh) - 8 * rr + 2 * Math.PI * rr };
      mark(N.l + EDGE, N.ky, wrap.s0);   // the knot, where the thread meets the work
      // how the drawing follows the scroll: the stretch down to a row is drawn as the reader's eye line comes down to
      // its knot, and the row's wraps (with the short stretches between them) as it crosses the row
      if (!A || N.row !== A.row) {
        var yk = Math.max(N.ky, prevEnd + 1);
        T.wins.push({ ya: prevEnd, yb: yk, s0: run.s0, s1: run.s0 + len });
        rowWin = { ya: yk, yb: Math.max(yk + 1, N.t + DONE * N.h), s0: wrap.s0, s1: wrap.s0 + wrap.len }; T.wins.push(rowWin); prevEnd = rowWin.yb;
      } else rowWin.s1 = wrap.s0 + wrap.len;
      T.segs.push(run, wrap); s = wrap.s0 + wrap.len; A = N;
    });
    T.total = s;
    // the lit end, at the last held work's knot; its halo shrinks only where a screen edge would cut it
    var wl = wrapEl.getBoundingClientRect().left, vw = document.documentElement.clientWidth, onScreen = wl + A.l + EDGE;
    T.light = window.Night ? window.Night.light(lit, A.l + EDGE, A.ky, { width: 2.6, reach: vw >= 700 ? 9 : 7, halo: Math.min(onScreen, vw - onScreen) - 2 }) : null;
    // the halo sits on its own layer, which screens over the page: over a white frame it lifts the colour and reads
    // as light, never as a yellow stain; the dot stays in the seam and keeps its exact gold
    if (T.light && glow) {
      T.halo = document.createElementNS(NS, "g"); T.halo.setAttribute("class", "seam-light");
      T.halo.appendChild(T.light.querySelector("defs")); T.halo.appendChild(T.light.querySelector(".seam-halo")); glow.appendChild(T.halo);
    }
  }
  // draw the thread as far as `drawn`: each part by its dash offset, each knot as the gold reaches it, the light at the end
  function paint() {
    T.segs.forEach(function (g) { var p = g.len ? Math.max(0, Math.min(1, (drawn - g.s0) / g.len)) : 1; g.el.style.strokeDashoffset = (1 - p).toFixed(4); g.el.style.visibility = p > 0.0005 ? "visible" : "hidden"; });   // hidden until the gold reaches it, so no speck marks its start
    T.marks.forEach(function (m) { m.el.classList.toggle("on", drawn >= m.at - 0.5); });
    var done = drawn >= T.total - 0.5; [T.light, T.halo].forEach(function (g) { if (g) g.classList.toggle("is-waiting", !done); });
  }
  // how far the reader has brought the thread: the eye line sits a little below the middle of the screen
  function aim() {
    if (!T.total) return 0;
    var y = window.innerHeight * REACH - wrapEl.getBoundingClientRect().top, t = 0;
    for (var i = 0; i < T.wins.length; i++) { var w = T.wins[i]; if (y <= w.ya) break; t = y >= w.yb ? w.s1 : w.s0 + (w.s1 - w.s0) * (y - w.ya) / (w.yb - w.ya); }
    return t;
  }
  function stopChase() { if (chaseRaf) cancelAnimationFrame(chaseRaf); chaseRaf = 0; }
  // the leading end follows the scroll at a pace the eye can follow, and rests when it gets there: nothing runs
  // while nobody scrolls. What is drawn stays drawn until another thread is chosen.
  function chase(now) {
    chaseRaf = 0;
    var dt = Math.min(64, now - chaseLast), gap = high - drawn; chaseLast = now;
    if (gap < 0.5) { drawn = high; paint(); return; }
    drawn += Math.min(gap, Math.max(500, Math.min(2200, gap * 4.5)) * dt / 1000); paint();
    chaseRaf = requestAnimationFrame(chase);
  }
  function follow() {
    if (RM || !T.total) return;
    if (held) { clearTimeout(holdTimer); holdTimer = setTimeout(function () { held = false; follow(); }, 160); return; }   // a glide is on its way to the works
    var t = aim(); if (t > high) high = t;
    if (high - drawn > 0.5 && !chaseRaf) { chaseLast = performance.now(); chaseRaf = requestAnimationFrame(chase); }
  }
  window.addEventListener("scroll", follow, { passive: true });
  // "Follow it through" glides to the works, and the draw starts there, from the top
  var go = document.querySelector(".r-go");
  if (go) go.addEventListener("click", function () {
    if (RM) return;
    stopChase(); drawn = high = 0; paint(); held = true; clearTimeout(holdTimer); holdTimer = setTimeout(function () { held = false; follow(); }, 260);
  });

  // an address ending #thread-pilot (and the other three) opens that thread: the gold knots on every page land here
  function fromHash() {
    var m = /^#thread-(hood|sys|chaos|pilot)$/.exec(location.hash);
    return m ? m[1] : null;
  }
  function redraw() { drawLoom(); pick(cur || fromHash() || "pilot", false); }
  window.addEventListener("resize", redraw);
  window.addEventListener("hashchange", function () { var k = fromHash(); if (k) pick(k, true); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(redraw);
  drawLoom(); pick(fromHash() || "pilot", !!fromHash());
  watch(strandsEl, function (on) { loomSeen = on; wakeSpark(); });
  // the plane's bob and the live dot pause while the works are off screen
  watch(wrapEl, function (on) { wrapEl.classList.toggle("is-away", !on); });
  wakeSpark();
})();
