/* SignalForge Kit — Zero-Build Signal Desk UI Component Library */
(function (global) {
  function resolveBase(explicitBase) {
    if (explicitBase !== undefined && explicitBase !== null) return String(explicitBase).replace(/\/$/, "");
    if (window.location.pathname.startsWith("/p/")) {
      const segs = window.location.pathname.split("/").filter(Boolean);
      return "/" + segs.slice(0, 2).join("/");
    }
    return "";
  }

  async function apiFetch(path, { method = "GET", body = null, token = "", apiKey = "", base = undefined } = {}) {
    const headers = {};
    if (body !== null) headers["Content-Type"] = "application/json";
    if (apiKey) headers["X-API-Key"] = apiKey;
    else if (token) headers["Authorization"] = "Bearer " + token;
    const url = resolveBase(base) + path;
    const resp = await fetch(url, { method, headers, body: body !== null ? JSON.stringify(body) : undefined });
    const txt = await resp.text();
    let data = {};
    try { data = txt ? JSON.parse(txt) : {}; } catch (_) { data = { raw: txt }; }
    return { status: resp.status, ok: resp.ok, data };
  }

  async function downloadFile(path, filename, { token = "", apiKey = "", base = undefined } = {}) {
    const headers = {};
    if (apiKey) headers["X-API-Key"] = apiKey;
    else if (token) headers["Authorization"] = "Bearer " + token;
    const resp = await fetch(resolveBase(base) + path, { headers });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function mountAuthBar(container, { defaultEmail = "dev@signalforge.io", defaultPassword = "SignalForge!2026", base = undefined, onAuth = () => {} } = {}) {
    const el = typeof container === "string" ? document.querySelector(container) : container;
    if (!el) return;
    el.innerHTML = `
      <div class="sf-authbar">
        <strong>Account:</strong>
        <input class="sf-input" data-sf-email type="email" value="${defaultEmail}" placeholder="you@company.io" />
        <input class="sf-input" data-sf-pwd type="password" value="${defaultPassword}" placeholder="password (min 8 chars)" />
        <button class="sf-btn sf-btn-primary" data-sf-signup>Sign Up</button>
        <button class="sf-btn" data-sf-signin>Sign In</button>
        <span class="sf-pill" data-sf-status>Connecting...</span>
      </div>`;
    const emailEl = el.querySelector("[data-sf-email]");
    const pwdEl = el.querySelector("[data-sf-pwd]");
    const statusEl = el.querySelector("[data-sf-status]");

    async function doAuth(endpoint, verb) {
      const r = await apiFetch(endpoint, { method: "POST", body: { email: emailEl.value, password: pwdEl.value }, base });
      if (r.ok && r.data.token) {
        statusEl.textContent = verb + ": " + r.data.user.email;
        onAuth(r.data.token, r.data.user, r.data);
      } else {
        statusEl.textContent = "Error: " + (r.data.error || r.status);
        onAuth("", null, r.data);
      }
    }
    el.querySelector("[data-sf-signup]").onclick = () => doAuth("/api/auth/register", "Signed up");
    el.querySelector("[data-sf-signin]").onclick = () => doAuth("/api/auth/login", "Signed in");
  }

  global.SignalDesk = { resolveBase, apiFetch, downloadFile, mountAuthBar };
})(window);
