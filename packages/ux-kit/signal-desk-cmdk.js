/* Signal Desk Global Foundry Command Palette (Ctrl+K / Cmd+K)
   Zero-dependency, zero-CDN, pure DOM APIs, WCAG 2.1 AA, 390px-safe.
   Exposes:
     window.SignalDeskCmdK = { open, close, toggle, mount }
*/
(function () {
  "use strict";

  var STYLE_ID = "sf-cmdk-styles";
  var BACKDROP_ID = "sf-cmdk-backdrop";
  var TRIGGER_ID = "sf-cmdk-trigger";
  var LISTBOX_ID = "sf-cmdk-listbox";
  var MAX_RESULTS = 60;

  var CONTROL_PLANE_COMMANDS = [
    {
      id: "cp-portal",
      group: "Control Planes",
      title: "Portal",
      subtitle: "Unified Startup Factory Portal & Fleet Directory",
      badge: "Control Plane",
      href: "/",
      keywords: "home index catalog startups wings portal",
    },
    {
      id: "cp-north-star",
      group: "Control Planes",
      title: "North Star",
      subtitle: "Interactive 3D Platform Stack & Guided Role Journeys",
      badge: "Control Plane",
      href: "/north-star",
      keywords: "north star 3d journey stack mars",
    },
    {
      id: "cp-studio",
      group: "Control Planes",
      title: "Foundry Studio",
      subtitle: "Scaffold & Launch New Startups on the Shared Core",
      badge: "Control Plane",
      href: "/studio",
      keywords: "foundry studio scaffold create builder",
    },
    {
      id: "cp-ops",
      group: "Control Planes",
      title: "Fleet Ops",
      subtitle: "Live Fleet Health, Runtime States & Surface Coverage",
      badge: "Control Plane",
      href: "/ops",
      keywords: "fleet ops operations monitoring summary health",
    },
    {
      id: "cp-billing",
      group: "Control Planes",
      title: "Commercial Billing",
      subtitle: "Plans, Metering & Commercial Readiness",
      badge: "Control Plane",
      href: "/billing",
      keywords: "commercial billing plans metering pricing",
    },
    {
      id: "cp-governance",
      group: "Control Planes",
      title: "Enterprise Governance Hub",
      subtitle: "Policy Guardrails, Approvals & Tamper-Evident Audit Trails",
      badge: "Control Plane",
      href: "/governance",
      keywords: "enterprise governance hub policy compliance rbac approvals",
    },
    {
      id: "cp-deploy",
      group: "Control Planes",
      title: "Cloud Deploy & Preflight",
      subtitle: "10-Point Cloud Preflight & Per-Startup Spin-Out / IaC Launcher",
      badge: "Control Plane",
      href: "/deploy",
      keywords: "cloud deploy preflight helm terraform docker render spinout iac",
    },
    {
      id: "cp-demo-theater",
      group: "Control Planes",
      title: "Live Executive Demo Theater",
      subtitle: "1-Click Live 5-Vertical Proof Runner with Real Audit Receipts",
      badge: "Control Plane",
      href: "/demo-theater",
      keywords: "demo theater live proof showcase 5 verticals executive",
    },
    {
      id: "cp-api-docs",
      group: "Control Planes",
      title: "API & SDK Explorer",
      subtitle: "Live OpenAPI 3.1 Specs & Python/TypeScript SDK Downloads",
      badge: "Control Plane",
      href: "/api-docs",
      keywords: "api docs openapi sdk python typescript curl developer",
    },
    {
      id: "cp-security-ops",
      group: "Control Planes",
      title: "Security & Auth Ops",
      subtitle: "68-App Security Scan, Scoped API Keys & Signed Session Tokens",
      badge: "Control Plane",
      href: "/security-ops",
      keywords: "security ops rbac keys tokens scan auth ciso",
    },
    {
      id: "cp-onboarding",
      group: "Control Planes",
      title: "Design Partner Onboarding",
      subtitle: "Guided 4-Step Wizard: Tenant, Key, Live Probe & Launch Kit",
      badge: "Control Plane",
      href: "/onboarding",
      keywords: "onboarding wizard launchpad tenant pilot quickstart",
    },
    {
      id: "cp-webhooks",
      group: "Control Planes",
      title: "Webhooks & Event Integrations",
      subtitle: "SSRF-Protected Endpoints, Signed Delivery & Dead-Letter Replay",
      badge: "Control Plane",
      href: "/webhooks",
      keywords: "webhooks events dlq replay slack pagerduty siem hmac",
    },
    {
      id: "cp-observability",
      group: "Control Planes",
      title: "SRE Observability & SLOs",
      subtitle: "Live Empirical Latency Benchmarks, Cold-Start & Prometheus Metrics",
      badge: "Control Plane",
      href: "/observability",
      keywords: "observability sre slo latency benchmark prometheus metrics",
    },
    {
      id: "cp-audit-explorer",
      group: "Control Planes",
      title: "Cryptographic Audit Explorer",
      subtitle: "Verify Unified SHA-256 Chains & HMAC-Signed Compliance Artifacts",
      badge: "Control Plane",
      href: "/audit-explorer",
      keywords: "audit explorer hmac sha256 verify evidence tamper ledger",
    },
    {
      id: "cp-atlas",
      group: "Control Planes",
      title: "Living Architecture Atlas",
      subtitle: "4-Layer Platform Stack, Reuse Heat Bars & 6 Domain Clusters",
      badge: "Control Plane",
      href: "/atlas",
      keywords: "architecture atlas reuse leverage stack clusters packages",
    },
    {
      id: "cp-compare",
      group: "Control Planes",
      title: "Side-by-Side Startup Compare",
      subtitle: "Compare 2-4 Startups Across Readiness, 3D, OpenAPI & Health",
      badge: "Control Plane",
      href: "/compare",
      keywords: "compare matrix side by side startups openapi health",
    },
    {
      id: "cp-dataroom",
      group: "Control Planes",
      title: "Security Data Room",
      subtitle: "Security Architecture, Verification & Evidence Artifacts",
      badge: "Control Plane",
      href: "/dataroom",
      keywords: "security data room dataroom compliance evidence",
    },
    {
      id: "cp-audit-report",
      group: "Control Planes",
      title: "Executive Audit Report",
      subtitle: "Fleet-Wide Verification & Quality Summary",
      badge: "Control Plane",
      href: "/audit-report",
      keywords: "executive audit report verification summary",
    },
    {
      id: "cp-master-pack",
      group: "Exports",
      title: "Master Data Room (.zip)",
      subtitle: "Download Complete Fleet Security & Diligence Archive",
      badge: "ZIP Export",
      href: "/api/factory/dataroom/master-pack.zip",
      keywords: "master data room zip download export archive pack",
      isDownload: true,
    },
  ];

  var state = {
    mounted: false,
    isOpen: false,
    fleetLoaded: false,
    fleetLoading: false,
    fleetOffline: false,
    fleetStartupCount: 0,
    fleetCommands: [],
    filtered: [],
    activeIndex: 0,
    previousFocus: null,
    keyListenerBound: false,
    els: {},
  };

  function ensureStyles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = [
      ".sf-cmdk-trigger {",
      "  display: inline-flex;",
      "  align-items: center;",
      "  gap: 8px;",
      "  min-height: 40px;",
      "  padding: 6px 12px;",
      "  border-radius: var(--radius, 10px);",
      "  border: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface, #fbf7f0);",
      "  color: var(--ink, #2b2622);",
      "  font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif);",
      "  font-size: 0.875rem;",
      "  font-weight: 600;",
      "  cursor: pointer;",
      "  box-sizing: border-box;",
      "  transition: border-color 0.15s ease, background-color 0.15s ease;",
      "}",
      ".sf-cmdk-trigger:hover {",
      "  border-color: var(--accent, #9a4a22);",
      "  background: var(--surface-alt, #ece4d5);",
      "}",
      ".sf-cmdk-trigger:focus-visible {",
      "  outline: 2px solid var(--accent, #9a4a22);",
      "  outline-offset: 2px;",
      "}",
      ".sf-cmdk-kbd {",
      "  display: inline-block;",
      "  padding: 2px 6px;",
      "  border-radius: 6px;",
      "  border: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface-alt, #ece4d5);",
      "  color: var(--ink-muted, #5a4b41);",
      "  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);",
      "  font-size: 0.75rem;",
      "  font-weight: 600;",
      "  line-height: 1.2;",
      "}",
      ".sf-cmdk-backdrop {",
      "  position: fixed;",
      "  inset: 0;",
      "  z-index: 9999;",
      "  display: flex;",
      "  align-items: flex-start;",
      "  justify-content: center;",
      "  padding: min(10vh, 72px) 12px 16px;",
      "  background: rgba(28, 24, 21, 0.56);",
      "  backdrop-filter: blur(3px);",
      "  box-sizing: border-box;",
      "  overflow-x: hidden;",
      "  overflow-y: auto;",
      "}",
      ".sf-cmdk-backdrop[hidden] {",
      "  display: none;",
      "}",
      ".sf-cmdk-dialog {",
      "  width: 100%;",
      "  max-width: min(640px, calc(100vw - 24px));",
      "  max-height: calc(100vh - 32px);",
      "  display: flex;",
      "  flex-direction: column;",
      "  background: var(--surface, #fbf7f0);",
      "  color: var(--ink, #2b2622);",
      "  border: 1px solid var(--border, #d8cfc0);",
      "  border-radius: calc(var(--radius, 10px) + 2px);",
      "  box-shadow: 0 24px 60px rgba(28, 24, 21, 0.28);",
      "  font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif);",
      "  box-sizing: border-box;",
      "  overflow: hidden;",
      "}",
      "[data-theme='dark'] .sf-cmdk-dialog {",
      "  background: var(--surface, #26201c);",
      "  color: var(--ink, #f3ede2);",
      "  border-color: var(--border, #463a32);",
      "  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55);",
      "}",
      ".sf-cmdk-header {",
      "  display: flex;",
      "  align-items: center;",
      "  gap: 8px;",
      "  padding: 12px 14px;",
      "  border-bottom: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface, #fbf7f0);",
      "  box-sizing: border-box;",
      "}",
      "[data-theme='dark'] .sf-cmdk-header {",
      "  background: var(--surface, #26201c);",
      "  border-bottom-color: var(--border, #463a32);",
      "}",
      ".sf-cmdk-input {",
      "  flex: 1 1 auto;",
      "  min-width: 0;",
      "  min-height: 44px;",
      "  padding: 8px 10px;",
      "  border: 1px solid transparent;",
      "  border-radius: 8px;",
      "  background: var(--surface-alt, #ece4d5);",
      "  color: var(--ink, #2b2622);",
      "  font-family: inherit;",
      "  font-size: 0.95rem;",
      "  box-sizing: border-box;",
      "}",
      "[data-theme='dark'] .sf-cmdk-input {",
      "  background: var(--surface-alt, #2f2823);",
      "  color: var(--ink, #f3ede2);",
      "}",
      ".sf-cmdk-input::placeholder {",
      "  color: var(--ink-muted, #5a4b41);",
      "}",
      "[data-theme='dark'] .sf-cmdk-input::placeholder {",
      "  color: var(--ink-muted, #c9bfb2);",
      "}",
      ".sf-cmdk-input:focus-visible {",
      "  outline: 2px solid var(--accent, #9a4a22);",
      "  outline-offset: 1px;",
      "}",
      ".sf-cmdk-close {",
      "  flex: 0 0 auto;",
      "  min-width: 44px;",
      "  min-height: 44px;",
      "  padding: 6px 10px;",
      "  border-radius: 8px;",
      "  border: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface, #fbf7f0);",
      "  color: var(--ink, #2b2622);",
      "  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);",
      "  font-size: 0.75rem;",
      "  font-weight: 700;",
      "  cursor: pointer;",
      "  box-sizing: border-box;",
      "}",
      "[data-theme='dark'] .sf-cmdk-close {",
      "  background: var(--surface-alt, #2f2823);",
      "  color: var(--ink, #f3ede2);",
      "  border-color: var(--border, #463a32);",
      "}",
      ".sf-cmdk-close:hover {",
      "  border-color: var(--accent, #9a4a22);",
      "}",
      ".sf-cmdk-close:focus-visible {",
      "  outline: 2px solid var(--accent, #9a4a22);",
      "  outline-offset: 2px;",
      "}",
      ".sf-cmdk-status {",
      "  padding: 6px 14px;",
      "  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);",
      "  font-size: 0.75rem;",
      "  color: var(--ink-muted, #5a4b41);",
      "  background: var(--surface-alt, #ece4d5);",
      "  border-bottom: 1px solid var(--border, #d8cfc0);",
      "  box-sizing: border-box;",
      "}",
      "[data-theme='dark'] .sf-cmdk-status {",
      "  color: var(--ink-muted, #c9bfb2);",
      "  background: var(--surface-alt, #2f2823);",
      "  border-bottom-color: var(--border, #463a32);",
      "}",
      ".sf-cmdk-list {",
      "  list-style: none;",
      "  margin: 0;",
      "  padding: 8px;",
      "  overflow-y: auto;",
      "  overflow-x: hidden;",
      "  max-height: min(56vh, 420px);",
      "  box-sizing: border-box;",
      "}",
      ".sf-cmdk-option {",
      "  display: flex;",
      "  align-items: center;",
      "  justify-content: space-between;",
      "  gap: 10px;",
      "  padding: 10px 12px;",
      "  margin-bottom: 4px;",
      "  border-radius: 8px;",
      "  border: 1px solid transparent;",
      "  cursor: pointer;",
      "  box-sizing: border-box;",
      "  min-width: 0;",
      "}",
      ".sf-cmdk-option:last-child {",
      "  margin-bottom: 0;",
      "}",
      ".sf-cmdk-option:hover {",
      "  background: var(--surface-alt, #ece4d5);",
      "}",
      "[data-theme='dark'] .sf-cmdk-option:hover {",
      "  background: var(--surface-alt, #2f2823);",
      "}",
      ".sf-cmdk-option[aria-selected='true'] {",
      "  background: var(--surface-alt, #ece4d5);",
      "  border-color: var(--accent, #9a4a22);",
      "}",
      "[data-theme='dark'] .sf-cmdk-option[aria-selected='true'] {",
      "  background: var(--surface-alt, #2f2823);",
      "  border-color: var(--accent, #c96b3b);",
      "}",
      ".sf-cmdk-opt-main {",
      "  display: flex;",
      "  flex-direction: column;",
      "  min-width: 0;",
      "  flex: 1 1 auto;",
      "}",
      ".sf-cmdk-opt-title {",
      "  font-size: 0.92rem;",
      "  font-weight: 700;",
      "  color: var(--ink, #2b2622);",
      "  overflow: hidden;",
      "  text-overflow: ellipsis;",
      "  white-space: nowrap;",
      "}",
      "[data-theme='dark'] .sf-cmdk-opt-title {",
      "  color: var(--ink, #f3ede2);",
      "}",
      ".sf-cmdk-opt-sub {",
      "  font-size: 0.78rem;",
      "  color: var(--ink-muted, #5a4b41);",
      "  overflow: hidden;",
      "  text-overflow: ellipsis;",
      "  white-space: nowrap;",
      "  margin-top: 2px;",
      "}",
      "[data-theme='dark'] .sf-cmdk-opt-sub {",
      "  color: var(--ink-muted, #c9bfb2);",
      "}",
      ".sf-cmdk-opt-badge {",
      "  flex: 0 0 auto;",
      "  padding: 3px 8px;",
      "  border-radius: 999px;",
      "  border: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface, #fbf7f0);",
      "  color: var(--accent, #9a4a22);",
      "  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);",
      "  font-size: 0.72rem;",
      "  font-weight: 700;",
      "  white-space: nowrap;",
      "}",
      "[data-theme='dark'] .sf-cmdk-opt-badge {",
      "  background: var(--surface, #26201c);",
      "  border-color: var(--border, #463a32);",
      "  color: var(--accent, #c96b3b);",
      "}",
      ".sf-cmdk-empty {",
      "  padding: 24px 14px;",
      "  text-align: center;",
      "  font-size: 0.88rem;",
      "  color: var(--ink-muted, #5a4b41);",
      "}",
      ".sf-cmdk-footer {",
      "  display: flex;",
      "  align-items: center;",
      "  justify-content: space-between;",
      "  flex-wrap: wrap;",
      "  gap: 8px;",
      "  padding: 8px 14px;",
      "  border-top: 1px solid var(--border, #d8cfc0);",
      "  background: var(--surface-alt, #ece4d5);",
      "  color: var(--ink-muted, #5a4b41);",
      "  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);",
      "  font-size: 0.72rem;",
      "  box-sizing: border-box;",
      "}",
      "[data-theme='dark'] .sf-cmdk-footer {",
      "  background: var(--surface-alt, #2f2823);",
      "  border-top-color: var(--border, #463a32);",
      "  color: var(--ink-muted, #c9bfb2);",
      "}",
      "@media (max-width: 480px) {",
      "  .sf-cmdk-backdrop {",
      "    padding: 12px;",
      "  }",
      "  .sf-cmdk-option {",
      "    flex-direction: column;",
      "    align-items: flex-start;",
      "    gap: 6px;",
      "  }",
      "  .sf-cmdk-opt-title, .sf-cmdk-opt-sub {",
      "    white-space: normal;",
      "    word-break: break-word;",
      "  }",
      "}",
    ].join("\n");
    document.head.appendChild(style);
  }

  function humanizeSlug(slug) {
    return String(slug || "")
      .split("-")
      .filter(Boolean)
      .map(function (part) {
        return part.charAt(0).toUpperCase() + part.slice(1);
      })
      .join(" ");
  }

  function buildStartupCommands(startups) {
    var items = [];
    if (!Array.isArray(startups)) return items;
    for (var i = 0; i < startups.length; i += 1) {
      var s = startups[i];
      if (!s || !s.slug) continue;
      var slug = String(s.slug).trim();
      if (!slug) continue;
      var title = String(s.title || humanizeSlug(slug)).trim();
      var runtimeState = String(s.runtime_state || "lazy-standby");
      var baseKw = [slug, title.toLowerCase(), runtimeState].join(" ");

      items.push({
        id: "st-" + slug + "-landing",
        group: "Startups",
        slug: slug,
        title: title + " — Open Landing",
        subtitle: "/" + slug + "/ · " + runtimeState,
        badge: "Landing",
        href: "/" + slug + "/",
        keywords: baseKw + " landing home overview",
        defaultPriority: true,
      });
      items.push({
        id: "st-" + slug + "-app",
        group: "Startups",
        slug: slug,
        title: title + " — Open Workbench",
        subtitle: "/" + slug + "/app · Interactive application",
        badge: "Workbench",
        href: "/" + slug + "/app",
        keywords: baseKw + " workbench app live",
        defaultPriority: false,
      });
      items.push({
        id: "st-" + slug + "-diligence",
        group: "Exports",
        slug: slug,
        title: title + " — Diligence Pack",
        subtitle: "/api/factory/diligence-pack/" + slug,
        badge: "Diligence",
        href: "/api/factory/diligence-pack/" + slug,
        keywords: baseKw + " diligence pack export pdf audit",
        isDownload: true,
        defaultPriority: false,
      });
      items.push({
        id: "st-" + slug + "-spinout",
        group: "Exports",
        slug: slug,
        title: title + " — Spin-Out Repo",
        subtitle: "/api/factory/export-bundle/" + slug,
        badge: "Spin-Out",
        href: "/api/factory/export-bundle/" + slug,
        keywords: baseKw + " spin-out spinout repo bundle export zip",
        isDownload: true,
        defaultPriority: false,
      });
      items.push({
        id: "st-" + slug + "-iac",
        group: "Exports",
        slug: slug,
        title: title + " — Cloud IaC Pack",
        subtitle: "/api/factory/iac-pack/" + slug,
        badge: "IaC",
        href: "/api/factory/iac-pack/" + slug,
        keywords: baseKw + " cloud iac terraform deploy infrastructure pack",
        isDownload: true,
        defaultPriority: false,
      });
    }
    return items;
  }

  function getAllCommands() {
    return CONTROL_PLANE_COMMANDS.concat(state.fleetCommands);
  }

  function scoreCommand(cmd, tokens) {
    var hay = [
      cmd.title || "",
      cmd.subtitle || "",
      cmd.badge || "",
      cmd.group || "",
      cmd.slug || "",
      cmd.href || "",
      cmd.keywords || "",
    ]
      .join(" ")
      .toLowerCase();

    for (var i = 0; i < tokens.length; i += 1) {
      if (hay.indexOf(tokens[i]) === -1) {
        return -1;
      }
    }

    var score = 10;
    var titleLower = (cmd.title || "").toLowerCase();
    var slugLower = (cmd.slug || "").toLowerCase();
    var fullQuery = tokens.join(" ");

    if (slugLower && slugLower === fullQuery) score += 100;
    else if (slugLower && slugLower.indexOf(fullQuery) === 0) score += 60;
    if (titleLower.indexOf(fullQuery) === 0) score += 50;
    if (titleLower.indexOf(fullQuery) !== -1) score += 25;
    if (!cmd.slug) score += 5;
    return score;
  }

  function filterCommands(rawQuery) {
    var query = String(rawQuery || "").trim().toLowerCase();
    var all = getAllCommands();

    if (!query) {
      var initial = CONTROL_PLANE_COMMANDS.slice();
      for (var i = 0; i < state.fleetCommands.length; i += 1) {
        if (state.fleetCommands[i].defaultPriority) {
          initial.push(state.fleetCommands[i]);
        }
        if (initial.length >= MAX_RESULTS) break;
      }
      return initial;
    }

    var tokens = query.split(/\s+/).filter(Boolean);
    var scored = [];
    for (var j = 0; j < all.length; j += 1) {
      var s = scoreCommand(all[j], tokens);
      if (s > 0) {
        scored.push({ cmd: all[j], score: s, order: j });
      }
    }
    scored.sort(function (a, b) {
      if (b.score !== a.score) return b.score - a.score;
      return a.order - b.order;
    });

    var out = [];
    var limit = Math.min(scored.length, MAX_RESULTS);
    for (var k = 0; k < limit; k += 1) {
      out.push(scored[k].cmd);
    }
    return out;
  }

  function updateStatusText() {
    var statusEl = state.els.status;
    if (!statusEl) return;
    var parts = [];
    if (state.fleetLoading) {
      parts.push("Indexing fleet startups...");
    } else if (state.fleetOffline) {
      parts.push("Offline fallback — built-in control planes ready");
    } else if (state.fleetLoaded) {
      parts.push(
        state.fleetStartupCount +
          " startups indexed + " +
          CONTROL_PLANE_COMMANDS.length +
          " control plane actions"
      );
    } else {
      parts.push(CONTROL_PLANE_COMMANDS.length + " control plane actions ready");
    }
    parts.push(state.filtered.length + " shown");
    statusEl.textContent = parts.join(" · ");
  }

  function syncSelectionDom() {
    var listEl = state.els.list;
    var inputEl = state.els.input;
    if (!listEl || !inputEl) return;

    var options = listEl.querySelectorAll("[role='option']");
    if (options.length === 0) {
      inputEl.removeAttribute("aria-activedescendant");
      return;
    }

    if (state.activeIndex < 0) state.activeIndex = 0;
    if (state.activeIndex >= options.length) state.activeIndex = options.length - 1;

    for (var i = 0; i < options.length; i += 1) {
      var isSelected = i === state.activeIndex;
      options[i].setAttribute("aria-selected", isSelected ? "true" : "false");
      if (isSelected) {
        inputEl.setAttribute("aria-activedescendant", options[i].id);
        if (typeof options[i].scrollIntoView === "function") {
          options[i].scrollIntoView({ block: "nearest" });
        }
      }
    }
  }

  function executeCommand(cmd) {
    if (!cmd || !cmd.href) return;
    close();
    window.location.assign(cmd.href);
  }

  function renderResults() {
    var listEl = state.els.list;
    if (!listEl) return;

    var query = state.els.input ? state.els.input.value : "";
    state.filtered = filterCommands(query);
    if (state.activeIndex >= state.filtered.length) {
      state.activeIndex = 0;
    }

    var frag = document.createDocumentFragment();
    if (state.filtered.length === 0) {
      var empty = document.createElement("li");
      empty.className = "sf-cmdk-empty";
      empty.setAttribute("role", "presentation");
      empty.textContent = "No matching control planes, startups, or exports.";
      frag.appendChild(empty);
    } else {
      for (var i = 0; i < state.filtered.length; i += 1) {
        (function (idx, cmd) {
          var li = document.createElement("li");
          li.className = "sf-cmdk-option";
          li.id = "sf-cmdk-opt-" + idx;
          li.setAttribute("role", "option");
          li.setAttribute("aria-selected", idx === state.activeIndex ? "true" : "false");
          li.setAttribute("data-href", cmd.href);

          var main = document.createElement("span");
          main.className = "sf-cmdk-opt-main";

          var titleEl = document.createElement("span");
          titleEl.className = "sf-cmdk-opt-title";
          titleEl.textContent = cmd.title;

          var subEl = document.createElement("span");
          subEl.className = "sf-cmdk-opt-sub";
          subEl.textContent = cmd.subtitle;

          main.appendChild(titleEl);
          main.appendChild(subEl);

          var badgeEl = document.createElement("span");
          badgeEl.className = "sf-cmdk-opt-badge";
          badgeEl.textContent = cmd.badge;

          li.appendChild(main);
          li.appendChild(badgeEl);

          li.addEventListener("mouseenter", function () {
            state.activeIndex = idx;
            syncSelectionDom();
          });
          li.addEventListener("click", function () {
            executeCommand(cmd);
          });

          frag.appendChild(li);
        })(i, state.filtered[i]);
      }
    }

    listEl.replaceChildren(frag);
    syncSelectionDom();
    updateStatusText();
  }

  function loadFleetIndexIfNeeded() {
    if (state.fleetLoaded || state.fleetLoading) return;
    if (typeof window.fetch !== "function") {
      state.fleetOffline = true;
      updateStatusText();
      return;
    }

    state.fleetLoading = true;
    updateStatusText();

    window
      .fetch("/api/factory/ops/summary", {
        method: "GET",
        headers: { Accept: "application/json" },
      })
      .then(function (resp) {
        if (!resp.ok) {
          throw new Error("HTTP " + resp.status);
        }
        return resp.json();
      })
      .then(function (data) {
        var startups = data && Array.isArray(data.startups) ? data.startups : [];
        state.fleetCommands = buildStartupCommands(startups);
        state.fleetStartupCount = startups.length;
        state.fleetLoaded = true;
        state.fleetOffline = false;
      })
      .catch(function () {
        state.fleetOffline = true;
      })
      .finally(function () {
        state.fleetLoading = false;
        renderResults();
      });
  }

  function ensureDialogDom() {
    if (document.getElementById(BACKDROP_ID)) {
      state.els.backdrop = document.getElementById(BACKDROP_ID);
      state.els.dialog = state.els.backdrop.querySelector("[role='dialog']");
      state.els.input = state.els.backdrop.querySelector(".sf-cmdk-input");
      state.els.closeBtn = state.els.backdrop.querySelector(".sf-cmdk-close");
      state.els.status = state.els.backdrop.querySelector(".sf-cmdk-status");
      state.els.list = document.getElementById(LISTBOX_ID);
      return;
    }

    var backdrop = document.createElement("div");
    backdrop.id = BACKDROP_ID;
    backdrop.className = "sf-cmdk-backdrop";
    backdrop.hidden = true;

    var dialog = document.createElement("div");
    dialog.className = "sf-cmdk-dialog";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-label", "Global Foundry Command Palette");

    var header = document.createElement("div");
    header.className = "sf-cmdk-header";

    var input = document.createElement("input");
    input.type = "search";
    input.className = "sf-cmdk-input";
    input.placeholder = "Search startups, control planes, Diligence, Spin-Out, or IaC...";
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-expanded", "true");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-controls", LISTBOX_ID);
    input.setAttribute("aria-label", "Search startups, control planes, and exports");
    input.autocomplete = "off";
    input.spellcheck = false;

    var closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "sf-cmdk-close";
    closeBtn.setAttribute("aria-label", "Close command palette");
    closeBtn.textContent = "ESC";

    header.appendChild(input);
    header.appendChild(closeBtn);

    var status = document.createElement("div");
    status.className = "sf-cmdk-status";
    status.setAttribute("aria-live", "polite");

    var list = document.createElement("ul");
    list.id = LISTBOX_ID;
    list.className = "sf-cmdk-list";
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", "Command palette results");

    var footer = document.createElement("div");
    footer.className = "sf-cmdk-footer";

    var navHint = document.createElement("span");
    navHint.textContent = "Up/Down navigate · Enter open · Esc close";
    var shortcutHint = document.createElement("span");
    shortcutHint.textContent = "Ctrl+K / Cmd+K";
    footer.appendChild(navHint);
    footer.appendChild(shortcutHint);

    dialog.appendChild(header);
    dialog.appendChild(status);
    dialog.appendChild(list);
    dialog.appendChild(footer);
    backdrop.appendChild(dialog);
    document.body.appendChild(backdrop);

    backdrop.addEventListener("click", function (e) {
      if (e.target === backdrop) {
        close();
      }
    });

    closeBtn.addEventListener("click", function () {
      close();
    });

    input.addEventListener("input", function () {
      state.activeIndex = 0;
      renderResults();
    });

    dialog.addEventListener("keydown", function (e) {
      if (!state.isOpen) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (state.filtered.length > 0) {
          state.activeIndex = (state.activeIndex + 1) % state.filtered.length;
          syncSelectionDom();
        }
        return;
      }

      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (state.filtered.length > 0) {
          state.activeIndex =
            (state.activeIndex - 1 + state.filtered.length) % state.filtered.length;
          syncSelectionDom();
        }
        return;
      }

      if (e.key === "Enter") {
        if (document.activeElement === closeBtn) {
          return;
        }
        if (state.filtered.length > 0 && state.filtered[state.activeIndex]) {
          e.preventDefault();
          executeCommand(state.filtered[state.activeIndex]);
        }
        return;
      }

      if (e.key === "Tab") {
        var focusables = [input, closeBtn];
        var idx = focusables.indexOf(document.activeElement);
        e.preventDefault();
        if (e.shiftKey) {
          var prev = idx <= 0 ? focusables.length - 1 : idx - 1;
          focusables[prev].focus();
        } else {
          var next = idx === -1 || idx >= focusables.length - 1 ? 0 : idx + 1;
          focusables[next].focus();
        }
      }
    });

    state.els.backdrop = backdrop;
    state.els.dialog = dialog;
    state.els.input = input;
    state.els.closeBtn = closeBtn;
    state.els.status = status;
    state.els.list = list;
  }

  function injectNavTrigger() {
    if (document.getElementById(TRIGGER_ID)) return;
    var nav =
      document.querySelector("header .sf-nav") ||
      document.querySelector("nav.sf-nav") ||
      document.querySelector(".sf-nav");
    if (!nav) return;

    var btn = document.createElement("button");
    btn.id = TRIGGER_ID;
    btn.type = "button";
    btn.className = "sf-btn sf-cmdk-trigger";
    btn.setAttribute("aria-haspopup", "dialog");
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-label", "Search (Ctrl+K)");

    var label = document.createElement("span");
    label.textContent = "Search";
    var kbd = document.createElement("kbd");
    kbd.className = "sf-cmdk-kbd";
    kbd.textContent = "Ctrl+K";

    btn.appendChild(label);
    btn.appendChild(kbd);
    btn.addEventListener("click", function () {
      open();
    });

    var themeBtn = nav.querySelector("#sf-theme-toggle");
    if (themeBtn && themeBtn.parentNode === nav) {
      nav.insertBefore(btn, themeBtn);
    } else {
      nav.appendChild(btn);
    }
  }

  function bindGlobalKeys() {
    if (state.keyListenerBound) return;
    state.keyListenerBound = true;
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && !e.altKey && String(e.key || "").toLowerCase() === "k") {
        e.preventDefault();
        toggle();
        return;
      }
      if (e.key === "Escape" && state.isOpen) {
        e.preventDefault();
        close();
      }
    });
  }

  function mount() {
    if (!document.body || !document.head) return;
    ensureStyles();
    ensureDialogDom();
    injectNavTrigger();
    bindGlobalKeys();
    state.mounted = true;
  }

  function open() {
    if (!state.mounted) mount();
    if (!state.els.backdrop) return;
    if (state.isOpen) {
      if (state.els.input) state.els.input.focus();
      return;
    }

    state.previousFocus =
      document.activeElement && typeof document.activeElement.focus === "function"
        ? document.activeElement
        : null;
    state.isOpen = true;
    state.activeIndex = 0;
    state.els.backdrop.hidden = false;

    var trigger = document.getElementById(TRIGGER_ID);
    if (trigger) trigger.setAttribute("aria-expanded", "true");

    if (state.els.input) {
      state.els.input.value = "";
      state.els.input.focus();
    }

    renderResults();
    loadFleetIndexIfNeeded();
  }

  function close() {
    if (!state.isOpen) return;
    state.isOpen = false;
    if (state.els.backdrop) {
      state.els.backdrop.hidden = true;
    }
    var trigger = document.getElementById(TRIGGER_ID);
    if (trigger) trigger.setAttribute("aria-expanded", "false");

    if (state.previousFocus && document.contains(state.previousFocus)) {
      state.previousFocus.focus();
    }
    state.previousFocus = null;
  }

  function toggle() {
    if (state.isOpen) {
      close();
    } else {
      open();
    }
  }

  window.SignalDeskCmdK = {
    open: open,
    close: close,
    toggle: toggle,
    mount: mount,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
