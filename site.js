/* mjazzly.github.io, small site behaviours. Plain JavaScript, no libraries.

   1. A figure with a drawing gets "is-playing" the first time it scrolls
      into view, so its parts arrive in order, once.
   2. Resting the pointer on a card that holds a drawing (a model, a case,
      the tracker, the harness) marks it "is-focus" and plays the drawing
      once more; on the Models page the other cards step back while one is
      in focus. A play never restarts while it is still running.
   3. The five-depths staircase gets "is-in" when it scrolls into view.
   Without JavaScript nothing is hidden: the "js" class below is what
   switches the hidden starting states on. */

document.documentElement.classList.add("js");

// The three shelves in the header. The script runs them itself (Safari on a
// phone does not pass a tap on the page through to it, and handles <details>
// unevenly): every shelf stays [open] and .is-open shows its card. A tap on the
// shelf toggles it; a tap on the dim, Escape, or choosing a page closes it.
// Without JavaScript each shelf still opens and closes natively.
(function () {
  var shelves = [].slice.call(document.querySelectorAll("nav.top .shelf"));
  if (!shelves.length) return;
  var dim = document.createElement("div");
  dim.className = "shelf-dim"; dim.setAttribute("aria-hidden", "true");
  document.body.appendChild(dim);
  function set(d, on) {
    d.classList.toggle("is-open", on);
    d.querySelector("summary").setAttribute("aria-expanded", on ? "true" : "false");
  }
  // While a menu is open the page behind it holds still (1 Dec 2026): a wheel or a finger moves only a menu that is
  // taller than the screen and scrolls inside itself (night.css gives the card its height from --menu-top, where the
  // card starts on the screen). Nothing is changed on the page itself, so nothing shifts when a menu opens.
  var nav = document.querySelector("nav.top"), held = false;
  function hold(e) {
    var card = e.target && e.target.closest ? e.target.closest(".menu-card") : null;
    if (card && card.scrollHeight > card.clientHeight + 1) return;
    if (e.cancelable) e.preventDefault();
  }
  function room() {
    var open = shelves.filter(function (d) { return d.classList.contains("is-open"); })[0];
    if (open) nav.style.setProperty("--menu-top", Math.max(0, Math.round(open.querySelector(".menu").getBoundingClientRect().top)) + "px");
  }
  function holdPage(on) {
    if (on === held) return;
    held = on;
    ["wheel", "touchmove"].forEach(function (t) {
      if (on) document.addEventListener(t, hold, { passive: false }); else document.removeEventListener(t, hold, { passive: false });
    });
  }
  window.addEventListener("resize", room);
  function closeAll() {
    shelves.forEach(function (d) { set(d, false); });
    dim.classList.remove("is-on");
    holdPage(false);
  }
  shelves.forEach(function (d) {
    d.open = true;
    set(d, false);
    var sum = d.querySelector("summary");
    sum.addEventListener("click", function (e) {
      e.preventDefault();
      var opening = !d.classList.contains("is-open");
      closeAll();
      if (opening) { set(d, true); dim.classList.add("is-on"); room(); holdPage(true); }
    });
    [].slice.call(d.querySelectorAll(".go")).forEach(function (a) {
      a.addEventListener("click", closeAll);
    });
  });
  dim.addEventListener("click", closeAll);
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var open = shelves.filter(function (d) { return d.classList.contains("is-open"); })[0];
    if (open) { closeAll(); open.querySelector("summary").focus(); }
  });
})();

// The seams beside the name: measure the name so the marine seam knows how far to travel on hover
(function () {
  var brand = document.querySelector("nav.top .brand");
  var name = brand && brand.querySelector(".brand-name");
  if (!name) return;
  function measure() { brand.style.setProperty("--w", name.offsetWidth + "px"); }
  measure(); window.addEventListener("resize", measure);

  // On the Systems page the seams open together, then part, once per visit
  var home = document.querySelector("nav.top.is-home");
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (home && !calm) {
    brand.classList.add("no-anim", "is-joined");
  }
  var ready = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
  ready.then(function () {
    measure();
    if (!brand.classList.contains("is-joined")) return;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        brand.classList.remove("no-anim");
        setTimeout(function () { brand.classList.remove("is-joined"); }, 450);  // seen together first, then they part; the map starts as the parting ends
      });
    });
  });
})();

