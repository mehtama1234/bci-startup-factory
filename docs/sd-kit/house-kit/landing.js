/* Landing page behaviour: theme, reader picker, heat check, tool filter, company search, Ctrl K.
   State is shown in words and shape, never in rust: rust belongs to the one part in focus in Fig. 1. */
(function () {
  "use strict";
  var root = document.documentElement;
  function $(s) { return document.querySelector(s); }
  function $$(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }

  /* ---- theme: the site stores research-dark / research-light; the kit reads dark / light ---- */
  var tBtn = $("#nsThemeBtn");
  function isDark() {
    var t = root.getAttribute("data-theme");
    return t === "dark" || (t !== "light" && window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function paintTheme() { if (tBtn) tBtn.textContent = isDark() ? "Light mode" : "Dark mode"; }
  function setTheme(dark) {
    root.setAttribute("data-theme", dark ? "dark" : "light");
    try { localStorage.setItem("sd_theme", dark ? "research-dark" : "research-light"); } catch (e) {}
    paintTheme();
  }
  if (tBtn) tBtn.addEventListener("click", function () { setTheme(!isDark()); });
  window.addEventListener("storage", function (e) {
    if (e.key === "sd_theme" && e.newValue) setTimeout(function () { setTheme(e.newValue === "research-dark"); }, 0);
  });
  paintTheme();

  /* ---- the site-wide buttons from sense-cmdk.js sit in the page, not floating over it:
          the search button goes in the app bar, "New here?" in the "you are here" strip ---- */
  document.addEventListener("DOMContentLoaded", function () {
    /* the shared account link reads "Team Workspace" until someone signs in; say what it is */
    var bar = document.querySelector(".hk-appbar__end");
    if (bar && window.MutationObserver) new MutationObserver(function () {
      var p = document.getElementById("sense-account-pill");
      if (p && p.textContent === "Team Workspace") { p.textContent = "Saved work"; p.title = "Sign in to save and share your work with your team"; }
    }).observe(bar, { childList: true, subtree: true, characterData: true });
    var end = $(".hk-appbar__end"), fab = $("#sense-cmdk-fab");
    if (end && fab) {
      fab.classList.add("hk-appbar__icon", "lp-docked");
      fab.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/></svg><span>Search</span>';
      fab.setAttribute("aria-label", "Search pages and companies (keys: Ctrl and K)");
      end.insertBefore(fab, $("#nsThemeBtn"));
    }
    var slot = $("[data-lp-primer]"), pf = $(".scmd-primer-fab");
    if (slot && pf) { pf.classList.add("lp-docked"); pf.textContent = "New here? Six plain facts"; slot.appendChild(pf); }
  });

  /* ---- 1. reader picker ---- */
  var roles = {
    investor: {
      summary: "Start with how simpler devices can make money sooner, and how that pays for the slow implant work.",
      links: [["Compare two or three companies", "BCI_HEAD_TO_HEAD.html"], ["Who might want each idea, our guess", "BCI_MA_EXIT_MATCHMAKER.html"], ["The investor slide show", "decks/studio-investor-deck.html"]]
    },
    founder: {
      summary: "Check your idea against the body's limits, the US regulator's route and the patents already filed.",
      links: [["Score a company idea", "BCI_VENTURE_GRADER.html"], ["Steps to US approval (FDA)", "BCI_FDA_TRIAL_PLANNER.html"], ["Map of how everything connects", "BCI_KNOWLEDGE_GRAPH.html", "our name for it: Knowledge Graph"]]
    },
    clinician: {
      summary: "See the tests in people listed in public records, how hospitals are paid, and how long each operation takes.",
      links: [["Does the hospital make money?", "BCI_CAPITAL_HOSPITAL_ROI.html"], ["The hospital slide show", "decks/hospital-acquirer-deck.html"], ["Notes on all 23 companies and 15 ideas", "memos/index.html"]]
    },
    newcomer: {
      summary: "No background needed. Start with the plain word list, then walk down the five places in the drawing.",
      links: [["Plain word list", "BCI_PLAIN_GLOSSARY.html"], ["The full written report", "BCI_ATLAS_WHITEPAPER.html"], ["Scalp to brain cell, drawn", "BCI_INTELLIGENCE_ATLAS.html#anatomy-cutaway"]]
    }
  };
  var rolePanel = $("#ns-role-panel");
  function renderRole(key) {
    var r = roles[key] || roles.investor;
    $$(".ns-role-btn").forEach(function (b) {
      var on = b.getAttribute("data-role") === key;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    if (!rolePanel) return;
    rolePanel.innerHTML = "<p>" + esc(r.summary) + '</p><ol class="hk-rows">' + r.links.map(function (l, i) {
      return '<li><span class="hk-disc" aria-hidden="true">' + (i + 1) + '</span><div><a href="' + l[1] + '"><b>' + esc(l[0]) + "</b></a>" + (l[2] ? '<span class="lp-row-say">' + esc(l[2]) + "</span>" : "") + "</div></li>";
    }).join("") + "</ol>";
  }
  $$(".ns-role-btn").forEach(function (b) { b.addEventListener("click", function () { renderRole(b.getAttribute("data-role")); }); });

  /* ---- 2. heat check (an engineering model; never measured in a person) ---- */
  var layers = [
    { id: "scalp", name: "Scalp", how: "no surgery", heat: 0.012, match: "rapideeg-icu", matchName: "RapidEEG ICU", peer: "Ceribell", peerStatus: "has several devices allowed for sale by the US regulator (FDA)" },
    { id: "skull", name: "Skull", how: "sound waves through bone", heat: 0.022, match: "sonofocus-os", matchName: "SonoFocus OS", peer: "Insightec", peerStatus: "is allowed for sale by the US regulator (FDA) for tremor; its use for opening the brain barrier is still being tested in people" },
    { id: "vein", name: "Blood vein", how: "a sensor inside it", heat: 0.018, match: "venolink-stent", matchName: "VenoLink Stent-16", peer: "Synchron", peerStatus: "is being tested in people and is not allowed for sale by the US regulator (FDA)" },
    { id: "surface", name: "Brain surface", how: "a thin sheet", heat: 0.031, match: "cortexfilm-studio", matchName: "CortexFilm Studio", peer: "Precision Neuroscience", peerStatus: "has a version for short use, up to 30 days, allowed for sale by the US regulator (FDA); its version for long use is not allowed yet" },
    { id: "cortex", name: "Brain tissue", how: "hair-thin wires", heat: 0.033, match: "spikelink-os", matchName: "SpikeLink OS", peer: "Neuralink", peerStatus: "is being tested in people and is not allowed for sale by the US regulator (FDA)" }
  ];
  var active = layers[3];
  var layersEl = $("#wb-layers"), powerEl = $("#wb-power"), powerVal = $("#wb-power-val"), out = $("#wb-output");
  function renderLayers() {
    if (!layersEl) return;
    layersEl.innerHTML = layers.map(function (l, i) {
      return '<button type="button" data-wb-layer="' + l.id + '" aria-pressed="' + (l.id === active.id) + '">'
        + '<span class="hk-disc" aria-hidden="true">' + "ABCDE".charAt(i) + "</span><span><b>" + esc(l.name) + "</b><small>" + esc(l.how) + "</small></span></button>";
    }).join("");
  }
  function half(x) { var v = Math.round(x * 2) / 2; return v % 1 ? v.toFixed(1) : String(v); }
  function renderOut() {
    var mw = Number(powerEl.value) || 28, dt = mw * active.heat, over = dt > 2.0;
    powerVal.textContent = mw + " milliwatts";
    var lo = dt * 0.6, hi = dt * 1.4;
    var cross = lo <= 2 && hi > 2;
    var verdict = cross ? (over ? "Estimate: the middle is over the 2 °C limit" : "Estimate: the middle is under the 2 °C limit") : over ? "Estimate: over the 2 °C limit" : "Estimate: under the 2 °C limit";
    var strict = lo > 1 ? " All of the range is over the stricter 1 °C limit some brain studies use." : hi > 1 ? " It could go over the stricter 1 °C limit some brain studies use." : " It stays under the stricter 1 °C limit some brain studies use too.";
    out.setAttribute("data-state", over ? "over" : "ok");
    out.innerHTML = '<p class="lp-out__k">Our rough estimate: ' + esc(active.name).toLowerCase() + " at " + mw + " milliwatts</p>"
      + '<div class="lp-out__head"><span class="lp-out__dt">' + lo.toFixed(1) + " to " + hi.toFixed(1) + "\u00a0°C warmer</span>"
      + '<span class="hk-flag lp-verdict">' + verdict + "</span></div>"
      + '<p class="lp-out__say">This is our own rough rule, not a test. The middle of the range is about ' + dt.toFixed(1) + "\u00a0°C."
        + (cross ? (over ? " The low end of the range is under the limit." : " The high end of the range is over the limit.") : over ? " A real device would need less power." : "") + strict
        + (active.id === "scalp" ? " Scalp devices are not put inside the body, so the line is only for comparison." : active.id === "skull" ? " Sound warms tissue in another way, so this row is only a loose guide." : "")
        + " Only tests on a real device can show if it is safe.</p>"
      + '<details class="lp-how"><summary>How we work it out</summary><p class="lp-out__fine">Our rough rule here: about ' + (active.heat * 10).toFixed(1) + " °C for every 10 milliwatts. How far off it could be is also our guess: up to 40 percent either way. The rule is ours, not from a published study. It leaves out the device's size and how long it is switched on."
        + (active.id === "vein" ? " Flowing blood carries heat away, so we use a lower rule for the vein; for other places we leave blood flow out." : " It also leaves out blood flow, which carries heat away.") + "</p></details>"
      + '<p class="lp-out__fine">A real company at this depth: ' + esc(active.peer) + ". It " + esc(active.peerStatus) + ". It is a real company, shown for comparison only; its status does not apply to any of our ideas.</p>"
  }
  if (layersEl) layersEl.addEventListener("click", function (e) {
    var b = e.target.closest("[data-wb-layer]");
    if (!b) return;
    active = layers.filter(function (x) { return x.id === b.getAttribute("data-wb-layer"); })[0] || active;
    renderLayers(); renderOut();
  });
  if (powerEl) { powerEl.addEventListener("input", renderOut); renderLayers(); renderOut(); }

  /* ---- 3. tool filter: a chosen group shows all its rows ---- */
  var fold = $("[data-hk-tfold]");
  $$(".ns-pillar-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var g = btn.getAttribute("data-pillar") || "all";
      $$(".ns-pillar-btn").forEach(function (b) {
        var on = b === btn;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      $$("#ns-hub-grid .hub-card").forEach(function (row) {
        row.hidden = !(g === "all" || row.getAttribute("data-pillar") === g);
      });
      if (fold) fold.classList.toggle("lp-filtered", g !== "all");
    });
  });

  /* ---- 4. company search (atlas_data/startups.json) ---- */
  var PLAIN = {
    intracortical: "Hair-thin wires inside brain tissue", tfus: "Sound waves sent through the skull", ecog: "A thin sheet on the brain surface",
    cmos_afe: "A brain-recording chip", noninvasive_eeg: "Sensors on the scalp", biohybrid: "Living cells joined to a device",
    "td-fnirs": "Light shone through the scalp", retinal: "An implant behind the eye", endovascular: "A sensor inside a blood vein",
    wireless_me: "A wireless implant above the brain", closed_loop_rns: "An implant that stops seizures early",
    bioelectronic_vns: "A device that sends small pulses to a neck nerve", bbb_fus: "Sound waves that help medicine reach the brain",
    rapid_icu_eeg: "A quick scalp headband for very sick hospital patients", directional_dbs: "A device that sends small pulses deep in the brain", spinal_bci: "A brain-to-spine link"
  };
  var all = [], input = $("#ns-search"), results = $("#ns-search-results"), count = $("#sr-count");
  function renderSearch() {
    var q = (input.value || "").trim().toLowerCase();
    var hits = all.filter(function (s) {
      if (!q) return true;
      var blob = [s.name, s.modality_label, PLAIN[s.modality] || "", s.stage_summary, s.cohort, (s.playbook && s.playbook.problem_solved) || ""].join(" ").toLowerCase();
      return blob.indexOf(q) !== -1;
    });
    count.textContent = q ? hits.length + " of " + all.length : "23 real, 15 ours";
    if (!q) {   /* before typing: three real companies and three of our ideas */
      hits = hits.filter(function (s) { return s.cohort !== "ours"; }).slice(0, 3).concat(hits.filter(function (s) { return s.cohort === "ours"; }).slice(0, 3));
    }
    results.innerHTML = hits.slice(0, 6).map(function (s) {
      var ours = s.cohort === "ours";
      return '<li class="lp-hit"><div><a href="memos/' + encodeURIComponent(s.id) + '.html"><b>' + esc(s.name) + "</b></a>"
        + '<span class="lp-hit__how">' + esc(PLAIN[s.modality] || s.modality_label) + "</span></div>"
        + '<span class="hk-pill">' + (ours ? "Our idea" : "Real company") + "</span></li>";
    }).join("") || '<li class="lp-none"><div><b>No company matches.</b><span class="hk-mono">Try a name, an illness or "ultrasound".</span></div></li>';
  }
  if (input) {
    input.addEventListener("input", renderSearch);
    fetch("atlas_data/startups.json")
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (doc) { all = doc.startups || []; renderSearch(); })
      .catch(function () { results.innerHTML = '<li class="lp-none"><div><b>Search needs the site served over the web.</b><span class="hk-mono">Open it from a web address, not a file.</span></div></li>'; });
  }
})();
