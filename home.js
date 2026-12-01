/* mjazzly.github.io, the home page: the field, the four threads and the nine works. Plain JavaScript, no libraries.
   Loaded after site.js on index.html only.

   1. The field: marks drift in a slow flow and dance around the pointer; "Find the order" sets them into a calm
      grid crossed by one gold seam, and the saying turns with it.
   2. The loom: one seam comes in at the lower left and splits into four threads; choosing a thread lights it,
      a small light runs along it, and its quote shows beside it.
   3. The works: the gold runs in the joins between the works the chosen thread holds, climbing from the lowest.
   Every loop (the field's drift, the light on the thread, the plane's bob and the live dot) pauses when it is
   off screen or the tab is hidden, and with reduced motion nothing moves: the field is drawn once and the
   threads and the seam appear complete. An address ending #thread-sys (and the other three) opens that thread. */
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
  var fieldLight = document.getElementById("fieldLight");
  function rnd(a, b) { return a + Math.random() * (b - a); }
  function layoutTargets() {
    // the order: a calm grid of cells on the open side, its shading like a table of values, crossed by one gold seam
    var phone = W < 640, x0 = phone ? W * 0.06 : W * 0.55, x1 = phone ? W * 0.94 : W * 0.93, y0 = phone ? H * 0.72 : H * 0.2, y1 = phone ? H * 0.95 : H * 0.84;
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
    seamDraw = k * 14 + 700; seamDone = 300 + seamDraw;   // the line draws as the marks land; its light comes up when it arrives
  }
  function build() {
    var r = field.getBoundingClientRect(); DPR = Math.min(2, window.devicePixelRatio || 1);
    W = r.width; H = r.height; cv.width = W * DPR; cv.height = H * DPR; g.setTransform(DPR, 0, 0, DPR, 0, 0);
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
      path = document.getElementById("seamPath"), ink = document.getElementById("seamInk"), joints = document.getElementById("joints"), lit = document.getElementById("seamLight"), glow = document.getElementById("seamGlow"), litTimer = 0,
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
    grid.classList.add("filtering");
    works.forEach(function (w) { var on = has(w, k); w.classList.toggle("on", on); w.querySelectorAll(".tie").forEach(function (x) { x.classList.toggle("on", on && x.getAttribute("data-k") === k); }); });
    drawSeam(anim);
  }

  /* In the works the gold runs only in the joins between them, climbing from the lowest work it holds to the highest. */
  function drawSeam(anim) {
    var wr = wrapEl.getBoundingClientRect(); seam.setAttribute("viewBox", "0 0 " + wr.width + " " + wr.height);
    var rects = works.map(function (w) { var r = w.getBoundingClientRect(); return { l: r.left - wr.left, t: r.top - wr.top, r: r.right - wr.left, b: r.bottom - wr.top }; });
    var uniq = function (a) { return a.filter(function (v, i) { return a.findIndex(function (u) { return Math.abs(u - v) < 2; }) === i; }).sort(function (x, y) { return x - y; }); };
    var lefts = uniq(rects.map(function (r) { return r.l; })), tops = uniq(rects.map(function (r) { return r.t; }));
    var first = function (key, val) { return rects.find(function (r) { return Math.abs(r[key] - val) < 2; }); };
    var gx = lefts.length > 1 ? lefts[1] - first("l", lefts[0]).r : 16, gy = tops.length > 1 ? tops[1] - first("t", tops[0]).b : 22;
    var X = lefts.map(function (l) { return l - gx / 2; }); X.push(Math.max.apply(null, rects.map(function (r) { return r.r; })) + gx / 2);
    var Y = tops.map(function (t) { return t - gy / 2; }); Y.push(Math.max.apply(null, rects.map(function (r) { return r.b; })) + gy / 2);
    var cell = function (r) { return { c: lefts.findIndex(function (l) { return Math.abs(l - r.l) < 2; }), r: tops.findIndex(function (t) { return Math.abs(t - r.t) < 2; }) }; };
    var on = works.map(function (w, i) { return has(w, cur) ? cell(rects[i]) : null; }).filter(Boolean);
    on.sort(function (a, b) { return (b.r - a.r) || (a.c - b.c); });   // lowest row first, left to right: the gold climbs
    var pts = [], at = null, J = [];
    on.forEach(function (c, idx) {
      var corners = [[c.r + 1, c.c], [c.r + 1, c.c + 1], [c.r, c.c + 1], [c.r, c.c]];   // lower left, lower right, upper right, upper left
      var d = function (a) { return at ? Math.abs(a[0] - at[0]) + Math.abs(a[1] - at[1]) : 0; };
      var ai = 0; if (at) corners.forEach(function (a, i) { if (d(a) < d(corners[ai])) ai = i; });
      var nx = on[idx + 1], A = corners[ai], Bs = [corners[(ai + 1) % 4], corners[(ai + 3) % 4]], B = Bs[0];
      if (nx) { var dd = function (b) { return Math.abs(b[0] - nx.r) + Math.abs(b[1] - nx.c); }; if (dd(Bs[1]) < dd(Bs[0])) B = Bs[1]; }
      else { B = Bs[0][0] < Bs[1][0] ? Bs[0] : Bs[1]; }   // the last edge rises
      if (at) pts.push([at[0], A[1]]);
      pts.push(A); pts.push(B); at = B; J.push(A, B);
    });
    var Q = []; pts.forEach(function (q) { var v = [X[q[1]], Y[q[0]]], L = Q[Q.length - 1]; if (!L || Math.abs(L[0] - v[0]) > 0.5 || Math.abs(L[1] - v[1]) > 0.5) Q.push(v); });
    Q = Q.filter(function (v, i) { if (i === 0 || i === Q.length - 1) return true; var a = Q[i - 1], b = Q[i + 1]; return !((Math.abs(a[0] - v[0]) < 0.5 && Math.abs(b[0] - v[0]) < 0.5) || (Math.abs(a[1] - v[1]) < 0.5 && Math.abs(b[1] - v[1]) < 0.5)); });
    if (Q.length < 2) { path.setAttribute("d", ""); ink.innerHTML = ""; joints.innerHTML = ""; lit.innerHTML = ""; if (glow) glow.innerHTML = ""; return; }
    var Rr = 10, d = "M" + Q[0][0].toFixed(1) + " " + Q[0][1].toFixed(1);
    for (var i = 1; i < Q.length; i++) {
      var a = Q[i - 1], b = Q[i], c = Q[i + 1];
      if (!c) { d += " L" + b[0].toFixed(1) + " " + b[1].toFixed(1); break; }
      var l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]), r = Math.min(Rr, l1 / 2, l2 / 2);
      var p1 = [b[0] - (b[0] - a[0]) / l1 * r, b[1] - (b[1] - a[1]) / l1 * r], p2 = [b[0] + (c[0] - b[0]) / l2 * r, b[1] + (c[1] - b[1]) / l2 * r];
      d += " L" + p1[0].toFixed(1) + " " + p1[1].toFixed(1) + " Q" + b[0].toFixed(1) + " " + b[1].toFixed(1) + " " + p2[0].toFixed(1) + " " + p2[1].toFixed(1);
    }
    // the seam is inked as a brushstroke that tapers out at both ends; the path under the mask draws it in
    path.setAttribute("d", d);
    ink.innerHTML = "";
    if (window.Night) window.Night.brush(ink, window.Night.along(d), { width: 2.6, taper: 90, ramp: [0.7, 1] });
    // the rising end arrives lit; its halo shrinks only where a screen edge would cut it
    clearTimeout(litTimer); lit.innerHTML = ""; if (glow) glow.innerHTML = "";
    var top = Q[Q.length - 1], onScreen = wr.left + top[0];
    var light = window.Night && window.Night.light(lit, top[0], top[1], { width: 2.6, reach: document.documentElement.clientWidth >= 700 ? 9 : 7, halo: Math.min(onScreen, document.documentElement.clientWidth - onScreen) - 2 });
    // the halo moves to its own layer, which screens over the page: over a pale poster it lifts the colour and reads
    // as light, never as a yellow stain; the ink and the dot stay in the seam and keep their exact gold
    var halo = null;
    if (light && glow) {
      halo = document.createElementNS("http://www.w3.org/2000/svg", "g"); halo.setAttribute("class", "seam-light");
      halo.appendChild(light.querySelector("defs")); halo.appendChild(light.querySelector(".seam-halo")); glow.appendChild(halo);
    }
    // where the gold turns: small plain dots, no ring; the two ends carry none, so the stroke tapers out
    var ends = {}; [Q[0], Q[Q.length - 1]].forEach(function (v) { ends[v[0].toFixed(1) + "," + v[1].toFixed(1)] = 1; });
    var seen = {}; joints.innerHTML = J.map(function (q) { var k = q[0] + "," + q[1]; if (seen[k] || ends[X[q[1]].toFixed(1) + "," + Y[q[0]].toFixed(1)]) return ""; seen[k] = 1; return '<circle r="3.5" cx="' + X[q[1]].toFixed(1) + '" cy="' + Y[q[0]].toFixed(1) + '"/>'; }).join("");
    path.style.transition = "none"; path.style.strokeDashoffset = anim && !RM ? 1 : 0; path.getBoundingClientRect();
    if (anim && !RM) {
      if (light) { [light, halo].forEach(function (g) { if (g) g.classList.add("is-waiting"); }); litTimer = setTimeout(function () { [light, halo].forEach(function (g) { if (g) g.classList.remove("is-waiting"); }); }, 1350); }
      path.style.transition = "stroke-dashoffset 1.6s cubic-bezier(.35,.6,.2,1)"; path.style.strokeDashoffset = 0;
      joints.querySelectorAll("circle").forEach(function (c, i) { c.style.opacity = 0; setTimeout(function () { c.style.opacity = 1; }, 200 + i * 120); });
    }
  }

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