// The folds, on every page and under reduced motion too (5 Nov 2026: they sat after the reduced-motion exit
// of the drawings script, so a phone with Reduce Motion on opened every fold and hid its button).
(function () {
  // The fold: each case opens on its button; without JavaScript every case stays open
  Array.prototype.forEach.call(document.querySelectorAll(".case, .work"), function (card) {
    var button = card.querySelector(".case-toggle");
    var body = card.querySelector(".case-body");
    if (!button || !body) return;
    var openLabel = button.getAttribute("data-open") || "Read the case";
    function setOpen(open) {
      button.setAttribute("aria-expanded", open ? "true" : "false");
      button.querySelector(".case-toggle-label").textContent = open ? "Close" : openLabel;
      body.hidden = !open;
    }
    card.openFold = function () { setOpen(true); };
    button.hidden = false;
    setOpen(false);
    button.addEventListener("click", function () {
      setOpen(button.getAttribute("aria-expanded") !== "true");
    });
  });
  // The other folds (5 Nov 2026): long reference parts of a page start folded so the page ends sooner.
  // data-fold-below="860" folds only on phones and tablets and leaves wider screens open with no button;
  // without it the part folds on every width. A folded part is hidden "until found", so a search on the page
  // opens it at the match. Without JavaScript every part stays open.
  Array.prototype.forEach.call(document.querySelectorAll(".fold"), function (box) {
    var button = box.querySelector(".case-toggle");
    var body = box.querySelector(".case-body");
    if (!button || !body) return;
    var openLabel = button.getAttribute("data-open") || "Show";
    var below = box.getAttribute("data-fold-below");
    var narrow = below && window.matchMedia ? window.matchMedia("(max-width:" + below + "px)") : null;
    function setOpen(open) {
      button.setAttribute("aria-expanded", open ? "true" : "false");
      button.querySelector(".case-toggle-label").textContent = open ? "Close" : openLabel;
      box.classList.toggle("is-folded", !open);
      if (open) body.removeAttribute("hidden"); else body.setAttribute("hidden", "until-found");
    }
    function settle() {
      if (narrow && !narrow.matches) { button.hidden = true; setOpen(true); return; }
      button.hidden = false;
      setOpen(false);
    }
    box.openFold = function () { setOpen(true); };
    body.addEventListener("beforematch", function () { setOpen(true); });
    button.addEventListener("click", function () { box.classList.add("is-opened"); setOpen(button.getAttribute("aria-expanded") !== "true"); });
    if (narrow && narrow.addEventListener) narrow.addEventListener("change", settle);
    settle();
  });
  // A link to a folded entry (the tiles at the top, or a shared address) opens it on arrival
  function openHash() {
    if (!location.hash) return;
    var target = document.getElementById(location.hash.slice(1));
    if (!target) return;
    // the fold the address points into: the card itself, or one whose folded body holds the target
    var card = target.closest(".work, .case, .fold");
    if (card && card !== target) {
      var inner = card.querySelector(".case-body");
      if (!inner || !inner.contains(target)) card = null;
    }
    if (!card) card = target.querySelector(".work, .case");
    if (card && card.openFold) card.openFold();
  }
  openHash();
  window.addEventListener("hashchange", openHash);
})();

