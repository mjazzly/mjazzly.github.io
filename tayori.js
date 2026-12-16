/* tayori.js (11 Dec 2026): the Tayori Terminal page only, loaded after site.js and night.js.
   1. "What it teaches": the card is open in the page, so a reader without the script sees it; the script closes it on
      load. A press opens it in place; a second press, or Escape while the press or the card has focus, closes it.
   2. The seam: drawn as every rising seam is, with Night.brush (it begins thin and faint and grows brighter as it
      rises) and Night.light (its lit end, the halo small and breathing), along the route in the page. The terminal's
      paper plane rests on the lit end in place of the dot. Once, after a short wait, the plane flies the seam in about
      1.5 seconds and brakes, the line drawing in behind it and the light coming up as it lands. With reduced motion,
      or where the seam is not shown (1100px and under), it is simply there, at rest. Without the script it is not shown.
   3. Larger text (16 Dec 2026): a box set 100px across (.tt-probe) grows with the reader's own text size; when a
      window wider than 1100px is narrower than 1100px times that size, the band is marked is-big and takes its stacked
      arrangement, so no word sits on the terminal (at 1100px and under the stylesheet stacks it already). Wherever
      the text is larger and the band stacked, the band is also marked is-large: the night stays under every word and
      the dusk begins behind the still, below the last word. At ordinary text size it never marks the band, and the layout is the stylesheet's. */
(function () {
  var tt = document.querySelector(".tt");
  if (!tt) return;
  var probe = document.createElement("span");
  probe.className = "tt-probe"; probe.setAttribute("aria-hidden", "true"); tt.appendChild(probe);
  function size() {
    var k = parseFloat(getComputedStyle(probe).fontSize) / 100 || 1;
    var w = window.innerWidth, large = k >= 1.05 && w < 1101 * k;   // larger text, and the band stacked
    tt.classList.toggle("is-large", large);
    tt.classList.toggle("is-big", large && w > 1100);   // at 1100px and under the stylesheet stacks it already
  }
  size();
  window.addEventListener("resize", size);
  if (window.ResizeObserver) new ResizeObserver(size).observe(probe);
})();

(function () {
  var ask = document.querySelector(".tt-ask"), card = document.getElementById("tt-card");
  if (!ask || !card) return;
  function open(on) { ask.setAttribute("aria-expanded", on ? "true" : "false"); card.classList.toggle("is-open", on); }
  open(false);
  ask.addEventListener("click", function () { open(!card.classList.contains("is-open")); });
  // Escape closes it whenever it is open, unless a shelf menu is open (site.js closes that first). Safari does not
  // focus a button that is clicked or tapped, so the press may not hold focus: focus goes back to the press when it was
  // on the press, inside the card or nowhere in particular (WebKit gives a tap's focus to the nearest focusable holder,
  // main), and stays where it is otherwise.
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !card.classList.contains("is-open") || document.querySelector("nav.top .shelf.is-open")) return;
    var at = document.activeElement, back = !at || at.contains(ask) || card.contains(at);
    open(false);
    if (back) ask.focus();
  });
})();

(function () {
  var svg = document.querySelector(".tt-seam");
  if (!svg || !window.Night || !Night.brush || !Night.light || !Night.along) return;
  var NS = "http://www.w3.org/2000/svg";
  var route = svg.querySelector(".route"), plane = svg.querySelector(".tt-plane");
  if (!route || !plane || !route.getTotalLength) return;
  var W = 2.6, pts = Night.along(route.getAttribute("d"), 2), end = pts[pts.length - 1];
  var ink = Night.brush(svg, pts, { width: W, ramp: [0.7, 1] });
  var lit = Night.light(svg, end[0], end[1], { width: W, reach: 7 });
  svg.appendChild(plane);   // the plane above the line and its light

  var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (calm || getComputedStyle(svg).display === "none") return;   // at rest, as the page draws it

  // the line draws in behind the plane through a mask: a wide stroke along the same route, dashed so that only the
  // stretch already flown shows (a period of 3 path lengths, so no dash starts at the route's end in WebKit)
  var L = route.getTotalLength(), DUR = 1500, WAIT = 350, t0 = null;
  var mask = document.createElementNS(NS, "mask"), mp = document.createElementNS(NS, "path");
  mask.setAttribute("id", "tt-draw"); mask.setAttribute("maskUnits", "userSpaceOnUse");
  mask.setAttribute("x", "-40"); mask.setAttribute("y", "-40"); mask.setAttribute("width", "400"); mask.setAttribute("height", "240");
  mp.setAttribute("d", route.getAttribute("d")); mp.setAttribute("pathLength", "1"); mp.setAttribute("fill", "none");
  mp.setAttribute("stroke", "#fff"); mp.setAttribute("stroke-width", "16"); mp.setAttribute("stroke-linecap", "round");
  mp.setAttribute("stroke-dasharray", "1 2"); mp.setAttribute("stroke-dashoffset", "1");
  mask.appendChild(mp); svg.insertBefore(mask, svg.firstChild);
  ink.setAttribute("mask", "url(#tt-draw)");
  lit.classList.add("is-waiting");
  var rest = plane.getAttribute("transform");
  function place(k) {
    var a = route.getPointAtLength(Math.max(0, L * k - 1.5)), b = route.getPointAtLength(L * k);
    var ang = k < 0.01 ? -3 : Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
    plane.setAttribute("transform", "translate(" + b.x.toFixed(2) + " " + b.y.toFixed(2) + ") rotate(" + (ang + 90).toFixed(2) + ")");
    mp.setAttribute("stroke-dashoffset", (1 - k).toFixed(4));
  }
  plane.style.opacity = 0; place(0);
  function tick(ts) {
    if (t0 === null) t0 = ts;
    var k = Math.min(1, Math.max(0, (ts - t0 - WAIT) / DUR)), e = 1 - Math.pow(1 - k, 3);
    plane.style.opacity = k > 0 ? 1 : 0; place(e);
    if (k < 1) { requestAnimationFrame(tick); return; }
    ink.removeAttribute("mask"); svg.removeChild(mask);
    plane.setAttribute("transform", rest); plane.style.opacity = "";
    lit.classList.remove("is-waiting");
  }
  requestAnimationFrame(tick);
})();
