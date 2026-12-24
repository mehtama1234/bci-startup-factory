/* house-kit deck.js: optional arrow-key steps through a deck built with deck.css. Load it with defer.
   Left and right arrows (and Page Up / Page Down when nothing else has focus) move one slide; Home and End go to the
   first and last. It moves focus to the slide, so a screen reader reads it. It does nothing while the reader types
   or holds a modifier key. Without it the deck is a plain scrolling column. Nothing is stored or sent. */
(function () {
  'use strict';
  var slides = [].slice.call(document.querySelectorAll('.hk-slide'));
  if (!slides.length) return;
  slides.forEach(function (s) { if (!s.hasAttribute('tabindex')) s.setAttribute('tabindex', '-1'); });
  var smooth = true;
  try { smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}

  function current() {
    // the last slide whose top has reached the space just under the sticky bar
    var line = 120, at = 0;
    slides.forEach(function (s, i) { if (s.getBoundingClientRect().top <= line) at = i; });
    return at;
  }
  function go(i) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    slides[i].scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' });
    slides[i].focus({ preventScroll: true });
  }
  document.addEventListener('keydown', function (e) {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    if (document.querySelector('dialog[open]')) return;
    var onPage = !t || t === document.body || (t.classList && t.classList.contains('hk-slide'));
    var k = e.key, step = 0;
    if (k === 'ArrowRight' || (onPage && k === 'PageDown')) step = 1;
    else if (k === 'ArrowLeft' || (onPage && k === 'PageUp')) step = -1;
    else if (onPage && k === 'Home') { e.preventDefault(); go(0); return; }
    else if (onPage && k === 'End') { e.preventDefault(); go(slides.length - 1); return; }
    if (!step) return;
    e.preventDefault();
    go(current() + step);
  });
})();
