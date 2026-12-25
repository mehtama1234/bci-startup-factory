/* Signal Desk UI Workbench Runtime (zero-CDN, pure DOM APIs, WCAG 2.1 AA)
   Provides:
   1. Slide-over Evidence Drawer: sfOpenDrawer(opts) / sfCloseDrawer()
   2. Command Palette (Ctrl+K / Cmd+K): quick navigation to /, /app, /deck, /whitepaper, /security, /pilot
   3. Pure DOM SVG horizontal bar & roofline comparison chart renderer: sfRenderBarChart(container, items, options)
*/
(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  function announce(msg, assertive = false) {
    if (window.FactoryKit && typeof window.FactoryKit.announce === "function") {
      window.FactoryKit.announce(msg, assertive);
      return;
    }
    const el = document.getElementById(assertive ? "sf-live-assertive" : "sf-live-polite");
    if (el) el.textContent = msg;
  }

  /* ------------------------------------------------------------------ */
  /* 1. Accessible Slide-Over Evidence Drawer                           */
  /* ------------------------------------------------------------------ */
  let drawerState = {
    initialized: false,
    backdrop: null,
    panel: null,
    badgeEl: null,
    titleEl: null,
    subtitleEl: null,
    bodyEl: null,
    closeBtn: null,
    lastFocused: null,
  };

  function ensureDrawer() {
    if (drawerState.initialized) return drawerState;

    const backdrop = document.createElement("div");
    backdrop.id = "sf-drawer-backdrop";
    backdrop.className = "sf-drawer-backdrop";
    backdrop.setAttribute("aria-hidden", "true");

    const panel = document.createElement("aside");
    panel.id = "sf-evidence-drawer";
    panel.className = "sf-drawer";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "true");
    panel.setAttribute("aria-labelledby", "sf-drawer-title");
    panel.setAttribute("aria-hidden", "true");
    panel.tabIndex = -1;

    const header = document.createElement("div");
    header.className = "sf-drawer-header";

    const headText = document.createElement("div");
    const badgeEl = document.createElement("span");
    badgeEl.className = "sd-tier-badge sd-tier-badge--verified";
    badgeEl.textContent = "Verified Architecture";

    const titleEl = document.createElement("h2");
    titleEl.id = "sf-drawer-title";
    titleEl.className = "sf-drawer-title";
    titleEl.textContent = "Evidence Inspector";

    const subtitleEl = document.createElement("p");
    subtitleEl.className = "sf-drawer-subtitle";

    headText.appendChild(badgeEl);
    headText.appendChild(titleEl);
    headText.appendChild(subtitleEl);

    const closeBtn = document.createElement("button");
    closeBtn.id = "sf-drawer-close";
    closeBtn.type = "button";
    closeBtn.className = "sf-btn";
    closeBtn.setAttribute("aria-label", "Close evidence drawer");
    closeBtn.textContent = "Close";
    closeBtn.addEventListener("click", sfCloseDrawer);

    header.appendChild(headText);
    header.appendChild(closeBtn);

    const bodyEl = document.createElement("div");
    bodyEl.className = "sf-drawer-body";

    panel.appendChild(header);
    panel.appendChild(bodyEl);

    backdrop.addEventListener("click", sfCloseDrawer);
    document.body.appendChild(backdrop);
    document.body.appendChild(panel);

    drawerState = {
      initialized: true,
      backdrop,
      panel,
      badgeEl,
      titleEl,
      subtitleEl,
      bodyEl,
      closeBtn,
      lastFocused: null,
    };
    return drawerState;
  }

  function sfOpenDrawer(opts = {}) {
    const st = ensureDrawer();
    st.lastFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;

    const tier = String(opts.tier || "verified").toLowerCase();
    st.badgeEl.className = "sd-tier-badge";
    if (tier === "fixture" || tier === "benchmark") {
      st.badgeEl.classList.add("sd-tier-badge--fixture");
    } else if (tier === "hypothesis" || tier === "pilot") {
      st.badgeEl.classList.add("sd-tier-badge--hypothesis");
    } else {
      st.badgeEl.classList.add("sd-tier-badge--verified");
    }
    st.badgeEl.textContent = opts.badge || "Verified Architecture";
    st.titleEl.textContent = opts.title || "Evidence Provenance";
    st.subtitleEl.textContent = opts.subtitle || "";
    st.subtitleEl.style.display = opts.subtitle ? "block" : "none";

    const children = [];
    if (opts.summary) {
      const sec = document.createElement("section");
      sec.className = "sf-drawer-section";
      const lbl = document.createElement("p");
      lbl.className = "sf-drawer-section-label";
      lbl.textContent = "Technical Summary";
      const p = document.createElement("p");
      p.style.margin = "0";
      p.style.fontSize = "14px";
      p.style.lineHeight = "1.55";
      p.textContent = String(opts.summary);
      sec.appendChild(lbl);
      sec.appendChild(p);
      children.push(sec);
    }

    if (Array.isArray(opts.metrics) && opts.metrics.length > 0) {
      const sec = document.createElement("section");
      sec.className = "sf-drawer-section";
      const lbl = document.createElement("p");
      lbl.className = "sf-drawer-section-label";
      lbl.textContent = "Verified Parameters & Artifacts";
      const ul = document.createElement("ul");
      ul.className = "sf-drawer-kv-list";
      opts.metrics.forEach((m) => {
        const li = document.createElement("li");
        li.className = "sf-drawer-kv-item";
        const k = document.createElement("span");
        k.className = "sf-drawer-kv-key";
        k.textContent = String(m.label || "");
        const v = document.createElement("span");
        v.className = "sf-drawer-kv-val";
        v.textContent = String(m.value || "");
        li.appendChild(k);
        li.appendChild(v);
        ul.appendChild(li);
      });
      sec.appendChild(lbl);
      sec.appendChild(ul);
      children.push(sec);
    }

    if (Array.isArray(opts.items) && opts.items.length > 0) {
      const sec = document.createElement("section");
      sec.className = "sf-drawer-section";
      const lbl = document.createElement("p");
      lbl.className = "sf-drawer-section-label";
      lbl.textContent = opts.itemsHeading || "Invariants & Source References";
      const ul = document.createElement("ul");
      ul.style.margin = "0";
      ul.style.paddingLeft = "18px";
      ul.style.fontSize = "13.5px";
      ul.style.lineHeight = "1.55";
      opts.items.forEach((txt) => {
        const li = document.createElement("li");
        li.style.marginBottom = "6px";
        li.textContent = String(txt);
        ul.appendChild(li);
      });
      sec.appendChild(lbl);
      sec.appendChild(ul);
      children.push(sec);
    }

    if (opts.chart && Array.isArray(opts.chart.items)) {
      const chartHost = document.createElement("div");
      sfRenderBarChart(chartHost, opts.chart.items, opts.chart.options || {});
      children.push(chartHost);
    }

    st.bodyEl.replaceChildren(...children);
    st.backdrop.classList.add("is-open");
    st.backdrop.setAttribute("aria-hidden", "false");
    st.panel.classList.add("is-open");
    st.panel.setAttribute("aria-hidden", "false");
    st.closeBtn.focus();
    announce(`Opened evidence drawer: ${st.titleEl.textContent}`);
  }

  function sfCloseDrawer() {
    if (!drawerState.initialized || !drawerState.panel.classList.contains("is-open")) return;
    drawerState.backdrop.classList.remove("is-open");
    drawerState.backdrop.setAttribute("aria-hidden", "true");
    drawerState.panel.classList.remove("is-open");
    drawerState.panel.setAttribute("aria-hidden", "true");
    if (drawerState.lastFocused && typeof drawerState.lastFocused.focus === "function") {
      drawerState.lastFocused.focus();
    }
    announce("Closed evidence drawer");
  }

  /* ------------------------------------------------------------------ */
  /* 2. Command Palette (Ctrl+K / Cmd+K)                                */
  /* ------------------------------------------------------------------ */
  const DEFAULT_COMMANDS = [
    { label: "Overview & Interactive Estimator", path: "/", category: "Navigate" },
    { label: "Live Operations Console", path: "/app", category: "Navigate" },
    { label: "10-Slide Executive Deck", path: "/deck", category: "Navigate" },
    { label: "Technical Architecture Whitepaper", path: "/whitepaper", category: "Navigate" },
    { label: "1-Page Plain-English Overview", path: "/one-pager", category: "Navigate" },
    { label: "Security & Compliance Posture", path: "/security", category: "Navigate" },
    { label: "Design-Partner 30-Day Pilot", path: "/pilot", category: "Navigate" },
  ];

  let cmdState = {
    initialized: false,
    backdrop: null,
    input: null,
    list: null,
    filtered: [],
    selectedIdx: 0,
    lastFocused: null,
  };

  function collectCommands() {
    const cmds = DEFAULT_COMMANDS.map((c) => Object.assign({}, c));
    const tocLinks = document.querySelectorAll(".wp-toc a[href^='#']");
    tocLinks.forEach((a) => {
      const href = a.getAttribute("href");
      const text = (a.textContent || "").trim();
      if (href && text) {
        cmds.push({ label: `Section: ${text}`, path: href, category: "Jump" });
      }
    });
    return cmds;
  }

  function renderCmdOptions() {
    if (!cmdState.initialized) return;
    const q = (cmdState.input.value || "").trim().toLowerCase();
    const all = collectCommands();
    cmdState.filtered = q
      ? all.filter((c) => c.label.toLowerCase().includes(q) || c.path.toLowerCase().includes(q))
      : all;

    if (cmdState.selectedIdx >= cmdState.filtered.length) {
      cmdState.selectedIdx = Math.max(0, cmdState.filtered.length - 1);
    }

    const nodes = [];
    if (cmdState.filtered.length === 0) {
      const empty = document.createElement("li");
      empty.style.padding = "12px";
      empty.style.fontSize = "13px";
      empty.style.color = "var(--sd-muted)";
      empty.textContent = "No matching routes or sections.";
      nodes.push(empty);
    } else {
      cmdState.filtered.forEach((item, idx) => {
        const li = document.createElement("li");
        li.setAttribute("role", "presentation");
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "sf-cmd-option";
        btn.setAttribute("role", "option");
        btn.setAttribute("aria-selected", idx === cmdState.selectedIdx ? "true" : "false");

        const lbl = document.createElement("span");
        lbl.textContent = item.label;

        const pathSpan = document.createElement("span");
        pathSpan.className = "sf-cmd-path";
        pathSpan.textContent = item.path;

        btn.appendChild(lbl);
        btn.appendChild(pathSpan);
        btn.addEventListener("click", () => executeCommand(item));
        li.appendChild(btn);
        nodes.push(li);
      });
    }
    cmdState.list.replaceChildren(...nodes);
  }

  function executeCommand(item) {
    closeCommandPalette();
    if (!item || !item.path) return;
    if (item.path.startsWith("#")) {
      const target = document.querySelector(item.path);
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
        announce(`Jumped to ${item.label}`);
      }
      return;
    }
    window.location.assign(item.path);
  }

  function ensureCommandPalette() {
    if (cmdState.initialized) return cmdState;

    const backdrop = document.createElement("div");
    backdrop.id = "sf-cmd-backdrop";
    backdrop.className = "sf-cmd-backdrop";
    backdrop.setAttribute("aria-hidden", "true");

    const dialog = document.createElement("div");
    dialog.id = "sf-cmd-palette";
    dialog.className = "sf-cmd-dialog";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-label", "Quick navigation command palette");

    const searchRow = document.createElement("div");
    searchRow.className = "sf-cmd-search-row";

    const lbl = document.createElement("label");
    lbl.className = "sr-only";
    lbl.setAttribute("for", "sf-cmd-input");
    lbl.textContent = "Search routes and sections";

    const input = document.createElement("input");
    input.id = "sf-cmd-input";
    input.type = "text";
    input.className = "sf-cmd-input";
    input.placeholder = "Jump to /, /app, /deck, /whitepaper, /security, /pilot...";
    input.setAttribute("autocomplete", "off");

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "sf-btn";
    closeBtn.textContent = "Esc";
    closeBtn.setAttribute("aria-label", "Close command palette");
    closeBtn.addEventListener("click", closeCommandPalette);

    searchRow.appendChild(lbl);
    searchRow.appendChild(input);
    searchRow.appendChild(closeBtn);

    const list = document.createElement("ul");
    list.id = "sf-cmd-list";
    list.className = "sf-cmd-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "Navigation targets");

    const footer = document.createElement("div");
    footer.className = "sf-cmd-footer";
    const hintLeft = document.createElement("span");
    hintLeft.textContent = "Up/Down to select · Enter to open";
    const hintRight = document.createElement("span");
    hintRight.className = "tnum";
    hintRight.textContent = "Ctrl+K / Cmd+K";
    footer.appendChild(hintLeft);
    footer.appendChild(hintRight);

    dialog.appendChild(searchRow);
    dialog.appendChild(list);
    dialog.appendChild(footer);
    backdrop.appendChild(dialog);

    backdrop.addEventListener("click", (ev) => {
      if (ev.target === backdrop) closeCommandPalette();
    });

    input.addEventListener("input", () => {
      cmdState.selectedIdx = 0;
      renderCmdOptions();
    });

    input.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowDown") {
        ev.preventDefault();
        if (cmdState.filtered.length > 0) {
          cmdState.selectedIdx = (cmdState.selectedIdx + 1) % cmdState.filtered.length;
          renderCmdOptions();
        }
      } else if (ev.key === "ArrowUp") {
        ev.preventDefault();
        if (cmdState.filtered.length > 0) {
          cmdState.selectedIdx =
            (cmdState.selectedIdx - 1 + cmdState.filtered.length) % cmdState.filtered.length;
          renderCmdOptions();
        }
      } else if (ev.key === "Enter") {
        ev.preventDefault();
        const chosen = cmdState.filtered[cmdState.selectedIdx];
        if (chosen) executeCommand(chosen);
      } else if (ev.key === "Escape") {
        ev.preventDefault();
        closeCommandPalette();
      }
    });

    document.body.appendChild(backdrop);
    cmdState = {
      initialized: true,
      backdrop,
      input,
      list,
      filtered: [],
      selectedIdx: 0,
      lastFocused: null,
    };
    return cmdState;
  }

  function openCommandPalette() {
    const st = ensureCommandPalette();
    st.lastFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    st.input.value = "";
    st.selectedIdx = 0;
    renderCmdOptions();
    st.backdrop.classList.add("is-open");
    st.backdrop.setAttribute("aria-hidden", "false");
    st.input.focus();
    announce("Command palette opened");
  }

  function closeCommandPalette() {
    if (!cmdState.initialized || !cmdState.backdrop.classList.contains("is-open")) return;
    cmdState.backdrop.classList.remove("is-open");
    cmdState.backdrop.setAttribute("aria-hidden", "true");
    if (cmdState.lastFocused && typeof cmdState.lastFocused.focus === "function") {
      cmdState.lastFocused.focus();
    }
    announce("Command palette closed");
  }

  /* ------------------------------------------------------------------ */
  /* 3. Pure DOM SVG Horizontal Bar & Roofline Comparison Renderer      */
  /* ------------------------------------------------------------------ */
  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs).forEach((k) => {
      el.setAttribute(k, String(attrs[k]));
    });
    return el;
  }

  function sfRenderBarChart(container, items, options = {}) {
    const target =
      typeof container === "string" ? document.querySelector(container) : container;
    if (!target) return;

    const list = Array.isArray(items) ? items : [];
    const card = document.createElement("div");
    card.className = "sf-chart-card";

    if (options.title || options.subtitle) {
      const head = document.createElement("div");
      head.className = "sf-chart-head";
      if (options.title) {
        const h = document.createElement("p");
        h.className = "sf-chart-title";
        h.textContent = String(options.title);
        head.appendChild(h);
      }
      if (options.subtitle) {
        const sub = document.createElement("p");
        sub.className = "sf-chart-subtitle";
        sub.textContent = String(options.subtitle);
        head.appendChild(sub);
      }
      card.appendChild(head);
    }

    const width = 640;
    const padL = 178;
    const padR = 94;
    const padT = options.ridgePoint != null ? 28 : 14;
    const padB = 22;
    const rowH = 34;
    const barH = 18;
    const height = Math.max(88, padT + list.length * rowH + padB);
    const plotW = width - padL - padR;

    const rawMax = Number(options.maxValue || 0);
    const itemMax = list.reduce((acc, it) => Math.max(acc, Number(it.value || 0), Number(it.max || 0)), 0);
    const ridgeVal = options.ridgePoint != null ? Number(options.ridgePoint) : 0;
    const maxVal = Math.max(1e-6, rawMax || Math.max(itemMax, ridgeVal) * 1.12);

    const svg = svgEl("svg", {
      class: "sf-chart-svg",
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": options.ariaLabel || options.title || "Quantitative bar comparison chart",
    });

    // Subtle vertical gridlines (0%, 25%, 50%, 75%, 100%)
    [0, 0.25, 0.5, 0.75, 1].forEach((frac) => {
      const gx = padL + plotW * frac;
      svg.appendChild(
        svgEl("line", {
          x1: gx.toFixed(1),
          y1: padT - 4,
          x2: gx.toFixed(1),
          y2: height - padB,
          stroke: "var(--sd-line, #d9cdba)",
          "stroke-width": frac === 0 ? "1.2" : "0.8",
          "stroke-dasharray": frac === 0 ? "none" : "3 3",
        })
      );
    });

    const palette = [
      "var(--sd-cat-2, #9a4a22)",
      "var(--sd-cat-3, #5a4b41)",
      "var(--sd-cat-1, #3a2e26)",
      "var(--sd-cat-4, #8f7d69)",
      "var(--sd-cat-5, #7b4e1d)",
    ];

    list.forEach((item, idx) => {
      const val = Math.max(0, Number(item.value || 0));
      const y = padT + idx * rowH;
      const barY = y + (rowH - barH) / 2;
      const barW = Math.max(2, Math.min(plotW, (val / maxVal) * plotW));
      const fill = item.color || palette[idx % palette.length];

      // Label
      const labelText = svgEl("text", {
        x: padL - 10,
        y: barY + barH / 2 + 4,
        "text-anchor": "end",
        fill: "var(--sd-ink, #2b2622)",
        "font-size": "12",
        "font-weight": "600",
      });
      const rawLabel = String(item.label || `Item ${idx + 1}`);
      labelText.textContent = rawLabel.length > 26 ? rawLabel.slice(0, 25) + "…" : rawLabel;
      svg.appendChild(labelText);

      // Track
      svg.appendChild(
        svgEl("rect", {
          x: padL,
          y: barY,
          width: plotW,
          height: barH,
          rx: 4,
          fill: "var(--sd-sand, #ece4d5)",
          opacity: "0.7",
        })
      );

      // Bar
      svg.appendChild(
        svgEl("rect", {
          x: padL,
          y: barY,
          width: barW.toFixed(1),
          height: barH,
          rx: 4,
          fill,
        })
      );

      // Value readout
      const valLabel = svgEl("text", {
        x: padL + plotW + 8,
        y: barY + barH / 2 + 4,
        "text-anchor": "start",
        fill: "var(--sd-ink, #2b2622)",
        "font-size": "12",
        "font-family": "var(--font-mono)",
        "font-weight": "700",
      });
      const unitStr = item.unit || options.unit || "";
      valLabel.textContent =
        item.formattedValue != null
          ? String(item.formattedValue)
          : `${val.toLocaleString("en-US", { maximumFractionDigits: 2 })}${unitStr ? " " + unitStr : ""}`;
      svg.appendChild(valLabel);
    });

    // Optional Roofline / Policy Threshold line
    if (options.ridgePoint != null && !Number.isNaN(Number(options.ridgePoint))) {
      const rp = Math.max(0, Math.min(maxVal, Number(options.ridgePoint)));
      const rx = padL + (rp / maxVal) * plotW;
      svg.appendChild(
        svgEl("line", {
          x1: rx.toFixed(1),
          y1: padT - 8,
          x2: rx.toFixed(1),
          y2: height - padB + 4,
          stroke: "var(--danger, #7c2d23)",
          "stroke-width": "2",
          "stroke-dasharray": "5 3",
        })
      );
      const rTxt = svgEl("text", {
        x: Math.min(width - 10, Math.max(padL + 4, rx)).toFixed(1),
        y: 14,
        "text-anchor": rx > width - 120 ? "end" : "middle",
        fill: "var(--danger, #7c2d23)",
        "font-size": "11",
        "font-family": "var(--font-mono)",
        "font-weight": "700",
      });
      rTxt.textContent = options.ridgeLabel || `Threshold (${rp})`;
      svg.appendChild(rTxt);
    }

    card.appendChild(svg);

    if (options.footnote) {
      const fn = document.createElement("p");
      fn.style.margin = "8px 0 0 0";
      fn.style.fontSize = "12px";
      fn.style.color = "var(--sd-muted)";
      fn.textContent = String(options.footnote);
      card.appendChild(fn);
    }

    target.replaceChildren(card);
  }

  /* ------------------------------------------------------------------ */
  /* Global Keybindings & Declarative Button Triggers                   */
  /* ------------------------------------------------------------------ */
  document.addEventListener("keydown", (ev) => {
    const key = (ev.key || "").toLowerCase();
    if ((ev.ctrlKey || ev.metaKey) && key === "k") {
      ev.preventDefault();
      if (cmdState.initialized && cmdState.backdrop.classList.contains("is-open")) {
        closeCommandPalette();
      } else {
        openCommandPalette();
      }
      return;
    }
    if (ev.key === "Escape") {
      if (cmdState.initialized && cmdState.backdrop.classList.contains("is-open")) {
        closeCommandPalette();
      } else if (drawerState.initialized && drawerState.panel.classList.contains("is-open")) {
        sfCloseDrawer();
      }
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-sf-cmd-open]").forEach((btn) => {
      btn.addEventListener("click", openCommandPalette);
    });
  });

  window.sfOpenDrawer = sfOpenDrawer;
  window.sfCloseDrawer = sfCloseDrawer;
  window.sfOpenCommandPalette = openCommandPalette;
  window.sfRenderBarChart = sfRenderBarChart;
  window.SignalDeskWorkbench = {
    openDrawer: sfOpenDrawer,
    closeDrawer: sfCloseDrawer,
    openCommandPalette,
    closeCommandPalette,
    renderBarChart: sfRenderBarChart,
  };
})();
