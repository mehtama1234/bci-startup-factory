/* House slide decks: keyboard navigation only. The deck works without this file (real #s-n links). */
(function () {
  "use strict";
  var deck = document.querySelector("main.s2d");
  if (!deck) return;
  var slides = Array.prototype.slice.call(deck.querySelectorAll("section.slide"));
  var N = slides.length;
  if (!N) return;
  var prog = deck.querySelector(".s2d-prog");
  var num = prog && prog.querySelector("b");
  var wide = window.matchMedia("(min-width: 900px)");

  function current() {
    var best = 0, bd = Infinity;
    for (var i = 0; i < N; i++) {
      var d = Math.abs(slides[i].getBoundingClientRect().top);
      if (d < bd) { bd = d; best = i; }
    }
    return best;
  }
  function plate() { if (num) num.textContent = String(current() + 1); }
  function go(i) {
    i = Math.max(0, Math.min(N - 1, i));
    slides[i].scrollIntoView({ block: "start", behavior: "auto" });
    slides[i].focus({ preventScroll: true });
    if (history.replaceState) history.replaceState(null, "", "#s-" + (i + 1));
    plate();
  }

  document.addEventListener("keydown", function (e) {
    if (!wide.matches || e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented) return;
    var t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    var k = e.key, i = current();
    if (k === "ArrowRight" || k === "PageDown") go(i + 1);
    else if (k === "ArrowLeft" || k === "PageUp") go(i - 1);
    else if (k === "Home") go(0);
    else if (k === "End") go(N - 1);
    else if (k === "Escape") { slides[i].focus({ preventScroll: true }); return; }
    else return;
    e.preventDefault();
  });

  var raf = 0;
  window.addEventListener("scroll", function () {
    if (raf) return;
    raf = requestAnimationFrame(function () { raf = 0; plate(); });
  }, { passive: true });
  if (prog) prog.hidden = false;
  plate();
})();
