/* Shared Startup Factory UX Kit helpers: theme toggle, API client, audit bar, live announcements */
window.FactoryKit = (() => {
  function initTheme() {
    const saved = localStorage.getItem("sf-theme") || "light";
    document.documentElement.setAttribute("data-theme", saved);
    const btn = document.getElementById("sf-theme-toggle");
    if (btn) {
      btn.textContent = saved === "dark" ? "Light Mode" : "Dark Mode";
      btn.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("sf-theme", next);
        btn.textContent = next === "dark" ? "Light Mode" : "Dark Mode";
      });
    }
  }

  function announce(msg, assertive = false) {
    const el = document.getElementById(assertive ? "sf-live-assertive" : "sf-live-polite");
    if (el) el.textContent = msg;
  }

  async function api(path, opts = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || data.detail || `HTTP ${res.status}`);
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  async function refreshAuditBar(targetId = "sf-audit-status") {
    const el = document.getElementById(targetId);
    if (!el) return;
    try {
      const v = await api("/api/audit/verify");
      if (v.valid) {
        const pill = document.createElement("span");
        pill.className = "sf-pill sf-pill--verified";
        pill.textContent = `SHA-256 Chain Verified (${v.entries_checked} entries)`;

        const head = document.createElement("span");
        head.className = "tnum sf-audit-head";
        head.style.fontSize = "12px";
        head.style.color = "var(--ink-muted)";
        head.textContent = `head: ${String(v.head_hash || "").slice(0, 14)}…`;

        el.replaceChildren(pill, document.createTextNode(" "), head);
      } else {
        const pill = document.createElement("span");
        pill.className = "sf-pill sf-pill--danger";
        pill.textContent = `TAMPER DETECTED at seq #${v.failed_seq} (${v.reason})`;
        el.replaceChildren(pill);
      }
    } catch (e) {
      const pill = document.createElement("span");
      pill.className = "sf-pill sf-pill--warn";
      pill.textContent = "Audit check offline";
      el.replaceChildren(pill);
    }
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  document.addEventListener("DOMContentLoaded", initTheme);
  return { api, announce, refreshAuditBar, escapeHtml };
})();
