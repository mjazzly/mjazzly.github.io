/* operator.js (1 Dec 2026): the ring on Operator and the four steps beside it, linked both ways.
   The ring itself (its names, the small card beside a name, the keyboard) is still run by site.js, as it was on the
   home page; this file adds three things on top of it and changes none of it:
   1. a step (Generate, Filter, Build, Land) lights its arc and its names on the ring when the pointer rests on it,
      a finger taps it or the keyboard reaches it; a tap, a click, Enter or Space holds it, and the same again, a press
      anywhere else or Escape lets go;
   2. a name on the ring lights its step, for as long as its small card is up;
   3. a name is a way to its own card further down the page: a click or Enter goes there. A finger's first tap shows
      the small card, as it always did, and a second tap on the same name goes. The card landed on is marked for
      about two seconds;
   4. the small card sits in one slot under the ring, where the caption is, and never over the ring.
   Nothing here moves on its own, and without this file the ring, the steps and every card are all on the page.
   Loaded after site.js and night.js on operator.html only. */
(function () {
  var fig = document.querySelector(".ring-card .hero-map");
  var svg = fig && fig.querySelector("svg.constellation");
  var tpl = fig && fig.querySelector("template[data-defs]");
  var chain = document.querySelector(".ring-card .chain");
  if (!svg || !tpl || !chain || !("MutationObserver" in window)) return;
  var each = function (list, fn) { Array.prototype.forEach.call(list, fn); };
  var rows = Array.prototype.slice.call(chain.querySelectorAll(".link-row[data-step]"));
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var hover = null, focused = null, held = null, named = null;

  // the step that is lit: a name's own step first, then the one under the pointer, the one in focus, the one held
  function paint() {
    var s = named || hover || focused || held;
    svg.classList.toggle("has-step", !!s);
    chain.classList.toggle("has-step", !!s);
    each(svg.querySelectorAll("[data-step]"), function (e) { e.classList.toggle("is-lit", e.getAttribute("data-step") === s); });
    rows.forEach(function (r) {
      r.classList.toggle("is-lit", r.getAttribute("data-step") === s);
      r.setAttribute("aria-pressed", r.getAttribute("data-step") === held ? "true" : "false");
    });
  }

  rows.forEach(function (r) {
    var s = r.getAttribute("data-step");
    r.setAttribute("tabindex", "0"); r.setAttribute("role", "button"); r.setAttribute("aria-pressed", "false");
    r.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") { hover = s; paint(); } });
    r.addEventListener("pointerleave", function () { hover = null; paint(); });
    r.addEventListener("click", function () { held = held === s ? null : s; paint(); });
    r.addEventListener("focus", function () { if (r.matches(":focus-visible")) { focused = s; paint(); } });
    r.addEventListener("blur", function () { focused = null; paint(); });
    r.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); held = held === s ? null : s; paint(); }
    });
  });
  // the step words inside the ring answer a mouse the same way
  each(svg.querySelectorAll("text.stage[data-step]"), function (t) {
    var s = t.getAttribute("data-step");
    t.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") { hover = s; paint(); } });
    t.addEventListener("pointerleave", function () { hover = null; paint(); });
  });
  document.addEventListener("pointerdown", function (e) {
    if (held && !chain.contains(e.target)) { held = null; paint(); }
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && held) { held = null; paint(); } });

  // The small card has one place: a slot directly under the ring, where the caption sits, so it never covers the ring,
  // its lit arc or the lit name (night.css pins it there over whatever position site.js gives it). The slot is as tall
  // as the tallest card, so nothing under it moves: every card's words lie in it unseen, one over another, and the
  // browser sizes the slot to the tallest of them at any width. The caption gives way while a card is up.
  each(tpl.content.querySelectorAll("[data-def]"), function (d) {
    var ghost = document.createElement("div"), head = document.createElement("div"), src = document.createElement("span");
    ghost.className = "def-card is-ghost"; ghost.setAttribute("aria-hidden", "true");
    head.className = "def-head"; src.className = "src"; src.textContent = d.getAttribute("data-src");
    head.appendChild(d.querySelector("b").cloneNode(true)); head.appendChild(src); ghost.appendChild(head);
    each(d.querySelectorAll("p"), function (p) { ghost.appendChild(p.cloneNode(true)); });
    fig.appendChild(ghost);
  });
  fig.classList.add("has-slot");

  // a name with its small card up (site.js marks the drawing has-def and the name is-def) lights its step
  new MutationObserver(function () {
    var up = svg.classList.contains("has-def");
    fig.classList.toggle("has-card", up);
    var on = up ? svg.querySelector("[data-def].is-def[data-step]") : null;
    var s = on ? on.getAttribute("data-step") : null;
    if (s !== named) { named = s; paint(); }
  }).observe(svg, { attributes: true, attributeFilter: ["class"], subtree: true });

  // a name is a way to its own card: where each one goes is written beside its words (data-go)
  var defs = {};
  each(tpl.content.querySelectorAll("[data-def]"), function (d) { defs[d.querySelector("b").textContent] = d; });
  var last = "mouse";
  svg.addEventListener("pointerdown", function (e) { last = e.pointerType || "mouse"; }, true);
  function defOf(e) {
    var hit = e.target && e.target.closest ? e.target.closest(".hit") : null;
    return hit ? defs[hit.getAttribute("aria-label")] : null;
  }
  function isUp(d) {
    return svg.classList.contains("has-def") && !!svg.querySelector('[data-def="' + d.getAttribute("data-def") + '"].is-def');
  }
  function go(d, byKeys) {
    var id = (d.getAttribute("data-go") || "").slice(1), to = id && document.getElementById(id);
    if (!to) return;
    document.dispatchEvent(new Event("pointerdown"));   // a press outside the ring: site.js puts the small card away
    if (location.hash === "#" + id) to.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth", block: "start" });
    else location.hash = id;
    if (byKeys) { to.setAttribute("tabindex", "-1"); to.focus({ preventScroll: true }); }   // the keyboard carries on from the card
    land(to);
  }
  // the card just landed on: a soft outline all round it that fades after about two seconds (night.css); with reduced
  // motion it simply shows, then goes
  var landed = null, landT = 0;
  function land(to) {
    if (landed) landed.classList.remove("is-landed");
    clearTimeout(landT);
    void to.offsetWidth;   // so a second landing on the same card shows again
    landed = to; to.classList.add("is-landed");
    landT = setTimeout(function () { to.classList.remove("is-landed"); landed = null; }, 2400);
  }
  // heard on the way down, before site.js hears them on the name itself
  svg.addEventListener("click", function (e) {
    var d = defOf(e);
    if (!d) return;
    if (last !== "mouse" && !isUp(d)) return;   // a finger's first tap: site.js shows the small card and holds it
    e.stopPropagation();
    go(d, false);
  }, true);
  svg.addEventListener("keydown", function (e) {
    var d = defOf(e);
    if (!d || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault(); e.stopPropagation();
    go(d, true);
  }, true);
})();
