/* House pages: runs each live panel through loading -> populated | empty | error (with retry). No data is made up here. */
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
          '<span class="guide-gap" role="img" aria-label="not wired">—</span> <span class="guide-gap__w">· not wired</span>' : esc(fmt(v));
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

  /* ---------- staff key (internal workbenches) ----------
     Kept in sessionStorage for this tab only and sent as a header; it never goes into a URL or a page. */
  var KEY = 'guide-staff-key';
  function readKey() { try { return JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) { return null; } }
  function authHeaders(h) {
    var k = readKey();
    var bar = document.querySelector('[data-keybar]'), name = (bar && bar.getAttribute('data-header')) || 'X-SSF-API-Key';
    if (k && k.v) { if (k.kind === 'token') h.Authorization = 'Bearer ' + k.v; else h[name] = k.v; }
    return h;
  }
  function initKeybar(bar) {
    var form = bar.querySelector('form'), say = bar.querySelector('.kb-say'), k = readKey();
    function paint() { k = readKey(); say.textContent = k && k.v ? 'A key is set for this tab.' : 'No key set. On a server without a staff token, none is needed.'; }
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var v = form.elements.key.value.trim();
      if (v) sessionStorage.setItem(KEY, JSON.stringify({ kind: form.elements.kind.value, v: v }));
      form.elements.key.value = '';
      paint();
      $$('[data-action]').forEach(function (b) { if (b.getAttribute('data-state') === 'needkey') runAction(b); });
    });
    bar.querySelector('.kb-forget').addEventListener('click', function () { sessionStorage.removeItem(KEY); paint(); });
    paint();
  }

  /* ---------- action panels: idle -> loading -> ok | empty | needkey | error (retry) ---------- */
  function fieldsBody(form) {
    var body = {};
    if (!form) return body;
    $$('input,select', form).forEach(function (el) {
      if (!el.name || el.value === '') return;
      body[el.name] = el.type === 'number' ? Number(el.value) : (el.type === 'checkbox' ? el.checked : el.value);
    });
    return body;
  }
  function call(cfg, body) {
    var url = cfg.src, opts = { method: cfg.method || 'GET', headers: authHeaders({ Accept: 'application/json' }), credentials: 'same-origin' };
    if (opts.method === 'GET' && body && Object.keys(body).length) url += (url.indexOf('?') < 0 ? '?' : '&') + new URLSearchParams(body).toString();
    if (opts.method !== 'GET') { opts.body = JSON.stringify(body || {}); opts.headers['Content-Type'] = 'application/json'; }
    var ctl = window.AbortController ? new AbortController() : null;
    if (ctl) { opts.signal = ctl.signal; setTimeout(function () { ctl.abort(); }, (cfg.timeout || 60) * 1000); }
    return fetch(url, opts).then(function (r) {
      return r.text().then(function (t) {
        var j = null; try { j = JSON.parse(t); } catch (e) { /* not JSON */ }
        if (r.status === 401 || r.status === 403) { var e1 = new Error('needkey'); e1.needkey = true; throw e1; }
        if (!r.ok) { var m = j && (j.error || j.message || j.detail); throw new Error('The backend answered ' + r.status + (m ? ': ' + m : '.')); }
        if (j == null) throw new Error('The backend answered, but not with JSON.');
        return j;
      });
    });
  }
  function dl(rows, j) {
    var html = '';
    (rows || []).forEach(function (f) {
      var v = get(j, f[1]), shown = (v === undefined || v === null || v === '') ?
        '<span class="guide-gap" role="img" aria-label="not wired">—</span> <span class="guide-gap__w">· not wired</span>' : esc(fmt(v));
      html += '<div><dt>' + esc(f[0]) + '</dt><dd>' + shown + '</dd></div>';
    });
    return html ? '<dl class="hk-kv">' + html + '</dl>' : '';
  }
  function table(t, j) {
    var rows = get(j, t.path);
    if (!Array.isArray(rows) || !rows.length) return '';
    var head = t.cols.map(function (c) { return '<th scope="col">' + esc(c[0]) + '</th>'; }).join('');
    var body = rows.slice(0, t.max || 50).map(function (r) {
      return '<tr>' + t.cols.map(function (c) { var v = get(r, c[1]); return '<td>' + (v === undefined || v === null || v === '' ? '—' : esc(fmt(v))) + '</td>'; }).join('') + '</tr>';
    }).join('');
    var more = rows.length > (t.max || 50) ? '<p class="guide-note">Showing ' + (t.max || 50) + ' of ' + rows.length + ' rows.</p>' : '';
    return '<div class="guide-tablewrap" tabindex="0" role="region" aria-label="' + esc(t.caption || 'Result table') + '"><table class="guide-table"><caption>' +
      esc(t.caption || '') + '</caption><thead><tr>' + head + '</tr></thead><tbody>' + body + '</tbody></table></div>' + more;
  }
  function runAction(box) {
    var cfg = readJSON(box.querySelector('.act-cfg'));
    if (!cfg) return;
    var form = box.querySelector('form.act-form');
    show(box, 'loading');
    call(cfg, fieldsBody(form)).then(function (j) {
      if (cfg.emptyIf && !get(j, cfg.emptyIf)) return show(box, 'empty');
      var ok = box.querySelector('.st-ok');
      ok.innerHTML = dl(cfg.fields, j) + (cfg.table ? table(cfg.table, j) : '') +
        '<details class="hk-fold guide-raw"><summary>Full answer from the backend</summary><pre>' + esc(JSON.stringify(j, null, 2)) + '</pre></details>';
      show(box, 'ok');
      if (cfg.after) box.dispatchEvent(new CustomEvent('guide:result', { bubbles: true, detail: j }));
    }).catch(function (e) {
      if (e && e.needkey) return show(box, 'needkey');
      box.querySelector('.err-msg').textContent = e && e.name === 'AbortError' ? 'The backend took longer than ' + (cfg.timeout || 60) + ' s.' :
        (e && e.message && e.message.indexOf('backend') >= 0 ? e.message : 'Could not reach ' + (cfg.shown || cfg.src) + '. Is the server running?');
      show(box, 'error');
    });
  }
  /* Prefill a form from a gated source so default values (which can be chip figures) never sit in the page itself. */
  function prefill(box) {
    var cfg = readJSON(box.querySelector('.act-cfg')), form = box.querySelector('form.act-form');
    if (!cfg || !cfg.prefill || !form) return;
    call({ src: cfg.prefill.src, timeout: 30 }, null).then(function (j) {
      Object.keys(cfg.prefill.fields).forEach(function (name) {
        var el = form.elements[name], v = get(j, cfg.prefill.fields[name]);
        if (el && v !== undefined && v !== null && el.value === '') el.value = v;
      });
    }).catch(function () { /* the form still works with typed values */ });
  }

  function init() {
    $$('[data-keybar]').forEach(initKeybar);
    $$('[data-action]').forEach(function (box) {
      var form = box.querySelector('form.act-form');
      if (form) form.addEventListener('submit', function (ev) { ev.preventDefault(); runAction(box); });
      $$('.retry', box).forEach(function (b) { b.addEventListener('click', function () { runAction(box); }); });
      prefill(box);
      if (box.hasAttribute('data-auto')) runAction(box);
    });
    $$('[data-live]').forEach(function (box) {
      box.querySelector('.retry').addEventListener('click', function () { runLive(box); });
      runLive(box);
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
