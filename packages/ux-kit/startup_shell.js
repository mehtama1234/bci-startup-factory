/* Shared House UI Shell Runtime (zero external dependencies). */
(function (global) {
  'use strict';

  function initThemeToggle(btnId) {
    var btn = document.getElementById(btnId);
    if (!btn) return;
    btn.addEventListener('click', function () {
      var dark = document.documentElement.getAttribute('data-theme') === 'dark';
      document.documentElement.setAttribute('data-theme', dark ? 'light' : 'dark');
      btn.setAttribute('aria-pressed', dark ? 'false' : 'true');
      btn.textContent = dark ? 'Dark paper' : 'Warm paper';
    });
  }

  function renderLimitRulerSvg(svgEl, value, limit, maxScale, unit, op) {
    if (!svgEl) return;
    var w = 320, h = 42, pad = 10, usable = w - pad * 2;
    var v = isFinite(value) ? Math.max(0, Math.min(maxScale, value)) : 0;
    var lim = Math.max(0, Math.min(maxScale, limit));
    var vx = pad + (v / maxScale) * usable;
    var lx = pad + (lim / maxScale) * usable;
    var badStart = (op === 'ge' || op === 'gt') ? pad : lx;
    var badWidth = (op === 'ge' || op === 'gt') ? Math.max(0, lx - pad) : Math.max(0, (pad + usable) - lx);
    var over = (op === 'ge' || op === 'gt') ? (value < limit) : (value > limit);
    svgEl.setAttribute('aria-label', 'Value ' + value + ' ' + unit + ' against limit ' + limit + ' ' + unit);
    svgEl.innerHTML =
      '<defs><pattern id="sdHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<line x1="0" y1="0" x2="0" y2="6" stroke="#9b4019" stroke-width="1.5" stroke-opacity="0.45"/></pattern></defs>' +
      '<rect x="' + pad + '" y="14" width="' + usable + '" height="12" rx="3" fill="#e8dcc8" stroke="#2a1f19" stroke-width="1"/>' +
      '<rect x="' + badStart + '" y="14" width="' + badWidth + '" height="12" fill="url(#sdHatch)"/>' +
      '<line x1="' + lx + '" y1="8" x2="' + lx + '" y2="32" stroke="#9b4019" stroke-width="2"/>' +
      '<circle cx="' + vx + '" cy="20" r="6" fill="' + (over ? '#9b4019' : '#2a1f19') + '"/>';
  }

  function downloadJsonReceipt(slug, payload) {
    var safe = String(slug || 'receipt').toLowerCase().replace(/[^a-z0-9_-]+/g, '_');
    var blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = safe + '_receipt.json';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function wirePilotForm(formId, msgId, slug) {
    var form = document.getElementById(formId);
    var msg = document.getElementById(msgId);
    if (!form || !msg) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var fd = new FormData(form);
      var payload = {
        startup_slug: slug,
        email: String(fd.get('email') || '').trim(),
        organization: String(fd.get('organization') || '').trim(),
        role: String(fd.get('role') || 'engineer'),
        consent: true
      };
      fetch('/api/leads', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
        .then(function (res) {
          msg.textContent = res.ok ? ('Pilot request saved (' + res.data.lead_id + ').') : ('Check your work email: ' + (res.data.error || 'invalid_email'));
          if (res.ok) form.reset();
        })
        .catch(function () { msg.textContent = 'Could not reach the server.'; });
    });
  }

  global.NeuroForgeShell = {
    initThemeToggle: initThemeToggle,
    renderLimitRulerSvg: renderLimitRulerSvg,
    downloadJsonReceipt: downloadJsonReceipt,
    wirePilotForm: wirePilotForm
  };
})(window);
