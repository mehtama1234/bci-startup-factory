/* Sense.Silicon Universal Command Palette (Ctrl+K / Cmd+K)
   Zero-dependency global navigation across all 11 Flagship Hubs, 38 Startups, 19 Decks & 38 Memos.
   Palette: Coffee Espresso (#241c17 / #3a2e26) + Warm Cream (#f3ede2 / #fbf7f0) + Occasional Rust (#9a4a22). */
(function () {
  "use strict";
  if (window.__senseCmdkLoaded) return;
  window.__senseCmdkLoaded = true;

  var isSubdir = /\/(decks|memos)\//.test(window.location.pathname);
  var prefix = isSubdir ? "../" : "";

  var HUBS = [
    { group: "Flagship Workbenches", title: "Flagship Front Door & Venture Workbench", sub: "Role router, 5-layer thermal simulator & 9-hub map", href: prefix + "index.html", badge: "HOME" },
    { group: "Flagship Workbenches", title: "7-Layer BCI Intelligence Atlas", sub: "Scalp-to-Neuron cutaway, Falsifier Gauges, 150 ms budget & 9 charts", href: prefix + "BCI_INTELLIGENCE_ATLAS.html", badge: "ATLAS" },
    { group: "Flagship Workbenches", title: "Head-to-Head Venture Comparator", sub: "Compare 2-3 startups with Dumbbell chart, 5-axis bars & IC Brief (.md)", href: prefix + "BCI_HEAD_TO_HEAD.html", badge: "COMPARE" },
    { group: "Flagship Workbenches", title: "Hospital CFO & Studio Capital Allocator", sub: "CMS per-case margin waterfall & 15-startup pooling simulator", href: prefix + "BCI_CAPITAL_HOSPITAL_ROI.html", badge: "ROI" },
    { group: "Flagship Workbenches", title: "FDA IDE / 510(k) & Trial Site Planner", sub: "14-document FDA gate, 6 foundry bottlenecks & NCT benchmarks", href: prefix + "BCI_FDA_TRIAL_PLANNER.html", badge: "FDA" },
    { group: "Flagship Workbenches", title: "Patent Design-Around & Science Radar", sub: "2x2 Patent Quadrant (27 families) & 30 verified papers", href: prefix + "BCI_PATENT_SCIENCE_RADAR.html", badge: "IP" },
    { group: "Flagship Workbenches", title: "M&A Exit & Strategic Acquirer Matchmaker", sub: "6 verified medtech buyers, 9 public/private comps & exit multiple modeler", href: prefix + "BCI_MA_EXIT_MATCHMAKER.html", badge: "EXITS" },
    { group: "Flagship Workbenches", title: "7-Layer BCI Startup Readiness Grader", sub: "Pitch your own BCI startup & get instant thermal, FDA, CMS & capital grades", href: prefix + "BCI_VENTURE_GRADER.html", badge: "GRADER" },
    { group: "Flagship Workbenches", title: "90-Day BCI Startup Launch Planner", sub: "Days 1-90 execution Gantt, foundry/IRB slippage stress-test & founder checklist", href: prefix + "BCI_90DAY_LAUNCH_PLANNER.html", badge: "LAUNCH" },
    { group: "Flagship Workbenches", title: "4-Law BCI Hardware Physics & Safety Benchtop", sub: "ISO 14708-3 heat, Shannon charge, 3T MRI SAR & biphasic pulse oscilloscope", href: prefix + "BCI_PHYSICS_SAFETY_BENCH.html", badge: "PHYSICS" },
    { group: "Flagship Workbenches", title: "Neural Decoder & 365-Day Chronic Drift Lab", sub: "Compare NDT3, HMM, RNN & Kalman decoders across 1 year of implant drift", href: prefix + "BCI_DECODER_DRIFT_LAB.html", badge: "DECODER" },
    { group: "Flagship Workbenches", title: "FDA 524B Cybersecurity & Neural Privacy Workbench", sub: "4-link RF/cloud attack surface, SBOM RTA gate & zero-trust telemetry overhead", href: prefix + "BCI_CYBER_PRIVACY_AUDITOR.html", badge: "SECURITY" },
    { group: "Flagship Workbenches", title: "Surgical OR, 5-Year Seal & Explant Safety", sub: "120-min OR time budget, Arrhenius 37 C survival curve & explant escrow", href: prefix + "BCI_CLINICAL_OR_LIFECYCLE.html", badge: "CLINICAL" },
    { group: "Flagship Workbenches", title: "15-Startup Executive Readiness Scorecard", sub: "Boardroom 15x7 HeatGrid matrix & 1-click Master Board Packet (.md)", href: prefix + "BCI_EXECUTIVE_SCORECARD.html", badge: "SCORECARD" },
    { group: "Flagship Workbenches", title: "CMOS Neural ASIC & AFE Floorplanner", sub: "180nm/65nm/28nm neural chip power, noise, RF bandwidth & 2D die floorplan", href: prefix + "BCI_ASIC_FLOORPLANNER.html", badge: "SILICON" },
    { group: "Flagship Workbenches", title: "CMS Reimbursement & Payer Coverage Lab", sub: "Medicare DRG/NTAP/TPT waterfall, ICER QALY cap & 9 verified CMS codes", href: prefix + "BCI_REIMBURSEMENT_PAYER.html", badge: "PAYER" },
    { group: "Course & Conference", title: "First-Principles BCI Master Course (8 Modules)", sub: "40 deep 5-Whys chains, 3 bespoke 2.5D illustrations & 8-question mastery check", href: prefix + "BCI_FIRST_PRINCIPLES_COURSE.html", badge: "COURSE" },
    { group: "Course & Conference", title: "First-Principles SOTA White Paper", sub: "Plain-English monograph covering 5 brain layers, 8 bedrock laws & 3-Wave strategy", href: prefix + "BCI_FIRST_PRINCIPLES_WHITEPAPER.html", badge: "MONOGRAPH" },
    { group: "Course & Conference", title: "Conference Big-Picture Keynote Deck (17 Slides)", sub: "Arrow-key Stage Mode, speaker notes & 2.5D architectural illustrations", href: prefix + "decks/conference-big-picture-deck.html", badge: "KEYNOTE" },
    { group: "Course & Conference", title: "All 18 BCI Concepts & All 38 Startups (5-Whys)", sub: "Complete first-principles encyclopedia covering every concept and all 38 ventures", href: prefix + "BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html", badge: "ALL 38" },
    { group: "Course & Conference", title: "Our Platform, Product & Solution Guide", sub: "Plain-English 4-step workflow, 80% shared core chart & who uses the platform", href: prefix + "BCI_PLATFORM_SOLUTION.html", badge: "PLATFORM" },
    { group: "Flagship Workbenches", title: "Live MCP Playground, Python SDK & SHA-256", sub: "Run 9 live JSON-RPC 2.0 MCP tools & inspect dataset checksums", href: prefix + "BCI_DEVELOPER_MCP_CONSOLE.html", badge: "MCP" },
    { group: "Flagship Workbenches", title: "4-Column Plain-English Knowledge Graph", sub: "62 nodes linking Problems, Solutions, Research SOTA & Patents", href: prefix + "BCI_KNOWLEDGE_GRAPH.html", badge: "GRAPH" },
    { group: "Publications & Directories", title: "15-Chapter Plain-English White Paper", sub: "Interactive 2.0 C thermal failure simulator & patient funnel", href: prefix + "BCI_ATLAS_WHITEPAPER.html", badge: "PAPER" },
    { group: "Publications & Directories", title: "19 Keynote Stage Decks", sub: "4 Master Decks + 15 Startup Deal Decks (arrow-key Stage Mode)", href: prefix + "decks/index.html", badge: "DECKS" },
    { group: "Publications & Directories", title: "38 Standalone Diligence Memos", sub: "Print-to-PDF 6-layer dossiers for 15 Ours + 23 Peers", href: prefix + "memos/index.html", badge: "MEMOS" },
    { group: "Publications & Directories", title: "15 Startup Business Playbooks", sub: "Problem, solution, pricing & hospital distribution channels", href: prefix + "BCI_STARTUP_PLAYBOOKS.html", badge: "PLAYBOOKS" },
    { group: "Publications & Directories", title: "Zero-Know-How Plain-English Glossary", sub: "Everyday definitions of every BCI, FDA & CMS billing term", href: prefix + "BCI_PLAIN_GLOSSARY.html", badge: "GLOSSARY" }
  ];

  var ACTIONS = [
    { group: "Quick Actions", title: "Toggle Warm Dark / Paper Light Theme", sub: "Switch between archival cream paper and warm espresso dark mode", action: "theme", badge: "THEME" },
    { group: "Quick Actions", title: "Print / Save Current Page as PDF", sub: "Opens browser print dialog with clean archival print styles", action: "print", badge: "PDF" }
  ];

  var style = document.createElement("style");
  style.textContent = [
    ".scmd-fab{position:fixed;right:18px;bottom:18px;z-index:90;display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:999px;background:#241c17;color:#f3ede2;border:1.5px solid #9a4a22;font-family:var(--font-mono,ui-monospace,monospace);font-size:12px;font-weight:600;cursor:pointer;box-shadow:0 6px 18px rgba(20,16,13,0.28);}",
    ".scmd-fab:hover{background:#3a2e26;border-color:#e3b98f;}",
    ".scmd-backdrop{position:fixed;inset:0;z-index:120;background:rgba(20,16,13,0.62);display:none;align-items:flex-start;justify-content:center;padding:72px 16px 24px;}",
    ".scmd-backdrop.is-open{display:flex;}",
    ".scmd-dialog{width:100%;max-width:640px;background:var(--paper,#fbf7f0);color:var(--ink,#2b2622);border:1.5px solid var(--line-strong,#8f7d69);border-top:4px solid #9a4a22;border-radius:8px;overflow:hidden;box-shadow:0 18px 44px rgba(20,16,13,0.38);display:flex;flex-direction:column;max-height:74vh;}",
    ".scmd-head{display:flex;align-items:center;gap:10px;padding:12px 16px;background:#241c17;color:#f3ede2;border-bottom:1px solid #5a4a3e;}",
    ".scmd-input{flex:1;background:transparent;border:0;outline:0;color:#f3ede2;font-family:var(--font-body,Georgia,serif);font-size:16px;}",
    ".scmd-input::placeholder{color:#b8a58e;}",
    ".scmd-kbd{font-family:var(--font-mono,monospace);font-size:11px;padding:2px 6px;border-radius:3px;border:1px solid #7a6858;color:#e3b98f;}",
    ".scmd-list{overflow-y:auto;padding:8px;display:flex;flex-direction:column;gap:4px;}",
    ".scmd-group{font-family:var(--font-label,system-ui,sans-serif);font-size:10.5px;font-weight:700;letter-spacing:0.07em;text-transform:uppercase;color:var(--muted,#5a5047);padding:8px 8px 3px;}",
    ".scmd-item{width:100%;text-align:left;padding:9px 11px;border-radius:5px;border:1px solid transparent;background:transparent;color:var(--ink,#2b2622);cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:10px;text-decoration:none;}",
    ".scmd-item:hover,.scmd-item.is-selected{background:var(--sand,#ece4d5);border-color:#9a4a22;}",
    ".scmd-item strong{display:block;font-family:var(--font-display,Georgia,serif);font-size:15px;color:var(--ink,#2b2622);}",
    ".scmd-item small{display:block;font-size:12.5px;color:var(--muted,#5a5047);}",
    ".scmd-badge{font-family:var(--font-mono,monospace);font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;background:#3a2e26;color:#f3ede2;white-space:nowrap;}",
    ".scmd-foot{display:flex;justify-content:space-between;align-items:center;padding:8px 14px;background:var(--sand,#ece4d5);border-top:1px solid var(--line,#d9cdba);font-family:var(--font-mono,monospace);font-size:11px;color:var(--muted,#5a5047);}",
    "@media print{.scmd-fab,.scmd-backdrop{display:none!important;}}"
  ].join("");
  document.head.appendChild(style);

  var fab = document.createElement("button");
  fab.type = "button";
  fab.className = "scmd-fab no-print";
  fab.id = "sense-cmdk-fab";
  fab.setAttribute("aria-label", "Open global quick jump palette (Ctrl+K)");
  fab.innerHTML = '<span>⌘K</span><span>Quick Jump</span>';
  document.body.appendChild(fab);

  var backdrop = document.createElement("div");
  backdrop.className = "scmd-backdrop no-print";
  backdrop.id = "sense-cmdk-modal";
  backdrop.setAttribute("role", "dialog");
  backdrop.setAttribute("aria-modal", "true");
  backdrop.setAttribute("aria-label", "Sense.Silicon Global Command Palette");
  backdrop.innerHTML =
    '<div class="scmd-dialog">'
    + '<div class="scmd-head">'
    + '<input id="sense-cmdk-input" class="scmd-input" type="search" placeholder="Jump to any hub, startup memo, deck, or action..." aria-label="Search hubs and startups" />'
    + '<span class="scmd-kbd">ESC</span>'
    + '</div>'
    + '<div id="sense-cmdk-list" class="scmd-list"></div>'
    + '<div class="scmd-foot"><span>&uarr;&darr; Navigate &middot; Enter Open</span><span>Sense.Silicon NeuroForge BCI OS</span></div>'
    + '</div>';
  document.body.appendChild(backdrop);

  var inputEl = document.getElementById("sense-cmdk-input");
  var listEl = document.getElementById("sense-cmdk-list");
  var startupItems = [], filtered = [], activeIdx = 0;

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function loadStartupsOnce() {
    if (startupItems.length) return;
    fetch(prefix + "atlas_data/startups.json")
      .then(function (r) { return r.ok ? r.json() : fetch("/atlas_data/startups.json").then(function (r2) { return r2.json(); }); })
      .then(function (doc) {
        (doc.startups || []).forEach(function (s) {
          startupItems.push({
            group: "38 Startups · Diligence Memos",
            title: s.name + " — Diligence Memo",
            sub: s.modality_label + " · " + s.regulatory_pathway,
            href: prefix + "memos/" + encodeURIComponent(s.id) + ".html",
            badge: s.cohort === "ours" ? "OUR 15" : "PEER"
          });
          if (s.cohort === "ours") {
            startupItems.push({
              group: "15 Startups · Keynote Decks",
              title: s.name + " — Keynote Stage Deck",
              sub: "8-slide plain-English investor & hospital deck",
              href: prefix + "decks/" + encodeURIComponent(s.id) + ".html",
              badge: "DECK"
            });
          }
        });
        if (backdrop.classList.contains("is-open")) renderList();
      })
      .catch(function () {});
  }

  function runItem(it) {
    closeModal();
    if (it.action === "theme") {
      var next = document.documentElement.getAttribute("data-theme") === "research-dark" ? "research-light" : "research-dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem("sd_theme", next); } catch (_) {}
      return;
    }
    if (it.action === "print") {
      window.print();
      return;
    }
    if (it.href) window.location.href = it.href;
  }

  function renderList() {
    var q = (inputEl.value || "").trim().toLowerCase();
    var pool = HUBS.concat(startupItems, ACTIONS);
    filtered = pool.filter(function (it) {
      if (!q) return it.group === "Flagship Workbenches" || it.group === "Quick Actions";
      return (it.title + " " + it.sub + " " + it.badge).toLowerCase().indexOf(q) !== -1;
    }).slice(0, 14);
    activeIdx = Math.min(activeIdx, Math.max(0, filtered.length - 1));

    var lastGroup = "";
    listEl.innerHTML = filtered.map(function (it, i) {
      var gHtml = it.group !== lastGroup ? '<div class="scmd-group">' + esc(it.group) + '</div>' : '';
      lastGroup = it.group;
      return gHtml + '<button type="button" class="scmd-item' + (i === activeIdx ? ' is-selected' : '') + '" data-scmd-idx="' + i + '">'
        + '<div><strong>' + esc(it.title) + '</strong><small>' + esc(it.sub) + '</small></div>'
        + '<span class="scmd-badge">' + esc(it.badge) + '</span></button>';
    }).join("") || '<div style="padding:18px;text-align:center;color:var(--muted);font-size:14px;">No matching hubs or startups.</div>';

    listEl.querySelectorAll("[data-scmd-idx]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var idx = Number(btn.getAttribute("data-scmd-idx"));
        if (filtered[idx]) runItem(filtered[idx]);
      });
    });
  }

  function openModal() {
    loadStartupsOnce();
    backdrop.classList.add("is-open");
    inputEl.value = "";
    activeIdx = 0;
    renderList();
    setTimeout(function () { inputEl.focus(); }, 20);
  }
  function closeModal() {
    backdrop.classList.remove("is-open");
  }

  fab.addEventListener("click", openModal);
  backdrop.addEventListener("click", function (e) { if (e.target === backdrop) closeModal(); });
  inputEl.addEventListener("input", function () { activeIdx = 0; renderList(); });

  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      // Let Atlas's own local Ctrl+K stand if present on BCI_INTELLIGENCE_ATLAS.html
      if (document.getElementById("cmdk-open-btn")) return;
      e.preventDefault();
      if (backdrop.classList.contains("is-open")) closeModal(); else openModal();
      return;
    }
    if (!backdrop.classList.contains("is-open")) return;
    if (e.key === "Escape") { e.preventDefault(); closeModal(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); activeIdx = Math.min(filtered.length - 1, activeIdx + 1); renderList(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); activeIdx = Math.max(0, activeIdx - 1); renderList(); }
    else if (e.key === "Enter" && filtered[activeIdx]) { e.preventDefault(); runItem(filtered[activeIdx]); }
  });
})();
