/* Safe DOM & SVG helpers for Science Wing apps and Unified Portal (zero HTML string injection) */
window.ScienceKit = (() => {
  const STANDALONE_ROOTS = new Set([
    "app",
    "app.html",
    "landing",
    "landing.html",
    "deck",
    "deck.html",
    "whitepaper",
    "whitepaper.html",
    "one-pager",
    "one-pager.html",
    "one_pager.html",
    "paper-to-startup",
    "paper-to-startup.html",
    "factory-ops",
    "factory-ops.html",
    "api",
    "ux-kit",
    "deck-kit",
    "whitepaper-kit",
    "security",
    "security.html",
    "pilot",
    "pilot.html",
    "health",
    "index.html"
  ]);

  const ALLOWED_PILL_VARIANTS = new Set(["verified", "warn", "danger", "accent", ""]);

  function resolveContainer(target) {
    if (!target) return null;
    if (typeof target === "string") return document.getElementById(target);
    return target instanceof Element ? target : null;
  }

  function appUrl(path) {
    const raw = String(path == null ? "/" : path);
    if (/^(?:https?:)?\/\//i.test(raw)) return raw;
    const norm = raw.startsWith("/") ? raw : `/${raw}`;
    if (norm.startsWith("/ux-kit/") || norm.startsWith("/deck-kit/") || norm.startsWith("/whitepaper-kit/")) return norm;

    const segs = window.location.pathname.split("/").filter(Boolean);
    if (
      window.location.protocol.startsWith("http") &&
      segs.length > 0 &&
      !STANDALONE_ROOTS.has(segs[0])
    ) {
      const prefix = `/${segs[0]}`;
      if (norm === prefix || norm.startsWith(`${prefix}/`)) return norm;
      return `${prefix}${norm}`;
    }
    return norm;
  }

  function applyAttrs(node, attrs, isSvg) {
    if (!attrs || typeof attrs !== "object") return;
    for (const [key, val] of Object.entries(attrs)) {
      if (/^on/i.test(key)) {
        throw new Error(`Unsafe event handler attribute rejected: ${key}`);
      }
      if (val === null || val === undefined) continue;

      if (key === "class" || key === "className") {
        if (isSvg) {
          node.setAttribute("class", String(val));
        } else {
          node.className = String(val);
        }
        continue;
      }

      if (key === "style") {
        if (typeof val === "string") {
          node.setAttribute("style", val);
        } else if (typeof val === "object") {
          for (const [prop, sVal] of Object.entries(val)) {
            if (sVal !== null && sVal !== undefined) {
              node.style[prop] = String(sVal);
            }
          }
        }
        continue;
      }

      if (key === "dataset" && typeof val === "object") {
        for (const [dKey, dVal] of Object.entries(val)) {
          if (dVal !== null && dVal !== undefined) {
            node.dataset[dKey] = String(dVal);
          }
        }
        continue;
      }

      if (key === "textContent" && !isSvg) {
        node.textContent = String(val);
        continue;
      }

      if (typeof val === "boolean") {
        if (val) {
          node.setAttribute(key, "");
        } else {
          node.removeAttribute(key);
        }
        continue;
      }

      node.setAttribute(key, String(val));
    }
  }

  function appendChildren(node, children) {
    if (children === null || children === undefined || children === false) return;
    if (Array.isArray(children)) {
      for (const child of children) {
        appendChildren(node, child);
      }
      return;
    }
    if (children instanceof Node) {
      node.appendChild(children);
      return;
    }
    node.appendChild(document.createTextNode(String(children)));
  }

  function el(tag, attrs = null, children = null) {
    const node = document.createElement(String(tag));
    applyAttrs(node, attrs, false);
    appendChildren(node, children);
    return node;
  }

  function svgEl(tag, attrs = null, children = null) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", String(tag));
    applyAttrs(node, attrs, true);
    appendChildren(node, children);
    return node;
  }

  function sanitizeSvgTree(node) {
    const children = Array.from(node.childNodes);
    for (const child of children) {
      if (child.nodeType !== Node.ELEMENT_NODE) continue;
      const local = (child.localName || child.tagName || "").toLowerCase();
      if (local === "script" || local === "foreignobject") {
        child.remove();
        continue;
      }
      const attrs = Array.from(child.attributes || []);
      for (const attr of attrs) {
        const name = attr.name.toLowerCase();
        if (name.startsWith("on")) {
          child.removeAttribute(attr.name);
        } else if ((name === "href" || name === "xlink:href") && /^\s*(?:javascript:|data:text\/html)/i.test(attr.value)) {
          child.removeAttribute(attr.name);
        }
      }
      sanitizeSvgTree(child);
    }
  }

  function mountSvg(container, svgMarkup) {
    const target = resolveContainer(container);
    if (!target) return null;
    if (!svgMarkup || typeof svgMarkup !== "string") {
      target.replaceChildren();
      return null;
    }

    const parser = new DOMParser();
    const doc = parser.parseFromString(svgMarkup, "image/svg+xml");
    const parserError = doc.querySelector("parsererror");
    const root = doc.documentElement;
    if (parserError || !root || (root.localName || "").toLowerCase() !== "svg") {
      target.replaceChildren(
        el("span", { class: "sf-pill sf-pill--warn" }, "Unable to render SVG graphic")
      );
      return null;
    }

    for (const attr of Array.from(root.attributes || [])) {
      if (/^on/i.test(attr.name)) {
        root.removeAttribute(attr.name);
      }
    }
    sanitizeSvgTree(root);

    const imported = document.importNode(root, true);
    imported.style.maxWidth = "100%";
    imported.style.height = "auto";
    target.replaceChildren(imported);
    return imported;
  }

  function pill(text, variant = "") {
    const v = ALLOWED_PILL_VARIANTS.has(String(variant || "")) ? String(variant || "") : "";
    const cls = v ? `sf-pill sf-pill--${v}` : "sf-pill";
    return el("span", { class: cls }, text == null ? "" : String(text));
  }

  function renderTable(container, headers, rows, emptyText = "No records yet.") {
    const target = resolveContainer(container);
    if (!target) return null;
    const hdrs = Array.isArray(headers) ? headers : [];
    const dataRows = Array.isArray(rows) ? rows : [];

    if (dataRows.length === 0) {
      const empty = el("p", { class: "sf-status-region" }, emptyText);
      target.replaceChildren(empty);
      return empty;
    }

    const thead = el(
      "thead",
      null,
      el(
        "tr",
        null,
        hdrs.map((h) => el("th", { scope: "col" }, String(h == null ? "" : h)))
      )
    );

    const tbody = el(
      "tbody",
      null,
      dataRows.map((row) => {
        const cells = Array.isArray(row) ? row : [];
        return el(
          "tr",
          null,
          cells.map((cell) => {
            if (cell instanceof Node) return el("td", null, cell);
            if (cell && typeof cell === "object" && !Array.isArray(cell)) {
              const tdAttrs = cell.className ? { class: cell.className } : null;
              return el("td", tdAttrs, cell.node instanceof Node ? cell.node : String(cell.text == null ? "" : cell.text));
            }
            return el("td", null, String(cell == null ? "" : cell));
          })
        );
      })
    );

    const table = el("table", { class: "sf-table" }, [thead, tbody]);
    target.replaceChildren(table);
    return table;
  }

  function renderDisclosureBanner(container, items) {
    const target = resolveContainer(container);
    if (!target) return null;
    const list = Array.isArray(items) ? items : [];
    if (list.length === 0) {
      target.replaceChildren();
      return null;
    }

    const ul = el(
      "ul",
      { class: "sf-disclosure-list" },
      list.map((item) => {
        if (typeof item === "string") {
          return el("li", { class: "sf-disclosure-item" }, [
            pill("Disclosure", "accent"),
            el("span", null, item)
          ]);
        }
        const obj = item || {};
        const badge = pill(obj.label || "Disclosure", obj.variant || "accent");
        const desc = el("span", null, String(obj.text || ""));
        return el("li", { class: "sf-disclosure-item" }, [badge, desc]);
      })
    );

    const banner = el(
      "section",
      { class: "sf-disclosure-banner", role: "note", "aria-label": "Simulation and verification disclosures" },
      ul
    );
    target.replaceChildren(banner);
    return banner;
  }

  return { appUrl, el, svgEl, mountSvg, renderTable, renderDisclosureBanner, pill };
})();