// Step by step, on every page and under reduced motion too (lighting a step answers the reader; it is not motion).
// Resting the pointer on a column, or tapping it, lights that step. The keyboard reaches each drawing once: it
// takes focus as a whole, the left and right arrows (and Home, End) move from step to step, and the step is announced.
(function () {
  // Remember whether the last press came from a finger, so a touch screen's phantom "pointer leaves" never undoes a tap
  var lastTouch = false;
  document.addEventListener("pointerdown", function (e) { lastTouch = e.pointerType === "touch"; }, true);

  Array.prototype.forEach.call(document.querySelectorAll(".diagram"), function (svg) {
    var parts = Array.prototype.slice.call(svg.querySelectorAll("[data-step]"));
    var hits = Array.prototype.slice.call(svg.querySelectorAll(".hit"));
    var fig = svg.closest(".figure");
    var at = -1;
    function light(step) {
      svg.classList.add("has-hot");
      parts.forEach(function (el) { el.classList.toggle("is-hot", el.getAttribute("data-step") === step); });
      if (fig) fig.classList.remove("is-playing");  // reading a step: the drawing sits complete
    }
    function clear() {
      at = -1;
      svg.classList.remove("has-hot");
      parts.forEach(function (el) { el.classList.remove("is-hot"); });
    }
    hits.forEach(function (hit) {
      hit.addEventListener("mouseenter", function () { light(hit.getAttribute("data-step")); });
      hit.addEventListener("click", function () { light(hit.getAttribute("data-step")); });
    });
    svg.addEventListener("mouseleave", function () { if (!lastTouch && document.activeElement !== svg) clear(); });
    // A tap or click anywhere outside the drawing returns it to normal (a touch screen has no "pointer leaves")
    document.addEventListener("pointerdown", function (e) {
      if (svg.classList.contains("has-hot") && !svg.contains(e.target)) clear();
    });

    // The keyboard: only a drawing with steps to light takes focus
    if (!hits.length) return;
    var names = hits.map(function (hit, k) {
      var no = svg.querySelectorAll(".step-no")[k], name = svg.querySelectorAll(".step-name")[k];
      return "Step " + (no ? no.textContent : k + 1) + " of " + hits.length + (name ? ", " + name.textContent : "");
    });
    var say = document.createElement("span");
    say.className = "visually-hidden";
    say.setAttribute("aria-live", "polite");
    (fig || svg.parentNode).appendChild(say);
    svg.setAttribute("tabindex", "0");
    function go(k) {
      if (fig && !fig.startedAt) fig.startedAt = Date.now();   // first reached by the keyboard: it sits complete rather than playing under a lit step
      at = Math.max(0, Math.min(hits.length - 1, k));
      light(hits[at].getAttribute("data-step"));
      say.textContent = names[at];
      // on a phone the drawing scrolls sideways: bring the lit column into its box
      var box = svg.closest(".scroll");
      if (box && box.scrollWidth > box.clientWidth) {
        var c = hits[at].getBoundingClientRect(), b = box.getBoundingClientRect();
        if (c.left < b.left) box.scrollLeft -= b.left - c.left + 8;
        else if (c.right > b.right) box.scrollLeft += c.right - b.right + 8;
      }
    }
    svg.addEventListener("focus", function () {
      if (!svg.matches(":focus-visible")) return;   // a click focuses it too; only the keyboard starts at the first step
      go(0);
      say.textContent = names[0] + ". Left and right arrows move between steps.";
    });
    svg.addEventListener("blur", clear);
    svg.addEventListener("keydown", function (e) {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      // left and right only: up and down still scroll the page
      var k = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: hits.length - 1 }[e.key];
      if (k === undefined) return;
      e.preventDefault();
      if (at < 0 && e.key === "ArrowLeft") k = hits.length - 1;
      go(k);
    });
  });
})();

