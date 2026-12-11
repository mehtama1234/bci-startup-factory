/* Reusable Archival Visual Scientific Instrument Widgets for Signal Desk / UX-Kit.
 * Palette: Warm paper (#faf6ef), warm sand (#f0e8dc), deep espresso ink (#2b2622),
 * muted graphite (#6d655b), hairline (#d8d0c3), rust accent (#9a4a22), hatched refused/escalated zones.
 * Strict rules: DOM-only SVG creation, zero green, zero blue, zero light-rust washes.
 */
window.ScienceWidgets = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  function svgEl(tag, attrs = {}, text = null) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    }
    if (text !== null && text !== undefined) node.textContent = String(text);
    return node;
  }

  function clearNode(el) {
    while (el && el.firstChild) el.removeChild(el.firstChild);
  }

  function resolve(target) {
    if (!target) return null;
    if (typeof target === "string") return document.getElementById(target);
    return target instanceof Element ? target : null;
  }

  function addHatch(svg, id) {
    const defs = svgEl("defs");
    const pat = svgEl("pattern", {
      id,
      width: 6,
      height: 6,
      patternUnits: "userSpaceOnUse",
      patternTransform: "rotate(45)",
    });
    pat.appendChild(svgEl("rect", { width: 6, height: 6, fill: "#f0e8dc" }));
    pat.appendChild(svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#2b2622", "stroke-width": 1.1, opacity: 0.55 }));
    defs.appendChild(pat);
    svg.appendChild(defs);
  }

  /* 1. Formal Proof / Interval Subgoal & Counterexample Tree SVG */
  function renderProofTreeSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const passed = Boolean(data.passed);
    const unitOk = data.unit_match !== false;
    const rangeOk = data.range_contained !== false;
    const leanRan = Boolean(data.lean4_executed);

    const svg = svgEl("svg", {
      viewBox: "0 0 640 210",
      role: "img",
      "aria-label": "Formal unit and range verification tree",
      style: "width:100%;max-width:640px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-proof-hatch");

    const drawNode = (x, y, w, h, title, sub, ok, dark) => {
      svg.appendChild(
        svgEl("rect", {
          x,
          y,
          width: w,
          height: h,
          rx: 7,
          fill: dark ? "#2b2622" : ok ? "#fffdf9" : "url(#sw-proof-hatch)",
          stroke: "#2b2622",
          "stroke-width": ok ? 1.5 : 1.4,
          "stroke-dasharray": ok ? null : "5 3",
        })
      );
      svg.appendChild(
        svgEl("text", { x: x + w / 2, y: y + 21, "text-anchor": "middle", fill: dark ? "#faf6ef" : "#2b2622", "font-size": 12, "font-weight": 700, "font-family": "Georgia,serif" }, title)
      );
      svg.appendChild(
        svgEl("text", { x: x + w / 2, y: y + 38, "text-anchor": "middle", fill: dark ? "#d8d0c3" : "#6d655b", "font-size": 10, "font-family": "ui-monospace,monospace" }, sub)
      );
    };

    drawNode(200, 16, 240, 50, "Formal Contract Goal", leanRan ? "Lean 4 Kernel" : "Exact Fraction Fallback", passed, true);
    svg.appendChild(svgEl("line", { x1: 260, y1: 66, x2: 120, y2: 112, stroke: "#2b2622", "stroke-width": 1.6 }));
    svg.appendChild(svgEl("line", { x1: 320, y1: 66, x2: 320, y2: 112, stroke: "#2b2622", "stroke-width": 1.6 }));
    svg.appendChild(svgEl("line", { x1: 380, y1: 66, x2: 520, y2: 112, stroke: "#2b2622", "stroke-width": 1.6 }));

    drawNode(24, 112, 186, 52, "1. Unit Match", unitOk ? "PASS · Units Match" : "FAIL · Unit Mismatch", unitOk, false);
    drawNode(227, 112, 186, 52, "2. Range Contained", rangeOk ? "PASS · Inside Bounds" : "FAIL · Counterexample", rangeOk, false);
    drawNode(430, 112, 186, 52, "3. Kernel Status", leanRan ? "Lean 4 Ran" : "No Lean Binary (Honest)", true, false);

    const driftTxt = data.max_relative_drift != null ? ` · Drift ${(Number(data.max_relative_drift) * 100).toFixed(2)}%` : "";
    const footText = passed
      ? `VERIFIED BY EXACT FRACTION MATH · NO LEAN 4 BINARY INSTALLED${driftTxt}`
      : `STOPPED · ${data.counterexample?.reason || "UNIT OR RANGE VIOLATION"}${driftTxt}`;
    svg.appendChild(svgEl("text", { x: 320, y: 192, "text-anchor": "middle", fill: "#6d655b", "font-size": 10, "font-family": "ui-monospace,monospace" }, footText.slice(0, 86)));
    box.appendChild(svg);
    return svg;
  }

  /* 2. SPR / BLI Association-Dissociation Binding Kinetics Sensorgram SVG */
  function renderKineticsCurveSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const times = Array.isArray(data.times_s) && data.times_s.length ? data.times_s.map(Number) : [0, 20, 40, 60, 80, 100, 120, 140];
    const resps = Array.isArray(data.responses_ru) && data.responses_ru.length ? data.responses_ru.map(Number) : [0, 18, 31, 40, 46, 42, 38, 34];
    const tDis = Number(data.dissociation_start_s ?? 80);
    const W = 520, H = 195, pl = 44, pr = 18, pt = 20, pb = 32;
    const maxT = Math.max(...times, 1);
    const maxR = Math.max(...resps, 1) * 1.15;
    const sx = (t) => pl + (t / maxT) * (W - pl - pr);
    const sy = (r) => H - pb - (r / maxR) * (H - pt - pb);

    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "SPR binding kinetics association and dissociation curve",
      style: "width:100%;max-width:520px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    svg.appendChild(svgEl("line", { x1: pl, y1: H - pb, x2: W - pr, y2: H - pb, stroke: "#6d655b", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: pl, y1: pt, x2: pl, y2: H - pb, stroke: "#6d655b", "stroke-width": 1.1 }));
    const xd = sx(tDis);
    svg.appendChild(svgEl("line", { x1: xd.toFixed(1), y1: pt, x2: xd.toFixed(1), y2: H - pb, stroke: "#9a4a22", "stroke-width": 1.2, "stroke-dasharray": "4 3" }));
    svg.appendChild(svgEl("text", { x: Math.min(W - 110, xd + 5).toFixed(1), y: pt + 11, fill: "#9a4a22", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `Dissociation (${tDis}s)`));

    const pts = times.map((t, i) => `${sx(t).toFixed(1)},${sy(resps[i] ?? 0).toFixed(1)}`).join(" ");
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: "#2b2622", "stroke-width": 2.2 }));
    times.forEach((t, i) => {
      svg.appendChild(svgEl("circle", { cx: sx(t).toFixed(1), cy: sy(resps[i] ?? 0).toFixed(1), r: 3.3, fill: "#faf6ef", stroke: "#2b2622", "stroke-width": 1.7 }));
    });
    const kdTxt = data.sequence_valid === false
      ? "SEQUENCE INVALID · BLOCKED"
      : (data.kd_nm != null ? `KD = ${Number(data.kd_nm).toFixed(2)} nM · R2 = ${Number(data.r_squared ?? 0).toFixed(3)}` : "1:1 Binding Sensorgram");
    svg.appendChild(svgEl("text", { x: W / 2, y: H - 7, "text-anchor": "middle", fill: "#6d655b", "font-size": 10, "font-family": "ui-monospace,monospace" }, `Time (s) · ${kdTxt}`));
    box.appendChild(svg);
    return svg;
  }

  /* 3. Medicinal Chemistry IC50 Hill / Michaelis-Menten Dose-Response Curve SVG */
  function renderMedChemCurveSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const precursorOk = data.precursor_allowed !== false;
    const mode = String(data.mode || "ic50").toLowerCase();
    const xsRaw = Array.isArray(data.x_values) && data.x_values.length ? data.x_values.map(Number) : [0.1, 1, 5, 20, 100, 500, 2500];
    const ysRaw = Array.isArray(data.y_values) && data.y_values.length ? data.y_values.map(Number) : [98, 94, 82, 52, 22, 8, 3];
    const W = 540, H = 195, pl = 48, pr = 20, pt = 26, pb = 34;

    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Dose-response and precursor safety curve",
      style: "width:100%;max-width:540px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-medchem-hatch");

    if (!precursorOk) {
      svg.appendChild(svgEl("rect", { x: 18, y: 18, width: W - 36, height: H - 36, rx: 8, fill: "url(#sw-medchem-hatch)", stroke: "#2b2622", "stroke-width": 1.5, "stroke-dasharray": "5 3" }));
      svg.appendChild(svgEl("text", { x: W / 2, y: 88, "text-anchor": "middle", fill: "#9a4a22", "font-size": 12, "font-weight": 700, "font-family": "ui-monospace,monospace" }, "BLOCKED FAIL-CLOSED · PRECURSOR OR SMILES REJECTED"));
      svg.appendChild(svgEl("text", { x: W / 2, y: 112, "text-anchor": "middle", fill: "#2b2622", "font-size": 11, "font-family": "Georgia,serif" }, String(data.smiles || "No curve fitted for restricted or invalid input").slice(0, 60)));
      box.appendChild(svg);
      return svg;
    }

    const logXs = xsRaw.map((x) => Math.log10(Math.max(x, 1e-4)));
    const minX = Math.min(...logXs);
    const maxX = Math.max(...logXs, minX + 1);
    const minY = Math.min(0, ...ysRaw);
    const maxY = Math.max(100, ...ysRaw) * 1.05;
    const sx = (lx) => pl + ((lx - minX) / Math.max(maxX - minX, 1e-6)) * (W - pl - pr);
    const sy = (y) => H - pb - ((y - minY) / Math.max(maxY - minY, 1e-6)) * (H - pt - pb);

    svg.appendChild(svgEl("line", { x1: pl, y1: H - pb, x2: W - pr, y2: H - pb, stroke: "#6d655b", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: pl, y1: pt, x2: pl, y2: H - pb, stroke: "#6d655b", "stroke-width": 1.1 }));

    const pts = logXs.map((lx, i) => `${sx(lx).toFixed(1)},${sy(ysRaw[i] ?? 0).toFixed(1)}`).join(" ");
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: "#2b2622", "stroke-width": 2.2 }));
    logXs.forEach((lx, i) => {
      svg.appendChild(svgEl("circle", { cx: sx(lx).toFixed(1), cy: sy(ysRaw[i] ?? 0).toFixed(1), r: 3.5, fill: "#faf6ef", stroke: "#2b2622", "stroke-width": 1.7 }));
    });

    if (mode === "ic50" && data.ic50_nm != null && Number(data.ic50_nm) > 0) {
      const xIc = sx(Math.min(maxX, Math.max(minX, Math.log10(Number(data.ic50_nm)))));
      svg.appendChild(svgEl("line", { x1: xIc.toFixed(1), y1: pt, x2: xIc.toFixed(1), y2: H - pb, stroke: "#9a4a22", "stroke-width": 1.3, "stroke-dasharray": "4 3" }));
      svg.appendChild(svgEl("text", { x: Math.min(W - 95, xIc + 5).toFixed(1), y: pt + 10, fill: "#9a4a22", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `IC50 ${Number(data.ic50_nm).toFixed(1)} nM`));
    }

    const headTxt = mode === "mm"
      ? `ENZYME KINETICS · Km = ${Number(data.km_um ?? 0).toFixed(2)} uM · R2 = ${Number(data.r_squared ?? 0).toFixed(3)}`
      : `DOSE-RESPONSE FIT · IC50 = ${Number(data.ic50_nm ?? 0).toFixed(2)} nM · R2 = ${Number(data.r_squared ?? 0).toFixed(3)}`;
    svg.appendChild(svgEl("text", { x: pl, y: 15, fill: "#2b2622", "font-size": 10.5, "font-weight": 700, "font-family": "ui-monospace,monospace" }, headTxt));
    svg.appendChild(svgEl("text", { x: W / 2, y: H - 8, "text-anchor": "middle", fill: "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `Log10 Concentration · SMILES ${String(data.smiles || "Assay").slice(0, 28)}`));
    box.appendChild(svg);
    return svg;
  }

  /* 4. Oncology Perturbation Holdout-Leakage & Nagoya Gate SVG */
  function renderCellGateSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const leakageFree = data.leakage_free !== false;
    const geneOverlap = Number(data.gene_overlap_count ?? 0);
    const cellOverlap = Number(data.cell_overlap_count ?? 0);
    const ratio = Number(data.control_to_perturbed_ratio ?? 1.0);
    const scapeWarn = Boolean(data.scape_downsampling_required);
    const nagoyaOk = data.nagoya_ok !== false;

    const W = 580, H = 185;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Single-cell perturbation holdout leakage and Nagoya gate",
      style: "width:100%;max-width:580px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-cell-hatch");

    const drawCard = (x, title, sub, ok) => {
      svg.appendChild(svgEl("rect", {
        x, y: 20, width: 170, height: 74, rx: 7,
        fill: ok ? "#fffdf9" : "url(#sw-cell-hatch)",
        stroke: "#2b2622", "stroke-width": 1.4, "stroke-dasharray": ok ? null : "5 3",
      }));
      svg.appendChild(svgEl("text", { x: x + 85, y: 46, "text-anchor": "middle", fill: "#2b2622", "font-size": 11.5, "font-weight": 700, "font-family": "Georgia,serif" }, title));
      svg.appendChild(svgEl("text", { x: x + 85, y: 68, "text-anchor": "middle", fill: ok ? "#6d655b" : "#9a4a22", "font-size": 10, "font-family": "ui-monospace,monospace" }, sub));
    };

    drawCard(20, "1. Gene Holdout", geneOverlap === 0 ? "PASS · 0 Shared Genes" : `BLOCKED · ${geneOverlap} Leaked`, geneOverlap === 0 && leakageFree);
    drawCard(205, "2. Cell-Line Split", cellOverlap === 0 ? "PASS · 0 Shared Lines" : `BLOCKED · ${cellOverlap} Leaked`, cellOverlap === 0 && leakageFree);
    drawCard(390, "3. SCAPE & Nagoya", (scapeWarn || !nagoyaOk) ? `REVIEW · ${ratio.toFixed(2)}x` : `PASS · ${ratio.toFixed(2)}x`, !scapeWarn && nagoyaOk);

    // Ratio gauge bar [0.4x .. 2.5x]
    const bx = 24, bw = 532;
    svg.appendChild(svgEl("rect", { x: bx, y: 120, width: bw, height: 18, rx: 4, fill: "#f0e8dc", stroke: "#2b2622", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("rect", { x: bx + bw * 0.14, y: 120, width: bw * 0.56, height: 18, fill: "#fffdf9", stroke: "#2b2622", "stroke-width": 1 }));
    const normR = Math.min(0.98, Math.max(0.02, ratio / 3.6));
    svg.appendChild(svgEl("circle", { cx: (bx + normR * bw).toFixed(1), cy: 129, r: 6.5, fill: "#2b2622", stroke: "#faf6ef", "stroke-width": 1.8 }));
    svg.appendChild(svgEl("text", { x: bx, y: 164, fill: "#6d655b", "font-size": 10, "font-family": "ui-monospace,monospace" }, `Control/Perturbed Ratio: ${ratio.toFixed(2)}x (Safe Band 0.40x–2.50x) · Nagoya: ${nagoyaOk ? "OK" : "HOLD"}`));
    box.appendChild(svg);
    return svg;
  }

  /* 5. Autonomous Wet-Lab XDL Interlock & Step Graph SVG */
  function renderXdlInterlockSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const compiled = data.compiled !== false;
    const precursorOk = data.precursor_allowed !== false;
    const steps = Array.isArray(data.steps) && data.steps.length ? data.steps.slice(0, 4) : [{ op: "Add", temp_c: 22, volume_ml: 25 }];
    const maxTemp = Number(data.max_temp_c ?? 120);
    const maxVol = Number(data.max_volume_ml ?? 250);
    const peakTemp = Math.max(...steps.map((s) => Number(s.temp_c ?? 22)));
    const peakVol = Math.max(...steps.map((s) => Number(s.volume_ml ?? 25)));

    const W = 580, H = 195;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "XDL wet-lab synthesis step and thermal volume interlock diagram",
      style: "width:100%;max-width:580px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-xdl-hatch");

    const okAll = compiled && precursorOk;
    svg.appendChild(svgEl("text", { x: 20, y: 22, fill: okAll ? "#2b2622" : "#9a4a22", "font-size": 10.5, "font-weight": 700, "font-family": "ui-monospace,monospace" },
      `XDL INTERLOCK: ${okAll ? "SAFE THERMAL/VOLUME ENVELOPE" : "BLOCKED BY SAFETY INTERLOCK"} · ${steps.length} STEP(S)`));

    const slotW = 122;
    steps.forEach((st, idx) => {
      const x = 20 + idx * 140;
      const tVal = Number(st.temp_c ?? 22);
      const vVal = Number(st.volume_ml ?? 25);
      const stepBad = !precursorOk || tVal < -78 || tVal > maxTemp || vVal <= 0 || vVal > maxVol || (Boolean(st.exothermic) && !Boolean(st.cooling_jacket_active));
      if (idx > 0) {
        svg.appendChild(svgEl("line", { x1: x - 18, y1: 68, x2: x, y2: 68, stroke: "#2b2622", "stroke-width": 1.6 }));
      }
      svg.appendChild(svgEl("rect", {
        x, y: 38, width: slotW, height: 60, rx: 6,
        fill: stepBad ? "url(#sw-xdl-hatch)" : "#fffdf9",
        stroke: "#2b2622", "stroke-width": 1.4, "stroke-dasharray": stepBad ? "4 3" : null,
      }));
      svg.appendChild(svgEl("text", { x: x + slotW / 2, y: 60, "text-anchor": "middle", fill: "#2b2622", "font-size": 11.5, "font-weight": 700, "font-family": "Georgia,serif" }, String(st.op || "Step").slice(0, 12)));
      svg.appendChild(svgEl("text", { x: x + slotW / 2, y: 80, "text-anchor": "middle", fill: stepBad ? "#9a4a22" : "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `${tVal} C · ${vVal} mL`));
    });

    // Thermal & Volume summary bars
    svg.appendChild(svgEl("rect", { x: 20, y: 120, width: 255, height: 22, rx: 4, fill: peakTemp > maxTemp ? "url(#sw-xdl-hatch)" : "#f0e8dc", stroke: "#2b2622", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("text", { x: 30, y: 135, fill: "#2b2622", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `Peak Temp: ${peakTemp} C (Max ${maxTemp} C)`));

    svg.appendChild(svgEl("rect", { x: 295, y: 120, width: 265, height: 22, rx: 4, fill: peakVol > maxVol ? "url(#sw-xdl-hatch)" : "#f0e8dc", stroke: "#2b2622", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("text", { x: 305, y: 135, fill: "#2b2622", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `Peak Vol: ${peakVol} mL (Cap ${maxVol} mL)`));

    const violTxt = Array.isArray(data.violations) && data.violations.length ? data.violations[0] : (precursorOk ? "Precursor screen: ALLOW · Hardware simulated locally" : "Precursor screen: BLOCKED");
    svg.appendChild(svgEl("text", { x: 20, y: 170, fill: "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, String(violTxt).slice(0, 82)));
    box.appendChild(svg);
    return svg;
  }

  /* 6. Mixture BOM wt% = 100% Stacked Bar SVG */
  function renderBomCompositionSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const comps = Array.isArray(data.components) ? data.components : [];
    const total = Number(data.total_wt_pct ?? comps.reduce((s, c) => s + Number(c.wt_pct || 0), 0));
    const ok = Boolean(data.passed);
    const W = 540, H = 110, x0 = 24, barW = 492;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Formulation weight percent composition bar",
      style: "width:100%;max-width:540px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-bom-hatch");
    svg.appendChild(svgEl("text", { x: x0, y: 20, fill: "#2b2622", "font-size": 11, "font-weight": 700, "font-family": "ui-monospace,monospace" }, `MIXTURE TOTAL: ${total.toFixed(2)} wt% · ${ok ? "PASS (100% +/- 0.05)" : "BLOCKED (MUST SUM TO 100%)"}`));
    svg.appendChild(svgEl("rect", { x: x0, y: 32, width: barW, height: 28, rx: 5, fill: ok ? "#f0e8dc" : "url(#sw-bom-hatch)", stroke: "#2b2622", "stroke-width": 1.3 }));

    const fills = ["#2b2622", "#5c534a", "#8f8477", "#bfb4a6", "#d8d0c3"];
    let curX = x0;
    const scale = Math.max(100, total);
    comps.forEach((c, idx) => {
      const pct = Math.max(0, Number(c.wt_pct || 0));
      const segW = (pct / scale) * barW;
      if (segW > 0.5) {
        svg.appendChild(svgEl("rect", { x: curX.toFixed(1), y: 32, width: segW.toFixed(1), height: 28, fill: fills[idx % fills.length], stroke: "#faf6ef", "stroke-width": 1 }));
        if (segW > 46) {
          svg.appendChild(svgEl("text", { x: (curX + segW / 2).toFixed(1), y: 50, "text-anchor": "middle", fill: idx < 2 ? "#faf6ef" : "#2b2622", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `${pct.toFixed(1)}%`));
        }
        curX += segW;
      }
    });
    const x100 = x0 + (100 / scale) * barW;
    svg.appendChild(svgEl("line", { x1: x100.toFixed(1), y1: 26, x2: x100.toFixed(1), y2: 68, stroke: "#9a4a22", "stroke-width": 1.6, "stroke-dasharray": "3 2" }));
    svg.appendChild(svgEl("text", { x: x0, y: 88, fill: "#6d655b", "font-size": 10, "font-family": "ui-monospace,monospace" }, comps.map((c) => `${c.name || "Part"} (${c.wt_pct}%)`).join("  ·  ").slice(0, 82)));
    box.appendChild(svg);
    return svg;
  }

  /* 7. 3D Solver Residual & Spatial OOD Escalation Gauge SVG */
  function renderResidualEscalationSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const res = Number(data.pde_residual_l2 ?? 0.0004);
    const thr = Number(data.residual_threshold ?? 0.001);
    const ood = data.spatial_ood_score != null ? Number(data.spatial_ood_score) : null;
    const escalated = Boolean(data.escalated);
    const W = 540, H = 108, x0 = 24, barW = 492;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "3D solver residual and escalation threshold gauge",
      style: "width:100%;max-width:540px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-res-hatch");
    const oodStr = ood !== null ? ` · OOD ${ood.toFixed(2)}` : "";
    svg.appendChild(svgEl("text", { x: x0, y: 20, fill: "#2b2622", "font-size": 10.5, "font-weight": 700, "font-family": "ui-monospace,monospace" }, `RESIDUAL: ${res.toExponential(2)} (LIMIT ${thr.toExponential(1)})${oodStr} · ${escalated ? "ESCALATED" : "ACCEPTED"}`));
    const splitX = x0 + barW * 0.55;
    svg.appendChild(svgEl("rect", { x: x0, y: 32, width: splitX - x0, height: 26, rx: 4, fill: "#fffdf9", stroke: "#2b2622", "stroke-width": 1.2 }));
    svg.appendChild(svgEl("rect", { x: splitX, y: 32, width: x0 + barW - splitX, height: 26, rx: 4, fill: "url(#sw-res-hatch)", stroke: "#2b2622", "stroke-width": 1.2, "stroke-dasharray": "4 3" }));
    const ratio = Math.min(1.8, res / Math.max(thr, 1e-12));
    const markerX = x0 + Math.min(0.97, Math.max(0.03, ratio / 1.8)) * barW;
    svg.appendChild(svgEl("circle", { cx: markerX.toFixed(1), cy: 45, r: 7, fill: "#2b2622", stroke: "#faf6ef", "stroke-width": 2 }));
    svg.appendChild(svgEl("text", { x: x0, y: 78, fill: "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, "Safe Surrogate Zone"));
    svg.appendChild(svgEl("text", { x: splitX, y: 78, "text-anchor": "middle", fill: "#2b2622", "font-size": 9.5, "font-weight": 700, "font-family": "ui-monospace,monospace" }, "Escalation Threshold"));
    svg.appendChild(svgEl("text", { x: x0 + barW, y: 78, "text-anchor": "end", fill: "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, "Certified CFD/FEA Required"));
    box.appendChild(svg);
    return svg;
  }

  /* 8. Multi-Branch Hypothesis & Dead-End Pruned DAG SVG */
  function renderBranchTreeSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);
    const branches = Array.isArray(data.branches) ? data.branches.slice(0, 4) : [];
    const W = 600, H = 195;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Multi-branch hypothesis and dead-end memory tree",
      style: "width:100%;max-width:600px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-br-hatch");
    svg.appendChild(svgEl("rect", { x: 20, y: 72, width: 120, height: 48, rx: 7, fill: "#2b2622" }));
    svg.appendChild(svgEl("text", { x: 80, y: 94, "text-anchor": "middle", fill: "#faf6ef", "font-size": 11, "font-weight": 700, "font-family": "Georgia,serif" }, "Research Goal"));
    svg.appendChild(svgEl("text", { x: 80, y: 110, "text-anchor": "middle", fill: "#d8d0c3", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `${branches.length} Branches`));

    const list = branches.length
      ? branches
      : [
          { hypothesis: "Branch A · Baseline", status: "PRUNED_DEAD_END", score: 0.41 },
          { hypothesis: "Branch B · Verified", status: "VERIFIED", score: 0.88 },
        ];
    const stepY = list.length > 1 ? 130 / (list.length - 1) : 0;
    list.forEach((b, idx) => {
      const y = list.length === 1 ? 74 : 18 + idx * stepY;
      const dead = String(b.status || "").includes("DEAD");
      svg.appendChild(svgEl("path", { d: `M 140 96 C 185 96, 185 ${y + 20}, 225 ${y + 20}`, fill: "none", stroke: "#2b2622", "stroke-width": dead ? 1.4 : 2, "stroke-dasharray": dead ? "4 3" : null }));
      svg.appendChild(
        svgEl("rect", {
          x: 225,
          y,
          width: 350,
          height: 40,
          rx: 6,
          fill: dead ? "url(#sw-br-hatch)" : "#fffdf9",
          stroke: "#2b2622",
          "stroke-width": 1.3,
          "stroke-dasharray": dead ? "5 3" : null,
        })
      );
      svg.appendChild(svgEl("text", { x: 238, y: y + 17, fill: "#2b2622", "font-size": 11, "font-weight": 700, "font-family": "Georgia,serif" }, String(b.hypothesis || "Hypothesis").slice(0, 38)));
      svg.appendChild(svgEl("text", { x: 238, y: y + 32, fill: dead ? "#9a4a22" : "#6d655b", "font-size": 9.5, "font-family": "ui-monospace,monospace" }, `${b.status || "ACTIVE"} · score ${b.score ?? "—"}`));
    });
    box.appendChild(svg);
    return svg;
  }

  function renderMarsScalingSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);

    const C = {
      paper: "#faf6ef",
      sand: "#f0e8dc",
      ink: "#2b2622",
      muted: "#6d655b",
      rule: "#d8d0c3",
      accent: "#9a4a22",
    };

    const mars = (data && data.mars) || data || {};
    const families = Array.isArray(mars.family_shares) && mars.family_shares.length
      ? mars.family_shares
      : [
          { label: "Family A", count: 6, share: 0.333 },
          { label: "Family B", count: 5, share: 0.278 },
          { label: "Family C", count: 4, share: 0.222 },
          { label: "Family D", count: 3, share: 0.167 },
        ];
    const sweep = Array.isArray(mars.scaling_sweep) && mars.scaling_sweep.length
      ? mars.scaling_sweep
      : [
          { n: 1, speedup: 1.0, efficiency: 1.0 },
          { n: 2, speedup: 1.58, efficiency: 0.79 },
          { n: 4, speedup: 2.24, efficiency: 0.56 },
          { n: 8, speedup: 2.79, efficiency: 0.35 },
          { n: 16, speedup: 3.12, efficiency: 0.195 },
          { n: 32, speedup: 3.24, efficiency: 0.101 },
        ];
    const agentN = Number(mars.agent_count || 4);
    const nEff = Number(mars.effective_families || 3.8);
    const speedupN = Number(mars.speedup || 2.24);
    const effN = Number(mars.compute_efficiency || 0.56);
    const collapsed = Boolean(mars.diversity_collapse);
    const regime = String(mars.learning_regime || "continual_learning") === "extremal_value"
      ? "Extremal-Value Regime"
      : "Continual-Learning Regime";

    const W = 560;
    const H = 250;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "MARS idea-family diversity and multiagent power-law speedup chart",
      style: "width:100%;max-width:640px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-mars-hatch");

    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: H, rx: 10, fill: C.paper, stroke: C.rule }));

    // Top title + regime pill
    svg.appendChild(svgEl("text", { x: 16, y: 22, "font-size": 12, "font-weight": 700, fill: C.ink }, "MARS Diversity & Power-Law Speedup (arXiv:2612.15488v1)"));
    svg.appendChild(svgEl("rect", {
      x: 378,
      y: 8,
      width: 168,
      height: 20,
      rx: 10,
      fill: collapsed ? "url(#sw-mars-hatch)" : C.sand,
      stroke: collapsed ? C.accent : C.rule,
    }));
    svg.appendChild(svgEl("text", {
      x: 462,
      y: 22,
      "font-size": 9.5,
      "font-weight": 700,
      "text-anchor": "middle",
      fill: collapsed ? C.accent : C.ink,
    }, collapsed ? "DIVERSITY COLLAPSE" : regime));

    // Left panel: Idea-Family Shares
    svg.appendChild(svgEl("rect", { x: 14, y: 36, width: 248, height: 174, rx: 8, fill: C.sand, stroke: C.rule, opacity: 0.55 }));
    svg.appendChild(svgEl("text", { x: 24, y: 54, "font-size": 11, "font-weight": 700, fill: C.ink }, `Idea-Family Diversity (N_eff = ${nEff.toFixed(2)})`));

    const shown = families.slice(0, 5);
    shown.forEach((fam, idx) => {
      const y = 68 + idx * 26;
      const pct = Math.max(0, Math.min(1, Number(fam.share || 0)));
      const barW = Math.max(4, Math.round(pct * 136));
      const isDom = collapsed && pct > 0.7;
      svg.appendChild(svgEl("text", { x: 24, y: y + 13, "font-size": 10, fill: C.ink }, String(fam.label || `F${idx + 1}`).slice(0, 10)));
      svg.appendChild(svgEl("rect", { x: 86, y: y + 2, width: 136, height: 14, rx: 3, fill: C.paper, stroke: C.rule }));
      svg.appendChild(svgEl("rect", {
        x: 86,
        y: y + 2,
        width: barW,
        height: 14,
        rx: 3,
        fill: isDom ? "url(#sw-mars-hatch)" : C.ink,
        stroke: isDom ? C.accent : C.ink,
        opacity: isDom ? 1 : 0.82,
      }));
      svg.appendChild(svgEl("text", {
        x: 228,
        y: y + 13,
        "font-size": 9.5,
        "font-weight": 600,
        fill: isDom ? C.accent : C.muted,
      }, `${Math.round(pct * 100)}%`));
    });

    // Right panel: Multiagent Speedup S(N) vs Compute Efficiency E(N)
    const rx = 274;
    const ry = 36;
    const rw = 272;
    const rh = 174;
    svg.appendChild(svgEl("rect", { x: rx, y: ry, width: rw, height: rh, rx: 8, fill: C.sand, stroke: C.rule, opacity: 0.55 }));
    svg.appendChild(svgEl("text", { x: rx + 10, y: ry + 18, "font-size": 10.5, "font-weight": 700, fill: C.ink }, `Speedup ${speedupN.toFixed(2)}x · Eff ${Math.round(effN * 100)}% (N=${agentN})`));

    const px0 = rx + 28;
    const py0 = ry + 32;
    const pw = rw - 44;
    const ph = rh - 58;
    svg.appendChild(svgEl("line", { x1: px0, y1: py0 + ph, x2: px0 + pw, y2: py0 + ph, stroke: C.ink, "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: px0, y1: py0, x2: px0, y2: py0 + ph, stroke: C.ink, "stroke-width": 1.1 }));

    const maxSp = Math.max(2.0, ...sweep.map((pt) => Number(pt.speedup || 1)));
    const maxLogN = Math.log2(Math.max(2, Number(sweep[sweep.length - 1].n || 32)));
    const mapX = (nVal) => px0 + (Math.log2(Math.max(1, nVal)) / maxLogN) * pw;
    const mapSpY = (sp) => py0 + ph - (Math.max(0, sp) / (maxSp * 1.1)) * ph;
    const mapEffY = (ef) => py0 + ph - Math.max(0, Math.min(1, ef)) * ph;

    const spPts = sweep.map((pt) => `${mapX(pt.n).toFixed(1)},${mapSpY(pt.speedup).toFixed(1)}`).join(" ");
    const efPts = sweep.map((pt) => `${mapX(pt.n).toFixed(1)},${mapEffY(pt.efficiency).toFixed(1)}`).join(" ");
    svg.appendChild(svgEl("polyline", { points: spPts, fill: "none", stroke: C.ink, "stroke-width": 2 }));
    svg.appendChild(svgEl("polyline", { points: efPts, fill: "none", stroke: C.accent, "stroke-width": 1.8, "stroke-dasharray": "4 3" }));

    const selX = Math.max(px0, Math.min(px0 + pw, mapX(agentN)));
    svg.appendChild(svgEl("line", { x1: selX, y1: py0, x2: selX, y2: py0 + ph, stroke: C.accent, "stroke-width": 1, "stroke-dasharray": "2 2" }));
    svg.appendChild(svgEl("circle", { cx: selX, cy: mapSpY(speedupN), r: 3.5, fill: C.ink }));
    svg.appendChild(svgEl("circle", { cx: selX, cy: mapEffY(effN), r: 3.5, fill: C.accent }));

    sweep.forEach((pt) => {
      svg.appendChild(svgEl("text", {
        x: mapX(pt.n),
        y: py0 + ph + 13,
        "font-size": 8.5,
        "text-anchor": "middle",
        fill: C.muted,
      }, String(pt.n)));
    });
    svg.appendChild(svgEl("text", { x: px0 + pw, y: py0 + 10, "font-size": 8.5, "text-anchor": "end", fill: C.ink }, "— Speedup S(N)"));
    svg.appendChild(svgEl("text", { x: px0 + pw, y: py0 + 21, "font-size": 8.5, "text-anchor": "end", fill: C.accent }, "-- Compute Eff E(N)"));

    svg.appendChild(svgEl("text", { x: 16, y: 232, "font-size": 9.3, fill: C.muted }, "Measured in local MARS simulator: single agent maximizes compute efficiency; teams trade compute for wall-clock speedup."));

    box.appendChild(svg);
    return svg;
  }

  function renderNucleoKitSvg(target, data = {}) {
    const box = resolve(target);
    if (!box) return null;
    clearNode(box);

    const C = {
      paper: "#faf6ef",
      sand: "#f0e8dc",
      ink: "#2b2622",
      muted: "#6d655b",
      rule: "#d8d0c3",
      accent: "#9a4a22",
    };

    const nk = (data && data.nucleokit) || data || {};
    const counts = nk.base_counts || { A: 5, C: 5, G: 5, U: 5 };
    const total = Math.max(1, Number(nk.length_nt || 20));
    const gcPct = Number(nk.gc_pct || 50.0);
    const tmC = Number(nk.tm_c || 58.0);
    const maxRun = Number(nk.max_homopolymer || 2);
    const flagged = Boolean(nk.design_flagged || !nk.sequence_valid);
    const curve = Array.isArray(nk.kit_curve) && nk.kit_curve.length
      ? nk.kit_curve
      : [
          { gen: 1, score: 0.42 },
          { gen: 2, score: 0.61 },
          { gen: 3, score: 0.78 },
          { gen: 4, score: 0.89 },
          { gen: 5, score: 0.94 },
        ];

    const W = 560;
    const H = 250;
    const svg = svgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "NucleoKit RNA sequence composition and auto-evolved kit fitness chart",
      style: "width:100%;max-width:640px;height:auto;display:block;border:1px solid var(--border,#d8d0c3);border-radius:8px;background:var(--surface,#faf6ef)",
    });
    addHatch(svg, "sw-nk-hatch");
    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: W, height: H, rx: 10, fill: C.paper, stroke: C.rule }));

    svg.appendChild(svgEl("text", { x: 16, y: 22, "font-size": 12, "font-weight": 700, fill: C.ink }, "NucleoKit Sequence & Auto-Evolved Kit (arXiv:2612.13014v1)"));
    svg.appendChild(svgEl("rect", {
      x: 392,
      y: 8,
      width: 154,
      height: 20,
      rx: 10,
      fill: flagged ? "url(#sw-nk-hatch)" : C.sand,
      stroke: flagged ? C.accent : C.rule,
    }));
    svg.appendChild(svgEl("text", {
      x: 469,
      y: 22,
      "font-size": 9.5,
      "font-weight": 700,
      "text-anchor": "middle",
      fill: flagged ? C.accent : C.ink,
    }, flagged ? "DESIGN FLAGGED" : `GC ${gcPct.toFixed(1)}% · Tm ${tmC.toFixed(1)}C`));

    // Left panel: Base composition bars
    svg.appendChild(svgEl("rect", { x: 14, y: 36, width: 248, height: 174, rx: 8, fill: C.sand, stroke: C.rule, opacity: 0.55 }));
    svg.appendChild(svgEl("text", { x: 24, y: 54, "font-size": 11, "font-weight": 700, fill: C.ink }, `Sequence (${total} nt · Max Run ${maxRun})`));

    const keys = Object.keys(counts).slice(0, 4);
    keys.forEach((b, idx) => {
      const y = 72 + idx * 30;
      const share = Math.max(0, Math.min(1, Number(counts[b] || 0) / total));
      const bw = Math.max(4, Math.round(share * 140));
      svg.appendChild(svgEl("text", { x: 26, y: y + 13, "font-size": 10.5, "font-weight": 700, fill: C.ink }, b));
      svg.appendChild(svgEl("rect", { x: 56, y: y + 2, width: 140, height: 14, rx: 3, fill: C.paper, stroke: C.rule }));
      svg.appendChild(svgEl("rect", {
        x: 56,
        y: y + 2,
        width: bw,
        height: 14,
        rx: 3,
        fill: (b === "G" || b === "C") ? C.ink : C.accent,
        opacity: 0.85,
      }));
      svg.appendChild(svgEl("text", { x: 204, y: y + 13, "font-size": 9.5, fill: C.muted }, `${counts[b]} (${Math.round(share * 100)}%)`));
    });

    // Right panel: Auto-Evolved Kit Fitness Curve
    const rx = 274;
    const ry = 36;
    const rw = 272;
    const rh = 174;
    svg.appendChild(svgEl("rect", { x: rx, y: ry, width: rw, height: rh, rx: 8, fill: C.sand, stroke: C.rule, opacity: 0.55 }));
    svg.appendChild(svgEl("text", { x: rx + 10, y: ry + 18, "font-size": 10.5, "font-weight": 700, fill: C.ink }, `Auto-Evolved Kit Fitness (Gen ${curve.length})`));

    const px0 = rx + 28;
    const py0 = ry + 32;
    const pw = rw - 44;
    const ph = rh - 58;
    svg.appendChild(svgEl("line", { x1: px0, y1: py0 + ph, x2: px0 + pw, y2: py0 + ph, stroke: C.ink, "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: px0, y1: py0, x2: px0, y2: py0 + ph, stroke: C.ink, "stroke-width": 1.1 }));

    const maxG = Math.max(2, curve.length);
    const mapX = (g) => px0 + ((g - 1) / (maxG - 1)) * pw;
    const mapY = (s) => py0 + ph - Math.max(0, Math.min(1, s)) * ph;

    const pts = curve.map((pt) => `${mapX(pt.gen).toFixed(1)},${mapY(pt.score).toFixed(1)}`).join(" ");
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: C.ink, "stroke-width": 2 }));
    curve.forEach((pt) => {
      svg.appendChild(svgEl("circle", { cx: mapX(pt.gen), cy: mapY(pt.score), r: 3.5, fill: C.accent }));
      svg.appendChild(svgEl("text", { x: mapX(pt.gen), y: py0 + ph + 13, "font-size": 8.5, "text-anchor": "middle", fill: C.muted }, `G${pt.gen}`));
    });

    svg.appendChild(svgEl("text", { x: 16, y: 232, "font-size": 9.3, fill: C.muted }, "Local sequence & kit simulation only — wet-lab synthesis requires external biosecurity screening and bench validation."));
    box.appendChild(svg);
    return svg;
  }

  return {
    renderBranchTreeSvg,
    renderKineticsCurveSvg,
    renderMedChemCurveSvg,
    renderCellGateSvg,
    renderXdlInterlockSvg,
    renderBomCompositionSvg,
    renderResidualEscalationSvg,
    renderProofTreeSvg,
    renderMarsScalingSvg,
    renderNucleoKitSvg,
  };
})();
