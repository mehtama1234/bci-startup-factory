/* S2S pages: runs each live panel through loading -> populated | empty | error (with retry). No data is made up here. */
(function () {
  'use strict';
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function readJSON(el) { try { return JSON.parse(el.textContent); } catch (e) { return null; } }

  /* ---------- live panels ---------- */
  function get(obj, path) {
    if (!path) return obj;
    var parts = String(path).split('.'), cur = obj;
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      if (cur == null) return undefined;
      if (p === '#') return Array.isArray(cur) ? cur.length : (cur && typeof cur === 'object' ? Object.keys(cur).length : undefined);
      cur = cur[p];
    }
    return cur;
  }
  function fmt(v) {
    if (v === true) return 'yes';
    if (v === false) return 'no';
    if (Array.isArray(v)) return v.length ? v.join(', ') : '';
    if (v && typeof v === 'object') return Object.keys(v).length + ' entries';
    return String(v);
  }
  function show(box, which) { $$('.st', box).forEach(function (s) { s.hidden = !s.classList.contains('st-' + which); }); box.setAttribute('data-state', which); box.setAttribute('aria-busy', which === 'loading' ? 'true' : 'false'); }

  function runLive(box) {
    var cfg = readJSON(box.querySelector('.live-cfg'));
    if (!cfg) return;
    show(box, 'loading');
    var ctl = window.AbortController ? new AbortController() : null, timer = ctl ? setTimeout(function () { ctl.abort(); }, 15000) : null;
    var opts = { method: cfg.method || 'GET', headers: { Accept: 'application/json' } };
    if (ctl) opts.signal = ctl.signal;
    if (cfg.body) { opts.body = JSON.stringify(cfg.body); opts.headers['Content-Type'] = 'application/json'; }
    fetch(cfg.src, opts).then(function (r) {
      return r.text().then(function (t) {
        var j = null; try { j = JSON.parse(t); } catch (e) { /* not JSON */ }
        if (!r.ok) { var m = j && (j.error || j.message); throw new Error('The backend answered ' + r.status + (m ? ': ' + m : '.')); }
        if (j == null) throw new Error('The backend answered, but not with JSON.');
        return j;
      });
    }).then(function (j) {
      if (timer) clearTimeout(timer);
      var rec = j;
      if (cfg.find) {
        var list = get(j, cfg.find.list);
        if (!Array.isArray(list) || !list.length) return show(box, 'empty');
        rec = list.filter(function (x) { return String(get(x, cfg.find.key)) === String(cfg.find.eq); })[0];
        if (!rec) return show(box, 'empty');
      }
      if (cfg.emptyIf && !get(j, cfg.emptyIf)) return show(box, 'empty');
      var html = '';
      (cfg.fields || []).forEach(function (f) {
        var v = get(f[2] === 'root' ? j : rec, f[1]), shown = (v === undefined || v === null || v === '') ?
          '<span class="s2s-gap" role="img" aria-label="not wired">—</span> <span class="s2s-gap__w">· not wired</span>' : esc(fmt(v));
        html += '<div><dt>' + esc(f[0]) + '</dt><dd>' + shown + '</dd></div>';
      });
      box.querySelector('.st-ok').innerHTML = html;
      show(box, 'ok');
    }).catch(function (e) {
      if (timer) clearTimeout(timer);
      var msg = e && e.name === 'AbortError' ? 'The backend took longer than 15 s.' : (e && e.message && e.message.indexOf('backend') >= 0 ? e.message : 'Could not reach ' + cfg.src + '. Is the server running?');
      box.querySelector('.err-msg').textContent = msg;
      show(box, 'error');
    });
  }

  function init() {
    $$('[data-live]').forEach(function (box) {
      box.querySelector('.retry').addEventListener('click', function () { runLive(box); });
      runLive(box);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
