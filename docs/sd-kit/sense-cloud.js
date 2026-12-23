/* Sense.Silicon Frontend-to-Backend Persistence & Workspace UX SDK (sense-cloud.js)
   - Persistent Live Workspace & Account Pill across all connected pages
   - Visual Coffee & Cream "Save & Share Run" Modal (Public Link vs. Private to My Org)
   - Automatic ?run=<id> hydration & honest offline fallback */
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

  var currentUser = null;
  var isSubdir = /\/(decks|memos)\//.test(window.location.pathname);
  var prefix = isSubdir ? "../" : "";

  // Inject persistent Workspace Account Pill into header (unless on /community which has its own)
  async function mountAccountPill() {
    if (document.getElementById("cm-user-badge") || document.getElementById("sense-account-pill")) return;
    var bar = document.querySelector("header.sd-espresso-bar > div:last-child")
      || document.querySelector("header.dk-top > div:last-child")
      || document.querySelector("header.pub-top > div:last-child");
    if (!bar) {
      var pubHdr = document.querySelector("header.pub-top");
      if (pubHdr) {
        var wrap = document.createElement("div");
        wrap.style.cssText = "display:flex;gap:6px;align-items:center;flex-wrap:wrap;";
        var lastChild = pubHdr.lastElementChild;
        if (lastChild && lastChild.tagName === "BUTTON") {
          pubHdr.insertBefore(wrap, lastChild);
          wrap.appendChild(lastChild);
          bar = wrap;
        }
      }
    }
    if (!bar) return;
    var pill = document.createElement("a");
    pill.id = "sense-account-pill";
    pill.href = prefix + "BCI_COMMUNITY_HUB.html";
    pill.className = "no-print";
    pill.style.cssText = "display:inline-flex;align-items:center;gap:5px;min-height:32px;padding:4px 9px;border-radius:4px;border:1px solid rgba(227,185,143,0.45);background:rgba(251,247,240,0.08);color:#e3b98f;text-decoration:none;font-family:var(--font-mono,monospace);font-size:11px;font-weight:600;white-space:nowrap;";
    pill.textContent = "Team Workspace";
    bar.insertBefore(pill, bar.firstChild);

    try {
      var r = await api("/api/v1/auth/me", { method: "GET" });
      if (r.status === 200 && r.data && r.data.user) {
        currentUser = r.data.user;
        pill.textContent = "● " + currentUser.name + " · " + currentUser.org_name;
        pill.style.borderColor = "#9a4a22";
        pill.style.color = "#fbf7f0";
      }
    } catch (_) {}
  }

  // Visual Coffee & Cream Save & Share Modal
  function ensureSaveModal() {
    var bg = document.getElementById("sense-save-modal");
    if (bg) return bg;
    var st = document.createElement("style");
    st.textContent = [
      ".ssave-bg{position:fixed;inset:0;z-index:1050;background:rgba(20,16,13,0.68);display:none;align-items:center;justify-content:center;padding:18px;}",
      ".ssave-bg.is-open{display:flex;}",
      ".ssave-box{width:min(480px,100%);background:var(--paper,#fbf7f0);color:var(--ink,#241c17);border:2px solid #9a4a22;border-top:5px solid #241c17;border-radius:8px;padding:20px 22px;box-shadow:0 24px 60px rgba(20,16,13,0.45);display:flex;flex-direction:column;gap:12px;}",
      ".ssave-box input[type=text]{width:100%;padding:8px 10px;border-radius:4px;border:1.5px solid var(--control-border,#8f7d69);background:var(--field,#fff);color:var(--ink,#241c17);font-size:14px;}",
      ".ssave-vis{display:grid;grid-template-columns:1fr 1fr;gap:8px;}",
      ".ssave-opt{padding:9px 10px;border-radius:5px;border:1.5px solid var(--line-strong,#8f7d69);background:var(--sand,#ece4d5);cursor:pointer;font-size:12.5px;display:flex;flex-direction:column;gap:2px;}",
      ".ssave-opt.is-picked{border-color:#9a4a22;background:#241c17;color:#fbf7f0;}",
      ".ssave-btn{padding:8px 14px;border-radius:4px;border:1px solid #241c17;background:#241c17;color:#fbf7f0;font-family:var(--font-mono,monospace);font-size:12px;font-weight:700;cursor:pointer;}",
      ".ssave-btn--rust{background:#9a4a22;border-color:#9a4a22;}"
    ].join("");
    document.head.appendChild(st);

    bg = document.createElement("div");
    bg.id = "sense-save-modal";
    bg.className = "ssave-bg no-print";
    bg.innerHTML = '<div class="ssave-box" role="dialog" aria-modal="true" aria-label="Save and Share Workbench Run">'
      + '<div style="display:flex;justify-content:space-between;align-items:center;">'
      + '<strong style="font-family:var(--font-display,Georgia,serif);font-size:20px;">Save &amp; Share Run</strong>'
      + '<button type="button" id="ssave-close" style="padding:4px 9px;border-radius:4px;border:1px solid var(--line-strong);background:var(--sand);color:var(--ink);font-family:var(--font-mono);font-size:11.5px;cursor:pointer;">Close</button>'
      + '</div>'
      + '<label style="font-family:var(--font-label);font-size:12.5px;font-weight:700;display:flex;flex-direction:column;gap:4px;">Run Name<input id="ssave-title" type="text" placeholder="Example: 1024-ch 65nm Safe Envelope" /></label>'
      + '<div><div style="font-family:var(--font-label);font-size:12.5px;font-weight:700;margin-bottom:5px;">Who Can Open This Link?</div>'
      + '<div class="ssave-vis">'
      + '<button type="button" class="ssave-opt is-picked" id="ssave-opt-pub" data-vis="public"><strong>Public Share Link</strong><span>Anyone with the URL can view</span></button>'
      + '<button type="button" class="ssave-opt" id="ssave-opt-priv" data-vis="private"><strong>Private to My Org</strong><span>Locked to your signed-in team</span></button>'
      + '</div></div>'
      + '<div id="ssave-priv-note" style="display:none;font-size:12px;color:var(--rust);font-family:var(--font-mono);">Sign in on <a href="' + prefix + 'BCI_COMMUNITY_HUB.html">Community &amp; Workspaces</a> first to lock runs to your organization.</div>'
      + '<div id="ssave-result" style="display:none;background:var(--sand);border:1.5px solid #9a4a22;border-radius:5px;padding:10px;font-size:12.5px;"></div>'
      + '<div style="display:flex;gap:8px;justify-content:flex-end;">'
      + '<button type="button" class="ssave-btn ssave-btn--rust" id="ssave-confirm">Save to Workspace</button>'
      + '</div></div>';
    document.body.appendChild(bg);
    bg.addEventListener("click", function (e) { if (e.target === bg || (e.target && e.target.id === "ssave-close")) bg.classList.remove("is-open"); });
    return bg;
  }

  function openSaveModal(cfg) {
    var bg = ensureSaveModal();
    var titleEl = document.getElementById("ssave-title");
    var optPub = document.getElementById("ssave-opt-pub");
    var optPriv = document.getElementById("ssave-opt-priv");
    var noteEl = document.getElementById("ssave-priv-note");
    var resEl = document.getElementById("ssave-result");
    var confirmBtn = document.getElementById("ssave-confirm");

    titleEl.value = cfg.getTitle ? cfg.getTitle() : (cfg.toolTitle || cfg.toolId) + " Run";
    resEl.style.display = "none";
    var isPublic = true;
    function syncVis() {
      optPub.classList.toggle("is-picked", isPublic);
      optPriv.classList.toggle("is-picked", !isPublic);
      noteEl.style.display = (!isPublic && !getToken()) ? "block" : "none";
    }
    optPub.onclick = function () { isPublic = true; syncVis(); };
    optPriv.onclick = function () { isPublic = false; syncVis(); };
    syncVis();

    confirmBtn.onclick = async function () {
      var payload = cfg.getPayload ? cfg.getPayload() : captureFormState();
      var title = titleEl.value.trim() || (cfg.toolTitle || cfg.toolId) + " Run";
      var verdict = cfg.getVerdict ? cfg.getVerdict() : "";
      try {
        var r = await api("/api/v1/runs", {
          method: "POST",
          body: JSON.stringify({ tool_id: cfg.toolId, title: title, verdict: verdict, payload: payload, is_public: isPublic })
        });
        if (r.status === 200 && r.data && r.data.ok && r.data.id) {
          var url = window.location.origin + window.location.pathname + "?run=" + encodeURIComponent(r.data.id);
          try { window.history.replaceState({}, "", "?run=" + encodeURIComponent(r.data.id)); } catch (_) {}
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).catch(function () {});
          resEl.style.display = "block";
          resEl.innerHTML = '<strong>Saved (' + r.data.id + ') · ' + (r.data.is_public ? 'Public Link Copied' : 'Private to ' + r.data.org_name) + '</strong><br/>'
            + '<div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;"><a href="' + prefix + 'BCI_COMMUNITY_HUB.html" style="color:var(--rust);font-weight:700;">Open in Team Workspace &rarr;</a></div>';
          return;
        }
      } catch (_) {}
      var lid = "local_" + Date.now().toString(36);
      try { localStorage.setItem("sense_run_" + lid, JSON.stringify({ id: lid, tool_id: cfg.toolId, title: title, verdict: verdict, payload: payload })); } catch (_) {}
      resEl.style.display = "block";
      resEl.innerHTML = '<strong>Saved locally in browser (' + lid + ')</strong><br/>Start <code>python run_neuroforge.py</code> for live team share links.';
    };

    bg.classList.add("is-open");
    setTimeout(function () { titleEl.focus(); }, 20);
  }

  function mountSharedRunBanner(run, cfg) {
    var existing = document.getElementById("sense-shared-run-banner");
    if (existing) existing.remove();
    var bar = document.createElement("div");
    bar.id = "sense-shared-run-banner";
    bar.className = "no-print";
    bar.style.cssText = "background:#fbf7f0;color:#241c17;border-bottom:2px solid #9a4a22;padding:10px 18px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:13px;box-shadow:0 4px 12px rgba(20,16,13,0.08);";
    var visBadge = run.is_public === false
      ? '<span style="background:#241c17;color:#e3b98f;padding:2px 7px;border-radius:3px;font-family:var(--font-mono,monospace);font-size:10.5px;font-weight:700;">PRIVATE ORG</span>'
      : '<span style="background:#ece4d5;color:#241c17;border:1px solid #8f7d69;padding:2px 7px;border-radius:3px;font-family:var(--font-mono,monospace);font-size:10.5px;font-weight:700;">PUBLIC SNAPSHOT</span>';
    bar.innerHTML = '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">'
      + visBadge
      + '<strong>Viewing Saved Run: ' + String(run.title || run.id).replace(/[&<>"]/g, "") + '</strong>'
      + '<span style="color:#5c4d41;font-family:var(--font-mono,monospace);font-size:11.5px;">by ' + String(run.org_name || "Community").replace(/[&<>"]/g, "") + ' &middot; ID: ' + String(run.id).replace(/[&<>"]/g, "") + '</span>'
      + '</div>'
      + '<div style="display:flex;gap:8px;flex-wrap:wrap;">'
      + '<button type="button" id="sense-fork-run-btn" style="padding:5px 11px;border-radius:4px;border:1px solid #9a4a22;background:#9a4a22;color:#fbf7f0;font-family:var(--font-mono,monospace);font-size:11.5px;font-weight:700;cursor:pointer;">Fork to My Workspace</button>'
      + '<button type="button" id="sense-copy-run-btn" style="padding:5px 11px;border-radius:4px;border:1px solid #241c17;background:#ece4d5;color:#241c17;font-family:var(--font-mono,monospace);font-size:11.5px;font-weight:700;cursor:pointer;">Copy Link</button>'
      + '</div>';
    var hdr = document.querySelector("header.sd-espresso-bar") || document.querySelector("header");
    if (hdr && hdr.parentNode) hdr.parentNode.insertBefore(bar, hdr.nextSibling);
    else document.body.insertBefore(bar, document.body.firstChild);

    var forkBtn = document.getElementById("sense-fork-run-btn");
    if (forkBtn) {
      forkBtn.addEventListener("click", function () {
        var forkCfg = Object.assign({}, cfg, {
          getTitle: function () { return "Fork of " + (run.title || run.id); }
        });
        openSaveModal(forkCfg);
      });
    }
    var copyBtn = document.getElementById("sense-copy-run-btn");
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(window.location.href).catch(function () {});
        }
        showToast("Shareable run link copied to clipboard.");
      });
    }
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
        mountSharedRunBanner(r.data.run, cfg);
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
      if (btn) btn.addEventListener("click", function () { openSaveModal(cfg); });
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
        btn.style.cssText = "display:inline-flex;align-items:center;gap:4px;min-height:32px;padding:4px 10px;border-radius:4px;border:1px solid #9a4a22;background:#9a4a22;color:#fbf6ee;font-family:var(--font-mono,monospace);font-size:11.5px;font-weight:600;cursor:pointer;white-space:nowrap;";
        bar.insertBefore(btn, bar.firstChild);
        btn.addEventListener("click", function () { openSaveModal(cfg); });
      }
      hydrateFromQuery(cfg);
    }
  };

  // Cross-tab Paper Light / Warm Dark sync + live enterprise footer status
  function initGlobalUx() {
    mountAccountPill();
    window.addEventListener("storage", function (e) {
      if (e.key === "sd_theme" && (e.newValue === "research-dark" || e.newValue === "research-light")) {
        document.documentElement.setAttribute("data-theme", e.newValue);
      }
    });
    var footStatus = document.getElementById("sd-footer-status");
    if (footStatus) {
      api("/api/v1/health", { method: "GET" }).then(function (r) {
        if (r.status === 200 && r.data && r.data.ok) {
          footStatus.textContent = "● All Systems Operational (" + r.data.saved_runs + " runs · " + r.data.users + " orgs)";
          footStatus.style.color = "#e3b98f";
        } else {
          footStatus.textContent = "● Offline copy: saving and sharing are off";
        }
      }).catch(function () {
        footStatus.textContent = "● Offline copy: saving and sharing are off";
      });
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initGlobalUx);
  else initGlobalUx();
})();