(function () {
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var ROUND = 3000;  // how long one play of a drawing takes, in milliseconds

  var figures = Array.prototype.slice.call(document.querySelectorAll(".figure"));
  var stairs = document.querySelector(".stairs");
  var traits = document.querySelector(".traits");

  // Plays a drawing once; a request while it is still playing is ignored, so it never stutters or repeats
  function play(fig) {
    var now = Date.now();
    var round = +fig.getAttribute("data-round") || ROUND;
    if (fig.startedAt && now - fig.startedAt < round) return;
    fig.classList.toggle("is-replay", !!fig.startedAt);  // a second play starts at once
    fig.startedAt = now;
    fig.classList.remove("is-playing");
    void fig.offsetWidth; // lets the browser notice the switch was off
    fig.classList.add("is-playing");
  }

  if (calm.matches || !("IntersectionObserver" in window)) {
    if (stairs) stairs.classList.add("is-in");
    if (traits) traits.classList.add("is-in");
    Array.prototype.forEach.call(document.querySelectorAll(".costs"), function (t) { t.classList.add("is-in"); });
    return;
  }

  // Play the first time a drawing scrolls into view, and never again on scroll
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        play(entry.target);
        seen.unobserve(entry.target);
      }
    });
  }, { threshold: 0.45 });
  figures.forEach(function (fig) { seen.observe(fig); });

  // Focus: the card under the pointer plays its drawing once
  figures.forEach(function (fig) {
    if (fig.classList.contains("shelf-fig") || fig.classList.contains("hero-map")) return;  // the shelf, the timeline and the constellation are pointed at for their names, so they never replay under the pointer
    var card = fig.closest(".model, .case, .deep, .panel, .hero-map");
    if (!card) return;
    var grid = card.closest(".models");

    card.addEventListener("mouseenter", function () {
      card.classList.add("is-focus");
      if (grid) grid.classList.add("has-focus");
      play(fig);
    });

    card.addEventListener("mouseleave", function () {
      card.classList.remove("is-focus");
      if (grid) grid.classList.remove("has-focus");
    });
  });

  // The same for a focused card: a tap elsewhere lets it go
  document.addEventListener("pointerdown", function (e) {
    Array.prototype.forEach.call(document.querySelectorAll(".is-focus"), function (card) {
      if (!card.contains(e.target)) {
        card.classList.remove("is-focus");
        var grid = card.closest(".models");
        if (grid) grid.classList.remove("has-focus");
      }
    });
  });


  // The INFJ-A bars fill once, and each percentage counts up beside its bar
  if (traits) {
    var fillIn = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      fillIn.disconnect();
      traits.classList.add("is-in");
      Array.prototype.forEach.call(traits.querySelectorAll(".pct[data-to]"), function (pct, k) {
        var to = +pct.getAttribute("data-to"), start = null, wait = 150 * k, span = 1400;
        pct.textContent = "0%";
        function step(t) {
          if (start === null) start = t + wait;
          var x = Math.min(Math.max((t - start) / span, 0), 1);
          var eased = 1 - Math.pow(1 - x, 3);
          pct.textContent = Math.round(to * eased) + "%";
          if (x < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    }, { threshold: 0.4 });
    fillIn.observe(traits);
  }

  // The scorecard's cost bars fill once, the first time the table scrolls into view
  Array.prototype.forEach.call(document.querySelectorAll(".costs"), function (table) {
    var fillBars = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      fillBars.disconnect();
      table.classList.add("is-in");
    }, { threshold: 0.2 });
    fillBars.observe(table);
  });

  if (stairs) {
    var rise = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { stairs.classList.add("is-in"); rise.disconnect(); }
      });
    }, { threshold: 0.2 });
    rise.observe(stairs);
  }
})();

