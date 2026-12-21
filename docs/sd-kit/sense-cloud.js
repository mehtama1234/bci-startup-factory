/* Sense.Silicon Frontend-to-Backend Persistence SDK (sense-cloud.js)
   Connects interactive workbenches to live /api/v1/runs & /api/v1/auth endpoints,
   with Public / Private-to-Org isolation, automatic ?run=<id> hydration, and offline fallback. */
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
    t.__tm = setTimeout(function () { t.style.display = "none"; }, 4400);
  }

  function captureFormState() {
    var out = {};
    document.querySelectorAll("main input[id], main select[id]").forEach(function (el) {
      if (el.type === "checkbox") out[el.id] = !!el.checked;
      else out[el.id] = el.value;
    });
    return out;
  }

  function applyFormState(state) {
    if (!state || typeof state !== "object") return;
    Object.keys(state).forEach(function (id) {
      var el = document.getElementById(id);
      if (!el) return;
      if (el.type === "checkbox") el.checked = !!state[id];
      else el.value = String(state[id]);
      el.dispatchEvent(new Event("input", { bubbles: true }));
      el.dispatchEvent(new Event("change", { bubbles: true }));
    });
  }

  async function saveWorkbenchRun(cfg, isPublic) {
    var payload = cfg.getPayload ? cfg.getPayload() : captureFormState();
    var title = cfg.getTitle ? cfg.getTitle() : (cfg.toolTitle || cfg.toolId) + " Run";
    var verdict = cfg.getVerdict ? cfg.getVerdict() : "";
    try {
      var r = await api("/api/v1/runs", {
        method: "POST",
        body: JSON.stringify({ tool_id: cfg.toolId, title: title, verdict: verdict, payload: payload, is_public: isPublic !== false })
      });
      if (r.status === 200 && r.data && r.data.ok && r.data.id) {
        var url = window.location.origin + window.location.pathname + "?run=" + encodeURIComponent(r.data.id);
        try { window.history.replaceState({}, "", "?run=" + encodeURIComponent(r.data.id)); } catch (_) {}
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).catch(function () {});
        }
        var visLabel = r.data.is_public ? "Public Share Link" : "Private to " + r.data.org_name;
        showToast("Saved (" + r.data.id + " · " + visLabel + ") — URL copied!");
        return r.data;
      }
    } catch (_) {}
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
    if (!rid) return;
    try {
      var r = await api("/api/v1/runs/" + encodeURIComponent(rid), { method: "GET" });
      if (r.status === 200 && r.data && r.data.ok && r.data.run && r.data.run.payload) {
        if (cfg.applyPayload) cfg.applyPayload(r.data.run.payload);
        else applyFormState(r.data.run.payload);
        showToast("Loaded shared run: " + r.data.run.title + " (" + rid + ")");
      } else if (r.status === 403) {
        showToast("Private run: sign in with the owning organization on /community to view.");
      }
    } catch (_) {}
  }

  window.SenseCloud = {
    api: api,
    getToken: getToken,
    setToken: setToken,
    showToast: showToast,
    bindWorkbench: function (cfg) {
      var btn = cfg.buttonId ? document.getElementById(cfg.buttonId) : null;
      if (btn) {
        btn.addEventListener("click", function (ev) {
          var makePrivate = ev.shiftKey && !!getToken();
          saveWorkbenchRun(cfg, !makePrivate);
        });
      }
      hydrateFromQuery(cfg);
    },
    autoMountWorkbench: function (toolId, toolTitle) {
      var bar = document.querySelector("header.sd-espresso-bar > div:last-child") || document.querySelector("header > div:last-child");
      var cfg = { toolId: toolId, toolTitle: toolTitle };
      if (bar && !document.getElementById("sense-auto-save-btn")) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.id = "sense-auto-save-btn";
        btn.textContent = "Save & Share Run";
        btn.title = "Click to save & copy share link (Shift+Click to save Private to your signed-in organization)";
        btn.style.cssText = "display:inline-flex;align-items:center;gap:4px;min-height:32px;padding:4px 10px;border-radius:4px;border:1px solid #9a4a22;background:#9a4a22;color:#fbf6ee;font-family:var(--font-mono,monospace);font-size:11.5px;font-weight:600;cursor:pointer;white-space:nowrap;";
        bar.insertBefore(btn, bar.firstChild);
        btn.addEventListener("click", function (ev) {
          var makePrivate = ev.shiftKey && !!getToken();
          saveWorkbenchRun(cfg, !makePrivate);
        });
      }
      hydrateFromQuery(cfg);
    }
  };
})();
