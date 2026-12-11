/* Signal Desk Interactive 3D Canvas Viewport (zero-CDN, pure Canvas 2D + DOM APIs, WCAG 2.1 AA, 390px-safe)
   Exposes: window.sfRender3DScene(container, spec)
*/
(() => {
  const STYLE_ID = "sf-3d-styles";

  function ensureStyles() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      .sf-3d-card {
        background: var(--sd-page, var(--bg, #f3ede2));
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        border-radius: 10px;
        padding: 14px;
        margin-top: 12px;
        max-width: 100%;
        min-width: 0;
        overflow: hidden;
        box-sizing: border-box;
      }
      .sf-3d-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 10px;
      }
      .sf-3d-title-wrap {
        min-width: 0;
        flex: 1 1 220px;
      }
      .sf-3d-title {
        margin: 0;
        font-size: 14.5px;
        font-weight: 700;
        color: var(--sd-ink, var(--ink, #2b2622));
      }
      .sf-3d-subtitle {
        margin: 3px 0 0 0;
        font-size: 12px;
        color: var(--sd-muted, var(--ink-muted, #5a4b41));
        font-family: var(--font-mono, monospace);
        overflow-wrap: anywhere;
      }
      .sf-3d-controls {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        align-items: center;
      }
      .sf-3d-btn {
        min-height: 44px;
        padding: 6px 12px;
        font-size: 12.5px;
        font-weight: 600;
        border-radius: 8px;
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        background: var(--sd-paper, var(--surface, #fbf7f0));
        color: var(--sd-ink, var(--ink, #2b2622));
        cursor: pointer;
        font-family: inherit;
        transition: background 0.15s, border-color 0.15s;
      }
      .sf-3d-btn:hover {
        background: var(--sd-sand, var(--surface-alt, #ece4d5));
        border-color: var(--sd-muted, var(--ink-muted, #5a4b41));
      }
      .sf-3d-btn[aria-pressed="true"] {
        background: var(--accent, #9a4a22);
        border-color: var(--accent, #9a4a22);
        color: #ffffff;
      }
      .sf-3d-stage {
        position: relative;
        width: 100%;
        max-width: 100%;
        min-width: 0;
        border-radius: 8px;
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        background: var(--sd-paper, var(--surface, #fbf7f0));
        overflow: hidden;
      }
      .sf-3d-canvas {
        display: block;
        width: 100%;
        max-width: 100%;
        height: 330px;
        touch-action: none;
        cursor: grab;
      }
      .sf-3d-canvas:active {
        cursor: grabbing;
      }
      .sf-3d-canvas:focus-visible {
        outline: 3px solid var(--accent, #9a4a22);
        outline-offset: -3px;
      }
      .sf-3d-footer {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        margin-top: 10px;
      }
      .sf-3d-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        min-width: 0;
      }
      .sf-3d-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 3px 8px;
        border-radius: 999px;
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        background: var(--sd-paper, var(--surface, #fbf7f0));
        color: var(--sd-ink, var(--ink, #2b2622));
        font-size: 11.5px;
        font-family: var(--font-mono, monospace);
        max-width: 100%;
        overflow-wrap: anywhere;
      }
      .sf-3d-chip--clash {
        border-color: var(--danger, #7c2d23);
        background: var(--danger-soft, #f2e4e0);
        color: var(--danger, #7c2d23);
        font-weight: 700;
      }
      .sf-3d-chip--warn {
        border-color: var(--warn, #7b4e1d);
        background: var(--warn-soft, #ece4d5);
        color: var(--warn, #7b4e1d);
        font-weight: 700;
      }
      .sf-3d-swatch {
        width: 10px;
        height: 10px;
        border-radius: 2px;
        flex-shrink: 0;
      }
      .sf-3d-hint {
        font-size: 11.5px;
        color: var(--sd-muted, var(--ink-muted, #5a4b41));
        font-family: var(--font-mono, monospace);
      }
      @media (max-width: 600px) {
        .sf-3d-card {
          padding: 10px;
        }
        .sf-3d-canvas {
          height: 250px;
        }
      }
    `;
    document.head.appendChild(style);
  }

  function hexToRgba(hex, alpha) {
    const clean = String(hex || "").trim();
    if (!clean.startsWith("#")) return clean;
    let h = clean.slice(1);
    if (h.length === 3) {
      h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    }
    if (h.length !== 6) return clean;
    const r = parseInt(h.slice(0, 2), 16);
    const g = parseInt(h.slice(2, 4), 16);
    const b = parseInt(h.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }

  function resolveColorToken(raw, fallback) {
    if (!raw) return fallback;
    const s = String(raw).trim();
    if (s.startsWith("var(")) {
      const m = s.match(/var\((--[^,\s)]+)/);
      if (m) {
        const val = getComputedStyle(document.documentElement).getPropertyValue(m[1]).trim();
        if (val) return val;
      }
      return fallback;
    }
    return s;
  }

  function getThemePalette() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const cs = getComputedStyle(document.documentElement);
    const read = (v, fb) => cs.getPropertyValue(v).trim() || fb;
    return {
      isDark,
      canvasBg: isDark ? "#201b17" : "#faf6ee",
      gridStroke: isDark ? "rgba(201, 191, 178, 0.16)" : "rgba(90, 75, 65, 0.16)",
      gridEdge: isDark ? "rgba(201, 191, 178, 0.30)" : "rgba(90, 75, 65, 0.28)",
      ink: read("--ink", isDark ? "#f3ede2" : "#2b2622"),
      muted: read("--ink-muted", isDark ? "#c9bfb2" : "#5a4b41"),
      labelBg: isDark ? "rgba(38, 32, 28, 0.88)" : "rgba(251, 247, 240, 0.90)",
      labelBorder: read("--border", isDark ? "#463a32" : "#d8cfc0"),
      clashRed: isDark ? "#f06d5e" : "#b82d22",
      warnAmber: isDark ? "#e6a84c" : "#b46209",
      series: isDark
        ? ["#7da8c9", "#d67d50", "#73b597", "#a59ed1", "#d49b4b", "#8cb6c4"]
        : ["#2e5a7d", "#9a4a22", "#2f6b53", "#4c5385", "#7b4e1d", "#3a6b78"],
    };
  }

  const BOX_FACES = [
    [0, 3, 2, 1], // bottom (z_min)
    [4, 5, 6, 7], // top (z_max)
    [0, 1, 5, 4], // front (y_min)
    [2, 3, 7, 6], // back (y_max)
    [0, 4, 7, 3], // left (x_min)
    [1, 2, 6, 5], // right (x_max)
  ];

  function sfRender3DScene(container, spec = {}) {
    ensureStyles();
    const target =
      typeof container === "string" ? document.querySelector(container) : container;
    if (!target) return null;

    if (typeof target._sf3dCleanup === "function") {
      target._sf3dCleanup();
      target._sf3dCleanup = null;
    }

    const rawBoxes = Array.isArray(spec.boxes) ? spec.boxes : [];
    const clashes = Array.isArray(spec.clashes) ? spec.clashes : [];

    const clashSeverityMap = new Map();
    clashes.forEach((c) => {
      const sev = c.severity === "hard_clash" ? "hard_clash" : "clearance_violation";
      [c.box_a_id, c.box_b_id].forEach((bid) => {
        if (!bid) return;
        if (clashSeverityMap.get(bid) !== "hard_clash") {
          clashSeverityMap.set(bid, sev);
        }
      });
    });

    const boxes = rawBoxes.map((b, idx) => {
      const xMin = Number(b.x_min ?? 0);
      const yMin = Number(b.y_min ?? 0);
      const zMin = Number(b.z_min ?? 0);
      const xMax = Number(b.x_max ?? xMin + 1);
      const yMax = Number(b.y_max ?? yMin + 1);
      const zMax = Number(b.z_max ?? zMin + 1);
      const id = String(b.id || `BOX-${idx + 1}`);
      const label = String(b.label || b.id || `Object ${idx + 1}`);
      let severity = clashSeverityMap.get(id) || null;
      if (!severity && b.clash) {
        severity = b.clash === "warn" || b.severity === "clearance_violation"
          ? "clearance_violation"
          : "hard_clash";
      } else if (!severity && (b.severity === "hard_clash" || b.severity === "clearance_violation")) {
        severity = b.severity;
      }
      return {
        id,
        label,
        system: String(b.system || ""),
        x_min: Math.min(xMin, xMax),
        y_min: Math.min(yMin, yMax),
        z_min: Math.min(zMin, zMax),
        x_max: Math.max(xMin, xMax),
        y_max: Math.max(yMin, yMax),
        z_max: Math.max(zMin, zMax),
        color: b.color || null,
        severity,
        idx,
      };
    });

    const hardCount = boxes.filter((b) => b.severity === "hard_clash").length;
    const warnCount = boxes.filter((b) => b.severity === "clearance_violation").length;

    // Build pure DOM card
    const card = document.createElement("div");
    card.className = "sf-3d-card";

    const head = document.createElement("div");
    head.className = "sf-3d-head";

    const titleWrap = document.createElement("div");
    titleWrap.className = "sf-3d-title-wrap";
    const titleEl = document.createElement("p");
    titleEl.className = "sf-3d-title";
    titleEl.textContent = spec.title || "Interactive 3D Spatial Envelope";
    const subEl = document.createElement("p");
    subEl.className = "sf-3d-subtitle";
    const statusWord = hardCount > 0
      ? `${hardCount} hard clash object(s)`
      : warnCount > 0
        ? `${warnCount} clearance alert(s)`
        : "0 spatial clashes";
    subEl.textContent = spec.subtitle || `${boxes.length} 3D objects · ${statusWord}`;
    titleWrap.appendChild(titleEl);
    titleWrap.appendChild(subEl);

    const controls = document.createElement("div");
    controls.className = "sf-3d-controls";

    const btnReset = document.createElement("button");
    btnReset.type = "button";
    btnReset.className = "sf-3d-btn";
    btnReset.textContent = "Reset View";

    const btnAuto = document.createElement("button");
    btnAuto.type = "button";
    btnAuto.className = "sf-3d-btn";
    let autoRotate = Boolean(spec.autoRotate);
    btnAuto.setAttribute("aria-pressed", autoRotate ? "true" : "false");
    btnAuto.textContent = autoRotate ? "Auto-Rotate: On" : "Auto-Rotate: Off";

    const btnZoomIn = document.createElement("button");
    btnZoomIn.type = "button";
    btnZoomIn.className = "sf-3d-btn";
    btnZoomIn.setAttribute("aria-label", "Zoom in 3D view");
    btnZoomIn.textContent = "+";

    const btnZoomOut = document.createElement("button");
    btnZoomOut.type = "button";
    btnZoomOut.className = "sf-3d-btn";
    btnZoomOut.setAttribute("aria-label", "Zoom out 3D view");
    btnZoomOut.textContent = "−";

    controls.append(btnReset, btnAuto, btnZoomIn, btnZoomOut);
    head.append(titleWrap, controls);

    const stage = document.createElement("div");
    stage.className = "sf-3d-stage";

    const canvas = document.createElement("canvas");
    canvas.className = "sf-3d-canvas";
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "img");
    canvas.setAttribute(
      "aria-label",
      spec.ariaLabel || `Interactive 3D spatial visualization with ${boxes.length} objects`
    );
    stage.appendChild(canvas);

    const footer = document.createElement("div");
    footer.className = "sf-3d-footer";
    const legend = document.createElement("div");
    legend.className = "sf-3d-legend";

    const initialPalette = getThemePalette();
    const swatches = [];
    boxes.forEach((b) => {
      const chip = document.createElement("span");
      chip.className = "sf-3d-chip";
      if (b.severity === "hard_clash") chip.classList.add("sf-3d-chip--clash");
      else if (b.severity === "clearance_violation") chip.classList.add("sf-3d-chip--warn");

      const sw = document.createElement("span");
      sw.className = "sf-3d-swatch";
      const baseColor = b.severity === "hard_clash"
        ? initialPalette.clashRed
        : b.severity === "clearance_violation"
          ? initialPalette.warnAmber
          : resolveColorToken(b.color, initialPalette.series[b.idx % initialPalette.series.length]);
      sw.style.backgroundColor = baseColor;
      swatches.push({ el: sw, box: b });

      const txt = document.createElement("span");
      txt.textContent = b.severity === "hard_clash"
        ? `${b.label} [CLASH]`
        : b.severity === "clearance_violation"
          ? `${b.label} [ALERT]`
          : b.label;

      chip.append(sw, txt);
      legend.appendChild(chip);
    });

    const hint = document.createElement("span");
    hint.className = "sf-3d-hint";
    hint.textContent = "Drag or arrow keys to orbit · R to reset";

    footer.append(legend, hint);
    card.append(head, stage, footer);
    target.replaceChildren(card);

    // Precompute normalization bounds
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    boxes.forEach((b) => {
      minX = Math.min(minX, b.x_min);
      minY = Math.min(minY, b.y_min);
      minZ = Math.min(minZ, b.z_min);
      maxX = Math.max(maxX, b.x_max);
      maxY = Math.max(maxY, b.y_max);
      maxZ = Math.max(maxZ, b.z_max);
    });
    if (!boxes.length || !Number.isFinite(minX)) {
      minX = -1; minY = -1; minZ = 0;
      maxX = 1; maxY = 1; maxZ = 1;
    }
    const cx = (minX + maxX) * 0.5;
    const cy = (minY + maxY) * 0.5;
    const cz = (minZ + maxZ) * 0.5;
    const span = Math.max(maxX - minX, maxY - minY, maxZ - minZ, 1e-3);
    const scale = 1.65 / span;

    function normPoint(x, y, z) {
      return [
        (x - cx) * scale,
        (z - cz) * scale, // engineering Z -> camera Y (up)
        (y - cy) * scale, // engineering Y -> camera Z (depth)
      ];
    }

    const DEFAULT_YAW = 0.66;
    const DEFAULT_PITCH = 0.44;
    const DEFAULT_ZOOM = 1.0;

    let yaw = DEFAULT_YAW;
    let pitch = DEFAULT_PITCH;
    let zoom = DEFAULT_ZOOM;
    let width = 600;
    let height = 330;
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    let rafId = 0;
    let destroyed = false;

    const ctx = canvas.getContext("2d");

    function project(pt, cosY, sinY, cosP, sinP, dist, fov) {
      const x1 = pt[0] * cosY - pt[2] * sinY;
      const z1 = pt[0] * sinY + pt[2] * cosY;
      const y2 = pt[1] * cosP - z1 * sinP;
      const z2 = pt[1] * sinP + z1 * cosP;
      const depth = Math.max(0.35, dist + z2);
      const sx = width * 0.5 + (x1 * fov) / depth;
      const sy = height * 0.5 - (y2 * fov) / depth;
      return { x: sx, y: sy, depth: z2 };
    }

    function syncSize() {
      const rect = canvas.getBoundingClientRect();
      const nextW = Math.max(220, Math.floor(rect.width || stage.clientWidth || 560));
      const nextH = Math.max(180, Math.floor(rect.height || 300));
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.floor(nextW * dpr) || canvas.height !== Math.floor(nextH * dpr)) {
        canvas.width = Math.floor(nextW * dpr);
        canvas.height = Math.floor(nextH * dpr);
      }
      width = nextW;
      height = nextH;
      if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw() {
      if (destroyed || !ctx) return;
      syncSize();
      const pal = getThemePalette();

      // Update legend swatches to match theme
      swatches.forEach(({ el, box }) => {
        el.style.backgroundColor =
          box.severity === "hard_clash"
            ? pal.clashRed
            : box.severity === "clearance_violation"
              ? pal.warnAmber
              : resolveColorToken(box.color, pal.series[box.idx % pal.series.length]);
      });

      ctx.fillStyle = pal.canvasBg;
      ctx.fillRect(0, 0, width, height);

      const cosY = Math.cos(yaw);
      const sinY = Math.sin(yaw);
      const cosP = Math.cos(pitch);
      const sinP = Math.sin(pitch);
      const dist = 3.15 / zoom;
      const fov = Math.min(width, height) * 0.96;

      // 1. Subtle floor reference grid
      const floorY = (minZ - cz) * scale - 0.03;
      const gridHalf = 1.1;
      const steps = 6;
      ctx.lineWidth = 1;
      for (let i = 0; i <= steps; i += 1) {
        const t = -gridHalf + (2 * gridHalf * i) / steps;
        const isEdge = i === 0 || i === steps;
        ctx.strokeStyle = isEdge ? pal.gridEdge : pal.gridStroke;

        const a1 = project([t, floorY, -gridHalf], cosY, sinY, cosP, sinP, dist, fov);
        const a2 = project([t, floorY, gridHalf], cosY, sinY, cosP, sinP, dist, fov);
        ctx.beginPath();
        ctx.moveTo(a1.x, a1.y);
        ctx.lineTo(a2.x, a2.y);
        ctx.stroke();

        const b1 = project([-gridHalf, floorY, t], cosY, sinY, cosP, sinP, dist, fov);
        const b2 = project([gridHalf, floorY, t], cosY, sinY, cosP, sinP, dist, fov);
        ctx.beginPath();
        ctx.moveTo(b1.x, b1.y);
        ctx.lineTo(b2.x, b2.y);
        ctx.stroke();
      }

      if (!boxes.length) {
        ctx.fillStyle = pal.muted;
        ctx.font = "600 13px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(spec.emptyMessage || "No 3D objects in scene", width * 0.5, height * 0.5);
        return;
      }

      // 2. Transform box vertices & collect faces for painter's algorithm
      const allFaces = [];
      const labelAnchors = [];
      const minVis = 0.014;

      boxes.forEach((b) => {
        const pMin = normPoint(b.x_min, b.y_min, b.z_min);
        const pMax = normPoint(b.x_max, b.y_max, b.z_max);
        let x0 = Math.min(pMin[0], pMax[0]);
        let x1 = Math.max(pMin[0], pMax[0]);
        let y0 = Math.min(pMin[1], pMax[1]);
        let y1 = Math.max(pMin[1], pMax[1]);
        let z0 = Math.min(pMin[2], pMax[2]);
        let z1 = Math.max(pMin[2], pMax[2]);

        if (x1 - x0 < minVis) { x0 -= minVis * 0.5; x1 += minVis * 0.5; }
        if (y1 - y0 < minVis) { y0 -= minVis * 0.5; y1 += minVis * 0.5; }
        if (z1 - z0 < minVis) { z0 -= minVis * 0.5; z1 += minVis * 0.5; }

        const verts = [
          project([x0, y0, z0], cosY, sinY, cosP, sinP, dist, fov),
          project([x1, y0, z0], cosY, sinY, cosP, sinP, dist, fov),
          project([x1, y0, z1], cosY, sinY, cosP, sinP, dist, fov),
          project([x0, y0, z1], cosY, sinY, cosP, sinP, dist, fov),
          project([x0, y1, z0], cosY, sinY, cosP, sinP, dist, fov),
          project([x1, y1, z0], cosY, sinY, cosP, sinP, dist, fov),
          project([x1, y1, z1], cosY, sinY, cosP, sinP, dist, fov),
          project([x0, y1, z1], cosY, sinY, cosP, sinP, dist, fov),
        ];

        const baseColor =
          b.severity === "hard_clash"
            ? pal.clashRed
            : b.severity === "clearance_violation"
              ? pal.warnAmber
              : resolveColorToken(b.color, pal.series[b.idx % pal.series.length]);

        BOX_FACES.forEach((fIdx) => {
          const pts = fIdx.map((i) => verts[i]);
          const avgDepth = (pts[0].depth + pts[1].depth + pts[2].depth + pts[3].depth) * 0.25;
          const cross =
            (pts[1].x - pts[0].x) * (pts[2].y - pts[0].y) -
            (pts[1].y - pts[0].y) * (pts[2].x - pts[0].x);
          const frontFacing = cross < 0;
          allFaces.push({ pts, avgDepth, frontFacing, baseColor, severity: b.severity });
        });

        const anchor = project(
          [(x0 + x1) * 0.5, y1 + 0.04, (z0 + z1) * 0.5],
          cosY, sinY, cosP, sinP, dist, fov
        );
        labelAnchors.push({
          x: anchor.x,
          y: anchor.y,
          depth: anchor.depth,
          text: b.id,
          severity: b.severity,
          color: baseColor,
        });
      });

      allFaces.sort((a, b) => b.avgDepth - a.avgDepth);

      allFaces.forEach((f) => {
        const pts = f.pts;
        ctx.beginPath();
        ctx.moveTo(pts[0].x, pts[0].y);
        ctx.lineTo(pts[1].x, pts[1].y);
        ctx.lineTo(pts[2].x, pts[2].y);
        ctx.lineTo(pts[3].x, pts[3].y);
        ctx.closePath();

        let alpha = f.frontFacing ? 0.24 : 0.10;
        if (f.severity === "hard_clash") alpha = f.frontFacing ? 0.36 : 0.16;
        else if (f.severity === "clearance_violation") alpha = f.frontFacing ? 0.30 : 0.14;

        ctx.fillStyle = hexToRgba(f.baseColor, alpha);
        ctx.fill();

        ctx.strokeStyle = hexToRgba(f.baseColor, f.frontFacing ? 0.95 : 0.55);
        ctx.lineWidth = f.severity === "hard_clash" ? (f.frontFacing ? 2.2 : 1.3) : (f.frontFacing ? 1.5 : 0.9);
        ctx.stroke();
      });

      // 3. Draw clash intersection markers if provided
      clashes.forEach((c) => {
        if (!Array.isArray(c.overlap_center) || c.overlap_center.length < 3) return;
        const np = normPoint(Number(c.overlap_center[0]), Number(c.overlap_center[1]), Number(c.overlap_center[2]));
        const pt = project(np, cosY, sinY, cosP, sinP, dist, fov);
        const markerColor = c.severity === "hard_clash" ? pal.clashRed : pal.warnAmber;
        const r = 7;
        ctx.save();
        ctx.strokeStyle = markerColor;
        ctx.fillStyle = hexToRgba(markerColor, 0.28);
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(pt.x, pt.y - r);
        ctx.lineTo(pt.x + r, pt.y);
        ctx.lineTo(pt.x, pt.y + r);
        ctx.lineTo(pt.x - r, pt.y);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      });

      // 4. Draw box ID labels (back-to-front)
      labelAnchors.sort((a, b) => b.depth - a.depth);
      ctx.font = "600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      labelAnchors.forEach((lb) => {
        const padX = 5;
        const boxH = 17;
        const textW = ctx.measureText(lb.text).width;
        const lx = Math.max(textW * 0.5 + 8, Math.min(width - textW * 0.5 - 8, lb.x));
        const ly = Math.max(14, Math.min(height - 14, lb.y));

        ctx.fillStyle = pal.labelBg;
        ctx.strokeStyle = lb.severity ? lb.color : pal.labelBorder;
        ctx.lineWidth = lb.severity ? 1.4 : 1;
        ctx.beginPath();
        ctx.roundRect
          ? ctx.roundRect(lx - textW * 0.5 - padX, ly - boxH * 0.5, textW + padX * 2, boxH, 4)
          : ctx.rect(lx - textW * 0.5 - padX, ly - boxH * 0.5, textW + padX * 2, boxH);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = lb.severity ? lb.color : pal.ink;
        ctx.fillText(lb.text, lx, ly + 0.5);
      });

      // 5. Draw X/Y/Z axis triad gizmo in bottom-left corner
      const gx = 38;
      const gy = height - 38;
      const axisLen = 22;
      const axes = [
        { label: "X", vec: [1, 0, 0], color: pal.clashRed },
        { label: "Y", vec: [0, 0, 1], color: pal.isDark ? "#73b597" : "#2f6b53" },
        { label: "Z", vec: [0, 1, 0], color: pal.isDark ? "#7da8c9" : "#2e5a7d" },
      ];
      const projectedAxes = axes.map((ax) => {
        const v = ax.vec;
        const x1 = v[0] * cosY - v[2] * sinY;
        const z1 = v[0] * sinY + v[2] * cosY;
        const y2 = v[1] * cosP - z1 * sinP;
        const z2 = v[1] * sinP + z1 * cosP;
        return {
          label: ax.label,
          color: ax.color,
          px: gx + x1 * axisLen,
          py: gy - y2 * axisLen,
          depth: z2,
        };
      });
      projectedAxes.sort((a, b) => b.depth - a.depth);
      ctx.font = "700 10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      projectedAxes.forEach((ax) => {
        ctx.strokeStyle = ax.color;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(gx, gy);
        ctx.lineTo(ax.px, ax.py);
        ctx.stroke();

        ctx.fillStyle = ax.color;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const dx = ax.px - gx;
        const dy = ax.py - gy;
        const len = Math.hypot(dx, dy) || 1;
        ctx.fillText(ax.label, ax.px + (dx / len) * 9, ax.py + (dy / len) * 9);
      });
    }

    function scheduleLoop() {
      if (destroyed) return;
      draw();
      if (autoRotate && !dragging) {
        yaw += 0.008;
        rafId = window.requestAnimationFrame(scheduleLoop);
      } else {
        rafId = 0;
      }
    }

    function stopLoop() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
    }

    // Pointer / Touch drag-to-orbit
    function onPointerDown(e) {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
      if (typeof canvas.setPointerCapture === "function") {
        try { canvas.setPointerCapture(e.pointerId); } catch (_err) { /* noop */ }
      }
    }
    function onPointerMove(e) {
      if (!dragging) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      yaw += dx * 0.009;
      pitch = Math.max(-1.35, Math.min(1.35, pitch + dy * 0.009));
      draw();
    }
    function onPointerUp(e) {
      if (!dragging) return;
      dragging = false;
      if (typeof canvas.releasePointerCapture === "function") {
        try { canvas.releasePointerCapture(e.pointerId); } catch (_err) { /* noop */ }
      }
      if (autoRotate && !rafId) scheduleLoop();
    }

    function onKeyDown(e) {
      let handled = true;
      if (e.key === "ArrowLeft") yaw -= 0.12;
      else if (e.key === "ArrowRight") yaw += 0.12;
      else if (e.key === "ArrowUp") pitch = Math.max(-1.35, pitch - 0.10);
      else if (e.key === "ArrowDown") pitch = Math.min(1.35, pitch + 0.10);
      else if (e.key === "r" || e.key === "R") {
        yaw = DEFAULT_YAW;
        pitch = DEFAULT_PITCH;
        zoom = DEFAULT_ZOOM;
      } else if (e.key === "+" || e.key === "=") {
        zoom = Math.min(2.4, zoom + 0.15);
      } else if (e.key === "-") {
        zoom = Math.max(0.55, zoom - 0.15);
      } else {
        handled = false;
      }
      if (handled) {
        e.preventDefault();
        draw();
      }
    }

    canvas.addEventListener("pointerdown", onPointerDown);
    canvas.addEventListener("pointermove", onPointerMove);
    canvas.addEventListener("pointerup", onPointerUp);
    canvas.addEventListener("pointercancel", onPointerUp);
    canvas.addEventListener("keydown", onKeyDown);

    btnReset.addEventListener("click", () => {
      yaw = DEFAULT_YAW;
      pitch = DEFAULT_PITCH;
      zoom = DEFAULT_ZOOM;
      draw();
    });

    btnAuto.addEventListener("click", () => {
      autoRotate = !autoRotate;
      btnAuto.setAttribute("aria-pressed", autoRotate ? "true" : "false");
      btnAuto.textContent = autoRotate ? "Auto-Rotate: On" : "Auto-Rotate: Off";
      if (autoRotate) {
        scheduleLoop();
      } else {
        stopLoop();
        draw();
      }
    });

    btnZoomIn.addEventListener("click", () => {
      zoom = Math.min(2.4, zoom + 0.18);
      draw();
    });
    btnZoomOut.addEventListener("click", () => {
      zoom = Math.max(0.55, zoom - 0.18);
      draw();
    });

    let resizeObs = null;
    if (typeof ResizeObserver === "function") {
      resizeObs = new ResizeObserver(() => draw());
      resizeObs.observe(stage);
    }
    const onWinResize = () => draw();
    window.addEventListener("resize", onWinResize);

    const themeObs = new MutationObserver(() => draw());
    themeObs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

    target._sf3dCleanup = () => {
      destroyed = true;
      stopLoop();
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      canvas.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("resize", onWinResize);
      if (resizeObs) resizeObs.disconnect();
      themeObs.disconnect();
    };

    if (autoRotate) scheduleLoop();
    else draw();

    return {
      redraw: draw,
      resetView: () => {
        yaw = DEFAULT_YAW;
        pitch = DEFAULT_PITCH;
        zoom = DEFAULT_ZOOM;
        draw();
      },
      destroy: () => {
        if (target._sf3dCleanup) target._sf3dCleanup();
      },
    };
  }

  window.sfRender3DScene = sfRender3DScene;
})();
