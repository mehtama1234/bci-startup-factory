(function (global) {
  var THEME_KEY = "sd_theme";
  var LEGACY_KEY = "sf_theme";
  var techMode = false;

  var MODALITY_LAYERS = {
    intracortical: [
      { n: 1, depth: "0 - 4 mm", plain: "Outer skin & wireless power coil", tech: "Scalp & Inductive Telemetry", why: "Keeps skin warming below 2.0 C while powering the implant." },
      { n: 2, depth: "4 - 11 mm", plain: "Flush skull bone titanium pocket", tech: "Grade 23 Ti Pedestal & 22nm ASIC", why: "Recesses electronics inside cranial bone with helium-tight seal." },
      { n: 3, depth: "11 - 14 mm", plain: "Protective fluid cushion", tech: "Dura & CSF Bioheat Buffer", why: "Absorbs brain motion and spreads chip heat safely." },
      { n: 4, depth: "14 - 16 mm", plain: "Hair-thin flexible threads", tech: "Polyimide / SIROF Micro-Threads", why: "Keeps Shannon k <= 1.75 so electrical pulses never harm cells." },
      { n: 5, depth: "16 - 18 mm", plain: "Movement nerve layer", tech: "Layer V Motor Cortex (M1)", why: "Maintains >= 180 um clearance from cortical blood vessels." }
    ],
    ecog: [
      { n: 1, depth: "0 - 4 mm", plain: "Outer skin & magnetic link", tech: "Scalp & Sub-Galeal Coil", why: "Streams 250x compressed surface signals without wires." },
      { n: 2, depth: "4 - 11 mm", plain: "Low-profile skull slot", tech: "Titanium Burr-Hole Slot", why: "Protects ribbon bend radius >= 2.5 mm over 10 years." },
      { n: 3, depth: "11 - 13 mm", plain: "Under-dura fluid cushion", tech: "Subdural Space", why: "Holds thin film flat against brain folds with minimal scar." },
      { n: 4, depth: "13 - 14 mm", plain: "12-micron sensor sheet", tech: "Polyimide / PtIr ECoG Film", why: "Drapes gently on brain surface with zero tissue piercing." },
      { n: 5, depth: "14 - 17 mm", plain: "Speech cortex folds", tech: "Ventral Sensorimotor Cortex", why: "Reads high-frequency speech cues without penetrating vessels." }
    ],
    tfus: [
      { n: 1, depth: "0 - 5 mm", plain: "Headset & acoustic gel pad", tech: "256-Element Phased Array", why: "Steers focused ultrasound electronically without surgery." },
      { n: 2, depth: "5 - 11 mm", plain: "Temporal bone window", tech: "Skull Acoustic Attenuation Gate", why: "Caps FDA Track 3 MI <= 1.9 and skull warming <= 1.5 C." },
      { n: 3, depth: "11 - 14 mm", plain: "Fluid sound path", tech: "Subarachnoid CSF Corridor", why: "Passes ultrasound energy cleanly without cavitation." },
      { n: 4, depth: "14 - 42 mm", plain: "Steered focal cone", tech: "500 kHz Convergent Beam", why: "Focuses energy on deep target while sparing outer cortex." },
      { n: 5, depth: "42 - 58 mm", plain: "Deep tremor circuit", tech: "VIM Thalamus Target", why: "Modulates tremor circuits within 15 ms closed-loop latency." }
    ]
  };

  function getStoredTheme() {
    try {
      var val = localStorage.getItem(THEME_KEY) || localStorage.getItem(LEGACY_KEY);
      if (val === "research-dark" || val === "dark") return "research-dark";
    } catch (_) {}
    return "research-light";
  }

  function setTheme(theme) {
    var next = theme === "research-dark" || theme === "dark" ? "research-dark" : "research-light";
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem(THEME_KEY, next);
      localStorage.setItem(LEGACY_KEY, next === "research-dark" ? "dark" : "light");
    } catch (_) {}
    document.querySelectorAll("[data-sd-theme-toggle]").forEach(function (btn) {
      btn.textContent = next === "research-dark" ? "Paper light" : "Warm dark";
    });
    return next;
  }

  function toggleTheme() {
    var cur = document.documentElement.getAttribute("data-theme");
    return setTheme(cur === "research-dark" || cur === "dark" ? "research-light" : "research-dark");
  }

  function setJargon(isTech) {
    techMode = Boolean(isTech);
    document.documentElement.setAttribute("data-sd-jargon-mode", techMode ? "tech" : "plain");
    document.querySelectorAll("[data-sd-jargon]").forEach(function (btn) {
      btn.textContent = techMode ? "Technical codes" : "Plain words";
    });
    document.querySelectorAll("[data-plain][data-tech]").forEach(function (el) {
      el.textContent = techMode ? el.getAttribute("data-tech") : el.getAttribute("data-plain");
    });
  }

  function toggleJargon() {
    setJargon(!techMode);
    return techMode;
  }

  function triggerConflict(container, message) {
    var root = typeof container === "string" ? document.querySelector(container) : container;
    if (!root) return;
    root.classList.add("is-conflict");
    var badge = root.querySelector("[data-sd-cutaway-badge]");
    if (badge) {
      badge.className = "sd-gw-state sd-gw-state--conflict";
      badge.textContent = "CONFLICT · UNSAFE LIMIT";
    }
    var msgEl = root.querySelector("[data-sd-cutaway-msg]");
    if (msgEl) {
      msgEl.textContent = message || "Safety limit crossed — hardware interlock halted output.";
    }
  }

  function clearConflict(container) {
    var root = typeof container === "string" ? document.querySelector(container) : container;
    if (!root) return;
    root.classList.remove("is-conflict");
    var badge = root.querySelector("[data-sd-cutaway-badge]");
    if (badge) {
      badge.className = "sd-gw-state sd-gw-state--verified";
      badge.textContent = "WITHIN SAFE BOUNDS";
    }
    var msgEl = root.querySelector("[data-sd-cutaway-msg]");
    if (msgEl) {
      msgEl.textContent = "All layers verified within physical safety limits.";
    }
  }

  function renderCutawayLayers(root, modKey, explodePct, selectedOrder) {
    var layers = MODALITY_LAYERS[modKey] || MODALITY_LAYERS.intracortical;
    var svg = root.querySelector("[data-sd-cutaway-svg]");
    var info = root.querySelector("[data-sd-cutaway-info]");
    var sep = (Number(explodePct || 45) / 100) * 20;

    if (svg) {
      var out = ['<defs><pattern id="sdGwHatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 10L10 -2M6 10L10 6M-2 2L2 -2" stroke="var(--control-border)" stroke-width="1" opacity="0.45"/></pattern></defs>'];
      layers.forEach(function (layer, idx) {
        var y = Math.min(242, 34 + idx * 32 + idx * sep * 0.55);
        var active = layer.n === selectedOrder;
        var fill = active ? "var(--selected-fill)" : (idx % 2 === 0 ? "var(--paper)" : "var(--sand)");
        var stroke = active ? "var(--rust)" : "var(--ink)";
        out.push(
          '<g data-layer-pick="' + layer.n + '" style="cursor:pointer;">' +
            '<polygon points="48,' + y + ' 320,' + (y - 16) + ' 392,' + (y + 8) + ' 120,' + (y + 24) + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + (active ? 2.2 : 1.4) + '"/>' +
            '<polygon points="48,' + y + ' 120,' + (y + 24) + ' 120,' + (y + 33) + ' 48,' + (y + 9) + '" fill="url(#sdGwHatch)" stroke="' + stroke + '" stroke-width="1.1"/>' +
            '<line x1="392" y1="' + (y + 10) + '" x2="424" y2="' + (y + 10) + '" stroke="' + stroke + '" stroke-width="1.4"/>' +
            '<circle cx="438" cy="' + (y + 10) + '" r="11" fill="' + (active ? "var(--rust)" : "var(--espresso)") + '" stroke="var(--paper)" stroke-width="2"/>' +
            '<text x="438" y="' + (y + 14) + '" text-anchor="middle" font-size="13" font-weight="700" font-family="var(--font-mono, monospace)" fill="var(--on-espresso)">' + layer.n + '</text>' +
            '<text x="456" y="' + (y + 14) + '" font-size="13" font-family="var(--font-label, sans-serif)" fill="var(--ink)">' + layer.depth + "</text>" +
          "</g>"
        );
      });
      svg.innerHTML = out.join("");
      svg.querySelectorAll("[data-layer-pick]").forEach(function (g) {
        g.addEventListener("click", function () {
          var n = Number(g.getAttribute("data-layer-pick"));
          root.setAttribute("data-sd-selected-layer", String(n));
          renderCutawayLayers(root, modKey, explodePct, n);
        });
      });
    }

    root.querySelectorAll("[data-sd-pin]").forEach(function (btn) {
      var n = Number(btn.getAttribute("data-sd-pin"));
      btn.setAttribute("aria-pressed", n === selectedOrder ? "true" : "false");
    });

    if (info) {
      var picked = layers.find(function (l) { return l.n === selectedOrder; }) || layers[0];
      info.innerHTML =
        "<strong>Layer " + picked.n + " (" + picked.depth + "): " +
        '<span data-plain="' + picked.plain + '" data-tech="' + picked.tech + '">' + (techMode ? picked.tech : picked.plain) + "</span></strong>" +
        '<div style="margin-top:4px;color:var(--muted);">' + picked.why + "</div>";
    }
  }

  function mountCutaway(elOrSelector) {
    var root = typeof elOrSelector === "string" ? document.querySelector(elOrSelector) : elOrSelector;
    if (!root || root.getAttribute("data-sd-mounted") === "1") return;
    root.setAttribute("data-sd-mounted", "1");

    var modKey = root.getAttribute("data-sd-modality") || "intracortical";
    var slider = root.querySelector("[data-sd-explode]");
    var selectedOrder = Number(root.getAttribute("data-sd-selected-layer") || 4);

    renderCutawayLayers(root, modKey, slider ? slider.value : 45, selectedOrder);

    if (slider) {
      slider.addEventListener("input", function () {
        var curOrder = Number(root.getAttribute("data-sd-selected-layer") || 4);
        var valEl = root.querySelector("[data-sd-explode-val]");
        if (valEl) valEl.textContent = slider.value + "%";
        renderCutawayLayers(root, modKey, slider.value, curOrder);
      });
    }

    root.querySelectorAll("[data-sd-pin]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var n = Number(btn.getAttribute("data-sd-pin"));
        root.setAttribute("data-sd-selected-layer", String(n));
        renderCutawayLayers(root, modKey, slider ? slider.value : 45, n);
      });
    });

    var failBtn = root.querySelector("[data-sd-test-failure]");
    if (failBtn) {
      failBtn.addEventListener("click", function () {
        triggerConflict(root, root.getAttribute("data-sd-fail-msg") || "Safety limit crossed — hardware interlock halted output.");
      });
    }
    var resetBtn = root.querySelector("[data-sd-reset-safe]");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        clearConflict(root);
      });
    }
  }

  function openLegendModal() {
    if (document.getElementById("sdGwHelpModal")) return;
    var wrap = document.createElement("div");
    wrap.id = "sdGwHelpModal";
    wrap.className = "sd-gw-modal-backdrop";
    wrap.innerHTML =
      '<div class="sd-gw-modal" role="dialog" aria-label="Visual legend">' +
      '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">' +
      '<span class="sd-gw-kicker" style="margin:0;">Signal Desk · Visual State Key</span>' +
      '<button type="button" class="sd-gw-action" data-sd-close-modal>Keep reading (Esc)</button>' +
      "</div>" +
      '<div style="display:flex;flex-direction:column;gap:8px;">' +
      '<div class="sd-gw-state sd-gw-state--verified">SOLID INK · Checked automatically by computer</div>' +
      '<div class="sd-gw-state sd-gw-state--waiting">DASHED · Waiting on a licensed specialist</div>' +
      '<div class="sd-gw-state sd-gw-state--conflict">DOUBLE RULE · Safety limit crossed, output stopped</div>' +
      "</div></div>";
    wrap.addEventListener("click", function (ev) {
      if (ev.target === wrap || ev.target.hasAttribute("data-sd-close-modal")) wrap.remove();
    });
    document.body.appendChild(wrap);
  }

  function init() {
    setTheme(getStoredTheme());
    document.querySelectorAll("[data-sd-theme-toggle]").forEach(function (btn) {
      if (!btn.getAttribute("data-sd-bound")) {
        btn.setAttribute("data-sd-bound", "1");
        btn.addEventListener("click", toggleTheme);
      }
    });
    document.querySelectorAll("[data-sd-jargon]").forEach(function (btn) {
      if (!btn.getAttribute("data-sd-bound")) {
        btn.setAttribute("data-sd-bound", "1");
        btn.addEventListener("click", toggleJargon);
      }
    });
    document.querySelectorAll("[data-sd-print]").forEach(function (btn) {
      if (!btn.getAttribute("data-sd-bound")) {
        btn.setAttribute("data-sd-bound", "1");
        btn.addEventListener("click", function () { global.print(); });
      }
    });
    document.querySelectorAll("[data-sd-help]").forEach(function (btn) {
      if (!btn.getAttribute("data-sd-bound")) {
        btn.setAttribute("data-sd-bound", "1");
        btn.addEventListener("click", openLegendModal);
      }
    });
    document.querySelectorAll("[data-sd-cutaway]").forEach(mountCutaway);

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        var modal = document.getElementById("sdGwHelpModal");
        if (modal) modal.remove();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  global.SdGateway = {
    init: init,
    setTheme: setTheme,
    toggleTheme: toggleTheme,
    setJargon: setJargon,
    toggleJargon: toggleJargon,
    mountCutaway: mountCutaway,
    triggerConflict: triggerConflict,
    clearConflict: clearConflict
  };
})(window);