// The constellation on the home hero (8 Nov 2026): pointing at a name, tapping it or reaching it by keyboard shows what it means in a small card beside it,
// read from the page's template[data-defs]; the rest of the drawing steps back while the card is up. Works with or without motion.
(function () {
  var fig = document.querySelector(".hero-map");
  var tpl = fig && fig.querySelector("template[data-defs]");
  var svg = fig && fig.querySelector("svg.constellation");
  if (!tpl || !svg || !svg.getBBox) return;
  var ns = "http://www.w3.org/2000/svg", defs = {}, order = [];
  Array.prototype.forEach.call(tpl.content.querySelectorAll("[data-def]"), function (d) {
    defs[d.getAttribute("data-def")] = d; order.push(d.getAttribute("data-def"));
  });
  var card = document.createElement("div");
  card.className = "def-card"; card.id = "map-def"; card.setAttribute("role", "tooltip"); card.setAttribute("aria-hidden", "true");
  fig.appendChild(card);
  var hint = fig.querySelector(".map-hint");
  var on = null, pinned = false, hits = {};

  function show(k) {
    var d = defs[k], hit = hits[k];
    if (!d || !hit) return;
    on = k;
    card.innerHTML = '<div class="def-head"></div>';
    var head = card.firstChild, name = d.querySelector("b").cloneNode(true), src = document.createElement("span");
    src.className = "src"; src.textContent = d.getAttribute("data-src");
    head.appendChild(name); head.appendChild(src);
    Array.prototype.forEach.call(d.querySelectorAll("p"), function (p) { card.appendChild(p.cloneNode(true)); });
    // beside the name: under it when the name sits in the top half, over it otherwise, always inside the figure's width
    var f = fig.getBoundingClientRect(), r = hit.getBoundingClientRect();
    var w = Math.min(250, f.width), x = Math.min(Math.max(r.left + r.width / 2 - f.left - w / 2, 0), f.width - w);
    card.style.width = w + "px"; card.style.left = x + "px";
    var h = card.offsetHeight, below = r.top + r.height / 2 - f.top < f.height * 0.45;
    card.style.top = (below ? r.bottom - f.top + 6 : r.top - f.top - h - 6) + "px";
    card.classList.add("is-on"); card.setAttribute("aria-hidden", "false");
    svg.classList.add("has-def");
    Array.prototype.forEach.call(svg.querySelectorAll("[data-def]"), function (e) { e.classList.toggle("is-def", e.getAttribute("data-def") === k); });
  }
  function hide() {
    on = null; pinned = false;
    card.classList.remove("is-on"); card.setAttribute("aria-hidden", "true");
    svg.classList.remove("has-def");
  }

  function build() {
    // one invisible target per name, covering its star and its label, laid over the drawing so a pointer anywhere on either finds it
    order.forEach(function (k) {
      var parts = svg.querySelectorAll('[data-def="' + k + '"]');
      if (!parts.length) return;
      var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      Array.prototype.forEach.call(parts, function (e) {
        var b = e.getBBox();
        x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
      });
      var hit = document.createElementNS(ns, "rect");
      hit.setAttribute("class", "hit"); hit.setAttribute("rx", "6");
      hit.setAttribute("x", x0 - 5); hit.setAttribute("y", y0 - 4); hit.setAttribute("width", x1 - x0 + 10); hit.setAttribute("height", y1 - y0 + 8);
      hit.setAttribute("tabindex", "0"); hit.setAttribute("role", "button");
      hit.setAttribute("aria-label", defs[k].querySelector("b").textContent);
      hit.setAttribute("aria-describedby", "map-def");
      hit.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse" && !pinned) show(k); });
      hit.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse" && !pinned) hide(); });
      hit.addEventListener("click", function () {
        if (pinned && on === k) { hide(); return; }
        show(k); pinned = true;
      });
      hit.addEventListener("focus", function () { if (hit.matches(":focus-visible")) show(k); });
      hit.addEventListener("blur", function () { if (!pinned) hide(); });
      hit.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(k); pinned = true; }
      });
      svg.appendChild(hit); hits[k] = hit;
    });
    svg.setAttribute("role", "group");   // its names are now reachable one by one; the label still reads the whole map
    if (hint) hint.hidden = false;
  }
  document.addEventListener("pointerdown", function (e) { if (on && !fig.contains(e.target)) hide(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && on) hide(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(build); else build();
})();

// Works with or without motion, so it sits outside the drawings' block
(function () {
  // A name over a pointed-at book or note: any link in a drawing with data-tip shows its name above it
  Array.prototype.forEach.call(document.querySelectorAll("svg.has-tips"), function (svg) {
    var ns = "http://www.w3.org/2000/svg";
    var tip = document.createElementNS(ns, "g"), box = document.createElementNS(ns, "rect"), label = document.createElementNS(ns, "text");
    tip.setAttribute("class", "tip"); box.setAttribute("rx", "6"); label.setAttribute("text-anchor", "middle");
    tip.appendChild(box); tip.appendChild(label); svg.appendChild(tip);
    var vb = svg.viewBox.baseVal;
    function show(a) {
      label.textContent = a.getAttribute("data-tip");
      var b = a.getBBox(), w = label.getComputedTextLength() + 18, h = 21;
      var x = Math.min(Math.max(b.x + b.width / 2 - w / 2, vb.x + 2), vb.x + vb.width - w - 2);
      var y = Math.max(b.y - h - 6, vb.y + 1);
      box.setAttribute("x", x); box.setAttribute("y", y); box.setAttribute("width", w); box.setAttribute("height", h);
      label.setAttribute("x", x + w / 2); label.setAttribute("y", y + 14.5);
      tip.classList.add("is-on");
    }
    function hide() { tip.classList.remove("is-on"); }
    Array.prototype.forEach.call(svg.querySelectorAll("a[data-tip]"), function (a) {
      // only a mouse or the keyboard shows the name; a finger goes straight to the card, so nothing is left lit behind
      a.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") show(a); });
      a.addEventListener("pointerleave", hide);
      a.addEventListener("focus", function () { if (a.matches(":focus-visible")) show(a); });
      a.addEventListener("blur", hide);
      a.addEventListener("click", function () { hide(); a.blur(); });
    });
  });
})();

// The output pages: items that share a data-src light together when the pointer rests on one, a finger taps one, or the keyboard reaches one; a press anywhere else clears them
(function () {
  Array.prototype.forEach.call(document.querySelectorAll(".linked"), function (box) {
    var items = Array.prototype.slice.call(box.querySelectorAll("[data-src]"));
    // an item may carry more than one id (an answer names its question and its metric); it lights whatever shares any of them
    function ids(el) { return (el.getAttribute("data-src") || "").split(/\s+/).filter(Boolean); }
    function light(id) {
      var want = id.split(/\s+/);
      box.classList.add("has-lit");
      items.forEach(function (el) {
        el.classList.toggle("is-lit", ids(el).some(function (x) { return want.indexOf(x) > -1; }));
      });
    }
    function clear() {
      box.classList.remove("has-lit");
      items.forEach(function (el) { el.classList.remove("is-lit"); });
    }
    // The peek: whatever lit up outside the screen is copied into a tray at the edge of the screen,
    // labelled with where it sits, so the match can be read without scrolling or zooming
    var tray = document.createElement("div");
    tray.className = "peek";
    tray.hidden = true;
    document.body.appendChild(tray);
    var current = null;
    function bare(n) {
      n.classList.remove("lit", "is-lit");
      [n].concat(Array.prototype.slice.call(n.querySelectorAll("*"))).forEach(function (c) {
        c.removeAttribute("data-src"); c.removeAttribute("tabindex"); c.removeAttribute("id");
      });
      return n;
    }
    function copyOf(el) {
      if (el.tagName === "TR") {
        var table = el.closest("table"), head = table.querySelector("thead tr, tr.head");
        var t = document.createElement("table");
        t.className = table.className;
        if (head && head !== el) t.appendChild(bare(head.cloneNode(true)));
        t.appendChild(bare(el.cloneNode(true)));
        var wrap = document.createElement("div");
        wrap.className = "peek-scroll";
        wrap.appendChild(t);
        return wrap;
      }
      if (el.tagName === "TH") {
        var chip = document.createElement("span");
        chip.className = "peek-chip";
        chip.textContent = el.textContent;
        return chip;
      }
      if (el.tagName === "LI") {   // a list item keeps its list around it, so it keeps its look
        var list = el.parentNode.cloneNode(false);
        list.removeAttribute("data-peek");
        list.appendChild(bare(el.cloneNode(true)));
        return list;
      }
      return bare(el.cloneNode(true));
    }
    function peek(from) {
      var away = items.filter(function (el) {
        if (el === from || !el.classList.contains("is-lit")) return false;
        var r = el.getBoundingClientRect();
        return r.top < 0 || r.bottom > window.innerHeight;
      });
      tray.innerHTML = "";
      if (!away.length) { tray.hidden = true; return; }
      var head = document.createElement("p");
      head.className = "peek-head";
      head.textContent = "Lit elsewhere on the page";
      tray.appendChild(head);
      away.slice(0, 6).forEach(function (el) {
        var item = document.createElement("div"), where = el.closest("[data-peek]"), k = document.createElement("p");
        item.className = "peek-item";
        k.className = "peek-k";
        k.textContent = where ? where.getAttribute("data-peek") : "";
        item.appendChild(k);
        item.appendChild(copyOf(el));
        tray.appendChild(item);
      });
      var r = from.getBoundingClientRect();
      tray.classList.toggle("at-top", r.top + r.height / 2 > window.innerHeight * 0.55);
      tray.hidden = false;
    }
    function point(el) { current = el; light(el.getAttribute("data-src")); peek(el); }
    function letGo() { current = null; clear(); tray.hidden = true; }
    window.addEventListener("scroll", function () { if (current) peek(current); }, { passive: true });

    items.forEach(function (el) {
      el.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") point(el); });
      el.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") letGo(); });
      el.addEventListener("click", function () { point(el); });
      el.addEventListener("focus", function () { point(el); });
      el.addEventListener("blur", letGo);
    });
    document.addEventListener("pointerdown", function (e) {
      if (box.classList.contains("has-lit") && !(e.target.closest && e.target.closest(".linked [data-src]"))) letGo();
    });
  });
})();

// The released board at full size: scaled to the width it is given, so it fills the page on any screen
(function () {
  Array.prototype.forEach.call(document.querySelectorAll(".board-stage"), function (stage) {
    var frame = stage.querySelector("iframe");
    var w = +stage.getAttribute("data-w"), h = +stage.getAttribute("data-h");
    if (!frame || !w || !h) return;
    function fit() {
      var k = stage.clientWidth / w;
      frame.style.transform = "scale(" + k + ")";
      stage.style.height = Math.ceil(h * k) + "px";
    }
    stage.classList.add("is-fit");
    fit();
    window.addEventListener("resize", fit);
  });
})();

// A link to a live demo carries today's question count from the demo itself, once, when the page opens.
// Without the script, or when the demo cannot be reached, the link reads as it is written.
(function () {
  Array.prototype.forEach.call(document.querySelectorAll("a[data-live]"), function (a) {
    var out = a.querySelector(".live-n");
    if (!out || !window.fetch) return;
    fetch(a.getAttribute("data-live")).then(function (r) { return r.ok ? r.json() : null; }).then(function (s) {
      if (s && typeof s.questions === "number" && s.daily_cap) out.textContent = "· " + s.questions + " of " + s.daily_cap + " asked today";
    }).catch(function () {});
  });
})();

// The walk: tour.js loads only when the address carries ?tour=N, so no page is heavier for anyone else.
// Change the date here when tour.js changes.
(function () {
  if (!/[?&]tour=(data-)?\d/.test(location.search)) return;
  var s = document.createElement("script");
  s.src = "tour.js?v=20261109";
  document.body.appendChild(s);
})();

// Back to top, on every page: a round button that shows once the first screen has scrolled away.
// It glides up, or jumps under reduced motion. Without the script there is no button.
(function () {
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var top = document.createElement("button");
  top.className = "to-top";
  top.type = "button";
  top.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#ic-chevron"/></svg>';
  top.setAttribute("aria-label", "Back to top");
  top.title = "Back to top";
  top.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: calm.matches ? "auto" : "smooth" });
  });
  document.body.appendChild(top);
  var ticking = false;
  function update() {
    ticking = false;
    top.classList.toggle("is-shown", window.pageYOffset > window.innerHeight);
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(update); }
  }, { passive: true });
  window.addEventListener("resize", update);
  update();
})();
