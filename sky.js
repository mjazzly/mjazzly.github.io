/* sky.js (1 Dec 2026): the slow dissolve between skies. Loaded in the head of every night page, after the
   stylesheets, because pagereveal fires before the first paint. When a move between two night pages changes the sky
   (the night or the brighter night to early morning, early morning to morning light, and back), the leaving page
   leaves its sky in sessionStorage as it goes (pageswap), and the arriving page compares it with its own (pagereveal):
   if they differ it marks <html> with is-sky-change and data-from-sky for the length of the transition, and night.css
   stages the change slowly, the old page out first, the sky shifting, the new page in after, so the two pages' words
   are never both strong on screen. The night and the brighter night share one ground, so a move between them stays
   the ordinary 0.3s fade. Without view transitions, storage or these events, nothing happens and the page loads as
   it always has. Nothing here is sent anywhere. */
(function () {
  var KEY = "night-sky-from", root = document.documentElement;
  // a transition the browser skips (the next page doesn't take part, or it was already shown) rejects its promises;
  // that is expected, so they are quietly handled rather than logged as errors
  function quiet(vt) { [vt.ready, vt.updateCallbackDone, vt.finished].forEach(function (q) { if (q && q.catch) q.catch(function () {}); }); }
  function sky() {
    var s = root.getAttribute("data-sky");
    return s === "compass" || s === "bookshelf" ? s : "night";
  }
  window.addEventListener("pageswap", function (e) {
    if (!e.viewTransition) return;
    quiet(e.viewTransition);
    try { sessionStorage.setItem(KEY, sky()); } catch (x) {}
  });
  window.addEventListener("pagereveal", function (e) {
    var from = null;
    try { from = sessionStorage.getItem(KEY); sessionStorage.removeItem(KEY); } catch (x) {}
    if (e.viewTransition) quiet(e.viewTransition);
    if (!e.viewTransition || !from || from === sky()) return;
    root.setAttribute("data-from-sky", from);
    root.classList.add("is-sky-change");
    var done = function () { root.classList.remove("is-sky-change"); root.removeAttribute("data-from-sky"); };
    e.viewTransition.finished.then(done, done);
  });
})();
