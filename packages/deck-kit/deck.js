/* Shared Slide Deck Navigation (Arrow keys, Space, Home/End, buttons) */
(() => {
  let idx = 0;
  function getSlides() { return Array.from(document.querySelectorAll(".sf-slide")); }
  function render() {
    const slides = getSlides();
    if (!slides.length) return;
    idx = Math.max(0, Math.min(idx, slides.length - 1));
    slides.forEach((s, i) => s.classList.toggle("is-active", i === idx));
    const counter = document.getElementById("sf-slide-counter");
    if (counter) counter.textContent = `Slide ${idx + 1} / ${slides.length}`;
  }
  document.addEventListener("DOMContentLoaded", () => {
    const prev = document.getElementById("sf-prev");
    const next = document.getElementById("sf-next");
    const printBtn = document.getElementById("sf-print");
    if (prev) prev.addEventListener("click", () => { idx -= 1; render(); });
    if (next) next.addEventListener("click", () => { idx += 1; render(); });
    if (printBtn) printBtn.addEventListener("click", () => window.print());
    document.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight" || e.key === " ") { idx += 1; render(); }
      else if (e.key === "ArrowLeft") { idx -= 1; render(); }
      else if (e.key === "Home") { idx = 0; render(); }
      else if (e.key === "End") { idx = getSlides().length - 1; render(); }
    });
    render();
  });
})();
