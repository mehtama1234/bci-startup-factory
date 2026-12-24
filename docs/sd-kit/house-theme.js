/* house-theme.js: dark mode follows the reader's system setting.
   Load it in <head>, without defer, after the page's own theme script.
   A choice the reader saved ("sd_theme" in localStorage) still wins; this only fills in the default. */
(function () {
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem("sd_theme"); } catch (e) {}
  if (saved || !window.matchMedia) return;
  var mq = window.matchMedia("(prefers-color-scheme: dark)");
  function apply() { root.setAttribute("data-theme", mq.matches ? "research-dark" : "research-light"); }
  apply();
  var onChange = function () {
    try { if (localStorage.getItem("sd_theme")) return; } catch (e) {}
    apply();
  };
  if (mq.addEventListener) mq.addEventListener("change", onChange);
  else if (mq.addListener) mq.addListener(onChange);
})();
