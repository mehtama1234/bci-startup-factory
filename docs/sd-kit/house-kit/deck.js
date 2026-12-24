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
    if (!step) {
      if (k === 'p' || k === 'P') { e.preventDefault(); togglePresenter(); }
      return;
    }
    e.preventDefault();
    go(current() + step);
    updateNotes();
  });

  /* Conference Presenter Mode: slide-by-slide spoken notes + 5m/20m countdown timer + Print/PDF */
  var toggleBtn = document.createElement('button');
  toggleBtn.type = 'button';
  toggleBtn.className = 'hk-presenter-toggle';
  toggleBtn.setAttribute('aria-expanded', 'false');
  toggleBtn.setAttribute('aria-label', 'Toggle conference presenter notes and timer');
  toggleBtn.textContent = 'Presenter (P)';

  var drawer = document.createElement('aside');
  drawer.className = 'hk-presenter';
  drawer.setAttribute('aria-label', 'Conference presenter notes');
  drawer.innerHTML =
    '<div class="hk-presenter__top">' +
      '<strong id="hkPresSlide">Slide 1 / ' + slides.length + '</strong>' +
      '<div class="hk-presenter__controls">' +
        '<span class="hk-presenter__timer" id="hkPresTimer">05:00</span>' +
        '<button type="button" id="hkPres5">5 min</button>' +
        '<button type="button" id="hkPres20">20 min</button>' +
        '<button type="button" id="hkPresRun">Start</button>' +
        '<button type="button" id="hkPresReset">Reset</button>' +
        '<button type="button" id="hkPresPrint">Print / PDF</button>' +
      '</div>' +
    '</div>' +
    '<p class="hk-presenter__notes" id="hkPresNotes" aria-live="polite"></p>' +
    '<p class="hk-presenter__qa">Q&amp;A check: state the exact safety limit, name the input that fails closed, and show the SHA-256 receipt.</p>';

  document.body.appendChild(drawer);
  document.body.appendChild(toggleBtn);

  var totalSec = 300, leftSec = 300, timerId = null;
  var slideLbl = document.getElementById('hkPresSlide');
  var timerLbl = document.getElementById('hkPresTimer');
  var notesLbl = document.getElementById('hkPresNotes');
  var runBtn = document.getElementById('hkPresRun');

  function fmt(sec) {
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }
  function updateNotes() {
    var idx = current();
    var s = slides[idx];
    if (!s) return;
    slideLbl.textContent = 'Slide ' + (idx + 1) + ' / ' + slides.length;
    var head = (s.querySelector('.hk-slide__head') || {}).textContent || '';
    var lede = (s.querySelector('.hk-slide__lede') || {}).textContent || '';
    var foot = (s.querySelector('.hk-slide__foot') || {}).textContent || '';
    var custom = s.getAttribute('data-speaker-note') || '';
    var text = custom || [head.trim(), lede.trim(), foot.trim()].filter(Boolean).join(' — ');
    notesLbl.textContent = 'Talking point: ' + (text || 'Walk through the visual and state the pass/hold limit clearly.');
  }
  function togglePresenter() {
    var open = drawer.classList.toggle('open');
    toggleBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) updateNotes();
  }
  toggleBtn.addEventListener('click', togglePresenter);
  document.getElementById('hkPres5').addEventListener('click', function () { totalSec = 300; leftSec = 300; timerLbl.textContent = fmt(leftSec); });
  document.getElementById('hkPres20').addEventListener('click', function () { totalSec = 1200; leftSec = 1200; timerLbl.textContent = fmt(leftSec); });
  document.getElementById('hkPresReset').addEventListener('click', function () {
    if (timerId) { clearInterval(timerId); timerId = null; runBtn.textContent = 'Start'; }
    leftSec = totalSec; timerLbl.textContent = fmt(leftSec);
  });
  runBtn.addEventListener('click', function () {
    if (timerId) { clearInterval(timerId); timerId = null; runBtn.textContent = 'Start'; return; }
    runBtn.textContent = 'Pause';
    timerId = setInterval(function () {
      if (leftSec > 0) { leftSec -= 1; timerLbl.textContent = fmt(leftSec); }
      else { clearInterval(timerId); timerId = null; runBtn.textContent = 'Done'; }
    }, 1000);
  });
  document.getElementById('hkPresPrint').addEventListener('click', function () { window.print(); });
  window.addEventListener('scroll', function () { if (drawer.classList.contains('open')) updateNotes(); }, { passive: true });
})();
