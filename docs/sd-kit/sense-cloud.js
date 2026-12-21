/* Sense.Silicon Frontend-to-Backend Persistence SDK (sense-cloud.js)
   Connects interactive workbenches to live /api/v1/runs & /api/v1/auth endpoints,
   with automatic ?run=<id> hydration and honest local fallback when opened offline. */
(function () {
  "use strict";

  function getToken() {
    try { return localStorage.getItem("sense_session_token") || ""; } catch (_) { return ""; }
  }
  function setToken(tok) {
    try {
      if (tok) localStorage.setItem("sense_session_token", tok);
      else localStorage.removeItem("sense_session_token");
    } catch (_) {}
  }

  async function api(path, opts) {
    var headers = Object.assign({ "Content-Type": "application/json" }, (opts && opts.headers) || {});
    var tok = getToken();
    if (tok) headers["X-Session-Token"] = tok;
    var res = await fetch(path, Object.assign({}, opts || {}, { headers: headers }));
    var data = await res.json().catch(function () { return { ok: false, error: "Invalid server response" }; });
    return { status: res.status, data: data };
  }

  function showToast(msg) {
    var t = document.getElementById("sense-cloud-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "sense-cloud-toast";
      t.setAttribute("role", "status");
      t.setAttribute("aria-live", "polite");
      t.style.cssText = "position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:1100;background:#241c17;color:#fbf7f0;border:1.5px solid #9a4a22;padding:9px 16px;border-radius:6px;font-family:var(--font-mono,monospace);font-size:12px;font-weight:600;box-shadow:0 12px 30px rgba(20,16,13,0.4);max-width:90vw;text-align:center;";
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.display = "block";
    clearTimeout(t.__tm);
    t.__tm = setTimeout(function () { t.style.display = "none"; }, 4200);
  }

  async function saveWorkbenchRun(cfg) {
    var payload = cfg.getPayload ? cfg.getPayload() : {};
    var title = cfg.getTitle ? cfg.getTitle() : (cfg.toolId + " run");
    var verdict = cfg.getVerdict ? cfg.getVerdict() : "";
    try {
      var r = await api("/api/v1/runs", {
        method: "POST",
        body: JSON.stringify({ tool_id: cfg.toolId, title: title, verdict: verdict, payload: payload, is_public: true })
      });
      if (r.status === 200 && r.data && r.data.ok && r.data.id) {
        var url = window.location.origin + window.location.pathname + "?run=" + encodeURIComponent(r.data.id);
        try { window.history.replaceState({}, "", "?run=" + encodeURIComponent(r.data.id)); } catch (_) {}
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).catch(function () {});
        }
        showToast("Saved to Backend (" + r.data.id + ") · Share link copied!");
        return r.data;
      }
    } catch (_) {}
    // Honest offline fallback
    try {
      var lid = "local_" + Date.now().toString(36);
      localStorage.setItem("sense_run_" + lid, JSON.stringify({ id: lid, tool_id: cfg.toolId, title: title, verdict: verdict, payload: payload }));
      showToast("Saved locally in browser (" + lid + ") · Start gateway for team share links.");
    } catch (_) {
      showToast("Could not save run.");
    }
    return null;
  }

  async function hydrateFromQuery(cfg) {
    var params = new URLSearchParams(window.location.search);
    var rid = params.get("run");
    if (!rid || !cfg.applyPayload) return;
    try {
      var r = await api("/api/v1/runs/" + encodeURIComponent(rid), { method: "GET" });
      if (r.status === 200 && r.data && r.data.ok && r.data.run && r.data.run.payload) {
        cfg.applyPayload(r.data.run.payload);
        showToast("Loaded shared run: " + r.data.run.title + " (" + rid + ")");
      }
    } catch (_) {}
  }

  window.SenseCloud = {
    api: api,
    getToken: getToken,
    setToken: setToken,
    showToast: showToast,
    bindWorkbench: function (cfg) {
      var btn = document.getElementById(cfg.buttonId);
      if (btn) {
        btn.addEventListener("click", function () { saveWorkbenchRun(cfg); });
      }
      hydrateFromQuery(cfg);
    }
  };
})();
