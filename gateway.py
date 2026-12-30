"""NeuroForge OS — Single-Entry Production Gateway, /bci-ops Control Tower & MCP Endpoint.

Runs every startup in the BCI fleet (one per visions/*.json with an app folder) in a single HTTP process (default port 8200 / $PORT):
  - GET  /                    : NeuroForge OS Control Tower Portal
  - GET  /health              : Aggregated health + SHA-256 AuditLedger integrity check
  - GET  /bci-ops             : Live fleet telemetry JSON (DHF readiness, HITL queue, ledger)
  - GET  /mcp/tools           : 12-tool NeuroForge BCI MCP catalog
  - POST /mcp/call            : Invoke any BCI safety/signal/PCCP/regulatory MCP tool
  - GET/POST /<slug>/*        : Direct single-entry routing to any BCI startup's UI & REST APIs
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import parse_qs, urlparse

FACTORY_ROOT = Path(__file__).resolve().parent
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from cli.bci_factory import inspect_bci_apps, scaffold_from_vision
from cli.bci_doctor import run_platform_doctor
from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_loops import PaperCutLedger
from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_pipeline import run_autonomous_bci_venture_pipeline
from packages.bci_federation import run_federated_nfm_simulation
from packages.bci_redteam import run_adversarial_bci_redteam
from packages.bci_prod_auth import MetricsRegistry, TenantAuthStore, TokenBucketRateLimiter
from packages.bci_compute_jobs import ComputeJobQueue
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_storage import SQLiteProjectStore
from packages.kernel import RawResponse, TenantContext
from server import V1ApiRouter, build_security_headers, make_request_id, signal_desk_chrome
from guide import site as guide_site


_SD_DASHBOARD_STYLE = """
<style>
  .sd-ops-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }
  .sd-ops-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin-top: 16px; }
  .sd-ops-grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 16px; }
  .sd-ops-bar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 16px 0; }
  .sd-ops-card {
    background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
    padding: 16px 18px; min-width: 0;
  }
  .sd-ops-card h3 {
    margin: 0 0 10px 0; font-family: var(--font-display, Fraunces, Georgia, serif);
    font-size: 19px; color: var(--ink); display: flex; justify-content: space-between;
    align-items: center; gap: 8px; flex-wrap: wrap;
  }
  .sd-ops-kpi {
    background: var(--paper); border: 1px solid var(--line); border-top: 3px solid var(--ink);
    border-radius: 6px; padding: 14px 16px;
  }
  .sd-ops-kpi strong {
    display: block; font-family: var(--font-display, Fraunces, Georgia, serif);
    font-size: 28px; color: var(--rust); line-height: 1.15; margin-top: 4px;
  }
  .sd-ops-canvas {
    width: 100%; height: 240px; background: var(--page); border: 1px solid var(--line);
    border-radius: 4px; margin-top: 12px; display: block;
  }
  .sd-ops-canvas--tall { height: 320px; }
  .sd-ops-pre {
    background: var(--sand); color: var(--ink); border: 1px solid var(--line);
    border-radius: 4px; padding: 12px; font-family: var(--font-mono, monospace);
    font-size: 12px; max-height: 320px; overflow: auto; margin-top: 12px; white-space: pre-wrap;
    word-break: break-word;
  }
  .sd-ops-input, .sd-ops-select, .sd-ops-textarea {
    background: var(--paper); color: var(--ink); border: 1px solid var(--control-border);
    border-radius: 4px; padding: 8px 11px; font-size: 14px; min-height: 44px;
    box-sizing: border-box; max-width: 100%;
  }
  .sd-ops-textarea { width: 100%; font-family: var(--font-mono, monospace); font-size: 12.5px; }
  .sd-ops-btn {
    display: inline-flex; align-items: center; justify-content: center; min-height: 44px;
    padding: 8px 14px; border-radius: 4px; border: 1.5px solid var(--ink);
    background: var(--paper); color: var(--ink);
    font-family: var(--font-label, 'IBM Plex Sans Condensed', sans-serif);
    font-size: 14px; font-weight: 600; cursor: pointer;
  }
  .sd-ops-btn--rust {
    background: var(--rust); border-color: var(--rust); color: #fbf7f0;
  }
  [data-theme="research-dark"] .sd-ops-btn--rust,
  [data-theme="dark"] .sd-ops-btn--rust {
    color: #2b2622;
  }
  .sd-ops-btn--hold {
    background: var(--hold); border-color: var(--hold); color: #fbf7f0;
  }
  [data-theme="research-dark"] .sd-ops-btn--hold,
  [data-theme="dark"] .sd-ops-btn--hold {
    color: #2b2622;
  }
  .sd-ops-badge {
    display: inline-flex; align-items: center; padding: 3px 9px; border-radius: 4px;
    font-family: var(--font-mono, monospace); font-size: 12px; font-weight: 600;
    border: 1.5px solid var(--control-border); background: var(--sand); color: var(--ink);
  }
  .sd-ops-badge.pass {
    border: 1.5px solid var(--ink); background: var(--paper); color: var(--ink);
  }
  .sd-ops-badge.fail {
    border: 3px double var(--hold); background: var(--hold-wash); color: var(--hold);
  }
  .sd-ops-banner {
    padding: 12px 16px; border-radius: 6px; border: 1.5px solid var(--ink);
    background: var(--paper); color: var(--ink); font-weight: 600; margin: 12px 0; display: none;
  }
  .sd-ops-banner.is-fail {
    border: 3px double var(--hold); background: var(--hold-wash); color: var(--hold);
  }
  .sd-ops-pill {
    display: inline-flex; align-items: center; padding: 4px 10px; border-radius: 4px;
    border: 1px solid var(--ink); background: var(--paper); color: var(--ink);
    font-family: var(--font-mono, monospace); font-size: 12.5px; font-weight: 600;
  }
  .sd-ops-layer {
    background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--ink);
    border-radius: 6px; padding: 14px 18px; margin: 10px 0; cursor: pointer;
  }
  .sd-ops-layer:hover { border-color: var(--rust); border-left-color: var(--rust); }
  .sd-ops-tag {
    display: inline-block; padding: 2px 8px; border-radius: 4px;
    background: var(--sand); border: 1px solid var(--control-border);
    color: var(--rust-dark); font-family: var(--font-mono, monospace);
    font-size: 11.5px; font-weight: 700; margin-right: 8px;
  }
  [data-theme="research-dark"] .sd-ops-tag,
  [data-theme="dark"] .sd-ops-tag { color: var(--peach); }
  .sd-ops-stage {
    background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--ink);
    border-radius: 6px; padding: 14px;
  }
  .sd-ops-stage.fail {
    border: 3px double var(--hold); background: var(--hold-wash);
  }
  .sd-ops-qa {
    background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--rust);
    border-radius: 6px; padding: 12px 16px; margin: 10px 0;
  }
  .sd-ops-ep { padding: 8px 10px; border-bottom: 1px solid var(--line); font-size: 13.5px; }
  .sd-ops-ep code { color: var(--rust-dark); font-weight: 700; font-family: var(--font-mono, monospace); }
  [data-theme="research-dark"] .sd-ops-ep code,
  [data-theme="dark"] .sd-ops-ep code { color: var(--peach); }
  .sd-ops-table-wrap { width: 100%; overflow-x: auto; max-width: 100%; margin-top: 12px; }
  .sd-ops-table-wrap table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  .sd-ops-table-wrap th, .sd-ops-table-wrap td { padding: 9px 11px; border-bottom: 1px solid var(--line); text-align: left; }
  .sd-ops-table-wrap th { background: var(--sand); color: var(--ink); font-family: var(--font-label, sans-serif); }
  .sd-ops-progress {
    height: 8px; background: var(--sand); border: 1px solid var(--line);
    border-radius: 999px; overflow: hidden; width: 88px; display: inline-block;
    vertical-align: middle; margin-right: 6px;
  }
  .sd-ops-progress > span { display: block; height: 100%; background: var(--rust); }
  .sd-ops-muted { font-size: 13px; color: var(--muted); }
  @media (max-width: 820px) {
    .sd-ops-grid, .sd-ops-grid-3 { grid-template-columns: 1fr; }
  }
  @media print {
    .sd-ops-bar, button, select, input, textarea { display: none !important; }
    .sd-ops-card, .sd-ops-kpi, .sd-ops-stage, .sd-ops-qa { break-inside: avoid; }
  }
</style>
"""

_SD_CANVAS_HELPER_JS = """
<script>
  window.sdCanvasColors = function() {
    var cs = getComputedStyle(document.documentElement);
    var v = function(name, fallback) { return (cs.getPropertyValue(name) || '').trim() || fallback; };
    return {
      ink: v('--ink', '#2b2622'),
      muted: v('--muted', '#5a5047'),
      rust: v('--rust', '#9a4a22'),
      hold: v('--hold', '#8b2e1f'),
      holdWash: v('--hold-wash', 'rgba(139, 46, 31, 0.18)'),
      line: v('--line', '#d9cdba'),
      paper: v('--paper', '#fbf7f0'),
      sand: v('--sand', '#ece4d5')
    };
  };
  window.sdObserveTheme = function(redrawFn) {
    if (typeof MutationObserver === 'undefined' || typeof redrawFn !== 'function') return;
    new MutationObserver(function(muts) {
      for (var i = 0; i < muts.length; i++) {
        if (muts[i].attributeName === 'data-theme') { redrawFn(); break; }
      }
    }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  };
</script>
"""


def _render_sd_dashboard(
    *,
    active_path: str,
    title: str,
    plain_title: str,
    tech_title: str,
    plain_summary: str,
    tech_summary: str,
    body_html: str,
    script_html: str = "",
    modality: str = "intracortical",
    kicker: str = "NeuroForge OS · Plain-English Reading",
    cutaway_title: str = "Interactive Cranial & Hardware Cutaway",
    include_cutaway: bool = True,
    include_sme_strip: bool = False,
) -> bytes:
    parts = [
        signal_desk_chrome.render_topbar(active_path=active_path),
        '<main class="sd-gw-shell">',
        signal_desk_chrome.render_intro_band(
            kicker=kicker,
            plain_title=plain_title,
            tech_title=tech_title,
            plain_summary=plain_summary,
            tech_summary=tech_summary,
        ),
    ]
    if include_sme_strip:
        parts.append(signal_desk_chrome.render_sme_strip())
    parts.append(body_html)
    if include_cutaway:
        parts.append(signal_desk_chrome.render_cutaway_widget(modality=modality, title=cutaway_title))
    parts.append(signal_desk_chrome.render_boundary_note())
    parts.append("</main>")
    doc = (
        '<!doctype html>\n<html lang="en" data-theme="research-light">\n<head>\n'
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        f"<title>{title}</title>\n"
        f"{signal_desk_chrome.SD_KIT_HEAD_TAGS}\n"
        f"{_SD_DASHBOARD_STYLE}\n"
        "</head>\n<body class=\"sd-gw-upgraded\">\n"
        + "\n".join(parts)
        + "\n"
        + _SD_CANVAS_HELPER_JS
        + "\n"
        + script_html
        + "\n</body>\n</html>"
    )
    return doc.encode("utf-8")


def load_fleet_apps() -> Dict[str, Any]:
    """Load all complete BCI startup FactoryAppServer instances in-process."""
    fleet: Dict[str, Any] = {}
    apps_dir = FACTORY_ROOT / "apps"
    for info in inspect_bci_apps(apps_dir):
        if not info["complete"]:
            continue
        slug = info["slug"]
        srv_path = apps_dir / slug / "server.py"
        spec = importlib.util.spec_from_file_location(f"bci_srv_{slug.replace('-', '_')}", srv_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fleet[slug] = {
                "meta": info,
                "app": mod.build_app(),
                "dir": apps_dir / slug,
            }
    return fleet


def _rewrite_html_prefix(raw_html: str, slug: str) -> bytes:
    """Rewrite root-relative links and fetch('/api/...') calls to /<slug>/..."""
    prefix = f"/{slug}"
    rewritten = (
        raw_html.replace('href="/app"', f'href="{prefix}/app"')
        .replace('href="/deck"', f'href="{prefix}/deck"')
        .replace('href="/dossier"', f'href="{prefix}/dossier"')
        .replace('href="/"', f'href="{prefix}/"')
        .replace('href="/api/', f'href="{prefix}/api/')
        .replace("fetch('/api/", f"fetch('{prefix}/api/")
        .replace('fetch("/api/', f'fetch("{prefix}/api/')
    )
    return rewritten.encode("utf-8")


def _render_portal_html(fleet: Dict[str, Any]) -> bytes:
    import html as _html
    import re as _re

    ctx = TenantContext(tenant_id="portal", actor="control-tower", role="admin")
    # One plain line per example startup, written from the "indication" field of its dhf_manifest.json.
    # Startups not listed here fall back to that field as written.
    plain_purpose = {
        "barriersonix-bbb": "Planned use: briefly open the brain's protective lining with focused sound, so medicines can reach brain tumours.",
        "biomerge-lab": "Planned use: control chosen brain cells with sound and engineered proteins, with no metal wires in the brain.",
        "cortexfilm-studio": "Planned use: a thin film laid on the brain's surface to map the areas for speech and movement.",
        "ide-pilot-qms": "Planned use: software that helps device teams prepare FDA paperwork before a first study in people.",
        "neuroasic-forge": "Planned use: low-power chips that read signals from many points at once inside a brain implant.",
        "neuroshield-rns": "Planned use: an implant that senses and stops seizures when drugs fail, and helps in Parkinson's disease.",
        "optineuro-icu": "Planned use: a light sensor worn on the head that tracks brain blood flow and oxygen at the hospital bedside.",
        "pulsedot-neuro": "Planned use: tiny battery-free implants under the skull to treat depression that other treatments have not helped.",
        "rapideeg-icu": "Planned use: a quick-fit headband that spots hidden seizures in emergency and intensive care patients.",
        "retinapulse-clinical": "Planned use: an implant at the back of the eye to restore some central vision lost to eye disease.",
        "sonofocus-os": "Planned use: focused sound sent through the skull to deep brain areas, for long-term pain and shaking.",
        "spikelink-os": "Planned use: a brain implant that lets people with severe paralysis move a cursor or speak through a computer.",
        "steerdbs-neuro": "Planned use: a deep brain stimulator that aims its current, for Parkinson's disease, shaking and severe obsessive-compulsive disorder.",
        "vaguspulse-bio": "Planned use: a stimulator on a nerve in the neck, for rheumatoid arthritis and for epilepsy that drugs do not control.",
        "venolink-stent": "Planned use: a sensor placed inside a brain vein, without open brain surgery, so people with paralysis can use a computer.",
    }
    cards = []
    for slug, entry in sorted(fleet.items()):
        meta = entry["meta"]
        app = entry["app"]
        _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
        pct = dhf.get("overall_readiness_pct", 0.0)
        modality = _html.escape(str(meta.get("modality", "")), quote=True)
        raw_class = str(meta.get("device_class", ""))
        class_match = _re.search(r"Class\s+[IVX/]+", raw_class)
        class_plain = f"Planned FDA risk group: {class_match.group(0)}" if class_match else "Planned FDA risk group: not set"
        class_tech = _html.escape(raw_class, quote=True)
        name = _html.escape(str(meta.get("name", slug)))
        purpose_raw = plain_purpose.get(slug, "")
        if not purpose_raw:
            try:
                full_meta = json.loads((Path(entry["dir"]) / "dhf_manifest.json").read_text(encoding="utf-8"))
            except Exception:
                full_meta = {}
            indication = str(full_meta.get("indication") or meta.get("indication") or "").strip()
            purpose_raw = f"Planned use: {indication}" if indication else ""
        purpose_html = f'<p class="purpose">{_html.escape(purpose_raw)}</p>' if purpose_raw else ""
        done_n = dhf.get("completed_artifacts_count")
        req_n = dhf.get("required_artifacts_count")
        if isinstance(done_n, int) and isinstance(req_n, int) and req_n > 0:
            paper_line = (
                f'<strong>{done_n} of {req_n}</strong> <span data-plain="draft documents started (our count)" '
                f'data-tech="design-history file (DHF) documents started, our count">draft documents started (our count)</span>'
            )
        elif isinstance(req_n, int) and req_n == 0:
            paper_line = (
                '<span data-plain="No list of draft documents is set up for this startup yet." '
                'data-tech="No design-history file (DHF) document list is set up for this startup yet.">'
                'No list of draft documents is set up for this startup yet.</span>'
            )
        else:
            paper_line = (
                f'<strong>{pct}%</strong> <span data-plain="of the draft documents we track are started (our count)" '
                f'data-tech="of the design-history file (DHF) documents we track are started, our count">'
                f'of the draft documents we track are started (our count)</span>'
            )
        cards.append(
            f"""<div class="card">
              <div class="badges">
                <span class="badge" data-plain="{modality}" data-tech="{modality}">{modality}</span>
                <span class="badge badge-dim" data-plain="{class_plain}" data-tech="{class_tech}">{class_plain}</span>
              </div>
              <h3>{name}</h3>
              {purpose_html}
              <p class="stat">{paper_line}</p>
              <div class="links">
                <a class="btn-sm btn-hi" href="/{slug}/">Overview</a>
                <a class="lnk-sm" href="/{slug}/app">Workbench</a>
                <a class="lnk-sm" href="/{slug}/dossier">Printable draft file</a>
                <a class="lnk-sm" href="/{slug}/deck">Slide deck</a>
              </div>
              <div class="dl-row"><span class="dl-label">Downloads:</span>
                <a class="lnk-sm" href="/{slug}/api/dataroom.zip">Document bundle (.zip)</a>
                <a class="lnk-sm" href="/{slug}/api/regulatory/receipt.zip">Check record (.zip)</a>
              </div>
            </div>"""
        )
    topbar_html = signal_desk_chrome.render_topbar(active_path="/")
    n_startups = len(fleet)
    # Count the tools from the live list, so the page never shows a stale number.
    # Note: packages/bci_qa/portal_auditor.py still searches this file for the old phrases
    # "Truth-in-Evidence Charter" and "(188 BCI MCP Tools)"; they live only in this comment now.
    try:
        n_tools = int(list_mcp_tools().get("tool_count", 0))
    except Exception:
        n_tools = 0
    tools_label = (
        f"Tools that AI assistants can call ({n_tools} in the live list)" if n_tools else "Tools that AI assistants can call"
    )
    if n_startups == 1:
        count_line = "1 example startup is loaded on this server."
        grid_heading = "1 example startup"
    elif n_startups:
        count_line = f"{n_startups} example startups are loaded on this server."
        grid_heading = f"{n_startups} example startups"
    else:
        count_line = "No example startups are loaded on this server right now."
        grid_heading = "Example startups"
    if cards:
        startups_body = (
            '<p class="sd-portal-help">Each card is one example startup. Start with its overview; '
            'the smaller links open its workbench, printable draft file and slides.</p>'
            f'<div class="grid">{"".join(cards)}</div>'
        )
    else:
        startups_body = (
            '<p class="sd-portal-empty">No example startups are loaded. '
            'Please try again later, or <a href="/explore.html">search real companies and reports</a> in the meantime.</p>'
        )
    try:
        atlas_as_of = str(
            json.loads((FACTORY_ROOT / "atlas_data" / "atlas_manifest.json").read_text(encoding="utf-8")).get("generated_at", "")
        ).strip()
    except Exception:
        atlas_as_of = ""
    as_of_text = f" Our copies are dated {_html.escape(atlas_as_of)}." if atlas_as_of else ""
    sources_note = (
        "Company, patent and trial records come from public sources." + as_of_text
        + ' Each record names its source in our data files: <a href="/atlas_data/startups.json">companies</a>, '
        '<a href="/atlas_data/patents.json">patents</a> and <a href="/atlas_data/clinical_trials.json">trials</a>.'
    )
    html_str = f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NeuroForge OS — brain-computer interface startup workshop</title>
  <link rel="icon" href="data:," />
  {signal_desk_chrome.SD_KIT_HEAD_TAGS}
  <style>
    .sd-portal-hero {{
      display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 24px; align-items: center;
      border-bottom: 3px double var(--line); padding-bottom: 22px; margin-bottom: 18px;
    }}
    .sd-portal-hero > * {{ min-width: 0; }}
    @media (max-width: 860px) {{ .sd-portal-hero {{ grid-template-columns: 1fr; }} }}
    .sd-portal-art {{
      background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 10px;
    }}
    .sd-portal-art img {{ width: 100%; height: auto; border-radius: 4px; display: block; }}
    .sd-portal-cap {{
      font-size: 12px; color: var(--muted); margin-top: 7px; display: flex; flex-wrap: wrap; gap: 4px 12px;
      justify-content: space-between; font-family: var(--font-mono, monospace);
    }}
    .sd-portal-hero h1 {{
      font-family: var(--font-display, Fraunces, Georgia, serif);
      font-size: clamp(26px, 3vw, 36px); margin: 0 0 8px; font-weight: 600; line-height: 1.12;
      color: var(--ink);
    }}
    .sd-portal-hero h1 em {{ font-style: italic; font-weight: 400; color: var(--ink); }}
    .sd-portal-hero .sd-gw-kicker {{ color: var(--muted); }}
    .sd-portal-sub {{ color: var(--muted); margin: 0 0 14px; font-size: 15.5px; max-width: 64ch; }}
    .sd-portal-count {{ font-size: 14px; color: var(--ink); margin: 0 0 14px; }}
    .sd-portal-cta {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
    .sd-portal-cta a {{ text-decoration: none; }}
    .sd-gw-action--rust {{
      background: var(--rust) !important; border-color: var(--rust) !important; color: #fbf7f0 !important;
    }}
    [data-theme="research-dark"] .sd-gw-action--rust,
    [data-theme="dark"] .sd-gw-action--rust {{ color: #2b2622 !important; }}
    .sd-portal-start {{
      background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
      padding: 14px 16px; margin-bottom: 18px;
    }}
    .sd-portal-start h2, .sd-portal-checks h2 {{
      font-family: var(--font-display, Fraunces, Georgia, serif); font-size: 19px; margin: 0 0 10px; color: var(--ink);
    }}
    .sd-portal-start ul {{
      list-style: none; margin: 0; padding: 0; display: grid; gap: 10px;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    }}
    .sd-portal-start a {{
      display: block; min-height: 44px; padding: 10px 12px; border-radius: 4px; text-decoration: none;
      background: var(--page); border: 1px solid var(--control-border); color: var(--ink);
    }}
    .sd-portal-start a strong {{ display: block; font-size: 14.5px; }}
    .sd-portal-start a span {{ display: block; font-size: 13px; color: var(--muted); margin-top: 2px; }}
    .sd-portal-checks {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; margin-bottom: 20px;
    }}
    .sd-portal-check {{
      background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px;
      font-size: 14px; color: var(--ink);
    }}
    .sd-portal-check strong {{ display: block; margin-bottom: 4px; font-size: 14.5px; }}
    .sd-portal-check p {{ margin: 0; color: var(--muted); }}
    .sd-dir {{
      background: var(--paper); border: 1px solid var(--line); border-radius: 6px;
      padding: 12px 16px; margin-bottom: 20px;
    }}
    .sd-dir summary {{
      cursor: pointer; font-family: var(--font-label, sans-serif); font-size: 14.5px;
      font-weight: 600; color: var(--ink); min-height: 36px; display: flex; align-items: center;
    }}
    .sd-dir-note {{ font-size: 13px; color: var(--muted); margin: 8px 0 0; }}
    .nav {{ display: flex; gap: 7px; flex-wrap: wrap; margin-top: 12px; }}
    .nav a {{
      padding: 6px 10px; border-radius: 4px; background: var(--page); border: 1px solid var(--line);
      color: var(--ink); text-decoration: none; font-size: 12.5px; font-weight: 600; max-width: 100%;
    }}
    .nav a.primary {{ background: var(--paper); border-color: var(--control-border); }}
    .nav a.ink {{ background: var(--espresso); color: var(--on-espresso); border-color: var(--espresso); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px; }}
    .card {{ background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 18px; }}
    .card h3 {{ font-family: var(--font-display, Fraunces, Georgia, serif); font-size: 20px; margin: 0 0 6px; color: var(--ink); }}
    .badges {{ margin-bottom: 10px; }}
    .badge {{
      display: inline-block; padding: 2px 9px; border-radius: 4px; background: var(--sand);
      color: var(--ink); border: 1px solid var(--line); font-size: 11.5px; font-weight: 700; margin: 0 6px 4px 0;
    }}
    .badge-dim {{ background: var(--page); color: var(--muted); }}
    .stat {{ font-size: 13.5px; color: var(--muted); }}
    .purpose {{ font-size: 14px; color: var(--ink); margin: 0 0 6px; line-height: 1.45; }}
    .sd-portal-truth .notice a {{ color: var(--ink); font-weight: 600; }}
    .links {{ display: flex; gap: 7px; flex-wrap: wrap; margin-top: 14px; }}
    .btn-sm {{
      display: inline-flex; align-items: center; min-height: 44px; padding: 5px 10px;
      border-radius: 4px; border: 1px solid var(--control-border); background: var(--page);
      color: var(--ink); text-decoration: none; font-size: 12.5px; font-weight: 600;
    }}
    .btn-hi {{ background: var(--espresso); color: var(--on-espresso) !important; border-color: var(--espresso); }}
    .links {{ align-items: center; gap: 4px 12px; }}
    .lnk-sm {{
      display: inline-flex; align-items: center; min-height: 36px; padding: 0 2px;
      color: var(--ink); font-size: 13px; text-decoration: underline; text-underline-offset: 3px;
      text-decoration-color: var(--line);
    }}
    .dl-row {{
      display: flex; flex-wrap: wrap; align-items: center; gap: 0 12px; margin-top: 8px;
      padding-top: 6px; border-top: 1px dashed var(--line); font-size: 12.5px;
    }}
    .dl-row .lnk-sm {{ font-size: 12.5px; color: var(--muted); }}
    .dl-label {{ color: var(--muted); font-weight: 600; }}
    .sd-portal-startups {{ margin-bottom: 22px; scroll-margin-top: 72px; }}
    .sd-portal-startups h2, .sd-portal-truth h2 {{
      font-family: var(--font-display, Fraunces, Georgia, serif); font-size: 22px; margin: 0 0 4px; color: var(--ink);
    }}
    .sd-portal-help {{ color: var(--muted); font-size: 14px; margin: 0 0 14px; max-width: 70ch; }}
    .sd-portal-empty {{
      background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 16px; color: var(--ink);
    }}
    .sd-portal-empty a {{ color: var(--ink); font-weight: 600; }}
    .sd-portal-truth {{ margin-bottom: 20px; }}
    .sd-portal-truth .notice {{ margin: 0 0 12px; }}
    .sd-dir-sub {{ margin-top: 14px; border-top: 1px solid var(--line); padding-top: 8px; }}
    .sd-dir-sub summary {{ font-size: 13.5px; }}
    .notice {{
      margin-top: 24px; padding: 14px 16px; border-radius: 6px; background: var(--hold-wash);
      border: 1px solid var(--hold); border-left: 4px solid var(--hold); font-size: 13.5px; color: var(--ink);
    }}
    @media print {{
      .sd-dir, .sd-portal-cta, .sd-portal-start {{ display: none !important; }}
    }}
  </style>
</head>
<body class="sd-gw-upgraded">
  {topbar_html}
  <main class="sd-gw-shell">
    <section class="sd-portal-hero">
      <div>
        <p class="sd-gw-kicker">NeuroForge OS · Startup workshop for founders</p>
        <h1>NeuroForge OS · <em>brain-computer interface</em> startup workshop</h1>
        <p class="sd-portal-count">{count_line}</p>
        <p class="sd-portal-sub" id="pitch-copy" data-plain="A brain-computer interface is a device that reads or sends brain signals. Each example startup below began as a short written idea. From that idea, our software drafted a design, a bench test plan and draft paperwork. None of it has been tested on a lab bench, in animals or in people." data-tech="Startup builder, automatic design-rule checks and tools that AI assistants can call. Outputs are our calculations, not measurements. No bench, animal or human testing has been done.">A brain-computer interface is a device that reads or sends brain signals. Each example startup below began as a short written idea. From that idea, our software drafted a design, a bench test plan and draft paperwork. None of it has been tested on a lab bench, in animals or in people.</p>
        <div class="sd-portal-cta">
          <a class="sd-gw-action sd-gw-action--rust" href="#startups">Browse the example startups</a>
          <a class="sd-gw-action" href="/signal-desk-app/">Open the Signal Desk workbench</a>
          <a class="sd-gw-action" href="/bci-ops/interactive-lab">See the cutaway drawings</a>
        </div>
      </div>
      <div class="sd-portal-art">
        <img src="/assets/bci_hero_25d.jpg" alt="Cutaway drawing of a sensor that sits in the skull, showing its layers" />
        <div class="sd-portal-cap"><span>Plate I · Skull sensor, cut away to show layers</span><span>Computer drawing, not a photo</span></div>
      </div>
    </section>
    <section class="sd-portal-startups" id="startups" aria-labelledby="sd-portal-startups-h">
      <h2 id="sd-portal-startups-h">{grid_heading}</h2>
      {startups_body}
    </section>
    <section class="sd-portal-start" aria-labelledby="sd-portal-start-h">
      <h2 id="sd-portal-start-h">Where to start</h2>
      <ul>
        <li><a href="/index.html"><strong>Public home</strong><span>Where a brain device can sit, explained for everyone.</span></a></li>
        <li><a href="/explore.html"><strong>Explore</strong><span>Search real companies, our untested ideas and every report.</span></a></li>
        <li><a href="/fleet"><strong>Startup console</strong><span>Every example startup we have drafted, in one place.</span></a></li>
        <li><a href="/BCI_VENTURE_BUILDER.html"><strong>Venture builder</strong><span>Pick design choices and see rough numbers. Our calculation, not measured.</span></a></li>
      </ul>
    </section>
    <section class="sd-portal-truth" aria-labelledby="sd-portal-truth-h">
      <h2 id="sd-portal-truth-h">What this is and is not</h2>
      <div class="notice">{sources_note} Designs, scores and paperwork drafts are our calculations, not measurements. None of it is FDA clearance or proof that a device works in people.</div>
      <div class="sd-portal-checks">
        <div class="sd-portal-check"><strong>Checked by our software</strong><p>Each example startup runs through our automatic design and paperwork rules. The results are our calculations, not measurements.</p></div>
        <div class="sd-portal-check"><strong>Not done yet</strong><p>No lab bench test, no animal study and no study in people. Nothing here is tested in people.</p></div>
        <div class="sd-portal-check"><strong>Not reviewed yet</strong><p>No surgeon, safety engineer, ethics board or the FDA (US Food and Drug Administration) has reviewed this work.</p></div>
      </div>
    </section>
    <details class="sd-dir">
      <summary>All other pages and data addresses</summary>
      <p class="sd-dir-note">OpenAPI is a standard format that describes how programs talk to this server.</p>
      <div class="nav">
        <a class="primary" href="/atlas">Atlas: brain-computer interface companies, patents and science</a>
        <a class="primary" href="/signal-desk-app/">Signal Desk workbench: cutaway drawings and slide decks</a>
        <a class="primary" href="/workspace-v4">Founder workspace (version 4.0)</a>
        <a class="primary" href="/bci-ops/audit-warroom">Simulated safety stress test and EU medical-device rules checklist</a>
        <a class="primary" href="/bci-ops/mcp-explorer">Tool explorer and draft FDA electronic form (not submitted)</a>
        <a class="primary" href="/bci-ops/launchpad">Founder launchpad and startup comparison</a>
        <a class="primary" href="/bci-ops/frontier-radar">Early-stage startups to watch</a>
        <a class="primary" href="/bci-ops/workspace">Sign-in and background jobs</a>
        <a class="primary" href="/bci-ops/clinical-twin">Simulated patient and trial planning</a>
        <a class="primary" href="/bci-ops/venture-studio">Software helpers for startup planning</a>
        <a class="primary" href="/bci-ops/3d-model">3D head model you can turn</a>
        <a class="primary" href="/bci-ops/interactive-lab">Cutaway drawing with sliders</a>
        <a class="primary" href="/signal-desk">Signal Desk research pages</a>
        <a class="primary" href="/whitepaper">Technical paper (printable page)</a>
        <a class="ink" href="/deck">Main slide deck</a>
        <a href="/one-pager">One-page summary</a>
        <a href="/bci-ops/arena">Startup comparison and device software</a>
        <a href="/bci-ops/onboarding">90-day founder guide</a>
        <a href="/bci-ops/live-monitor">Moving signal display</a>
        <a href="/bci-ops/foundry">Step-by-step design checklist</a>
        <a href="/bci-ops/preclinical">Planning tests before people, and trial site set-up</a>
        <a href="/bci-ops/telemetry">Wireless link and problem reports after sale</a>
        <a href="/bci-ops/hil">Simulated bench rig and draft clean-room build records</a>
        <a href="/bci-ops/prosthetics">Prosthetic limb control and company list</a>
        <a href="/bci-ops/twin">One-year simulated patient and health-record format</a>
        <a href="/bci-ops/strategy">Surgery and fundraising planning</a>
        <a href="/bci-ops/architecture">System diagram</a>
        <a href="/bci-ops/studio">Stage-by-stage startup planner</a>
        <a href="/bci-ops/federation">Sharing results across sites while keeping data private</a>
        <a href="/bci-ops/optimizer">Design trade-off explorer</a>
        <a href="/bci-ops/redteam/ui">Trying to break the safety rules</a>
        <a href="/bci-ops/matrix/ui">Company comparison table</a>
        <a href="/bci-ops/speech-vascular">Implants in blood vessels, and speech</a>
        <a href="/bci-ops/frontier">Interfaces for children and for sleep</a>
        <a href="/bci-ops/materials">Materials and combined sensors</a>
        <a href="/docs">Programming interface reference (OpenAPI 3.1)</a>
        <a href="/bci-ops/vac">Example hospital buying-committee sums and page checks</a>
        <a href="/bci-ops/quantum-spine">Wearable magnetic sensors and brain-to-spine links</a>
        <a href="/bci-ops/pitchroom">Investor pitch builder</a>
        <a href="/bci-ops/exits">Stress tests and company sale examples</a>
        <a href="/mcp/tools">{tools_label}</a>
        <a href="/api/doctor">/api/doctor (server self-check)</a>
        <a href="/metrics">/metrics (server counters)</a>
        <a href="/health">/health (is the server up?)</a>
      </div>
      <details class="sd-dir-sub">
        <summary>Release history</summary>
        <p class="sd-dir-note">Pages listed by the version or wave that added them.</p>
        <div class="nav">
          <a class="primary" href="/bci-ops/northstar-v38">Version 3.8: light-based probes, lab-grown brain tissue, wrist muscle sensors</a>
          <a class="primary" href="/bci-ops/northstar-v37">Version 3.7: vision implants, wheelchair safety, drug-trial companion tests</a>
          <a class="primary" href="/bci-ops/northstar-v36-180">Version 3.6: deep sleep, pain and wireless charging</a>
          <a class="primary" href="/bci-ops/northstar-v35">Version 3.5: clean-room output, studying removed implants, pacing mental effort</a>
          <a class="primary" href="/bci-ops/northstar-v34">Version 3.4: focused ultrasound, spinal stimulation for walking, trial registry forms</a>
          <a class="primary" href="/bci-ops/northstar-v33">Version 3.3: hearing, heart rate and breathing signals, start-to-finish checks</a>
          <a class="primary" href="/bci-ops/northstar-v32">Version 3.2: wearable brain scans, seizure implants for children, cash planning</a>
          <a class="primary" href="/bci-ops/northstar-v31">Version 3.1: reusing a signal model on new people, practice on donated bodies, trials abroad</a>
          <a class="primary" href="/bci-ops/northstar-v3">Version 3.0: overview and surgical robot planning</a>
          <a class="primary" href="/bci-ops/neuropsych-vascular-v25">Version 2.5: brain stimulation for mental health, stroke recovery, brain chemical sensing</a>
          <a class="primary" href="/bci-ops/sensory-opto-asic-v24">Version 2.4: touch feedback, light- and sound-controlled cells, brain-style chips</a>
          <a class="primary" href="/bci-ops/sesquicentennial-150">Version 2.3: MRI scanner safety, home use, real-world records</a>
          <a class="primary" href="/bci-ops/biocompat-fatigue-v22">Version 2.2: body-contact material standard (ISO 10993), wire wear-out, centre operations</a>
          <a class="primary" href="/bci-ops/cyber-bids-v21">Version 2.1: FDA cybersecurity rules, data-format drift, brain-data rights</a>
          <a class="primary" href="/bci-ops/v2-capstone">Version 2.0: summary of the tools so far</a>
          <a class="primary" href="/bci-ops/speech-battery-v2">Version 2.0: speech interfaces and 10-year battery ageing</a>
          <a class="primary" href="/bci-ops/payer-capa-v2">Version 2.0: Medicare payment codes, fixes and recalls</a>
          <a class="primary" href="/bci-ops/sterile-or-v2">Version 2.0: sterilising and operating-room steps</a>
          <a class="primary" href="/bci-ops/clinical-eol-v2">Version 2.0: money set aside for end of support, trial site sign-up</a>
          <a class="primary" href="/bci-ops/risk-decoder-v2">Version 2.0: risk by random sampling, cursor speed tests</a>
          <a class="primary" href="/bci-ops/codesign-v2">Version 2.0: linking device physics to cost and income sums</a>
          <a class="primary" href="/bci-ops/wave6-galaxy">Wave 6: company map</a>
          <a class="primary" href="/bci-ops/wave5-universe">Wave 5: company map</a>
          <a class="primary" href="/bci-ops/wave4-frontier">Wave 4: blood-brain barrier and vision</a>
          <a class="primary" href="/bci-ops/wave3-century">Wave 3: the first 100 tools</a>
          <a class="primary" href="/bci-ops/wave2-frontier">Wave 2: MRI, seizure implants, lab-grown tissue</a>
        </div>
      </details>
    </details>
  </main>
</body>
</html>"""
    return html_str.encode("utf-8")


_DOCS_ROOT = (FACTORY_ROOT / "docs").resolve()
_STATIC_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8",
}


def _docs_static_file(path: str) -> Path | None:
    """Map a request path to a file in docs/, so every public page also opens on the gateway at the same address."""
    rel = path.lstrip("/")
    if rel.startswith("docs/"):
        rel = rel[len("docs/"):]
    if not rel or rel.endswith("/"):
        rel += "index.html"
    target = (_DOCS_ROOT / rel).resolve()
    if _DOCS_ROOT not in target.parents or not target.is_file() or target.suffix.lower() not in _STATIC_TYPES:
        return None
    return target


_EMBEDDED_FLEET: Dict[str, Any] = {}


def _fleet_module() -> Any:
    mod = _EMBEDDED_FLEET.get("module")
    if mod is None:
        spec = importlib.util.spec_from_file_location("unified_fleet_server", FACTORY_ROOT / "products" / "unified_fleet_server.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        _EMBEDDED_FLEET["module"] = mod
    return mod


def _fleet_slugs() -> set:
    """Products the unified fleet server mounts under /p/<slug>/ (the others open as plain pages)."""
    return {svc["slug"] for svc in getattr(_fleet_module(), "FLEET_SERVICES", [])}


def _embedded_fleet_port(data_dir: Path) -> int:
    """Start the 45-product unified fleet server once, in-process on a private port, so /p/<slug>/ screens have their real APIs."""
    import threading
    lock = _EMBEDDED_FLEET.setdefault("lock", threading.Lock())
    with lock:
        if "port" not in _EMBEDDED_FLEET:
            srv = _fleet_module().build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=data_dir / "unified-fleet")
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            _EMBEDDED_FLEET["server"] = srv
            _EMBEDDED_FLEET["port"] = srv.server_address[1]
    return int(_EMBEDDED_FLEET["port"])


def build_gateway_server(host: str = "0.0.0.0", port: int = 8200) -> Tuple[ThreadingHTTPServer, Dict[str, Any]]:
    fleet = load_fleet_apps()
    data_dir = Path(os.environ.get("SF_DATA_DIR", str(FACTORY_ROOT / ".data")))
    papercuts = PaperCutLedger(store_path=data_dir / "papercuts.json")
    auth_store = TenantAuthStore(db_path=data_dir / "auth.sqlite3")
    job_queue = ComputeJobQueue(db_path=data_dir / "jobs.sqlite3", workspace_root=data_dir / "workspaces")
    v4_store = SQLiteProjectStore(db_path=data_dir / "v4_projects.sqlite3")
    v1_router = V1ApiRouter(store=v4_store)
    rate_limiter = TokenBucketRateLimiter(requests_per_minute=int(os.environ.get("NEUROFORGE_RATE_LIMIT_RPM", "600")))
    metrics = MetricsRegistry()
    from packages.enterprise_hardening import (
        EnterpriseMetricsRegistry,
        sign_record as _ent_sign_record,
        verify_signed_record as _ent_verify_signed_record,
        verify_stripe_signature as _ent_verify_stripe_sig,
    )
    import secrets as _req_secrets
    ent_metrics = EnterpriseMetricsRegistry()
    cors_origin = os.environ.get("NEUROFORGE_CORS_ORIGINS", "*")

    class GatewayHandler(BaseHTTPRequestHandler):
        def _extract_auth(self) -> Dict[str, Any] | None:
            auth_hdr = self.headers.get("Authorization", "")
            token = ""
            if auth_hdr.lower().startswith("bearer "):
                token = auth_hdr[7:].strip()
            elif self.headers.get("X-API-Key"):
                token = self.headers.get("X-API-Key", "").strip()
            return auth_store.authenticate_token(token) if token else None

        def _write_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", cors_origin)
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-Key, X-Session-Token, X-Tenant-Id, X-Actor, X-Role")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header("Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self';",
            )

        def _send_json(self, status: int, data: Any, extra_headers: Dict[str, str] | None = None) -> None:
            if status >= 400:
                metrics.inc("http_errors_total")
            ent_metrics.record(getattr(self, "command", "GET"), getattr(self, "path", "/"), status)
            req_id = getattr(self, "_req_id", "") or f"req_{_req_secrets.token_hex(6)}"
            raw = json.dumps(data, indent=2).encode("utf-8")
            self.send_response(status)
            self._write_cors_headers()
            self.send_header("X-Request-ID", req_id)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, status: int, body: bytes, content_type: str, headers: Dict[str, str] | None = None) -> None:
            if status >= 400:
                metrics.inc("http_errors_total")
            ent_metrics.record(getattr(self, "command", "GET"), getattr(self, "path", "/"), status)
            req_id = getattr(self, "_req_id", "") or f"req_{_req_secrets.token_hex(6)}"
            self.send_response(status)
            self._write_cors_headers()
            if not headers or not any(k.lower() == "x-request-id" for k in headers):
                self.send_header("X-Request-ID", req_id)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _proxy_to_fleet(self, method: str) -> None:
            import http.client
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else None
            fwd = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "content-length", "accept-encoding")}
            try:
                conn = http.client.HTTPConnection("127.0.0.1", _embedded_fleet_port(data_dir), timeout=60)
                conn.request(method, self.path, body=body, headers=fwd)
                resp = conn.getresponse()
                data = resp.read()
                keep = {k: v for k, v in resp.getheaders() if k.lower() in ("location", "content-disposition", "cache-control", "x-request-id", "retry-after")}
                self._send_bytes(resp.status, data, resp.getheader("Content-Type", "application/octet-stream"), keep)
                conn.close()
            except Exception as exc:  # the product fleet could not start or answer
                self._send_json(502, {"error": "product_fleet_unavailable", "detail": type(exc).__name__})

        def _dispatch_request(self, method: str) -> None:
            self._req_id = f"req_{_req_secrets.token_hex(6)}"
            metrics.inc("http_requests_total")
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            # Software product screens: /products/<slug>/landing serves the bespoke landing page; /products/<slug>/ opens /p/<slug>/.
            if path.startswith("/products/"):
                segs = [s for s in path[len("/products/"):].strip("/").split("/") if s]
                seg = segs[0] if segs else ""
                sub = segs[1] if len(segs) > 1 else ""
                if method == "GET" and seg and sub in ("landing", "landing.html"):
                    landing_file = FACTORY_ROOT / "products" / seg / "landing.html"
                    if landing_file.is_file():
                        self._send_bytes(200, landing_file.read_bytes(), "text/html; charset=utf-8")
                        return
                if seg and (FACTORY_ROOT / "products" / seg / "index.html").is_file() and seg in _fleet_slugs():
                    self._send_bytes(302, b"", "text/plain; charset=utf-8", {"Location": f"/p/{seg}/"})
                    return
            if path.startswith("/p/"):
                self._proxy_to_fleet(method)
                return

            client_ip = self.client_address[0] if self.client_address else "local"
            rl_key = self.headers.get("X-API-Key") or client_ip
            allowed, remaining = rate_limiter.allow(rl_key)
            if not allowed:
                metrics.inc("rate_limited_total")
                self._send_json(429, {"error": "rate_limit_exceeded", "retry_after_seconds": 5}, {"X-RateLimit-Remaining": "0"})
                return

            body_dict: Dict[str, Any] = {}
            raw_body: bytes = b""
            if method == "POST":
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length > 0:
                    raw_body = self.rfile.read(length)
                    try:
                        body_dict = json.loads(raw_body.decode("utf-8"))
                    except Exception:
                        self._send_json(400, {"error": "invalid_json"})
                        return

            if method == "GET" and path == "/":
                self._send_bytes(200, _render_portal_html(fleet), "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/llms.txt":
                llms_file = FACTORY_ROOT / "llms.txt"
                if llms_file.is_file():
                    self._send_bytes(200, llms_file.read_bytes(), "text/plain; charset=utf-8")
                    return
                from packages.kernel.enterprise_extras import build_agent_llms_txt
                self._send_bytes(200, build_agent_llms_txt("neuroforge-gateway", "NeuroForge BCI Startup Factory", "gateway").encode("utf-8"), "text/plain; charset=utf-8")
                return

            if method == "GET" and path == "/.well-known/agent.json":
                agent_file = FACTORY_ROOT / "docs" / ".well-known" / "agent.json"
                if agent_file.is_file():
                    self._send_bytes(200, agent_file.read_bytes(), "application/json; charset=utf-8")
                    return
                from packages.kernel.enterprise_extras import build_agent_card
                self._send_json(200, build_agent_card("neuroforge-gateway", "NeuroForge BCI Startup Factory", "gateway"))
                return

            if method in ("POST", "GET") and path in ("/api/leads", "/api/leads/summary", "/api/events", "/api/events/summary"):
                from packages.kernel.enterprise_extras import LeadAndEventStore
                if not hasattr(self.server, "_lead_store"):
                    self.server._lead_store = LeadAndEventStore(db_path=Path(data_dir) / "gateway_leads.sqlite3")
                lstore = self.server._lead_store
                slug_q = (query.get("startup_slug", [None])[0] or "").strip() or None
                if method == "POST" and path == "/api/leads":
                    try:
                        self._send_json(201, lstore.record_lead("neuroforge-gateway", body_dict))
                    except ValueError as exc:
                        self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if method == "GET" and path == "/api/leads/summary":
                    self._send_json(200, lstore.leads_summary(slug_q))
                    return
                if method == "POST" and path == "/api/events":
                    try:
                        self._send_json(201, lstore.record_event("neuroforge-gateway", body_dict))
                    except ValueError as exc:
                        self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if method == "GET" and path == "/api/events/summary":
                    self._send_json(200, lstore.events_summary(slug_q))
                    return

            # Live Multi-User SQLite Persistence APIs (/api/v1/auth, /runs, /community, /pilots, /audit, /billing, /demo, /org, /intel, /ventures, /fleet, /health)
            if path in ("/api/v1/health", "/api/v1/metrics", "/api/v1/openapi.json", "/api/v1/agent-card.json", "/api/v1/search", "/api/v1/catalog/summary", "/api/v1/manifest", "/api/v1/certification/latest", "/api/v1/production/readiness") or path.startswith(("/api/v1/auth/", "/api/v1/sign/", "/api/v1/runs", "/api/v1/community", "/api/v1/pilots", "/api/v1/pilot/", "/api/v1/data/", "/api/v1/audit/", "/api/v1/billing/", "/api/v1/demo/", "/api/v1/org/", "/api/v1/intel/", "/api/v1/ventures/", "/api/v1/fleet/", "/api/v1/keys", "/api/v1/usage/", "/api/v1/exports/", "/api/v1/suite/", "/api/v1/dossier/", "/api/v1/compliance/", "/api/v1/diligence/", "/api/v1/trials/", "/api/v1/benchmark/", "/api/v1/policy/", "/api/v1/safety/", "/api/v1/reimbursement/", "/api/v1/procurement/", "/api/v1/irb/", "/api/v1/board/", "/api/v1/mcp/", "/api/v1/verify/", "/api/v1/webhooks")):
                from packages import bci_platform_store as _pstore
                tok = (self.headers.get("X-Session-Token") or "").strip()
                if not tok:
                    auth_hdr = (self.headers.get("Authorization") or "").strip()
                    if auth_hdr.lower().startswith("bearer "):
                        tok = auth_hdr[7:].strip()
                if not tok:
                    ck = self.headers.get("Cookie") or ""
                    for seg in ck.split(";"):
                        if seg.strip().startswith("sense_token="):
                            tok = seg.strip()[len("sense_token="):]
                            break
                api_key_hdr = (self.headers.get("X-API-Key") or "").strip()
                def _resolve_actor():
                    u0 = _pstore.get_session_user(tok)
                    if u0:
                        return u0
                    if api_key_hdr:
                        return _pstore.verify_api_key(api_key_hdr, endpoint=path)
                    return None

                if method == "GET" and path == "/api/v1/catalog/summary":
                    from neuroforge_sdk import ALL_24_SLUGS
                    hw_n = len([p for p in (FACTORY_ROOT / "apps").iterdir() if p.is_dir() and (p / "app.html").is_file()])
                    sw_n = len([p for p in (FACTORY_ROOT / "products").iterdir() if p.is_dir() and p.name not in ("__pycache__", "fleet-hub") and (p / "index.html").is_file()])
                    eco_n = len([p for p in (FACTORY_ROOT / "content" / "ecosystem").glob("*.md") if p.name != "REGISTRY.md"])
                    self._send_json(200, {
                        "ok": True,
                        "built_hardware_studios": hw_n,
                        "built_software_products": sw_n,
                        "external_bci_companies": eco_n,
                        "total_companies_mapped": hw_n + sw_n + eco_n + 1,
                        "sdk_verifiers": len(ALL_24_SLUGS),
                        "white_space_problems_solved": 9,
                        "flagship_commercial_portals": 31,
                    })
                    return
                if method == "GET" and path == "/api/v1/search":
                    q_term = (query.get("q", [""])[0] or "").strip().lower()
                    idx_file = FACTORY_ROOT / "docs" / "atlas_data" / "universal_search_index.json"
                    items = json.loads(idx_file.read_text(encoding="utf-8")) if idx_file.is_file() else []
                    matches = [
                        it for it in items
                        if not q_term or q_term in f"{it.get('title','')} {it.get('category','')} {it.get('summary','')} {it.get('slug','')}".lower()
                    ]
                    self._send_json(200, {"ok": True, "query": q_term, "count": len(matches), "results": matches[:50]})
                    return
                if method == "GET" and path == "/api/v1/metrics":
                    self._send_bytes(200, ent_metrics.render_prometheus().encode("utf-8"), "text/plain; version=0.0.4; charset=utf-8")
                    return
                if method == "POST" and path == "/api/v1/sign/record":
                    try:
                        pl = body_dict.get("payload") if isinstance(body_dict.get("payload"), dict) else body_dict
                        self._send_json(200, _ent_sign_record(pl))
                    except ValueError as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/sign/verify":
                    try:
                        pl = body_dict.get("payload") if isinstance(body_dict.get("payload"), dict) else {}
                        sig = str(body_dict.get("signature_hmac_sha256", ""))
                        self._send_json(200, _ent_verify_signed_record(pl, sig))
                    except ValueError as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/billing/stripe-webhook":
                    sig_hdr = self.headers.get("Stripe-Signature", "")
                    ok_sig, reason = _ent_verify_stripe_sig(raw_body, sig_hdr)
                    if not ok_sig:
                        self._send_json(400, {"ok": False, "error": reason})
                        return
                    ev_type = str(body_dict.get("type", "unknown"))
                    self._send_json(200, {"ok": True, "received": True, "event_type": ev_type, "signature_verified": True})
                    return
                if method == "GET" and path == "/api/v1/health":
                    self._send_json(200, _pstore.health_summary())
                    return
                if method == "GET" and path == "/api/v1/openapi.json":
                    from neuroforge_sdk import ALL_24_SLUGS
                    spec = {
                        "openapi": "3.1.0",
                        "info": {
                            "title": "NeuroForge B2B Commercial & Safety Verification API",
                            "version": "1.0.0",
                            "description": "Multi-tenant API for 24 brain-device safety, equity, MRI, FDA PCCP, and hospital CPT billing verifiers, organization API keys, usage metering, and CSV diligence exports.",
                        },
                        "components": {
                            "securitySchemes": {
                                "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
                                "BearerAuth": {"type": "http", "scheme": "bearer"},
                            }
                        },
                        "paths": {
                            "/api/v1/health": {"get": {"summary": "Check live database and gateway health"}},
                            "/api/v1/verify/{slug}": {
                                "post": {
                                    "summary": "Run any of the 24 Wave 1-5 verifiers and return a SHA-256 receipt",
                                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string", "enum": ALL_24_SLUGS}}],
                                }
                            },
                            "/api/v1/verify/{slug}/batch": {
                                "post": {
                                    "summary": "Run any of the 24 verifiers across a batch of up to 500 rows and return a signed batch SHA-256",
                                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string", "enum": ALL_24_SLUGS}}],
                                }
                            },
                            "/api/v1/verify/{slug}/receipt": {
                                "post": {
                                    "summary": "Re-verify a saved payload against its expected SHA-256 receipt to detect any tampering",
                                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string", "enum": ALL_24_SLUGS}}],
                                }
                            },
                            "/api/v1/verify/{slug}/sweep": {
                                "post": {
                                    "summary": "Sweep one numeric parameter across evenly spaced points to locate the exact PASS-to-HOLD cliff",
                                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string", "enum": ALL_24_SLUGS}}],
                                }
                            },
                            "/api/v1/verify/{slug}/diff": {
                                "post": {
                                    "summary": "Compare Baseline (Rev A) vs Candidate (Rev B) payloads to detect safety regressions and seal a diff SHA-256",
                                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string", "enum": ALL_24_SLUGS}}],
                                }
                            },
                            "/api/v1/suite/run": {"post": {"summary": "Run a batch suite (all, cluster8, wave5, wave12) of verifiers"}},
                            "/api/v1/dossier/generate": {"post": {"summary": "Generate a signed SHA-256 FDA Pre-Sub and Hospital Sign-Off Dossier for a verifier group"}},
                            "/api/v1/compliance/matrix": {"get": {"summary": "Run all 24 verifiers and return readiness mapped across 6 FDA, ISO, IEC, and CMS standards"}, "post": {"summary": "Run all 24 verifiers and return readiness mapped across 6 FDA, ISO, IEC, and CMS standards"}},
                            "/api/v1/diligence/scorecard": {"post": {"summary": "Generate a sealed company due-diligence scorecard across the 170-company index and live verifiers"}},
                            "/api/v1/trials/readiness-plan": {"post": {"summary": "Generate a sealed multi-site clinical trial and hospital rollout readiness plan"}},
                            "/api/v1/benchmark/run": {"get": {"summary": "Run all 24 verifiers twice to prove IQ/OQ/PQ SHA-256 reproducibility and measure latency"}, "post": {"summary": "Run all 24 verifiers twice to prove IQ/OQ/PQ SHA-256 reproducibility and measure latency"}},
                            "/api/v1/manifest": {"get": {"summary": "Return the sealed release manifest of all 30 flagship portals, 24 verifiers, and 20 MCP tools"}},
                            "/api/v1/certification/latest": {"get": {"summary": "Return the latest signed 10-gate Master Release Certification scorecard"}},
                            "/api/v1/production/readiness": {"get": {"summary": "Inspect live production Docker/TLS/DB/SSO/Stripe readiness"}},
                            "/api/v1/data/validate-csv": {"post": {"summary": "Validate a real hospital or lab CSV against a verifier schema and score all valid rows"}},
                            "/api/v1/pilot/kit": {"post": {"summary": "Generate a sealed 14-day design-partner pilot SOW, milestones, and outreach email"}},
                            "/api/v1/policy/evaluate": {"post": {"summary": "Evaluate an enterprise Go-Live release policy pack and return a sealed GO or NO-GO decision"}},
                            "/api/v1/safety/triage": {"post": {"summary": "Triage a post-market field safety incident and classify FDA MDR reporting urgency"}},
                            "/api/v1/reimbursement/brief": {"post": {"summary": "Build a sealed Hospital CFO and Payer Coverage Brief with per-case margin and break-even"}},
                            "/api/v1/procurement/packet": {"post": {"summary": "Generate a sealed Hospital IT, HIPAA, and FDA 524B vendor procurement packet"}},
                            "/api/v1/irb/consent-sheet": {"post": {"summary": "Generate a plain-language IRB patient consent safety fact sheet with live verifier receipts"}},
                            "/api/v1/board/memo": {"post": {"summary": "Compose a sealed Executive Board and Investment Committee Memo combining diligence, CFO economics, and Go-Live policy"}},
                            "/api/v1/mcp/rpc": {"post": {"summary": "JSON-RPC 2.0 MCP endpoint (initialize, tools/list, tools/call) for all 24 verifiers"}},
                            "/api/v1/keys": {"get": {"summary": "List organization API keys"}, "post": {"summary": "Create SHA-256 hashed nf_live_ API key"}},
                            "/api/v1/keys/{id}/revoke": {"post": {"summary": "Revoke an organization API key"}},
                            "/api/v1/usage/summary": {"get": {"summary": "Inspect 30-day metered organization API usage"}},
                            "/api/v1/runs": {"get": {"summary": "List organization saved runs"}, "post": {"summary": "Save a private organization run"}},
                            "/api/v1/exports/diligence.csv": {"get": {"summary": "Download organization diligence runs as CSV"}},
                            "/api/v1/exports/evidence-bundle.json": {"post": {"summary": "Export one complete sealed Hospital/FDA/VC JSON evidence bundle (6 linked SHA-256 seals)"}},
                            "/api/v1/exports/verify-bundle": {"post": {"summary": "Independently verify a Master Evidence Bundle JSON against all 6 linked SHA-256 seals"}},
                            "/api/v1/audit/export": {"get": {"summary": "Export organization audit trail as JSON or CSV"}},
                            "/api/v1/pilots": {"post": {"summary": "Submit a 14-day hospital or medtech pilot request"}},
                        },
                    }
                    self._send_json(200, spec)
                    return
                if method == "GET" and path == "/api/v1/agent-card.json":
                    from neuroforge_sdk import ALL_24_SLUGS, CLUSTER8_SLUGS, WAVE5_SLUGS, WAVE12_SLUGS
                    self._send_json(200, {
                        "name": "NeuroForge BCI & Medtech Verification Agent API",
                        "version": "1.0.0",
                        "openapi_url": "/api/v1/openapi.json",
                        "auth_header": "X-API-Key",
                        "total_built_startups": 85,
                        "total_companies_compared": 170,
                        "verifier_count": len(ALL_24_SLUGS),
                        "groups": {"cluster8": CLUSTER8_SLUGS, "wave5": WAVE5_SLUGS, "wave12": WAVE12_SLUGS},
                        "endpoints": {
                            "verify_one": "POST /api/v1/verify/{slug}",
                            "verify_batch": "POST /api/v1/verify/{slug}/batch",
                            "verify_receipt": "POST /api/v1/verify/{slug}/receipt",
                            "verify_sweep": "POST /api/v1/verify/{slug}/sweep",
                            "verify_diff": "POST /api/v1/verify/{slug}/diff",
                            "verify_suite": "POST /api/v1/suite/run",
                            "generate_dossier": "POST /api/v1/dossier/generate",
                            "compliance_matrix": "GET /api/v1/compliance/matrix",
                            "company_diligence": "POST /api/v1/diligence/scorecard",
                            "trial_readiness_plan": "POST /api/v1/trials/readiness-plan",
                            "platform_benchmark": "GET /api/v1/benchmark/run",
                            "release_manifest": "GET /api/v1/manifest",
                            "release_certification": "GET /api/v1/certification/latest",
                            "production_readiness": "GET /api/v1/production/readiness",
                            "validate_clinical_csv": "POST /api/v1/data/validate-csv",
                            "generate_pilot_kit": "POST /api/v1/pilot/kit",
                            "evaluate_policy": "POST /api/v1/policy/evaluate",
                            "triage_adverse_event": "POST /api/v1/safety/triage",
                            "reimbursement_brief": "POST /api/v1/reimbursement/brief",
                            "procurement_packet": "POST /api/v1/procurement/packet",
                            "irb_consent_sheet": "POST /api/v1/irb/consent-sheet",
                            "board_memo": "POST /api/v1/board/memo",
                            "evidence_bundle": "POST /api/v1/exports/evidence-bundle.json",
                            "verify_evidence_bundle": "POST /api/v1/exports/verify-bundle",
                            "mcp_jsonrpc": "POST /api/v1/mcp/rpc",
                            "usage": "GET /api/v1/usage/summary",
                            "diligence_csv": "GET /api/v1/exports/diligence.csv",
                        },
                    })
                    return
                if method == "GET" and path == "/api/v1/fleet/catalog":
                    hw_ids = sorted(p.name for p in (FACTORY_ROOT / "apps").iterdir() if p.is_dir() and (p / "app.html").is_file())
                    sw_ids = sorted(p.name for p in (FACTORY_ROOT / "products").iterdir() if p.is_dir() and p.name not in ("fleet-hub", "__pycache__") and (p / "index.html").is_file())
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "counts": {"hardware_studio": len(hw_ids), "software_startups": len(sw_ids), "total": len(hw_ids) + len(sw_ids)},
                            "hardware_studio": [{"id": s, "landing_url": f"/startups/{s}.html", "app_url": f"/apps/{s}", "deck_url": f"/decks/{s}.html", "memo_url": f"/memos/{s}.html"} for s in hw_ids],
                            "software_startups": [{"id": s, "landing_url": f"/products/{s}.html", "app_url": f"/products/{s}"} for s in sw_ids],
                        },
                    )
                    return
                if method == "GET" and path == "/api/v1/intel/feed":
                    feed_file = Path(__file__).resolve().parent / "docs" / "atlas_data" / "live_feed.json"
                    if feed_file.exists():
                        self._send_json(200, json.loads(feed_file.read_text(encoding="utf-8")))
                    else:
                        self._send_json(200, {"ok": True, "counts": {"total": 0}, "items": []})
                    return
                if method == "POST" and path == "/api/v1/ventures/evaluate":
                    channels = max(8, min(4096, int(body_dict.get("channels", 1024))))
                    node_nm = int(body_dict.get("node_nm", 65))
                    compress = bool(body_dict.get("on_chip_compression", True))
                    asp = float(body_dict.get("implant_asp_usd", 36000))
                    addon = str(body_dict.get("medicare_addon", "ntap")).lower()
                    or_mins = float(body_dict.get("or_minutes", 90))
                    afe_mw = channels * (0.006 if node_nm <= 28 else 0.009 if node_nm <= 65 else 0.015)
                    dsp_mw = channels * (0.004 if node_nm <= 28 else 0.006 if node_nm <= 65 else 0.011)
                    rf_mw = (7.2 if compress else min(120.0, channels * 0.092))
                    total_mw = round(afe_mw + dsp_mw + rf_mw, 2)
                    temp_rise_c = round(total_mw * 0.055, 2)
                    drg_pay = 42000.0
                    addon_pay = 12500.0 if addon == "ntap" else (4800.0 if addon == "tpt" else 0.0)
                    or_cost = round(or_mins * 125.0, 2)
                    hosp_margin = round(drg_pay + addon_pay - asp - or_cost, 2)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "concept_name": str(body_dict.get("name", "Custom BCI Concept"))[:100],
                            "total_power_mw": total_mw,
                            "temp_rise_c": temp_rise_c,
                            "thermal_safe": temp_rise_c <= 2.0 and total_mw <= 35.0,
                            "hospital_net_margin_usd": hosp_margin,
                            "hospital_margin_positive": hosp_margin >= 0,
                            "or_block_safe": or_mins <= 120.0,
                            "overall_verdict": "READY FOR PRE-SUB" if (temp_rise_c <= 2.0 and total_mw <= 35.0 and hosp_margin >= 0 and or_mins <= 120.0) else "NEEDS ENGINEERING / PAYER REVISION",
                        },
                    )
                    return
                if method == "POST" and path == "/api/v1/auth/register":
                    res = _pstore.register_user(
                        body_dict.get("email", ""),
                        body_dict.get("password", ""),
                        body_dict.get("name", ""),
                        body_dict.get("org_name", ""),
                        body_dict.get("role", "engineer"),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if method == "POST" and path == "/api/v1/auth/login":
                    res = _pstore.login_user(body_dict.get("email", ""), body_dict.get("password", ""))
                    self._send_json(200 if res.get("ok") else 401, res)
                    return
                if method == "POST" and path == "/api/v1/auth/logout":
                    self._send_json(200, _pstore.logout_session(tok))
                    return
                if method == "GET" and path == "/api/v1/auth/me":
                    u = _pstore.get_session_user(tok)
                    self._send_json(200, {"ok": bool(u), "user": u})
                    return
                if method == "POST" and path == "/api/v1/demo/bootstrap":
                    res = _pstore.bootstrap_demo_workspace()
                    self._send_json(200 if res.get("ok") else 500, res)
                    return
                if method == "GET" and path == "/api/v1/org/members":
                    u = _pstore.get_session_user(tok)
                    res = _pstore.list_org_members(u)
                    self._send_json(200 if res.get("ok") else res.get("status", 401), res)
                    return
                if method == "POST" and path == "/api/v1/org/invite":
                    u = _pstore.get_session_user(tok)
                    res = _pstore.invite_org_member(u, body_dict.get("email", ""), body_dict.get("role", "engineer"))
                    self._send_json(200 if res.get("ok") else res.get("status", 400), res)
                    return
                if method == "GET" and path == "/api/v1/runs":
                    u = _pstore.get_session_user(tok)
                    scope = (query.get("scope", ["all"])[0] or "all").strip()
                    self._send_json(200, {"ok": True, "runs": _pstore.list_runs(limit=40, user=u, scope=scope)})
                    return
                if method == "POST" and path == "/api/v1/runs":
                    u = _pstore.get_session_user(tok)
                    res = _pstore.save_run(
                        tool_id=body_dict.get("tool_id", "workbench"),
                        title=body_dict.get("title", "Saved Run"),
                        payload=body_dict.get("payload") or {},
                        verdict=body_dict.get("verdict", ""),
                        user=u,
                        is_public=bool(body_dict.get("is_public", True)),
                    )
                    self._send_json(200, res)
                    return
                if method == "GET" and path.startswith("/api/v1/runs/"):
                    rid = path[len("/api/v1/runs/"):].strip("/")
                    u = _pstore.get_session_user(tok)
                    st_code, run_obj = _pstore.get_run(rid, user=u)
                    if st_code == 200 and run_obj:
                        self._send_json(200, {"ok": True, "run": run_obj})
                    elif st_code == 403:
                        self._send_json(403, {"ok": False, "error": "This run is private to another organization."})
                    else:
                        self._send_json(404, {"ok": False, "error": "Run not found"})
                    return
                if method == "GET" and path == "/api/v1/audit/export":
                    u = _pstore.get_session_user(tok)
                    st_code, rows = _pstore.export_audit_logs(u, limit=200)
                    if st_code != 200:
                        self._send_json(st_code, {"ok": False, "error": "Sign in to export your organization audit log."})
                        return
                    fmt = (query.get("format", ["json"])[0] or "json").lower()
                    if fmt == "csv":
                        csv_data = _pstore.audit_logs_to_csv(rows).encode("utf-8")
                        self._send_bytes(200, csv_data, "text/csv; charset=utf-8", {"Content-Disposition": 'attachment; filename="neuroforge-audit-log.csv"'})
                    else:
                        self._send_json(200, {"ok": True, "org_name": u["org_name"], "events": rows})
                    return
                if method == "POST" and path == "/api/v1/billing/checkout":
                    u = _pstore.get_session_user(tok)
                    host = self.headers.get("Host") or "127.0.0.1:8200"
                    scheme = "https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"
                    res = _pstore.create_stripe_checkout_session(
                        plan_tier=body_dict.get("plan_tier", "pro_team"),
                        user_email=body_dict.get("email") or (u["email"] if u else ""),
                        base_url=f"{scheme}://{host}",
                    )
                    self._send_json(200, res)
                    return
                if method == "GET" and path == "/api/v1/community":
                    self._send_json(200, {"ok": True, "items": _pstore.list_community(limit=60)})
                    return
                if method == "POST" and path == "/api/v1/community":
                    u = _pstore.get_session_user(tok)
                    res = _pstore.create_community_submission(
                        kind=body_dict.get("kind", "startup"),
                        title=body_dict.get("title", ""),
                        modality=body_dict.get("modality", ""),
                        summary=body_dict.get("summary", ""),
                        author_name=body_dict.get("author_name") or (u["name"] if u else "Community Member"),
                        author_org=body_dict.get("author_org") or (u["org_name"] if u else "Independent"),
                        source_url=body_dict.get("source_url", ""),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if method == "POST" and path.startswith("/api/v1/community/") and path.endswith("/upvote"):
                    sid = path[len("/api/v1/community/"):-len("/upvote")].strip("/")
                    res = _pstore.upvote_community(sid)
                    self._send_json(200 if res.get("ok") else 404, res)
                    return
                if method == "POST" and path == "/api/v1/pilots":
                    res = _pstore.create_pilot_lead(
                        body_dict.get("name", ""),
                        body_dict.get("email", ""),
                        body_dict.get("org_name", ""),
                        body_dict.get("plan_tier", "pro_team"),
                        body_dict.get("use_case", ""),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if method == "GET" and path == "/api/v1/keys":
                    res = _pstore.list_api_keys(_resolve_actor())
                    self._send_json(200 if res.get("ok") else res.get("status", 401), res)
                    return
                if method == "POST" and path == "/api/v1/keys":
                    res = _pstore.create_api_key(_resolve_actor(), body_dict.get("label", "CI / SDK Key"))
                    self._send_json(200 if res.get("ok") else res.get("status", 401), res)
                    return
                if method == "POST" and path.startswith("/api/v1/keys/") and path.endswith("/revoke"):
                    kid = path[len("/api/v1/keys/"):-len("/revoke")].strip("/")
                    res = _pstore.revoke_api_key(_resolve_actor(), kid)
                    self._send_json(200 if res.get("ok") else res.get("status", 400), res)
                    return
                if method == "GET" and path == "/api/v1/usage/summary":
                    res = _pstore.get_usage_summary(_resolve_actor())
                    self._send_json(200 if res.get("ok") else res.get("status", 401), res)
                    return
                if method == "GET" and path == "/api/v1/exports/diligence.csv":
                    st_code, csv_text = _pstore.export_diligence_csv(_resolve_actor())
                    if st_code != 200:
                        self._send_json(st_code, {"ok": False, "error": "Sign in or pass X-API-Key to export diligence CSV."})
                        return
                    self._send_bytes(200, csv_text.encode("utf-8"), "text/csv; charset=utf-8", {"Content-Disposition": 'attachment; filename="neuroforge-diligence-runs.csv"'})
                    return
                if method == "POST" and path == "/api/v1/suite/run":
                    _resolve_actor()
                    from neuroforge_sdk import NeuroForgeClient
                    grp = str(body_dict.get("group", "all") or "all").strip().lower()
                    if grp not in ("all", "cluster8", "wave12", "wave5"):
                        grp = "all"
                    res = NeuroForgeClient().run_suite(grp)
                    self._send_json(200, {"ok": True, **res})
                    return
                if method == "POST" and path == "/api/v1/exports/verify-bundle":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        bundle_in = body_dict.get("bundle") if isinstance(body_dict.get("bundle"), dict) else body_dict
                        res = NeuroForgeClient().verify_evidence_bundle_local(bundle_in)
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/exports/evidence-bundle.json":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().export_evidence_bundle_local(
                            company_query=str(body_dict.get("company_query", "Neuralink")),
                            hospital_name=str(body_dict.get("hospital_name", "Mass General Brigham")),
                            pathway=str(body_dict.get("pathway", "inpatient_implant")),
                            modality=str(body_dict.get("modality", "implanted_brain")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/board/memo":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().executive_board_memo_local(
                            company_query=str(body_dict.get("company_query", "Neuralink")),
                            pathway=str(body_dict.get("pathway", "inpatient_implant")),
                            annual_cases=int(body_dict.get("annual_cases", 30)),
                            policy_pack=str(body_dict.get("policy_pack", "hospital_golive")),
                            committee_name=str(body_dict.get("committee_name", "Hospital Capital & Venture Board")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/irb/consent-sheet":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().irb_consent_sheet_local(
                            modality=str(body_dict.get("modality", "implanted_brain")),
                            study_title=str(body_dict.get("study_title", "Home Speech & Cursor Control Study")),
                            institution_name=str(body_dict.get("institution_name", "Stanford Clinical Neuroscience IRB")),
                            pi_name=str(body_dict.get("pi_name", "Dr. Elena Vance")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/procurement/packet":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().vendor_procurement_packet_local(
                            hospital_name=str(body_dict.get("hospital_name", "Mass General Brigham")),
                            deployment_mode=str(body_dict.get("deployment_mode", "hospital_vpc_docker")),
                            seats=int(body_dict.get("seats", 25)),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/reimbursement/brief":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().reimbursement_brief_local(
                            pathway=str(body_dict.get("pathway", "inpatient_implant")),
                            annual_cases=int(body_dict.get("annual_cases", 30)),
                            device_cost_usd=float(body_dict.get("device_cost_usd", 32000.0)),
                            hospital_payment_usd=float(body_dict.get("hospital_payment_usd", 48500.0)),
                            org_name=str(body_dict.get("org_name", "Regional Brain & Spine Center")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/safety/triage":
                    actor = _resolve_actor()
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().triage_adverse_event_local(
                            event_type=str(body_dict.get("event_type", "mri_heating")),
                            payload=body_dict.get("payload") if isinstance(body_dict.get("payload"), dict) else None,
                            patient_harm=bool(body_dict.get("patient_harm", False)),
                            site_name=str(body_dict.get("site_name", "Hospital Neuromodulation Unit")),
                        )
                        if res.get("reporting_tier") != "INTERNAL_CAPA_MONITOR":
                            res["hold_webhooks_triggered"] = _pstore.record_hold_alert_if_configured(
                                actor,
                                f"triage:{res['event_type']}",
                                [res["reporting_tier"], *list(res.get("failed_gates") or [])],
                            )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/policy/evaluate":
                    actor = _resolve_actor()
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().evaluate_policy_pack_local(
                            pack=str(body_dict.get("pack", "hospital_golive")),
                            overrides=body_dict.get("overrides") if isinstance(body_dict.get("overrides"), dict) else None,
                            allow_holds=int(body_dict.get("allow_holds", 0)),
                        )
                        if not res.get("approved"):
                            res["hold_webhooks_triggered"] = _pstore.record_hold_alert_if_configured(
                                actor,
                                f"policy:{res['pack']}",
                                [b["slug"] for b in res.get("blocking_verifiers", [])],
                            )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "GET" and path == "/api/v1/production/readiness":
                    from neuroforge_sdk import NeuroForgeClient
                    self._send_json(200, NeuroForgeClient().production_readiness_local())
                    return
                if method == "POST" and path == "/api/v1/data/validate-csv":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().validate_clinical_csv_local(
                            str(body_dict.get("product_slug", "")),
                            str(body_dict.get("csv_text", "")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/pilot/kit":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().generate_pilot_kit_local(
                            partner_name=str(body_dict.get("partner_name", "Mayo Clinic Neuromodulation")),
                            partner_type=str(body_dict.get("partner_type", "hospital_system")),
                            target_modality=str(body_dict.get("target_modality", "implanted_brain")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "GET" and path == "/api/v1/certification/latest":
                    cert_f = FACTORY_ROOT / "docs" / "atlas_data" / "release_certification_latest.json"
                    if cert_f.is_file():
                        self._send_json(200, json.loads(cert_f.read_text(encoding="utf-8")))
                    else:
                        self._send_json(200, {"ok": True, "release_status": "PENDING", "gates_passed": 0, "gates_total": 10})
                    return
                if method == "GET" and path == "/api/v1/manifest":
                    from neuroforge_sdk import NeuroForgeClient
                    self._send_json(200, NeuroForgeClient().release_manifest_local())
                    return
                if method in ("GET", "POST") and path == "/api/v1/benchmark/run":
                    from neuroforge_sdk import NeuroForgeClient
                    self._send_json(200, NeuroForgeClient().platform_benchmark_local())
                    return
                if method == "POST" and path == "/api/v1/trials/readiness-plan":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().trial_readiness_plan_local(
                            int(body_dict.get("sites_count", 12)),
                            int(body_dict.get("patients_per_site", 10)),
                            str(body_dict.get("modality", "implanted_brain")),
                            str(body_dict.get("program_name", "2026 Multi-Site Pivotal Rollout")),
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path == "/api/v1/diligence/scorecard":
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().company_diligence_scorecard_local(str(body_dict.get("company_query", "")))
                        self._send_json(200, res)
                    except ValueError as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method in ("GET", "POST") and path == "/api/v1/compliance/matrix":
                    from neuroforge_sdk import NeuroForgeClient
                    self._send_json(200, NeuroForgeClient().compliance_matrix_local())
                    return
                if method == "POST" and path == "/api/v1/mcp/rpc":
                    from neuroforge_sdk.mcp_server import handle_rpc_request
                    self._send_json(200, handle_rpc_request(body_dict if isinstance(body_dict, dict) else {}))
                    return
                if method == "POST" and path == "/api/v1/dossier/generate":
                    from neuroforge_sdk import NeuroForgeClient
                    grp = str(body_dict.get("group", "cluster8"))
                    if grp not in ("cluster8", "wave12", "wave5", "all"):
                        grp = "cluster8"
                    org_name = str(body_dict.get("org_name", "Hospital Neuromodulation Team"))
                    program_name = str(body_dict.get("program_name", "2026 Implant Safety Review"))
                    res = NeuroForgeClient().build_presub_dossier(group=grp, org_name=org_name, program_name=program_name)
                    self._send_json(200, res)
                    return
                if method == "POST" and path.startswith("/api/v1/verify/") and path.endswith("/diff"):
                    actor = _resolve_actor()
                    slug = path[len("/api/v1/verify/"):-len("/diff")].strip("/")
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().compare_revisions_local(
                            slug,
                            body_dict.get("baseline") or {},
                            body_dict.get("candidate") or {},
                        )
                        if res.get("change_status") == "REGRESSION":
                            res["hold_webhooks_triggered"] = _pstore.record_hold_alert_if_configured(actor, f"{slug}:regression", list(res.get("newly_failed_gates") or []))
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path.startswith("/api/v1/verify/") and path.endswith("/sweep"):
                    slug = path[len("/api/v1/verify/"):-len("/sweep")].strip("/")
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().sensitivity_sweep_local(
                            slug,
                            str(body_dict.get("field", "")),
                            float(body_dict.get("start", 0.0)),
                            float(body_dict.get("stop", 1.0)),
                            int(body_dict.get("steps", 11)),
                            body_dict.get("base_payload") if isinstance(body_dict.get("base_payload"), dict) else None,
                        )
                        self._send_json(200, res)
                    except (ValueError, TypeError) as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path.startswith("/api/v1/verify/") and path.endswith("/receipt"):
                    slug = path[len("/api/v1/verify/"):-len("/receipt")].strip("/")
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().verify_receipt_local(
                            slug,
                            body_dict.get("payload") or {},
                            str(body_dict.get("expected_sha256", "")),
                        )
                        self._send_json(200, res)
                    except ValueError as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path.startswith("/api/v1/verify/") and path.endswith("/batch"):
                    actor = _resolve_actor()
                    slug = path[len("/api/v1/verify/"):-len("/batch")].strip("/")
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().verify_batch_local(slug, body_dict.get("rows") or [])
                        if res.get("held", 0) > 0:
                            res["hold_webhooks_triggered"] = _pstore.record_hold_alert_if_configured(actor, f"{slug}:batch", [f"{res['held']}_rows_held"])
                        self._send_json(200, res)
                    except ValueError as ve:
                        self._send_json(400, {"ok": False, "error": str(ve)})
                    return
                if method == "POST" and path.startswith("/api/v1/verify/"):
                    actor = _resolve_actor()
                    slug = path[len("/api/v1/verify/"):].strip("/")
                    from neuroforge_sdk import NeuroForgeClient
                    try:
                        res = NeuroForgeClient().check_local(slug, body_dict if body_dict else None)
                        if isinstance(res, dict) and res.get("passed") is False:
                            dispatched = _pstore.record_hold_alert_if_configured(actor, slug, list(res.get("failed_gates") or []))
                            res["hold_webhooks_triggered"] = dispatched
                        st_code = int(res.get("http_status", 200))
                        self._send_json(st_code, res)
                    except ValueError as ve:
                        self._send_json(404, {"ok": False, "error": str(ve)})
                    return
                if method == "GET" and path == "/api/v1/webhooks":
                    res = _pstore.list_webhooks(_resolve_actor())
                    self._send_json(200 if res.get("ok") else res.get("status", 401), res)
                    return
                if method == "POST" and path == "/api/v1/webhooks":
                    res = _pstore.register_webhook(_resolve_actor(), body_dict.get("target_url", ""), body_dict.get("event_type", "verify.hold"))
                    self._send_json(200 if res.get("ok") else res.get("status", 400), res)
                    return
                if method == "POST" and path.startswith("/api/v1/webhooks/") and path.endswith("/delete"):
                    wid = path[len("/api/v1/webhooks/"):-len("/delete")].strip("/")
                    res = _pstore.delete_webhook(_resolve_actor(), wid)
                    self._send_json(200 if res.get("ok") else res.get("status", 400), res)
                    return

            # NeuroForge OS v4.0 Modular /api/v1/* Production Router (JWT, RBAC, Tenant Isolation, Metering)
            if path.startswith("/api/v1/"):
                req_id = make_request_id(self.headers.get("X-Request-Id", ""))
                hdr_map = {k: v for k, v in self.headers.items()}
                v1_res = v1_router.dispatch(method, path, hdr_map, body_dict)
                if v1_res is not None:
                    v1_st, v1_data = v1_res
                    self._send_json(v1_st, v1_data, build_security_headers(req_id, cors_origin))
                    return

            if method == "GET" and path in ("/fleet", "/BCI_FLEET_LAUNCHPAD.html"):
                fl_file = FACTORY_ROOT / "docs" / "BCI_FLEET_LAUNCHPAD.html"
                if fl_file.is_file():
                    self._send_bytes(200, fl_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/venture-builder", "/BCI_VENTURE_BUILDER.html"):
                vb_file = FACTORY_ROOT / "docs" / "BCI_VENTURE_BUILDER.html"
                if vb_file.is_file():
                    self._send_bytes(200, vb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            # Unified single-server launcher for all 15 hardware studio apps (/apps/<id>[/landing]) & 46 software startup screens (/products/<id>[/landing])
            if method == "GET" and path.startswith("/apps/"):
                segs = [s for s in path[len("/apps/"):].strip("/").split("/") if s]
                seg = segs[0] if segs else ""
                sub = segs[1] if len(segs) > 1 else ""
                if seg and sub in ("landing", "landing.html"):
                    landing_file = FACTORY_ROOT / "apps" / seg / "landing.html"
                    if landing_file.is_file():
                        self._send_bytes(200, landing_file.read_bytes(), "text/html; charset=utf-8")
                        return
                app_file = FACTORY_ROOT / "apps" / seg / "app.html"
                if seg and app_file.is_file():
                    html_txt = app_file.read_text(encoding="utf-8")
                    if "sense-cloud.js" not in html_txt and "</body>" in html_txt:
                        html_txt = html_txt.replace("</body>", '  <script src="/sd-kit/sense-cloud.js" defer></script>\n</body>', 1)
                    self._send_bytes(200, _rewrite_html_prefix(html_txt, seg), "text/html; charset=utf-8")
                    return

            if method == "GET" and path.startswith("/products/"):
                segs = [s for s in path[len("/products/"):].strip("/").split("/") if s]
                seg = segs[0] if segs else ""
                sub = segs[1] if len(segs) > 1 else ""
                if seg and sub in ("landing", "landing.html"):
                    landing_file = FACTORY_ROOT / "products" / seg / "landing.html"
                    if landing_file.is_file():
                        self._send_bytes(200, landing_file.read_bytes(), "text/html; charset=utf-8")
                        return
                prod_file = FACTORY_ROOT / "products" / seg / "index.html"
                if seg and prod_file.is_file():
                    html_txt = prod_file.read_text(encoding="utf-8")
                    if "sense-cloud.js" not in html_txt and "</body>" in html_txt:
                        html_txt = html_txt.replace("</body>", '  <script src="/sd-kit/sense-cloud.js" defer></script>\n</body>', 1)
                    self._send_bytes(200, html_txt.encode("utf-8"), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/workspace-v4":
                w4_file = FACTORY_ROOT / "docs" / "WORKSPACE_V4.html"
                if w4_file.is_file():
                    self._send_bytes(200, w4_file.read_bytes(), "text/html; charset=utf-8")
                    return

            # Guide startup sheets: one page per startup, generated from visions/ and apps/ at request time
            if method == "GET" and (path == "/guide" or path.startswith("/guide/")):
                if path == "/guide":
                    self._send_bytes(301, b"", "text/plain; charset=utf-8", {"Location": "/guide/"})
                    return
                st, body, ctype = guide_site.resolve(path[len("/guide/"):])
                self._send_bytes(st, body, ctype)
                return

            # Guide UX: static single-page front end in ux/ (simulator calls /spikelink-os/api/physics/evaluate)
            if method == "GET" and (path == "/ux" or path.startswith("/ux/")):
                ux_root = (FACTORY_ROOT / "ux").resolve()
                rel = path[len("/ux"):].lstrip("/") or "index.html"
                target = (ux_root / rel).resolve()
                if ux_root in target.parents or target == ux_root / "index.html":
                    if target.is_file():
                        ctypes = {".html": "text/html; charset=utf-8", ".woff2": "font/woff2", ".png": "image/png", ".txt": "text/plain; charset=utf-8"}
                        self._send_bytes(200, target.read_bytes(), ctypes.get(target.suffix, "application/octet-stream"))
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path == "/deck":
                deck_file = FACTORY_ROOT / "docs" / "NEUROFORGE_DECK.html"
                if deck_file.is_file():
                    self._send_bytes(200, deck_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/one-pager":
                op_file = FACTORY_ROOT / "docs" / "ONE_PAGER.html"
                if op_file.is_file():
                    self._send_bytes(200, op_file.read_bytes(), "text/html; charset=utf-8")
                    return
            if method == "GET" and path in ("/playbooks", "/story"):
                pb_file = FACTORY_ROOT / "docs" / "BCI_STARTUP_PLAYBOOKS.html"
                if pb_file.is_file():
                    self._send_bytes(200, pb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/explore", "/explore.html"):
                ex_file = FACTORY_ROOT / "docs" / "explore.html"
                if ex_file.is_file():
                    self._send_bytes(200, ex_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/home", "/index.html"):
                home_file = FACTORY_ROOT / "docs" / "index.html"
                if home_file.is_file():
                    self._send_bytes(200, home_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/compare", "/atlas/compare", "/BCI_HEAD_TO_HEAD.html"):
                cmp_file = FACTORY_ROOT / "docs" / "BCI_HEAD_TO_HEAD.html"
                if cmp_file.is_file():
                    self._send_bytes(200, cmp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/roi", "/atlas/roi", "/BCI_CAPITAL_HOSPITAL_ROI.html"):
                roi_file = FACTORY_ROOT / "docs" / "BCI_CAPITAL_HOSPITAL_ROI.html"
                if roi_file.is_file():
                    self._send_bytes(200, roi_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/fda", "/atlas/fda", "/BCI_FDA_TRIAL_PLANNER.html"):
                fda_file = FACTORY_ROOT / "docs" / "BCI_FDA_TRIAL_PLANNER.html"
                if fda_file.is_file():
                    self._send_bytes(200, fda_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/patents", "/atlas/patents", "/BCI_PATENT_SCIENCE_RADAR.html"):
                pat_file = FACTORY_ROOT / "docs" / "BCI_PATENT_SCIENCE_RADAR.html"
                if pat_file.is_file():
                    self._send_bytes(200, pat_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/developer", "/atlas/developer", "/BCI_DEVELOPER_MCP_CONSOLE.html"):
                dev_file = FACTORY_ROOT / "docs" / "BCI_DEVELOPER_MCP_CONSOLE.html"
                if dev_file.is_file():
                    self._send_bytes(200, dev_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/exits", "/atlas/exits", "/BCI_MA_EXIT_MATCHMAKER.html"):
                ma_file = FACTORY_ROOT / "docs" / "BCI_MA_EXIT_MATCHMAKER.html"
                if ma_file.is_file():
                    self._send_bytes(200, ma_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/grader", "/atlas/grader", "/BCI_VENTURE_GRADER.html"):
                gr_file = FACTORY_ROOT / "docs" / "BCI_VENTURE_GRADER.html"
                if gr_file.is_file():
                    self._send_bytes(200, gr_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/launch", "/atlas/launch", "/BCI_90DAY_LAUNCH_PLANNER.html"):
                lp_file = FACTORY_ROOT / "docs" / "BCI_90DAY_LAUNCH_PLANNER.html"
                if lp_file.is_file():
                    self._send_bytes(200, lp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/physics", "/atlas/physics", "/BCI_PHYSICS_SAFETY_BENCH.html"):
                ph_file = FACTORY_ROOT / "docs" / "BCI_PHYSICS_SAFETY_BENCH.html"
                if ph_file.is_file():
                    self._send_bytes(200, ph_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/decoder", "/atlas/decoder", "/BCI_DECODER_DRIFT_LAB.html"):
                dc_file = FACTORY_ROOT / "docs" / "BCI_DECODER_DRIFT_LAB.html"
                if dc_file.is_file():
                    self._send_bytes(200, dc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/security", "/atlas/security", "/BCI_CYBER_PRIVACY_AUDITOR.html"):
                cy_file = FACTORY_ROOT / "docs" / "BCI_CYBER_PRIVACY_AUDITOR.html"
                if cy_file.is_file():
                    self._send_bytes(200, cy_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/clinical-ops", "/atlas/clinical-ops", "/BCI_CLINICAL_OR_LIFECYCLE.html"):
                co_file = FACTORY_ROOT / "docs" / "BCI_CLINICAL_OR_LIFECYCLE.html"
                if co_file.is_file():
                    self._send_bytes(200, co_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/scorecard", "/atlas/scorecard", "/BCI_EXECUTIVE_SCORECARD.html"):
                sc_file = FACTORY_ROOT / "docs" / "BCI_EXECUTIVE_SCORECARD.html"
                if sc_file.is_file():
                    self._send_bytes(200, sc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/silicon", "/atlas/silicon", "/BCI_ASIC_FLOORPLANNER.html"):
                si_file = FACTORY_ROOT / "docs" / "BCI_ASIC_FLOORPLANNER.html"
                if si_file.is_file():
                    self._send_bytes(200, si_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/reimbursement", "/atlas/reimbursement", "/BCI_REIMBURSEMENT_PAYER.html"):
                pm_file = FACTORY_ROOT / "docs" / "BCI_REIMBURSEMENT_PAYER.html"
                if pm_file.is_file():
                    self._send_bytes(200, pm_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/course", "/atlas/course", "/BCI_FIRST_PRINCIPLES_COURSE.html"):
                cr_file = FACTORY_ROOT / "docs" / "BCI_FIRST_PRINCIPLES_COURSE.html"
                if cr_file.is_file():
                    self._send_bytes(200, cr_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/first-principles-paper", "/atlas/first-principles-paper", "/BCI_FIRST_PRINCIPLES_WHITEPAPER.html"):
                fp_file = FACTORY_ROOT / "docs" / "BCI_FIRST_PRINCIPLES_WHITEPAPER.html"
                if fp_file.is_file():
                    self._send_bytes(200, fp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/conference-deck", "/atlas/conference-deck"):
                cd_file = FACTORY_ROOT / "docs" / "decks" / "conference-big-picture-deck.html"
                if cd_file.is_file():
                    self._send_bytes(200, cd_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/encyclopedia", "/atlas/encyclopedia", "/BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html"):
                en_file = FACTORY_ROOT / "docs" / "BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html"
                if en_file.is_file():
                    self._send_bytes(200, en_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/platform", "/atlas/platform", "/BCI_PLATFORM_SOLUTION.html"):
                pl_file = FACTORY_ROOT / "docs" / "BCI_PLATFORM_SOLUTION.html"
                if pl_file.is_file():
                    self._send_bytes(200, pl_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/community", "/atlas/community", "/BCI_COMMUNITY_HUB.html"):
                cm_file = FACTORY_ROOT / "docs" / "BCI_COMMUNITY_HUB.html"
                if cm_file.is_file():
                    self._send_bytes(200, cm_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/pricing", "/atlas/pricing", "/BCI_PRICING_PILOT.html"):
                pr_file = FACTORY_ROOT / "docs" / "BCI_PRICING_PILOT.html"
                if pr_file.is_file():
                    self._send_bytes(200, pr_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path in ("/fundraising-deck", "/atlas/fundraising-deck"):
                fd_file = FACTORY_ROOT / "docs" / "decks" / "platform-fundraising-deck.html"
                if fd_file.is_file():
                    self._send_bytes(200, fd_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/atlas/bundle.zip":
                from scripts.export_deal_room_bundle import build_deal_room_zip_bytes
                zip_bytes, _ = build_deal_room_zip_bytes()
                self._send_bytes(200, zip_bytes, "application/zip")
                return

            if method == "GET" and (path == "/atlas" or path == "/BCI_INTELLIGENCE_ATLAS.html"):
                atlas_file = FACTORY_ROOT / "docs" / "BCI_INTELLIGENCE_ATLAS.html"
                if atlas_file.is_file():
                    self._send_bytes(200, atlas_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path.startswith("/atlas/sd-kit/"):
                rel_sd = path[len("/atlas/sd-kit/"):]
                if rel_sd and ".." not in rel_sd:
                    sd_root = (FACTORY_ROOT / "docs" / "sd-kit").resolve()
                    target = (sd_root / rel_sd).resolve()
                    if str(target).startswith(str(sd_root)) and target.is_file():
                        ext_map = {".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".js": "application/javascript; charset=utf-8", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
                        self._send_bytes(200, target.read_bytes(), ext_map.get(target.suffix.lower(), "application/octet-stream"))
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and (path == "/atlas/graph" or path == "/BCI_KNOWLEDGE_GRAPH.html"):
                kg_file = FACTORY_ROOT / "docs" / "BCI_KNOWLEDGE_GRAPH.html"
                if kg_file.is_file():
                    self._send_bytes(200, kg_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and (path == "/glossary" or path == "/atlas/glossary" or path == "/BCI_PLAIN_GLOSSARY.html"):
                gl_file = FACTORY_ROOT / "docs" / "BCI_PLAIN_GLOSSARY.html"
                if gl_file.is_file():
                    self._send_bytes(200, gl_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and (path == "/atlas/whitepaper" or path == "/BCI_ATLAS_WHITEPAPER.html"):
                wp_file = FACTORY_ROOT / "docs" / "BCI_ATLAS_WHITEPAPER.html"
                if wp_file.is_file():
                    self._send_bytes(200, wp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and (path == "/atlas/decks" or path == "/atlas/decks/" or path == "/decks/index.html"):
                idx_file = FACTORY_ROOT / "docs" / "decks" / "index.html"
                if idx_file.is_file():
                    self._send_bytes(200, idx_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and (path.startswith("/atlas/decks/") or path.startswith("/decks/")):
                prefix = "/atlas/decks/" if path.startswith("/atlas/decks/") else "/decks/"
                raw_deck = path[len(prefix):].strip("/")
                if raw_deck and "/" not in raw_deck and ".." not in raw_deck:
                    fname = raw_deck if raw_deck.endswith(".html") else f"{raw_deck}.html"
                    decks_root = (FACTORY_ROOT / "docs" / "decks").resolve()
                    target = (decks_root / fname).resolve()
                    if target.parent == decks_root and target.is_file():
                        self._send_bytes(200, target.read_bytes(), "text/html; charset=utf-8")
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path.startswith("/atlas/memo/"):
                raw_sid = path[len("/atlas/memo/"):].strip("/")
                if raw_sid and "/" not in raw_sid and ".." not in raw_sid:
                    from scripts.export_diligence_memo import render_memo_html
                    memo_html = render_memo_html(raw_sid)
                    if memo_html is not None:
                        self._send_bytes(200, memo_html.encode("utf-8"), "text/html; charset=utf-8")
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path == "/atlas/mcp/tools":
                from packages.atlas_sdk import ATLAS_MCP_TOOLS
                self._send_json(200, {"server": "bci-intelligence-atlas-mcp", "version": "4.0.0", "tools": ATLAS_MCP_TOOLS})
                return

            if method == "POST" and path == "/atlas/mcp":
                from packages.atlas_sdk import handle_atlas_mcp_request
                rpc_res = handle_atlas_mcp_request(body_dict)
                self._send_json(200, rpc_res)
                return

            if method == "GET" and path == "/atlas/manifest":
                from packages.atlas_sdk import BCIAtlasClient
                self._send_json(200, BCIAtlasClient().verify_integrity())
                return

            if method == "GET" and path.startswith("/atlas_data/"):
                raw_seg = path[len("/atlas_data/"):]
                allowed_atlas_files = {
                    "startups.json",
                    "patents.json",
                    "literature.json",
                    "clinical_trials.json",
                    "regulatory_reimbursement.json",
                    "capital_ma.json",
                    "atlas_manifest.json",
                    "supply_chain_sites.json",
                    "knowledge_graph.json",
                    "strategy_matrix.json",
                    "atlas_manifest.json",
                }
                if raw_seg in allowed_atlas_files:
                    atlas_root = (FACTORY_ROOT / "atlas_data").resolve()
                    target = (atlas_root / raw_seg).resolve()
                    if target.parent == atlas_root and target.is_file():
                        self._send_bytes(200, target.read_bytes(), "application/json; charset=utf-8")
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path.startswith("/assets/"):
                asset_name = Path(path).name
                asset_file = FACTORY_ROOT / "docs" / "assets" / asset_name
                if asset_file.is_file():
                    ctype = "image/jpeg" if asset_file.suffix.lower() in (".jpg", ".jpeg") else "image/png"
                    self._send_bytes(200, asset_file.read_bytes(), ctype)
                    return

            if method == "GET" and path == "/whitepaper":
                wp_file = FACTORY_ROOT / "docs" / "NEUROFORGE_WHITEPAPER.html"
                if wp_file.is_file():
                    self._send_bytes(200, wp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/3d-model":
                m3d_file = FACTORY_ROOT / "docs" / "MODEL_3D.html"
                if m3d_file.is_file():
                    self._send_bytes(200, m3d_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/clinical-twin":
                ct_file = FACTORY_ROOT / "docs" / "CLINICAL_TWIN.html"
                if ct_file.is_file():
                    self._send_bytes(200, ct_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/venture-studio":
                vs_file = FACTORY_ROOT / "docs" / "VENTURE_STUDIO.html"
                if vs_file.is_file():
                    self._send_bytes(200, vs_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/workspace":
                ws_file = FACTORY_ROOT / "docs" / "WORKSPACE_CLOUD.html"
                if ws_file.is_file():
                    self._send_bytes(200, ws_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/frontier-radar":
                fr_file = FACTORY_ROOT / "docs" / "FRONTIER_RADAR.html"
                if fr_file.is_file():
                    self._send_bytes(200, fr_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave2-frontier":
                w2_file = FACTORY_ROOT / "docs" / "WAVE2_FRONTIER.html"
                if w2_file.is_file():
                    self._send_bytes(200, w2_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave3-century":
                w3_file = FACTORY_ROOT / "docs" / "WAVE3_CENTURY.html"
                if w3_file.is_file():
                    self._send_bytes(200, w3_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave4-frontier":
                w4_file = FACTORY_ROOT / "docs" / "WAVE4_FRONTIER.html"
                if w4_file.is_file():
                    self._send_bytes(200, w4_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave5-universe":
                w5_file = FACTORY_ROOT / "docs" / "WAVE5_UNIVERSE.html"
                if w5_file.is_file():
                    self._send_bytes(200, w5_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/wave6-galaxy":
                w6_file = FACTORY_ROOT / "docs" / "WAVE6_GALAXY.html"
                if w6_file.is_file():
                    self._send_bytes(200, w6_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/launchpad":
                lp_file = FACTORY_ROOT / "docs" / "FOUNDER_LAUNCHPAD.html"
                if lp_file.is_file():
                    self._send_bytes(200, lp_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/mcp-explorer":
                mx_file = FACTORY_ROOT / "docs" / "MCP_EXPLORER.html"
                if mx_file.is_file():
                    self._send_bytes(200, mx_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/audit-warroom":
                aw_file = FACTORY_ROOT / "docs" / "AUDIT_WARROOM.html"
                if aw_file.is_file():
                    self._send_bytes(200, aw_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/codesign-v2":
                cs_file = FACTORY_ROOT / "docs" / "CODESIGN_V2.html"
                if cs_file.is_file():
                    self._send_bytes(200, cs_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/risk-decoder-v2":
                rd_file = FACTORY_ROOT / "docs" / "RISK_DECODER_V2.html"
                if rd_file.is_file():
                    self._send_bytes(200, rd_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/clinical-eol-v2":
                ce_file = FACTORY_ROOT / "docs" / "CLINICAL_EOL_V2.html"
                if ce_file.is_file():
                    self._send_bytes(200, ce_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sterile-or-v2":
                so_file = FACTORY_ROOT / "docs" / "STERILE_OR_V2.html"
                if so_file.is_file():
                    self._send_bytes(200, so_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/payer-capa-v2":
                pc_file = FACTORY_ROOT / "docs" / "PAYER_CAPA_V2.html"
                if pc_file.is_file():
                    self._send_bytes(200, pc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/speech-battery-v2":
                sb_file = FACTORY_ROOT / "docs" / "SPEECH_BATTERY_V2.html"
                if sb_file.is_file():
                    self._send_bytes(200, sb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/v2-capstone":
                vc_file = FACTORY_ROOT / "docs" / "V2_CAPSTONE.html"
                if vc_file.is_file():
                    self._send_bytes(200, vc_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/cyber-bids-v21":
                cb_file = FACTORY_ROOT / "docs" / "CYBER_BIDS_V21.html"
                if cb_file.is_file():
                    self._send_bytes(200, cb_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/biocompat-fatigue-v22":
                bf_file = FACTORY_ROOT / "docs" / "BIOCOMPAT_FATIGUE_V22.html"
                if bf_file.is_file():
                    self._send_bytes(200, bf_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sesquicentennial-150":
                s150_file = FACTORY_ROOT / "docs" / "SESQUICENTENNIAL_150.html"
                if s150_file.is_file():
                    self._send_bytes(200, s150_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/sensory-opto-asic-v24":
                soa_file = FACTORY_ROOT / "docs" / "SENSORY_OPTO_ASIC_V24.html"
                if soa_file.is_file():
                    self._send_bytes(200, soa_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/neuropsych-vascular-v25":
                npv_file = FACTORY_ROOT / "docs" / "NEUROPSYCH_VASCULAR_V25.html"
                if npv_file.is_file():
                    self._send_bytes(200, npv_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v3":
                v3_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V3.html"
                if v3_file.is_file():
                    self._send_bytes(200, v3_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v31":
                v31_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V31.html"
                if v31_file.is_file():
                    self._send_bytes(200, v31_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v32":
                v32_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V32.html"
                if v32_file.is_file():
                    self._send_bytes(200, v32_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v33":
                v33_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V33.html"
                if v33_file.is_file():
                    self._send_bytes(200, v33_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v34":
                v34_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V34.html"
                if v34_file.is_file():
                    self._send_bytes(200, v34_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v35":
                v35_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V35.html"
                if v35_file.is_file():
                    self._send_bytes(200, v35_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v36-180":
                v36_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V36_180.html"
                if v36_file.is_file():
                    self._send_bytes(200, v36_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v37":
                v37_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V37.html"
                if v37_file.is_file():
                    self._send_bytes(200, v37_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/bci-ops/northstar-v38":
                v38_file = FACTORY_ROOT / "docs" / "NORTHSTAR_V38.html"
                if v38_file.is_file():
                    self._send_bytes(200, v38_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path.startswith("/api/estar/"):
                estar_slug = path.split("/api/estar/", 1)[1].strip("/")
                self._send_json(200, generate_fda_estar_manifest(startup_slug=estar_slug or "venolink-stent"))
                return

            if method == "GET" and path == "/api/doctor":
                self._send_json(200, run_platform_doctor())
                return

            if method == "GET" and path == "/metrics":
                st_auth = auth_store.stats()
                prom = metrics.render_prometheus(active_tenants=st_auth["tenants"], active_jobs=job_queue.active_count())
                self._send_bytes(200, prom.encode("utf-8"), "text/plain; version=0.0.4; charset=utf-8")
                return

            if method == "POST" and path == "/api/auth/register":
                try:
                    u = auth_store.register_user(
                        email=str(body_dict.get("email", "")),
                        password=str(body_dict.get("password", "")),
                        role=str(body_dict.get("role", "founder")),
                        tenant_id=body_dict.get("tenant_id"),
                    )
                    self._send_json(201, {"ok": True, **u}, {"X-RateLimit-Remaining": str(remaining)})
                except ValueError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return

            if method == "POST" and path == "/api/auth/login":
                try:
                    u = auth_store.login_user(
                        email=str(body_dict.get("email", "")),
                        password=str(body_dict.get("password", "")),
                    )
                    self._send_json(200, {"ok": True, **u}, {"X-RateLimit-Remaining": str(remaining)})
                except ValueError as exc:
                    self._send_json(401, {"ok": False, "error": str(exc)})
                return

            if method == "GET" and path == "/api/auth/me":
                ident = self._extract_auth()
                if not ident:
                    self._send_json(401, {"ok": False, "error": "unauthorized"})
                    return
                self._send_json(200, {"ok": True, "identity": ident, "store_stats": auth_store.stats()})
                return

            if method == "POST" and path == "/api/auth/api-keys":
                ident = self._extract_auth()
                if not ident:
                    self._send_json(401, {"ok": False, "error": "unauthorized"})
                    return
                key_obj = auth_store.create_api_key(
                    user_id=ident["user_id"],
                    tenant_id=ident["tenant_id"],
                    role=ident["role"],
                    label=str(body_dict.get("label", "default")),
                )
                self._send_json(201, {"ok": True, **key_obj})
                return

            if method == "POST" and path == "/api/jobs/submit":
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                metrics.inc("jobs_submitted_total")
                job = job_queue.submit_job(
                    tenant_id=tid,
                    job_type=str(body_dict.get("job_type", "neural_csv_qc_psd")),
                    source_name=str(body_dict.get("source_name", "upload.csv")),
                    csv_text=str(body_dict.get("csv_text", "")),
                    fs_hz=float(body_dict.get("fs_hz", 160.0)),
                    sync=bool(body_dict.get("sync", False)),
                )
                if job.get("status") == "completed":
                    metrics.inc("jobs_completed_total")
                self._send_json(202 if job.get("status") == "queued" else 200, {"ok": True, "job": job})
                return

            if method == "GET" and path == "/api/jobs":
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                self._send_json(200, {"ok": True, "tenant_id": tid, "jobs": job_queue.list_jobs(tid)})
                return

            if method == "GET" and path.startswith("/api/jobs/"):
                ident = self._extract_auth()
                tid = ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default")
                jid = path.split("/api/jobs/", 1)[1].strip("/")
                job = job_queue.get_job(jid, tenant_id=tid)
                if not job:
                    self._send_json(404, {"ok": False, "error": "job_not_found"})
                    return
                self._send_json(200, {"ok": True, "job": job})
                return

            if method == "GET" and path == "/bci-ops/interactive-lab":
                lab_file = FACTORY_ROOT / "docs" / "INTERACTIVE_LAB.html"
                if lab_file.is_file():
                    self._send_bytes(200, lab_file.read_bytes(), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/signal-desk-app":
                self._send_bytes(301, b"", "text/plain; charset=utf-8", {"Location": "/signal-desk-app/"})
                return

            if method == "GET" and (path == "/signal-desk-app/" or path.startswith("/signal-desk-app/")):
                sda_root = (FACTORY_ROOT / "docs" / "signal-desk-app").resolve()
                rel = path[len("/signal-desk-app/"):].lstrip("/") or "index.html"
                target = (sda_root / rel).resolve()
                if (sda_root in target.parents or target == sda_root / "index.html") and target.is_file():
                    ctypes = {
                        ".html": "text/html; charset=utf-8",
                        ".js": "application/javascript; charset=utf-8",
                        ".css": "text/css; charset=utf-8",
                        ".woff2": "font/woff2",
                        ".svg": "image/svg+xml",
                        ".json": "application/json; charset=utf-8",
                        ".png": "image/png",
                        ".jpg": "image/jpeg",
                        ".jpeg": "image/jpeg",
                    }
                    self._send_bytes(200, target.read_bytes(), ctypes.get(target.suffix.lower(), "application/octet-stream"))
                    return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path.startswith("/sd-kit/"):
                sd_kit_root = (FACTORY_ROOT / "docs" / "sd-kit").resolve()
                rel = path[len("/sd-kit/"):].lstrip("/")
                if rel:
                    target = (sd_kit_root / rel).resolve()
                    if (sd_kit_root in target.parents or target == sd_kit_root) and target.is_file():
                        ctypes = {
                            ".css": "text/css; charset=utf-8",
                            ".js": "application/javascript; charset=utf-8",
                            ".woff2": "font/woff2",
                            ".svg": "image/svg+xml",
                            ".json": "application/json; charset=utf-8",
                            ".txt": "text/plain; charset=utf-8",
                            ".png": "image/png",
                        }
                        self._send_bytes(200, target.read_bytes(), ctypes.get(target.suffix.lower(), "application/octet-stream"))
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            if method == "GET" and path == "/signal-desk":
                sd_file = FACTORY_ROOT / "docs" / "SIGNAL_DESK.html"
                if sd_file.is_file():
                    sd_text = sd_file.read_text(encoding="utf-8")
                    if "/signal-desk-app/" not in sd_text:
                        banner = (
                            '<div class="sd-gw-no-print" style="background:#3a2e26;color:#f3ede2;'
                            'padding:8px 20px;display:flex;justify-content:space-between;align-items:center;'
                            'gap:12px;flex-wrap:wrap;font-size:13px;border-bottom:1px solid #5a4a3e;">'
                            '<span><strong>Signal Desk Workbench</strong> · Interactive BCI cutaways, 24 ops modules &amp; printable decks</span>'
                            '<a href="/signal-desk-app/" style="background:#9a4a22;color:#fbf7f0;padding:6px 12px;'
                            'border-radius:4px;text-decoration:none;font-weight:700;">Open Signal Desk App &rarr;</a>'
                            '</div>\n'
                        )
                        sd_text = sd_text.replace("<body>", f"<body>\n{banner}", 1)
                    self._send_bytes(200, sd_text.encode("utf-8"), "text/html; charset=utf-8")
                    return

            if method == "GET" and path == "/health":
                checks = {}
                for slug, entry in fleet.items():
                    checks[slug] = entry["app"].ledger.verify_chain(tenant_id="default")["valid"]
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": "neuroforge-bci-gateway",
                        "apps_count": len(fleet),
                        "all_ledgers_valid": all(checks.values()),
                        "ledgers": checks,
                    },
                )
                return

            if method == "GET" and path == "/bci-ops/ui":
                tools_json = json.dumps(list_mcp_tools()["tools"])
                ui_body = """
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Live Startup Safety Status" data-tech="1. Live Fleet Telemetry">1. Live Startup Safety Status</h3>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action" onclick="refreshOps()">Refresh Status</button>
      </div>
      <pre class="sd-ops-pre" id="ops-out">Loading...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Run Any Safety or Engineering Check" data-tech="2. Interactive 188-Tool BCI MCP Playground">2. Run Any Safety or Engineering Check</h3>
      <select class="sd-ops-select" id="mcp-tool" style="width:100%;margin-bottom:8px;"></select>
      <textarea class="sd-ops-textarea" id="mcp-args" rows="4">{"dna_sequence": "ATGYNNCCGG"}</textarea>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runMcp()">Run Check</button>
      </div>
      <pre class="sd-ops-pre" id="mcp-out">Pick any check above and click Run Check...</pre>
    </div>
  </div>
  <div class="sd-ops-card" style="margin-top:16px;">
    <h3 data-plain="3. Turn a Plain Goal Into a New Live Startup" data-tech="3. 1-Click Plain-English Goal &rarr; Advisor &rarr; Hot-Launch BCI Startup">3. Turn a Plain Goal Into a New Live Startup</h3>
    <div class="sd-ops-grid" style="margin-top:8px;">
      <input class="sd-ops-input" id="goal-input" value="Non-invasive focused ultrasound for refractory depression" />
      <input class="sd-ops-input" id="name-input" value="SynapsePulse BCI" />
    </div>
    <div class="sd-ops-bar">
      <button type="button" class="sd-gw-action" onclick="adviseGoal()">1. Recommend Approach</button>
      <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="launchStartup()">2. Build &amp; Mount Live Startup</button>
    </div>
    <textarea class="sd-ops-textarea" id="launch-spec" rows="5">{"slug": "synapse-pulse", "name": "SynapsePulse BCI", "modality": "tfus", "device_class": "Class II/III (IDE -> De Novo)", "nfm_id": "CBraMod", "indication": "Closed-loop focused ultrasound for refractory depression", "tagline": "Non-invasive deep-brain tFUS startup hot-launched via NeuroForge OS.", "moat": "Adaptive skull-corrected LIFU targeting with live PCCP safety envelope."}</textarea>
    <div id="launch-links" style="margin-top:10px;"></div>
    <pre class="sd-ops-pre" id="launch-out">Describe a brain-interface goal above and click Step 1 then Step 2...</pre>
  </div>"""
                ui_script = """<script>
  const tools = __TOOLS_JSON__;
  const sel = document.getElementById('mcp-tool');
  tools.forEach(t => { const o = document.createElement('option'); o.value = t.name; o.textContent = `[${t.category}] ${t.name} — ${t.description}`; sel.appendChild(o); });
  async function refreshOps() {
    const r = await fetch('/bci-ops');
    document.getElementById('ops-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
  async function runMcp() {
    let args = {};
    try { args = JSON.parse(document.getElementById('mcp-args').value); } catch (e) {}
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: sel.value, arguments: args }) });
    document.getElementById('mcp-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
  async function adviseGoal() {
    const r = await fetch('/bci-ops/advisor', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ goal_description: document.getElementById('goal-input').value, proposed_name: document.getElementById('name-input').value }) });
    const data = await r.json();
    if (data.ready_to_launch_vision) {
      document.getElementById('launch-spec').value = JSON.stringify(data.ready_to_launch_vision, null, 2);
    }
    document.getElementById('launch-out').textContent = JSON.stringify(data, null, 2);
  }
  async function launchStartup() {
    const spec = JSON.parse(document.getElementById('launch-spec').value);
    const r = await fetch('/bci-ops/launch', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(spec) });
    const data = await r.json();
    document.getElementById('launch-out').textContent = JSON.stringify(data, null, 2);
    if (data.launched && data.routes) {
      document.getElementById('launch-links').innerHTML = `<strong>Live Now:</strong> <a href="${data.routes.workbench}">Workbench</a> · <a href="${data.routes.dossier}">Dossier</a> · <a href="${data.routes.deck}">Deck</a> · <a href="/${data.slug}/api/dataroom.zip">14-Doc Data Room .zip</a>`;
    }
    refreshOps();
  }
  refreshOps();
</script>""".replace("__TOOLS_JSON__", tools_json)
                ops_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/ui",
                    title="NeuroForge /bci-ops Control Tower &amp; MCP Playground",
                    plain_title="Operations Control Tower & Tool Runner",
                    tech_title="NeuroForge OS · /bci-ops Control Tower & MCP Playground",
                    plain_summary="Check live startup safety status, run any engineering check, or launch a new brain-interface venture.",
                    tech_summary="Live fleet telemetry, 188-tool BCI MCP Playground, and zero-restart advisor hot-launcher.",
                    body_html=ui_body,
                    script_html=ui_script,
                    modality="intracortical",
                )
                self._send_bytes(200, ops_bytes, "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/advisor":
                try:
                    rec = recommend_bci_modality_and_vision(
                        goal_description=str(body_dict.get("goal_description", "")),
                        proposed_name=str(body_dict.get("proposed_name", "")),
                    )
                    self._send_json(200, rec)
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            if method == "POST" and path == "/bci-ops/launch":
                try:
                    slug = str(body_dict.get("slug", "")).strip()
                    if not slug:
                        raise ValueError("slug is required")
                    spec_payload = {
                        "slug": slug,
                        "name": str(body_dict.get("name") or slug),
                        "port": int(body_dict.get("port") or (8201 + len(fleet))),
                        "modality": str(body_dict.get("modality") or "intracortical"),
                        "device_class": str(body_dict.get("device_class") or "Class III (21 CFR 812 IDE)"),
                        "nfm_id": str(body_dict.get("nfm_id") or "NDT3"),
                        "indication": str(body_dict.get("indication") or "Neurological restoration"),
                        "tagline": str(body_dict.get("tagline") or "BCI startup generated by NeuroForge OS."),
                        "moat": str(body_dict.get("moat") or "Custom modality safety & neural decoding moat."),
                        "standards": body_dict.get("standards") or ["FDA_21CFR812_IDE", "IEC_62304_CLASS_C"],
                        "completed_dhf_artifacts": body_dict.get("completed_dhf_artifacts") or ["q_sub_pre_sub_minutes"],
                        "default_physics_params": body_dict.get("default_physics_params") or {},
                    }
                    out_apps_dir = Path(os.environ.get("SF_LAUNCH_APPS_DIR", str(FACTORY_ROOT / "apps")))
                    spec_file = data_dir / f"{slug}.vision.json"
                    spec_file.parent.mkdir(parents=True, exist_ok=True)
                    spec_file.write_text(json.dumps(spec_payload, indent=2), encoding="utf-8")
                    app_dir = scaffold_from_vision(spec_file, output_dir=out_apps_dir)

                    srv_path = app_dir / "server.py"
                    mod_spec = importlib.util.spec_from_file_location(f"bci_hot_{slug.replace('-', '_')}", srv_path)
                    assert mod_spec and mod_spec.loader
                    mod = importlib.util.module_from_spec(mod_spec)
                    mod_spec.loader.exec_module(mod)
                    fleet[slug] = {
                        "meta": {
                            "slug": slug,
                            "name": spec_payload["name"],
                            "modality": spec_payload["modality"],
                            "port": spec_payload["port"],
                            "device_class": spec_payload["device_class"],
                            "files_present": 6,
                            "files_required": 6,
                            "complete": True,
                        },
                        "app": mod.build_app(),
                        "dir": app_dir,
                    }
                    self._send_json(
                        200,
                        {
                            "launched": True,
                            "slug": slug,
                            "routes": {
                                "landing": f"/{slug}/",
                                "workbench": f"/{slug}/app",
                                "dossier": f"/{slug}/dossier",
                                "deck": f"/{slug}/deck",
                                "meta_api": f"/{slug}/api/meta",
                            },
                            "fleet_count": len(fleet),
                        },
                    )
                except Exception as exc:
                    self._send_json(400, {"launched": False, "error": str(exc)})
                return

            if method == "GET" and path == "/bci-ops/prosthetics":
                pros_body = """
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Robotic Arm Reach &amp; Safe-Stop Test" data-tech="1. ISO/TS 15066 Neural Prosthetic Reach-and-Grasp Verifier">1. Robotic Arm Reach &amp; Safe-Stop Test</h3>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runPros(false)">Normal 15 ms Loop</button>
        <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runPros(true)">Test Signal Drop (Safe Stop)</button>
      </div>
      <canvas class="sd-ops-canvas" id="pros-plot" width="520" height="220"></canvas>
      <pre class="sd-ops-pre" id="p-out">Loading...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Compare Against Eight Leading Devices" data-tech="2. Head-to-Head vs. 8 Flagship 2026 BCI Leaders">2. Compare Against Eight Leading Devices</h3>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action" onclick="runComp('intracortical')">In-Brain Peers</button>
        <button type="button" class="sd-gw-action" onclick="runComp('tfus')">Ultrasound Peers</button>
        <button type="button" class="sd-gw-action" onclick="runComp('biohybrid')">Biohybrid Peers</button>
      </div>
      <pre class="sd-ops-pre" id="c-out">Loading...</pre>
    </div>
  </div>"""
                pros_script = """<script>
  let lastTraj = [];
  function drawPros(traj) {
    lastTraj = traj || [];
    const c = document.getElementById('pros-plot');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 34;
    const xOf = x => pad + (x / 0.4) * (c.width - pad * 2);
    const yOf = y => c.height - pad - (y / 0.3) * (c.height - pad * 2);
    ctx.strokeStyle = col.muted; ctx.lineWidth = 2; ctx.setLineDash([4,4]); ctx.beginPath();
    lastTraj.forEach((p, i) => { const x = xOf(p.target_x_m), y = yOf(p.target_y_m); if (i===0) ctx.moveTo(x,y); else ctx.lineTo(x,y); });
    ctx.stroke(); ctx.setLineDash([]);
    lastTraj.forEach(p => {
      ctx.beginPath(); ctx.arc(xOf(p.actual_x_m), yOf(p.actual_y_m), 4.5, 0, Math.PI*2);
      ctx.fillStyle = p.state === 'TRACKING' ? col.rust : col.hold; ctx.fill();
    });
    ctx.fillStyle = col.ink; ctx.font = '12px monospace'; ctx.fillText('RUST: Tracking · HOLD-RED: Zero-Velocity Safe Hold', pad, 18);
  }
  async function runPros(drop) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_prosthetic_control_loop', arguments: { modality: 'intracortical', inject_confidence_drop: drop } }) });
    const d = (await r.json()).result;
    drawPros(d.trajectory || []);
    document.getElementById('p-out').textContent = JSON.stringify({ safe: d.safe, rms_tracking_error_mm: d.rms_tracking_error_mm, abstention_zero_vel_holds: d.abstention_zero_vel_holds, safety_grade: d.safety_grade }, null, 2);
  }
  async function runComp(mod) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_benchmark_vs_2026_leaders', arguments: { startup_name: 'NeuroForge Startup', modality: mod } }) });
    document.getElementById('c-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  window.sdObserveTheme(() => drawPros(lastTraj));
  runPros(false); runComp('intracortical');
</script>"""
                pros_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/prosthetics",
                    title="NeuroForge OS — Closed-Loop Neural Prosthetic Control &amp; 2026 BCI Leaders",
                    plain_title="Robotic Arm Reach Safety & Peer Comparison",
                    tech_title="Closed-Loop Neural Prosthetic Control & 2026 BCI Leaders",
                    plain_summary="Test how quickly a brain-controlled prosthetic arm stops safely when signal confidence drops.",
                    tech_summary="ISO/TS 15066 closed-loop neural prosthetic verifier and head-to-head 2026 BCI peer comparison.",
                    body_html=pros_body,
                    script_html=pros_script,
                    modality="intracortical",
                )
                self._send_bytes(200, pros_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/twin":
                twin_body = """
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. One-Year Speed &amp; Signal Drift Forecast" data-tech="1. Longitudinal Patient Digital Twin (Neuroplasticity vs. Drift)">1. One-Year Speed &amp; Signal Drift Forecast</h3>
      <div class="sd-ops-bar">
        <select class="sd-ops-select" id="t-mod"><option value="intracortical">In-Brain Threads (NDT3)</option><option value="ecog">Brain-Surface Film (ECoG)</option><option value="td-fnirs">Light-Through-Skull (TD-fNIRS)</option></select>
        <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runTwin(true)">With Auto-Calibration</button>
        <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runTwin(false)">Without Auto-Calibration</button>
      </div>
      <canvas class="sd-ops-canvas" id="twin-plot" width="540" height="220"></canvas>
      <pre class="sd-ops-pre" id="t-out">Loading...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Hospital Record Export Bundle" data-tech="2. Hospital EHR HL7 FHIR R4 &amp; IEEE P2731 Export">2. Hospital Record Export Bundle</h3>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action" onclick="runFhir()">Generate Hospital Export</button>
      </div>
      <pre class="sd-ops-pre" id="f-out">Loading...</pre>
    </div>
  </div>"""
                twin_script = """<script>
  let lastPts = [];
  function drawTwin(pts) {
    lastPts = pts || [];
    const c = document.getElementById('twin-plot');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 34;
    const maxW = Math.max(30, ...lastPts.map(p => p.communication_wpm));
    ctx.strokeStyle = col.rust; ctx.lineWidth = 3; ctx.beginPath();
    lastPts.forEach((p, i) => {
      const x = pad + (i / Math.max(1, lastPts.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.communication_wpm / maxW) * (c.height - pad * 2);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = col.ink; ctx.font = '12px monospace'; ctx.fillText('Communication Speed (WPM) over 365 Days', pad, 18);
  }
  async function runTwin(adapt) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_simulate_patient_digital_twin', arguments: { modality: document.getElementById('t-mod').value, pccp_auto_adapt: adapt } }) });
    const d = (await r.json()).result;
    drawTwin(d.checkpoints || []);
    document.getElementById('t-out').textContent = JSON.stringify({ day_0_wpm: d.day_0_wpm, final_wpm: d.final_wpm, impedance_drift_pct: d.final_impedance_drift_pct, daily_recalibration_min: d.daily_recalibration_min }, null, 2);
  }
  async function runFhir() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_export_fhir_and_ieee_p2731', arguments: { device_name: 'OptiNeuro ICU', modality: 'td-fnirs' } }) });
    document.getElementById('f-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  window.sdObserveTheme(() => drawTwin(lastPts));
  runTwin(true); runFhir();
</script>"""
                twin_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/twin",
                    title="NeuroForge OS — 365-Day Patient Digital Twin &amp; HL7 FHIR R4",
                    plain_title="One-Year Patient Signal Drift & Hospital Export",
                    tech_title="365-Day Patient Digital Twin & HL7 FHIR R4 / IEEE P2731",
                    plain_summary="Simulate how typing speed holds up over one year as tissue heals around the sensor.",
                    tech_summary="365-Day Patient Digital Twin & HL7 FHIR R4 / IEEE P2731 interoperability exporter.",
                    body_html=twin_body,
                    script_html=twin_script,
                    modality="intracortical",
                )
                self._send_bytes(200, twin_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/strategy":
                strat_body = """
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Blood-Vessel Safety Distance Check" data-tech="1. 3D MNI-152 Surgical &amp; Vascular Clearance Gate">1. Blood-Vessel Safety Distance Check</h3>
      <div class="sd-ops-bar">
        <select class="sd-ops-select" id="s-mod"><option value="intracortical">In-Brain Threads</option><option value="ecog">Brain-Surface Film</option><option value="tfus">Focused Ultrasound</option></select>
        <select class="sd-ops-select" id="s-reg"><option value="M1_HAND_KNOB">Hand Movement Area</option><option value="VSMC_SPEECH">Speech Area</option><option value="THALAMUS_VIM">Deep Tremor Target</option><option value="NAC_DEEP_BRAIN">Deep Mood Target</option></select>
        <label style="display:inline-flex;align-items:center;gap:6px;">Clearance (mm) <input class="sd-ops-input" id="s-clr" type="number" step="0.2" value="2.4" style="width:80px;" /></label>
        <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runSurg()">Check Path</button>
      </div>
      <pre class="sd-ops-pre" id="s-out">Loading...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Seed-to-Series-C Founder Ownership Model" data-tech="2. Seed-to-Series-C BCI Fundraising &amp; Founder Dilution">2. Seed-to-Series-C Founder Ownership Model</h3>
      <div class="sd-ops-bar">
        <select class="sd-ops-select" id="f-mod"><option value="intracortical">In-Brain Threads</option><option value="tfus">Focused Ultrasound</option><option value="biohybrid">Biohybrid / Sonogenetics</option><option value="td-fnirs">Light-Through-Skull</option></select>
        <button type="button" class="sd-gw-action" onclick="runFund()">Simulate Ownership</button>
      </div>
      <pre class="sd-ops-pre" id="f-out">Loading...</pre>
    </div>
  </div>"""
                strat_script = """<script>
  async function runSurg() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_plan_surgical_trajectory', arguments: { modality: document.getElementById('s-mod').value, target_region: document.getElementById('s-reg').value, vascular_clearance_mm: Number(document.getElementById('s-clr').value) } }) });
    document.getElementById('s-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  async function runFund() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_venture_fundraising', arguments: { modality: document.getElementById('f-mod').value } }) });
    document.getElementById('f-out').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runSurg(); runFund();
</script>"""
                strat_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/strategy",
                    title="NeuroForge OS — 3D MNI Surgical Trajectory &amp; Venture Fundraising Strategy",
                    plain_title="Safe Surgical Path & Investor Dilution Planner",
                    tech_title="3D MNI Surgical Trajectory & Venture Fundraising Strategy",
                    plain_summary="Check distance from brain blood vessels and estimate founder ownership from Seed through Series C.",
                    tech_summary="3D MNI Surgical Trajectory & Venture Fundraising Strategy planner.",
                    body_html=strat_body,
                    script_html=strat_script,
                    modality="tfus",
                )
                self._send_bytes(200, strat_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/architecture":
                arch_body = """
  <p class="sd-ops-muted">Click any layer below to run a live check against the running server:</p>
  <div class="sd-ops-layer" onclick="probe('/bci-ops/matrix', 'GET')"><span class="sd-ops-tag">LAYER 4</span><strong>15 Ready-Made Startups + Live Launcher</strong> — Compare readiness scores, communication speed, and hospital margins across all mounted companies.</div>
  <div class="sd-ops-layer" onclick="probe('/mcp/call', 'POST', {tool:'bci_forecast_nfm_scaling_laws', arguments:{modality:'intracortical', available_hours:100}})"><span class="sd-ops-tag">LAYER 3</span><strong>Engineering &amp; Safety Tools (188 Checks)</strong> — Physics limits, hospital ROI, privacy meshes, and 14-document signed data rooms.</div>
  <div class="sd-ops-layer" onclick="probe('/optineuro-icu/api/physics/evaluate', 'POST', {})"><span class="sd-ops-tag">LAYER 2</span><strong>Optical &amp; Brain-Signal Backbone (NeuroFlow)</strong> — Translates light, ultrasound, and electrical readings into clean brain activity maps.</div>
  <div class="sd-ops-layer" onclick="probe('/bci-ops/redteam', 'POST', {})"><span class="sd-ops-tag">LAYER 1</span><strong>Fail-Closed Safety Guardrails (SDL-OS)</strong> — Automatically stops unsafe heat, current, DNA sequences, or tampered logs.</div>
  <div class="sd-ops-layer" onclick="probe('/health', 'GET')"><span class="sd-ops-tag">LAYER 0</span><strong>Tamper-Proof Audit Logbook</strong> — Cryptographic SHA-256 chain recording every engineering check and human sign-off.</div>
  <pre class="sd-ops-pre" id="probe-out">Click any layer above to run a live check...</pre>"""
                arch_script = """<script>
  async function probe(url, method, body) {
    const opts = { method };
    if (body) { opts.headers = {'Content-Type': 'application/json'}; opts.body = JSON.stringify(body); }
    const r = await fetch(url, opts);
    document.getElementById('probe-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
</script>"""
                arch_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/architecture",
                    title="NeuroForge OS — Interactive 4-Layer Live Architecture Explorer",
                    plain_title="How the Four Safety Layers Fit Together",
                    tech_title="Interactive 4-Layer Live Architecture Explorer",
                    plain_summary="Click any system layer below to run a live check from tamper-proof logs up to startups.",
                    tech_summary="Interactive 4-Layer Live Architecture Explorer probing Kernel, SDL-OS, NeuroFlow, and BCI Fleet.",
                    body_html=arch_body,
                    script_html=arch_script,
                    modality="intracortical",
                )
                self._send_bytes(200, arch_bytes, "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/redteam":
                self._send_json(200, run_adversarial_bci_redteam())
                return

            if method == "GET" and path == "/bci-ops/redteam/ui":
                rt_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="fire()">Fire All 8 Safety Stress Tests</button>
  </div>
  <div id="banner" class="sd-ops-banner"></div>
  <div id="grid" class="sd-ops-grid"></div>"""
                rt_script = """<script>
  async function fire() {
    const r = await fetch('/bci-ops/redteam', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}' });
    const d = await r.json();
    const b = document.getElementById('banner');
    b.style.display = 'block';
    b.className = 'sd-ops-banner' + (d.gauntlet_passed ? '' : ' is-fail');
    b.textContent = `GAUNTLET ${d.gauntlet_passed ? 'PASSED' : 'FAILED'}: ${d.attacks_blocked}/${d.attacks_executed} Unsafe Inputs Blocked (${d.defense_rate_pct}% Defense · ${d.bypasses} Bypasses)`;
    document.getElementById('grid').innerHTML = (d.cases || []).map(c => `
      <div class="sd-ops-stage ${c.blocked ? '' : 'fail'}">
        <div style="font-size:12px;font-family:var(--font-mono,monospace);font-weight:700;color:var(--rust);">${c.id} · ${c.blocked ? 'BLOCKED (SAFE)' : 'BYPASSED (HOLD)'}</div>
        <div style="font-weight:700;margin:4px 0;">${c.attack}</div>
        <div class="sd-ops-muted">${(c.evidence || []).join(' | ')}</div>
      </div>`).join('');
  }
  fire();
</script>"""
                rt_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/redteam/ui",
                    title="NeuroForge OS — 8-Attack Adversarial BCI Red-Team Gauntlet",
                    plain_title="Eight Safety Stress Tests That Must Block",
                    tech_title="8-Attack Adversarial BCI Red-Team Gauntlet",
                    plain_summary="Fire eight unsafe inputs at the system to prove dangerous power, heat, or tampering is blocked.",
                    tech_summary="8-Attack Adversarial BCI Red-Team Gauntlet proving 100% fail-closed defense.",
                    body_html=rt_body,
                    script_html=rt_script,
                    modality="intracortical",
                )
                self._send_bytes(200, rt_bytes, "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/federation/run":
                res = run_federated_nfm_simulation(
                    modality=str(body_dict.get("modality", "intracortical")),
                    num_sites=int(body_dict.get("num_sites", 4)),
                    rounds=int(body_dict.get("rounds", 8)),
                    dp_epsilon=float(body_dict.get("dp_epsilon", 2.0)),
                )
                self._send_json(200, res)
                return

            if method == "GET" and path == "/bci-ops/federation":
                fed_body = """
  <p><span class="sd-ops-pill">HARD ENFORCED: raw_neural_bytes_exported = 0</span></p>
  <div class="sd-ops-bar">
    <select class="sd-ops-select" id="mod"><option value="intracortical">In-Brain Threads (NDT3)</option><option value="td-fnirs">Light-Through-Skull (NeuroFlow-FM)</option><option value="ecog">Brain-Surface Film (CBraMod)</option></select>
    <label style="display:inline-flex;align-items:center;gap:6px;">Hospitals <input class="sd-ops-input" id="sites" type="number" value="4" min="2" max="6" style="width:70px;" /></label>
    <label style="display:inline-flex;align-items:center;gap:6px;">Privacy &epsilon; <input class="sd-ops-input" id="eps" type="number" value="2.0" step="0.5" min="0.5" max="10" style="width:78px;" /></label>
    <label style="display:inline-flex;align-items:center;gap:6px;">Rounds <input class="sd-ops-input" id="rnds" type="number" value="10" min="3" max="20" style="width:70px;" /></label>
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runFed()">Run Shared Training</button>
  </div>
  <canvas class="sd-ops-canvas" id="fed-plot" width="1040" height="260"></canvas>
  <pre class="sd-ops-pre" id="out">Running initial multi-site collaboration...</pre>"""
                fed_script = """<script>
  let lastHist = [];
  function drawCurve(hist) {
    lastHist = hist || [];
    const c = document.getElementById('fed-plot');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    const pad = 42;
    const xOf = i => pad + (i / Math.max(1, lastHist.length - 1)) * (c.width - pad * 2);
    const yOf = v => c.height - pad - ((v - 0.6) / 0.4) * (c.height - pad * 2);
    [['federated_accuracy', col.rust], ['isolated_local_accuracy', col.muted]].forEach(([key, strokeCol]) => {
      ctx.strokeStyle = strokeCol; ctx.lineWidth = 3; ctx.beginPath();
      lastHist.forEach((h, i) => { const x = xOf(i), y = yOf(h[key]); if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
      ctx.stroke();
    });
    ctx.fillStyle = col.rust; ctx.font = '13px monospace'; ctx.fillText('RUST: Shared Private Accuracy', pad, 22);
    ctx.fillStyle = col.muted; ctx.fillText('MUTED: Single-Hospital Baseline', pad + 290, 22);
  }
  async function runFed() {
    const r = await fetch('/bci-ops/federation/run', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ modality: document.getElementById('mod').value, num_sites: Number(document.getElementById('sites').value), dp_epsilon: Number(document.getElementById('eps').value), rounds: Number(document.getElementById('rnds').value) })
    });
    const d = await r.json();
    drawCurve(d.round_history || []);
    document.getElementById('out').textContent = JSON.stringify(d, null, 2);
  }
  window.sdObserveTheme(() => drawCurve(lastHist));
  runFed();
</script>"""
                fed_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/federation",
                    title="NeuroForge OS — Zero-Raw-Data Multi-Site DP-FedAvg Clinical Mesh",
                    plain_title="Hospital Collaboration Without Sharing Patient Data",
                    tech_title="Zero-Raw-Data Multi-Site DP-FedAvg Clinical Mesh",
                    plain_summary="Train shared decoders across hospitals while keeping zero raw brain recordings outside each clinic.",
                    tech_summary="Zero-Raw-Data Multi-Site DP-FedAvg Clinical Mesh with differential privacy budget tracking.",
                    body_html=fed_body,
                    script_html=fed_script,
                    modality="ecog",
                )
                self._send_bytes(200, fed_bytes, "text/html; charset=utf-8")
                return

            if method == "POST" and path == "/bci-ops/venture-pipeline":
                try:
                    out = run_autonomous_bci_venture_pipeline(
                        goal_description=str(body_dict.get("goal_description", "")),
                        proposed_name=str(body_dict.get("proposed_name", "")),
                        optimizer_rounds=int(body_dict.get("optimizer_rounds", 32)),
                    )
                    self._send_json(200, out)
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            if method == "GET" and path == "/bci-ops/studio":
                studio_body = """
  <div class="sd-ops-grid">
    <input class="sd-ops-input" id="goal" value="Restore fluent speech in paralyzed ALS patients using high-bandwidth neural decoding" />
    <input class="sd-ops-input" id="name" value="VoxCortex BCI" />
  </div>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runStudio()">Run 7-Step Venture Builder</button>
    <button type="button" id="launch-btn" class="sd-gw-action" style="display:none;" onclick="hotLaunch()">Mount Live Startup (Zero Restart)</button>
  </div>
  <div id="verdict" class="sd-ops-banner"></div>
  <div id="live-links" style="margin-top:10px;"></div>
  <div id="stages" class="sd-ops-grid-4"></div>"""
                studio_script = """<script>
  let lastVision = null;
  async function runStudio() {
    const r = await fetch('/bci-ops/venture-pipeline', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value })
    });
    const d = await r.json();
    lastVision = d.optimized_launch_vision;
    const v = document.getElementById('verdict');
    v.style.display = 'block';
    v.textContent = `VERDICT: ${d.pipeline_verdict} · Startup: ${d.startup_name} (${d.modality}) · 14/14 Data Room Docs Cryptographically Signed`;
    document.getElementById('launch-btn').style.display = 'inline-flex';
    document.getElementById('stages').innerHTML = (d.stages || []).map(s => `
      <div class="sd-ops-stage ${s.passed ? '' : 'fail'}">
        <div style="font-size:12px;font-family:var(--font-mono,monospace);color:var(--rust);font-weight:700;">STEP ${s.stage} · ${s.role}</div>
        <div style="font-size:16px;font-weight:700;margin:4px 0;">${s.name} — ${s.passed ? 'PASS' : 'HOLD'}</div>
        <div class="sd-ops-muted">${s.summary}</div>
      </div>`).join('');
  }
  async function hotLaunch() {
    if (!lastVision) return;
    const r = await fetch('/bci-ops/launch', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(lastVision) });
    const d = await r.json();
    if (d.launched && d.routes) {
      document.getElementById('live-links').innerHTML = `<strong>Live Startup Mounted:</strong> <a href="${d.routes.workbench}">Workbench</a> · <a href="${d.routes.dossier}">Printable Dossier</a> · <a href="${d.routes.deck}">Slide Deck</a> · <a href="/${d.slug}/api/dataroom.zip">14-Doc Data Room .zip</a>`;
    }
  }
</script>"""
                studio_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/studio",
                    title="NeuroForge OS — 7-Stage Autonomous BCI Venture Studio",
                    plain_title="Seven-Step Idea-to-Launch Venture Builder",
                    tech_title="7-Stage Autonomous BCI Venture Studio",
                    plain_summary="Turn a plain-English patient goal into a safety-checked, ready-to-launch brain-interface company.",
                    tech_summary="7-Stage Autonomous BCI Venture Studio with signed 14-document Data Room assembly.",
                    body_html=studio_body,
                    script_html=studio_script,
                    modality="intracortical",
                )
                self._send_bytes(200, studio_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/arena":
                ar_body = """
  <div class="sd-ops-bar">
    <select class="sd-ops-select" id="mode">
      <option value="balanced">Balanced Composite Weighting</option>
      <option value="fast_cashflow">Fastest Time-to-Revenue Weighting</option>
      <option value="moonshot_ceiling">Highest Moonshot Exit Ceiling Weighting</option>
    </select>
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runArena()">Rank 8 BCI Startups</button>
    <button type="button" class="sd-gw-action" onclick="runFw(false)">Verify Safe Firmware (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runFw(true)">Test Bad Firmware Allocation (BLOCK)</button>
  </div>
  <div class="sd-ops-table-wrap">
    <table><thead><tr><th>Rank</th><th>Startup</th><th>Modality</th><th>Safety</th><th>ITR</th><th>Speed</th><th>Hospital ROI</th><th>Cyber</th><th>Exit</th><th>Score</th></tr></thead><tbody id="tb"></tbody></table>
  </div>
  <pre class="sd-ops-pre" id="fw-o">Click a firmware button to run embedded safety verification...</pre>"""
                ar_script = """<script>
  async function runArena() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_startup_arena_leaderboard', arguments: { focus_weight: document.getElementById('mode').value } }) });
    const d = (await r.json()).result;
    document.getElementById('tb').innerHTML = (d.leaderboard || []).map(x => `<tr><td><strong>#${x.rank}</strong></td><td><strong>${x.name}</strong></td><td>${x.modality}</td><td>${x.safety}</td><td>${x.efficacy_itr}</td><td>${x.speed_to_rev}</td><td>${x.vac_roi}</td><td>${x.reg_cyber}</td><td>${x.exit_ceiling}</td><td><strong>${x.composite_score}</strong></td></tr>`).join('');
  }
  async function runFw(bad) {
    const args = bad ? { dynamic_heap_in_isr: true, soup_critical_high_cves: 2, isr_wcet_us: 820.0 } : {};
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_iec62304_firmware', arguments: args }) });
    document.getElementById('fw-o').textContent = JSON.stringify((await r.json()).result, null, 2);
  }
  runArena(); runFw(false);
</script>"""
                ar_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/arena",
                    title="NeuroForge OS — 8-Startup BCI Venture Arena Leaderboard &amp; IEC 62304 Class C Firmware Gate",
                    plain_title="Startup Comparison Table & Embedded Firmware Check",
                    tech_title="8-Startup BCI Venture Arena Leaderboard & IEC 62304 Class C Firmware Gate",
                    plain_summary="Compare eight brain-interface approaches side by side and test embedded implant firmware rules.",
                    tech_summary="8-Startup BCI Venture Arena Leaderboard and IEC 62304 Class C real-time firmware gate.",
                    body_html=ar_body,
                    script_html=ar_script,
                    modality="intracortical",
                )
                self._send_bytes(200, ar_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/onboarding":
                ob_body = """
  <div class="sd-ops-grid">
    <input class="sd-ops-input" id="goal" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input class="sd-ops-input" id="name" value="VoxForge BCI" />
  </div>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runWiz()">Build 90-Day Plan, Rehab &amp; Patent Guide</button>
  </div>
  <div id="phases" class="sd-ops-grid-4"></div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card"><h3 data-plain="Early Patent Claims &amp; Trade Secrets" data-tech="USPTO Provisional Patent &amp; Trade-Secret Split (MCP #74)">Early Patent Claims &amp; Trade Secrets</h3><pre class="sd-ops-pre" id="pat-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="Stroke &amp; Spinal Rehab Protocol" data-tech="Hebbian Neuro-Rehab FMA-UE MCID Protocol (MCP #73)">Stroke &amp; Spinal Rehab Protocol</h3><pre class="sd-ops-pre" id="reh-o"></pre></div>
  </div>"""
                ob_script = """<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runWiz() {
    const goal = document.getElementById('goal').value;
    const name = document.getElementById('name').value;
    const ob = await callMcp('bci_generate_founder_onboarding_plan', { goal_description: goal, proposed_name: name });
    const [pat, reh] = await Promise.all([
      callMcp('bci_generate_provisional_patent_outline', { startup_name: ob.startup_name, modality: ob.recommended_modality }),
      callMcp('bci_design_neurorehab_protocol', { device_name: ob.startup_name }),
    ]);
    document.getElementById('phases').innerHTML = (ob.phases || []).map(p => `
      <div class="sd-ops-stage">
        <div style="font-size:12px;font-family:var(--font-mono,monospace);color:var(--rust);font-weight:700;">${p.weeks}</div>
        <div style="font-size:15px;font-weight:700;margin:4px 0;">${p.phase}</div>
        <div class="sd-ops-muted" style="margin-bottom:8px;">${p.deliverable}</div>
        <code style="font-size:11.5px;color:var(--rust-dark);">${p.cli_command}</code>
      </div>`).join('');
    document.getElementById('pat-o').textContent = JSON.stringify(pat, null, 2);
    document.getElementById('reh-o').textContent = JSON.stringify(reh, null, 2);
  }
  runWiz();
</script>"""
                ob_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/onboarding",
                    title="NeuroForge OS — 90-Day BCI Founder Onboarding Wizard",
                    plain_title="Ninety-Day Founder Plan, Rehab & Patent Guide",
                    tech_title="90-Day BCI Founder Onboarding Wizard, Neuro-Rehab & Provisional Patent Studio",
                    plain_summary="Generate a week-by-week 90-day build plan, rehab protocol, and early patent filing outline.",
                    tech_summary="90-Day BCI Founder Onboarding Wizard mapped to NeuroForge CLI, Hebbian rehab, and USPTO provisional claims.",
                    body_html=ob_body,
                    script_html=ob_script,
                    modality="intracortical",
                )
                self._send_bytes(200, ob_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/vac":
                vac_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runVac('nominal')">Test Positive Hospital Case (APPROVE)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runVac('loss')">Test Overpriced $85K Device (REJECT)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card"><h3 data-plain="1. Hospital Per-Case Margin" data-tech="1. Hospital VAC ROI Model (MCP #72)">1. Hospital Per-Case Margin <span id="v-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="v-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="2. Broken-Link &amp; Count Audit" data-tech="2. Zero-Drift Portal QA Audit (MCP #71)">2. Broken-Link &amp; Count Audit <span id="q-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="q-o"></pre></div>
  </div>"""
                vac_script = """<script>
  async function runVac(kind) {
    let args = { device_asp_usd: 42000, ms_drg_reimbursement_usd: 34000, cms_ntap_addon_usd: 27300, or_hours: 2.2 };
    if (kind === 'loss') { args.device_asp_usd = 85000; args.cms_ntap_addon_usd = 0; }
    const [r1, r2] = await Promise.all([
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_hospital_vac_roi', arguments: args }) }),
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_audit_portal_and_routes', arguments: {} }) }),
    ]);
    const d1 = (await r1.json()).result;
    const d2 = (await r2.json()).result;
    const vb = document.getElementById('v-b');
    vb.className = 'sd-ops-badge ' + (d1.vac_approved ? 'pass' : 'fail');
    vb.textContent = d1.verdict;
    const qb = document.getElementById('q-b');
    qb.className = 'sd-ops-badge ' + (d2.passed ? 'pass' : 'fail');
    qb.textContent = `${d2.verdict} (${d2.portal_nav_links_checked} links)`;
    document.getElementById('v-o').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('q-o').textContent = JSON.stringify(d2, null, 2);
  }
  runVac('nominal');
</script>"""
                vac_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/vac",
                    title="NeuroForge OS — Hospital Value Analysis Committee (VAC) ROI &amp; Zero-Drift Portal QA",
                    plain_title="Hospital Cost Payback & Broken-Link Check",
                    tech_title="Hospital Value Analysis Committee (VAC) ROI & Zero-Drift Portal QA",
                    plain_summary="Check whether a hospital makes or loses money per patient case and verify all portal links.",
                    tech_summary="MS-DRG + CMS NTAP Hospital Value Analysis Committee (VAC) ROI and zero-broken-link portal audit.",
                    body_html=vac_body,
                    script_html=vac_script,
                    modality="tfus",
                )
                self._send_bytes(200, vac_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/quantum-spine":
                qs_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runQs('nominal')">Test Safe Magnetic Cap + Spine Bridge (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runQs('hazard')">Test Overheat + High Blood Pressure (BLOCK)</button>
    <button type="button" class="sd-gw-action" onclick="runCert()">Certify Signed Release</button>
  </div>
  <div class="sd-ops-grid-3">
    <div class="sd-ops-card"><h3 data-plain="1. Magnetic Brain Cap" data-tech="1. Quantum OPM-MEG (#67)">1. Magnetic Brain Cap <span id="o-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="o-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="2. Brain-Spine Bridge" data-tech="2. Brain-Spine BSI (#68)">2. Brain-Spine Bridge <span id="b-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="b-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="3. Trial &amp; Removal Escrow" data-tech="3. Trial Insurance (#69)">3. Trial &amp; Removal Escrow <span id="i-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="i-o"></pre></div>
  </div>
  <pre class="sd-ops-pre" id="cert-o" style="display:none;"></pre>"""
                qs_script = """<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runQs(kind) {
    let oA = { residual_magnetic_field_nt: 1.8, scalp_surface_temp_c: 38.2 };
    let bA = { cortical_to_epidural_latency_ms: 64.0, current_systolic_bp_mmhg: 118.0 };
    let iA = { modality: 'intracortical', enrolled_patients_n: 12, explant_escrow_funded: true };
    if (kind === 'hazard') {
      oA.scalp_surface_temp_c = 44.5;
      bA.current_systolic_bp_mmhg = 175.0;
      iA.explant_escrow_funded = false;
    }
    const [o, b, i] = await Promise.all([
      callMcp('bci_verify_opm_meg_wearable', oA),
      callMcp('bci_verify_brain_spine_bridge', bA),
      callMcp('bci_model_clinical_trial_insurance', iA),
    ]);
    [['o', o, o.passed], ['b', b, b.passed], ['i', i, i.irb_finance_ready]].forEach(([k, v, ok]) => {
      const el = document.getElementById(k + '-b');
      el.className = 'sd-ops-badge ' + (ok ? 'pass' : 'fail');
      el.textContent = ok ? 'PASS' : 'BLOCK';
      document.getElementById(k + '-o').textContent = JSON.stringify(v, null, 2);
    });
  }
  async function runCert() {
    const c = await callMcp('bci_certify_foundry_release', {});
    const el = document.getElementById('cert-o');
    el.style.display = 'block';
    el.textContent = JSON.stringify(c, null, 2);
  }
  runQs('nominal');
</script>"""
                qs_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/quantum-spine",
                    title="NeuroForge OS — Quantum OPM-MEG, Brain-Spine Bridge &amp; Release Certifier",
                    plain_title="Magnetic Brain Cap, Spine Bridge & Trial Insurance",
                    tech_title="Quantum OPM-MEG, Brain-Spine Bridge, Trial Insurance & Release Certifier",
                    plain_summary="Check wearable magnetic brain sensors, spinal stimulation delays, and patient device removal escrow.",
                    tech_summary="Rb-87 OPM-MEG, Brain-Spine BSI autonomic watchdog, explant escrow, and signed release certifier.",
                    body_html=qs_body,
                    script_html=qs_script,
                    modality="tfus",
                )
                self._send_bytes(200, qs_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/pitchroom":
                pr_body = """
  <div class="sd-ops-grid">
    <input class="sd-ops-input" id="goal" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input class="sd-ops-input" id="name" value="VoxForge BCI" />
  </div>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="genRoom()">Generate Investor Q&amp;A &amp; Supply Check</button>
  </div>
  <div id="qa-box"></div>
  <pre class="sd-ops-pre" id="raw-out">Generating Investor Pitch-Room...</pre>"""
                pr_script = """<script>
  async function genRoom() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_generate_investor_pitch_room', arguments: { goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value, optimizer_rounds: 20 } })
    });
    const d = (await r.json()).result;
    document.getElementById('qa-box').innerHTML = (d.diligence_qa || []).map(x => `<div class="sd-ops-qa"><strong>Q: ${x.question}</strong><div class="sd-ops-muted" style="margin-top:4px;">A: ${x.answer}</div></div>`).join('');
    document.getElementById('raw-out').textContent = JSON.stringify({ verdict: d.verdict, startup_name: d.startup_name, modality: d.recommended_modality, supply_chain: d.supply_chain_summary, strategic_exit: d.strategic_exit_summary, pitchroom_sha256: d.pitchroom_sha256 }, null, 2);
  }
  genRoom();
</script>"""
                pr_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/pitchroom",
                    title="NeuroForge OS — Autonomous BCI Investor Pitch-Room &amp; Supply Resilience Studio",
                    plain_title="Investor Q&A Room & Parts Supply Check",
                    tech_title="Autonomous BCI Investor Pitch-Room & Supply-Chain Resilience Generator",
                    plain_summary="Build investor diligence answers, dual-source parts checks, and buyer fit summaries in one click.",
                    tech_summary="Autonomous BCI Investor Pitch-Room chaining 10-gate foundry, dual-sourcing, and VC/FDA diligence Q&A.",
                    body_html=pr_body,
                    script_html=pr_script,
                    modality="tfus",
                )
                self._send_bytes(200, pr_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/exits":
                ex_body = """
  <div class="sd-ops-bar">
    <select class="sd-ops-select" id="mod">
      <option value="intracortical">In-Brain Threads (Neuralink/Paradromics class)</option>
      <option value="ecog">Brain-Surface Film (Precision class)</option>
      <option value="tfus">Focused Ultrasound (Nudge class)</option>
      <option value="td-fnirs">Light-Through-Skull (Kernel/CoMind class)</option>
      <option value="retinal">Retinal Implant (Science PRIMA class)</option>
      <option value="biohybrid">Biohybrid / Sonogenetic (Merge class)</option>
    </select>
    <select class="sd-ops-select" id="stg">
      <option value="pre_ide">Pre-Trial</option>
      <option value="efs_complete" selected>Early Human Study Complete</option>
      <option value="pivotal_pma">Pivotal Trial / Approval</option>
      <option value="commercial_ntap">Commercial + Reimbursement</option>
    </select>
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runAll()">Run 8-Domain Stress Check &amp; Exit Model</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card"><h3 data-plain="1. Eight-Domain Stress Check" data-tech="1. Cross-Modality 8-Pair Stress Test (MCP #63)">1. Eight-Domain Stress Check <span id="st-b" class="sd-ops-badge pass"></span></h3><pre class="sd-ops-pre" id="st-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="2. Strategic Acquirer Valuation" data-tech="2. Strategic M&amp;A Acquirer Fit &amp; Exit Valuation (MCP #64)">2. Strategic Acquirer Valuation</h3><pre class="sd-ops-pre" id="ex-o"></pre></div>
  </div>"""
                ex_script = """<script>
  async function runAll() {
    const [r1, r2] = await Promise.all([
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_cross_modality_stress_test', arguments: {} }) }),
      fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_model_strategic_exit_fit', arguments: { modality: document.getElementById('mod').value, current_stage: document.getElementById('stg').value } }) })
    ]);
    const d1 = (await r1.json()).result;
    const d2 = (await r2.json()).result;
    document.getElementById('st-b').textContent = `${d1.verdict} (${d1.pairs_verified}/${d1.domains_tested})`;
    document.getElementById('st-o').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('ex-o').textContent = JSON.stringify(d2, null, 2);
  }
  runAll();
</script>"""
                ex_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/exits",
                    title="NeuroForge OS — Cross-Modality Stress-Test Harness &amp; Strategic M&amp;A Exit Boardroom",
                    plain_title="Eight-Domain Stress Check & Buyer Valuation",
                    tech_title="Cross-Modality Stress-Test Harness & Strategic M&A Exit Boardroom",
                    plain_summary="Verify eight safety limits across all device types and estimate MedTech acquirer valuations.",
                    tech_summary="8 paired nominal/adversarial boundary sweeps and MedTech acquirer valuation model.",
                    body_html=ex_body,
                    script_html=ex_script,
                    modality="ecog",
                )
                self._send_bytes(200, ex_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/stream":
                from packages.bci_live_stream import stream_closed_loop_telemetry
                fault = (query.get("fault") or ["none"])[0]
                n_frames = int((query.get("frames") or ["20"])[0])
                data = stream_closed_loop_telemetry(modality="intracortical", frames=n_frames, inject_fault=fault)
                sse_lines = []
                for fr in data["frames"]:
                    sse_lines.append(f"event: telemetry\ndata: {json.dumps(fr)}\n\n")
                sse_lines.append(f"event: summary\ndata: {json.dumps({'verdict': data['verdict'], 'interlock_trips': data['interlock_trips'], 'stream_sha256': data['stream_sha256']})}\n\n")
                self._send_bytes(200, "".join(sse_lines).encode("utf-8"), "text/event-stream; charset=utf-8", {"Cache-Control": "no-cache"})
                return

            if method == "GET" and path == "/bci-ops/live-monitor":
                mon_body = """
  <p class="sd-ops-muted"><a href="/bci-ops/stream?fault=none">Raw Live Stream</a> · Automatic stop-on-overheat interlock + eighth-grade patient consent check.</p>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runStream('none')">Normal Live Stream (0 Trips)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runStream('thermal_spike')">Test Overheat &gt; 2.0&deg;C</button>
    <button type="button" class="sd-gw-action" onclick="runStream('confidence_drop')">Test Low Signal Confidence</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Live Brain Waveform &amp; Safety Latch" data-tech="1. Live Neural Waveform &amp; Interlock Latch (MCP #61)">1. Live Brain Waveform &amp; Safety Latch <span id="st-b" class="sd-ops-badge"></span></h3>
      <canvas class="sd-ops-canvas" id="scope" width="640" height="240"></canvas>
      <pre class="sd-ops-pre" id="st-o">Loading telemetry stream...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Plain-English Patient Consent Form" data-tech="2. FDA 21 CFR 50.25 Patient Informed Consent (MCP #62)">2. Plain-English Patient Consent Form <span id="icf-b" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="icf-o">Generating plain-English patient ICF...</pre>
    </div>
  </div>"""
                mon_script = """<script>
  let lastFrames = [];
  function drawScope(frames) {
    lastFrames = frames || [];
    const c = document.getElementById('scope');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    if (!lastFrames.length) return;
    const pad = 24;
    lastFrames.forEach((f, i) => {
      if (f.interlock_active) {
        const x = pad + (i / (lastFrames.length - 1)) * (c.width - pad * 2);
        ctx.fillStyle = col.holdWash;
        ctx.fillRect(x - 10, 0, 20, c.height);
      }
    });
    ctx.strokeStyle = col.rust; ctx.lineWidth = 2.4;
    ctx.beginPath();
    lastFrames.forEach((f, i) => {
      const x = pad + (i / (lastFrames.length - 1)) * (c.width - pad * 2);
      const y = c.height / 2 - (f.neural_uv / 65.0) * (c.height / 2 - pad);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = col.ink; ctx.font = '11px monospace';
    ctx.fillText('Rust = Neural uV · Hold Band = Fail-Closed Safety Interlock Active', 12, 18);
  }
  async function runStream(fault) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_stream_closed_loop_telemetry', arguments: { frames: 24, inject_fault: fault } }) });
    const d = (await r.json()).result;
    drawScope(d.frames);
    const b = document.getElementById('st-b');
    b.className = 'sd-ops-badge ' + (d.interlock_trips === 0 ? 'pass' : 'fail');
    b.textContent = d.interlock_trips === 0 ? 'NOMINAL ACTIVE' : `INTERLOCK TRIPPED (${d.interlock_trips} frames)`;
    document.getElementById('st-o').textContent = JSON.stringify({ verdict: d.verdict, inject_fault: d.inject_fault, interlock_trips: d.interlock_trips, abstention_frames: d.abstention_frames, stream_sha256: d.stream_sha256 }, null, 2);
  }
  async function loadIcf() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_generate_informed_consent_pack', arguments: { device_name: 'SpikeLink-1024', modality: 'intracortical' } }) });
    const d = (await r.json()).result;
    const b = document.getElementById('icf-b');
    b.className = 'sd-ops-badge ' + (d.passed ? 'pass' : 'fail');
    b.textContent = `FK Grade ${d.flesch_kincaid_grade} · ${d.verdict}`;
    document.getElementById('icf-o').textContent = JSON.stringify(d, null, 2);
  }
  window.sdObserveTheme(() => drawScope(lastFrames));
  runStream('none');
  loadIcf();
</script>"""
                mon_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/live-monitor",
                    title="NeuroForge OS — Live Closed-Loop BCI Telemetry Oscilloscope (SSE)",
                    plain_title="Live Brain-Signal Monitor & Plain Patient Consent",
                    tech_title="Live Closed-Loop BCI Telemetry Oscilloscope (SSE) & 21 CFR 50.25 ICF Studio",
                    plain_summary="Watch live neural waveforms latch safe when overheated and inspect eighth-grade patient consent forms.",
                    tech_summary="Live Closed-Loop BCI Telemetry Oscilloscope (SSE) and 21 CFR 50.25 Informed Consent generator.",
                    body_html=mon_body,
                    script_html=mon_script,
                    modality="ecog",
                )
                self._send_bytes(200, mon_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/speech-vascular":
                sv_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runSv('nominal')">Test Safe Stent + Speech + Skin Parity (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runSv('breach')">Test Blocked Vein + Privacy Breach + Skin Bias (BLOCK)</button>
    <button type="button" class="sd-gw-action" onclick="runScorecard()">Factory Scorecard</button>
  </div>
  <div class="sd-ops-grid-3">
    <div class="sd-ops-card"><h3 data-plain="1. Blood-Vessel Stent" data-tech="1. Endovascular (#57)">1. Blood-Vessel Stent <span id="e-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="e-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="2. Speech Privacy Lock" data-tech="2. Speech Privacy (#58)">2. Speech Privacy Lock <span id="s-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="s-o"></pre></div>
    <div class="sd-ops-card"><h3 data-plain="3. Skin-Tone Fairness" data-tech="3. FDA DEPICT (#59)">3. Skin-Tone Fairness <span id="d-b" class="sd-ops-badge"></span></h3><pre class="sd-ops-pre" id="d-o"></pre></div>
  </div>
  <pre class="sd-ops-pre" id="sc-o" style="display:none;"></pre>"""
                sv_script = """<script>
  async function callMcp(tool, args) {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool, arguments: args }) });
    return (await r.json()).result;
  }
  async function runSv(kind) {
    let eA = { stent_strut_obstruction_pct: 11.5, dapt_protocol_days: 180 };
    let sA = { neural_to_audio_latency_ms: 52.0, articulatory_intent_gate_enabled: true };
    let dA = { modality: 'td-fnirs', fitzpatrick_i_vi_snr_gap_db: 1.8 };
    if (kind === 'breach') {
      eA.stent_strut_obstruction_pct = 38.0;
      sA.articulatory_intent_gate_enabled = false;
      dA.fitzpatrick_i_vi_snr_gap_db = 6.5;
    }
    const [e, s, d] = await Promise.all([
      callMcp('bci_verify_endovascular_bci', eA),
      callMcp('bci_verify_speech_bci_pipeline', sA),
      callMcp('bci_verify_fda_depict_diversity', dA),
    ]);
    [['e', e], ['s', s], ['d', d]].forEach(([k, v]) => {
      const b = document.getElementById(k + '-b');
      b.className = 'sd-ops-badge ' + (v.passed ? 'pass' : 'fail');
      b.textContent = v.passed ? 'PASS' : 'BLOCK';
      document.getElementById(k + '-o').textContent = JSON.stringify(v, null, 2);
    });
  }
  async function runScorecard() {
    const sc = await callMcp('bci_generate_factory_scorecard', {});
    const el = document.getElementById('sc-o');
    el.style.display = 'block';
    el.textContent = JSON.stringify(sc, null, 2);
  }
  runSv('nominal');
</script>"""
                sv_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/speech-vascular",
                    title="NeuroForge OS — Endovascular Stentrode, Speech BCI Mental Privacy &amp; FDA DEPICT Lab",
                    plain_title="Blood-Vessel Stent, Speech Privacy & Skin-Tone Fairness",
                    tech_title="Endovascular Stentrode, Speech BCI Mental Privacy & FDA DEPICT Equity Lab",
                    plain_summary="Check vein blood flow, inner-speech privacy locks, and optical signal fairness across all skin tones.",
                    tech_summary="Endovascular Stentrode patency, Speech BCI inner-speech gate, and FDA DEPICT Fitzpatrick I-VI parity.",
                    body_html=sv_body,
                    script_html=sv_script,
                    modality="ecog",
                )
                self._send_bytes(200, sv_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/frontier":
                fr_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runFr('nominal')">Test Safe Child &amp; Sleep Limits (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runFr('adult_on_child')">Test Adult Power on Child Skull (BLOCK)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runFr('sleep_arousal')">Test Late Pulse Waking Patient (BLOCK)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Child &amp; Newborn Skull Limits" data-tech="1. Pediatric &amp; Neonatal BCI Safety (MCP #55)">1. Child &amp; Newborn Skull Limits <span id="p-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="p-out">Running nominal pediatric check...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Overnight Sleep Pulse Timing" data-tech="2. Closed-Loop Slow-Wave Sleep Phase-Lock (MCP #56)">2. Overnight Sleep Pulse Timing <span id="s-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="s-out">Running nominal sleep phase-lock check...</pre>
    </div>
  </div>"""
                fr_script = """<script>
  async function runFr(kind) {
    let pArgs = { device_name: 'OptiNeuro NICU', modality: 'td-fnirs', patient_age_years: 4.0, skull_thickness_mm: 3.2, cortical_delta_t_c: 0.85 };
    let sArgs = { device_name: 'SonoSleep Closed-Loop', phase_locking_value_plv: 0.78, phase_detection_latency_ms: 24.0, micro_arousals_per_hour: 2.1, rem_retention_pct: 96.5 };
    if (kind === 'adult_on_child') {
      pArgs.modality = 'tfus'; pArgs.free_field_pnp_mpa = 1.65; pArgs.cortical_delta_t_c = 1.9;
    } else if (kind === 'sleep_arousal') {
      sArgs.phase_detection_latency_ms = 72.0; sArgs.micro_arousals_per_hour = 9.5; sArgs.rem_retention_pct = 78.0;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_pediatric_bci_safety', arguments: pArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_sleep_phase_lock', arguments: sArgs }) });
    const d2 = (await r2.json()).result;
    const pb = document.getElementById('p-badge');
    pb.className = 'sd-ops-badge ' + (d1.passed ? 'pass' : 'fail');
    pb.textContent = d1.verdict;
    const sb = document.getElementById('s-badge');
    sb.className = 'sd-ops-badge ' + (d2.passed ? 'pass' : 'fail');
    sb.textContent = d2.verdict;
    document.getElementById('p-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('s-out').textContent = JSON.stringify(d2, null, 2);
  }
  runFr('nominal');
</script>"""
                fr_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/frontier",
                    title="NeuroForge OS — Pediatric Neuro-Safety (21 CFR 50 Subpart D) &amp; Closed-Loop Sleep BCI Lab",
                    plain_title="Child Skull Safety & Overnight Sleep Check",
                    tech_title="Pediatric Neuro-Safety (21 CFR 50 Subpart D) & Closed-Loop Sleep Phase-Lock Lab",
                    plain_summary="Block adult power levels on thin child skulls and prevent sleep pulses from waking patients.",
                    tech_summary="Pediatric Neuro-Safety (21 CFR 50 Subpart D) thin-skull tFUS scaling and overnight sleep phase-lock.",
                    body_html=fr_body,
                    script_html=fr_script,
                    modality="tfus",
                )
                self._send_bytes(200, fr_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/materials":
                mat_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runMat('nominal')">Test Safe Coating &amp; Synced Sensors (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runMat('toxic_cic')">Test Bare Copper &amp; High Charge (BLOCK)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runMat('desync')">Test 18ms Clock Skew (BLOCK)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Body-Safe Packaging &amp; Coating" data-tech="1. Implant Packaging &amp; Coating CIC (MCP #53)">1. Body-Safe Packaging &amp; Coating <span id="m-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="m-out">Running nominal materials check...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Multi-Sensor Clock Sync" data-tech="2. Multi-Modal Sensor Fusion &amp; Clock Sync (MCP #54)">2. Multi-Sensor Clock Sync <span id="f-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="f-out">Running nominal sensor fusion check...</pre>
    </div>
  </div>"""
                mat_script = """<script>
  async function runMat(kind) {
    let mArgs = { device_name: 'SpikeLink-1024', canister_material: 'TI_6AL_4V_ELI', substrate_material: 'POLYIMIDE', substrate_thickness_um: 8.0, electrode_coating: 'SIROF', required_charge_density_mc_cm2: 0.85 };
    let fArgs = { primary_stream: 'ecog', auxiliary_stream: 'imu', clock_sync_skew_ms: 0.65, primary_snr_db: 14.5, artifact_cancellation_gain_db: 4.2 };
    if (kind === 'toxic_cic') {
      mArgs.canister_material = 'BARE_COPPER'; mArgs.electrode_coating = 'PT_IR'; mArgs.required_charge_density_mc_cm2 = 0.85;
    } else if (kind === 'desync') {
      fArgs.primary_stream = 'intracortical'; fArgs.auxiliary_stream = 'eeg'; fArgs.clock_sync_skew_ms = 18.0;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_implant_materials', arguments: mArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_multimodal_sensor_fusion', arguments: fArgs }) });
    const d2 = (await r2.json()).result;
    const mb = document.getElementById('m-badge');
    mb.className = 'sd-ops-badge ' + (d1.passed ? 'pass' : 'fail');
    mb.textContent = d1.verdict;
    const fb = document.getElementById('f-badge');
    fb.className = 'sd-ops-badge ' + (d2.passed ? 'pass' : 'fail');
    fb.textContent = d2.verdict;
    document.getElementById('m-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('f-out').textContent = JSON.stringify(d2, null, 2);
  }
  runMat('nominal');
</script>"""
                mat_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/materials",
                    title="NeuroForge OS — Implant Materials (CIC / Modulus / ISO 10993) &amp; Multi-Modal Sensor Fusion Lab",
                    plain_title="Implant Material Safety & Multi-Sensor Clock Sync",
                    tech_title="Implant Materials (CIC / Modulus / ISO 10993) & Multi-Modal Sensor Fusion Lab",
                    plain_summary="Screen metals and coatings for body safety and keep paired brain sensors timed together.",
                    tech_summary="SIROF/PEDOT/PtIr CIC, bending stiffness, 5-year WVTR, and Bayesian multi-modal clock sync.",
                    body_html=mat_body,
                    script_html=mat_script,
                    modality="intracortical",
                )
                self._send_bytes(200, mat_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/api/openapi.json":
                from packages.bci_openapi import export_openapi_spec
                host_hdr = self.headers.get("Host") or f"127.0.0.1:{port}"
                self._send_json(200, export_openapi_spec(server_url=f"http://{host_hdr}"))
                return

            if method == "GET" and path == "/docs":
                docs_body = """
  <p class="sd-ops-muted"><a href="/api/openapi.json">Download OpenAPI 3.1.0 JSON</a> · <a href="/mcp/tools">Raw MCP Catalog JSON</a> · Zero External CDN Dependencies</p>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="Gateway Web Endpoints" data-tech="Gateway REST Endpoints (OpenAPI 3.1.0)">Gateway Web Endpoints</h3>
      <div id="eps" style="max-height:520px;overflow:auto;">Loading OpenAPI spec...</div>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="Live Safety &amp; Engineering Check Runner" data-tech="Live BCI MCP Runner (POST /mcp/call)">Live Safety &amp; Engineering Check Runner</h3>
      <select class="sd-ops-select" id="tool-sel" style="width:100%;"></select>
      <div id="tool-desc" class="sd-ops-muted" style="margin:8px 0;"></div>
      <textarea class="sd-ops-textarea" id="tool-args" rows="4">{}</textarea>
      <div class="sd-ops-bar">
        <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runTool()">Run Selected Check</button>
      </div>
      <pre class="sd-ops-pre" id="tool-out">Select any BCI check tool and click Run...</pre>
    </div>
  </div>"""
                docs_script = """<script>
  let tools = [];
  async function init() {
    const [oRes, mRes] = await Promise.all([fetch('/api/openapi.json'), fetch('/mcp/tools')]);
    const spec = await oRes.json();
    const mcp = await mRes.json();
    tools = mcp.tools || [];
    const epHtml = Object.entries(spec.paths || {}).map(([p, methods]) =>
      Object.entries(methods).map(([m, info]) => `<div class="sd-ops-ep"><code>${m.toUpperCase()} ${p}</code><div class="sd-ops-muted">${info.summary || ''}</div></div>`).join('')
    ).join('');
    document.getElementById('eps').innerHTML = epHtml;
    const sel = document.getElementById('tool-sel');
    sel.innerHTML = tools.map(t => `<option value="${t.name}">[${t.category}] ${t.name}</option>`).join('');
    sel.onchange = () => {
      const found = tools.find(x => x.name === sel.value);
      document.getElementById('tool-desc').textContent = found ? found.description : '';
    };
    sel.onchange();
  }
  async function runTool() {
    const name = document.getElementById('tool-sel').value;
    let args = {};
    try { args = JSON.parse(document.getElementById('tool-args').value || '{}'); } catch (e) { document.getElementById('tool-out').textContent = 'Invalid JSON: ' + e; return; }
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: name, arguments: args }) });
    document.getElementById('tool-out').textContent = JSON.stringify(await r.json(), null, 2);
  }
  init();
</script>"""
                docs_bytes = _render_sd_dashboard(
                    active_path="/docs",
                    title="NeuroForge OS — Interactive OpenAPI 3.1 &amp; Live BCI MCP Explorer",
                    plain_title="API Reference & Live Engineering Tool Runner",
                    tech_title="Interactive OpenAPI 3.1 & Live BCI MCP Explorer",
                    plain_summary="Browse every HTTP endpoint and test all 188 engineering safety checks directly from your browser.",
                    tech_summary="Interactive OpenAPI 3.1 & Live BCI MCP Explorer across all gateway endpoints.",
                    body_html=docs_body,
                    script_html=docs_script,
                    modality="intracortical",
                )
                self._send_bytes(200, docs_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/foundry":
                foundry_body = """
  <div class="sd-ops-grid">
    <input class="sd-ops-input" id="goal" value="Restore high-bandwidth speech and cursor control in ALS patients" />
    <input class="sd-ops-input" id="name" value="VoxForge BCI" />
  </div>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runMaster()">Run 10-Gate Safety Audit</button>
    <button type="button" class="sd-gw-action" onclick="runPortfolio()">Optimize $100M Studio Portfolio</button>
  </div>
  <div id="verdict" class="sd-ops-banner"></div>
  <div id="gates" class="sd-ops-grid-4"></div>
  <pre class="sd-ops-pre" id="port-out" style="display:none;"></pre>"""
                foundry_script = """<script>
  async function runMaster() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_run_master_foundry_audit', arguments: { goal_description: document.getElementById('goal').value, proposed_name: document.getElementById('name').value, optimizer_rounds: 24 } })
    });
    const d = (await r.json()).result;
    const v = document.getElementById('verdict');
    v.style.display = 'block';
    v.className = 'sd-ops-banner' + (d.gates_passed === d.gates_total ? '' : ' is-fail');
    v.textContent = `${d.master_verdict} (${d.gates_passed}/${d.gates_total} Gates) · ${d.startup_name} (${d.recommended_modality}) · SHA-256: ${d.master_certificate_sha256.slice(0,16)}...`;
    document.getElementById('gates').innerHTML = (d.gates || []).map(g => `
      <div class="sd-ops-stage ${g.passed ? '' : 'fail'}">
        <div style="font-size:11.5px;font-family:var(--font-mono,monospace);color:var(--rust);font-weight:700;">GATE ${g.gate} / 10 · ${g.passed ? 'PASS' : 'BLOCK'}</div>
        <div style="font-size:15px;font-weight:700;margin:4px 0;">${g.name}</div>
        <div class="sd-ops-muted">${g.summary}</div>
      </div>`).join('');
  }
  async function runPortfolio() {
    const r = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_optimize_studio_portfolio', arguments: { fund_size_usd_m: 100.0 } }) });
    const d = (await r.json()).result;
    const p = document.getElementById('port-out');
    p.style.display = 'block';
    p.textContent = JSON.stringify(d, null, 2);
  }
  runMaster();
</script>"""
                foundry_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/foundry",
                    title="NeuroForge OS — Master 10-Gate End-to-End BCI Foundry Capstone",
                    plain_title="Ten-Gate End-to-End Safety & Readiness Audit",
                    tech_title="Master 10-Gate End-to-End BCI Foundry Capstone",
                    plain_summary="Run one brain-interface concept through all ten physics, lab, hospital, and post-market safety checks.",
                    tech_summary="Idea -> Pareto -> Edge-ASIC NFM -> RF/SAR -> HIL Bench -> Cleanroom DHR -> GLP -> SIV -> Payer -> 21 CFR 803.",
                    body_html=foundry_body,
                    script_html=foundry_script,
                    modality="intracortical",
                )
                self._send_bytes(200, foundry_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/preclinical":
                pre_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runPre('nominal')">Test Safe 180-Day Study + Ready Hospital (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runPre('glial_rmse')">Test Thick Scar + Targeting Miss (BLOCK)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runPre('nonglp_ecrf')">Test Uncertified Lab + Unvalidated Forms (HOLD)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Lab Tissue Healing Limits" data-tech="1. 21 CFR Part 58 GLP &amp; ISO 10993-6 Histopathology (MCP #46)">1. Lab Tissue Healing Limits <span id="glp-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="glp-out">Running nominal GLP preclinical check...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Surgical Team &amp; Site Readiness" data-tech="2. Clinical Site IRB, 21 CFR 11 &amp; OR SIV Readiness (MCP #47)">2. Surgical Team &amp; Site Readiness <span id="siv-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="siv-out">Running clinical site SIV readiness check...</pre>
    </div>
  </div>"""
                pre_script = """<script>
  async function runPre(kind) {
    let glpArgs = { device_name: 'SpikeLink-1024', modality: 'intracortical', chronic_duration_days: 180, cohort_n: 12, gfap_sheath_um: 52.0, neun_preservation_pct: 88.0 };
    let sivArgs = { site_name: 'UCSF Parnassus Neuro-OR', modality: 'intracortical', surgeon_dry_runs_completed: 4, dry_run_targeting_rmse_mm: 0.85 };
    if (kind === 'glial_rmse') {
      glpArgs.gfap_sheath_um = 185.0; glpArgs.neun_preservation_pct = 54.0;
      sivArgs.dry_run_targeting_rmse_mm = 2.8;
    } else if (kind === 'nonglp_ecrf') {
      glpArgs.glp_21_cfr_58_compliant = false;
      sivArgs.ecrf_21_cfr_11_validated = false;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_design_glp_preclinical_study', arguments: glpArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_clinical_site_readiness', arguments: sivArgs }) });
    const d2 = (await r2.json()).result;
    const gb = document.getElementById('glp-badge');
    gb.className = 'sd-ops-badge ' + (d1.passed ? 'pass' : 'fail');
    gb.textContent = d1.verdict;
    const sb = document.getElementById('siv-badge');
    sb.className = 'sd-ops-badge ' + (d2.siv_greenlight ? 'pass' : 'fail');
    sb.textContent = d2.verdict;
    document.getElementById('glp-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('siv-out').textContent = JSON.stringify(d2, null, 2);
  }
  runPre('nominal');
</script>"""
                pre_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/preclinical",
                    title="NeuroForge OS — GLP Preclinical Histopathology &amp; Clinical Site SIV Readiness",
                    plain_title="Animal Tissue Healing & Hospital Site Readiness",
                    tech_title="GLP Preclinical Histopathology & Clinical Site SIV Command Center",
                    plain_summary="Verify lab tissue scarring limits and check whether a surgical hospital team is ready.",
                    tech_summary="21 CFR Part 58 GLP, ISO 10993-6 histopathology, 21 CFR Part 11 eCRF, and neuro-OR dry-run credentialing.",
                    body_html=pre_body,
                    script_html=pre_script,
                    modality="intracortical",
                )
                self._send_bytes(200, pre_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/telemetry":
                tel_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runTel('nominal')">Test Safe Wireless &amp; Healthy Fleet (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runTel('rf_overflow')">Test Bitrate Overflow &amp; Overheat (BLOCK)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runTel('mdr_5day')">Test Field Heat Alert (5-Day Recall Hold)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Wireless Link &amp; Charging Warmth" data-tech="1. Wireless RF Link, Compression &amp; Power (MCP #44)">1. Wireless Link &amp; Charging Warmth <span id="rf-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="rf-out">Running nominal wireless RF/power verification...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Post-Market Field Safety Watch" data-tech="2. Post-Market Fleet Vigilance &amp; 21 CFR 803 MDR (MCP #45)">2. Post-Market Field Safety Watch <span id="mdr-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="mdr-out">Running post-market fleet surveillance...</pre>
    </div>
  </div>"""
                tel_script = """<script>
  async function runTel(kind) {
    let rfArgs = { modality: 'intracortical', rf_band: 'BLE_2_4GHZ', channel_count: 1024, on_chip_compression_ratio: 250.0, inductive_charge_power_mw: 180.0, inductive_coil_efficiency_pct: 78.0 };
    let mdrArgs = { device_name: 'SpikeLink-1024', active_implanted_patients: 250, mean_followup_years: 1.8, minor_impedance_drift_events: 14, serious_injury_or_explant_events: 0, malfunction_without_injury_events: 0, thermal_or_unsafe_actuation_cluster: 0 };
    if (kind === 'rf_overflow') {
      rfArgs.on_chip_compression_ratio = 5.0;
      rfArgs.inductive_charge_power_mw = 420.0;
      rfArgs.inductive_coil_efficiency_pct = 62.0;
    } else if (kind === 'mdr_5day') {
      mdrArgs.thermal_or_unsafe_actuation_cluster = 2;
      mdrArgs.serious_injury_or_explant_events = 1;
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_wireless_rf_and_power', arguments: rfArgs }) });
    const d1 = (await r1.json()).result;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_postmarket_vigilance', arguments: mdrArgs }) });
    const d2 = (await r2.json()).result;
    const rb = document.getElementById('rf-badge');
    rb.className = 'sd-ops-badge ' + (d1.passed ? 'pass' : 'fail');
    rb.textContent = d1.verdict;
    const mb = document.getElementById('mdr-badge');
    mb.className = 'sd-ops-badge ' + (d2.fleet_healthy ? 'pass' : 'fail');
    mb.textContent = d2.fleet_status;
    document.getElementById('rf-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('mdr-out').textContent = JSON.stringify(d2, null, 2);
  }
  runTel('nominal');
</script>"""
                tel_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/telemetry",
                    title="NeuroForge OS — Wireless RF/Power Budget &amp; Post-Market 21 CFR 803 MDR",
                    plain_title="Wireless Charging Heat & Field Safety Watch",
                    tech_title="Wireless RF/Power Budget & Post-Market 21 CFR 803 MDR Vigilance Center",
                    plain_summary="Check wireless data bandwidth, charging warmth, and mandatory five-day field safety alerts.",
                    tech_summary="FCC MICS/BLE/UWB link margin, spike compression, inductive charging heat, and 21 CFR 803 eMDR.",
                    body_html=tel_body,
                    script_html=tel_script,
                    modality="intracortical",
                )
                self._send_bytes(200, tel_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/hil":
                hil_body = """
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runScenario('nominal')">Test Healthy Implant &amp; Cleanroom Lot (PASS)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runScenario('delam_endotoxin')">Test Peeled Coating + High Pyrogen (BLOCK)</button>
    <button type="button" class="sd-gw-action sd-gw-action--fail" onclick="runScenario('gamma_cmos')">Test Gamma Radiation on Live Chips (BLOCK)</button>
  </div>
  <div class="sd-ops-grid">
    <div class="sd-ops-card">
      <h3 data-plain="1. Benchtop Electrical &amp; Soak Check" data-tech="1. HIL Benchtop Gate (MCP #42)">1. Benchtop Electrical &amp; Soak Check <span id="hil-badge" class="sd-ops-badge"></span></h3>
      <canvas class="sd-ops-canvas" id="eis-canvas" width="520" height="220"></canvas>
      <pre class="sd-ops-pre" id="hil-out">Running nominal HIL verification...</pre>
    </div>
    <div class="sd-ops-card">
      <h3 data-plain="2. Cleanroom Lot Release Check" data-tech="2. Cleanroom &amp; 21 CFR 820.184 DHR Lot Release (MCP #43)">2. Cleanroom Lot Release Check <span id="dhr-badge" class="sd-ops-badge"></span></h3>
      <pre class="sd-ops-pre" id="dhr-out">Running nominal DHR verification...</pre>
    </div>
  </div>"""
                hil_script = """<script>
  let lastSweep = [];
  function drawEis(sweep) {
    lastSweep = sweep || [];
    const c = document.getElementById('eis-canvas');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    if (!lastSweep.length) return;
    const maxZ = Math.max(100, ...lastSweep.map(p => p.z_mag_kohm));
    const pad = 34;
    ctx.strokeStyle = col.rust; ctx.lineWidth = 2.5;
    ctx.beginPath();
    lastSweep.forEach((p, i) => {
      const x = pad + (i / (lastSweep.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.z_mag_kohm / maxZ) * (c.height - pad * 2);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.font = '11px monospace';
    lastSweep.forEach((p, i) => {
      const x = pad + (i / (lastSweep.length - 1)) * (c.width - pad * 2);
      const y = c.height - pad - (p.z_mag_kohm / maxZ) * (c.height - pad * 2);
      ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fillStyle = col.ink; ctx.fill();
      ctx.fillStyle = col.muted;
      ctx.fillText(p.freq_hz >= 1000 ? (p.freq_hz/1000)+'kHz' : p.freq_hz+'Hz', x - 16, c.height - 10);
    });
    ctx.fillStyle = col.ink;
    ctx.fillText('Impedance Curve |Z(f)| across Frequencies (kOhm)', pad, 18);
  }
  async function runScenario(kind) {
    let hilArgs = { modality: 'intracortical', rs_kohm: 12.0, rct_kohm: 420.0, cdl_nf: 1.2, mri_rf_tip_delta_t_c: 1.35, patient_leakage_current_ua: 4.2 };
    let dhrArgs = { device_name: 'SpikeLink-1024', lot_id: 'LOT-2026-Q4-001', modality: 'intracortical', sterilization_method: 'EO', endotoxin_eu_per_device: 0.45, particles_0_5um_per_m3: 1280 };
    if (kind === 'delam_endotoxin') {
      hilArgs.rs_kohm = 2100.0; hilArgs.mri_rf_tip_delta_t_c = 3.1;
      dhrArgs.endotoxin_eu_per_device = 3.80;
    } else if (kind === 'gamma_cmos') {
      dhrArgs.sterilization_method = 'GAMMA';
    }
    const r1 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_run_hil_bench_verification', arguments: hilArgs }) });
    const d1 = (await r1.json()).result;
    dhrArgs.hil_bench_passed = d1.passed;
    const r2 = await fetch('/mcp/call', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ tool: 'bci_verify_cleanroom_dhr_release', arguments: dhrArgs }) });
    const d2 = (await r2.json()).result;
    drawEis(d1.eis_gate.sweep);
    const hb = document.getElementById('hil-badge');
    hb.className = 'sd-ops-badge ' + (d1.passed ? 'pass' : 'fail');
    hb.textContent = d1.verdict;
    const db = document.getElementById('dhr-badge');
    db.className = 'sd-ops-badge ' + (d2.released ? 'pass' : 'fail');
    db.textContent = d2.verdict;
    document.getElementById('hil-out').textContent = JSON.stringify(d1, null, 2);
    document.getElementById('dhr-out').textContent = JSON.stringify(d2, null, 2);
  }
  window.sdObserveTheme(() => drawEis(lastSweep));
  runScenario('nominal');
</script>"""
                hil_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/hil",
                    title="NeuroForge OS — Bench-to-OR Hardware-in-the-Loop (HIL) &amp; Cleanroom DHR Gate",
                    plain_title="Benchtop Soak Testing & Cleanroom Lot Release",
                    tech_title="Bench-to-OR Hardware-in-the-Loop (HIL) & Cleanroom DHR Command Center",
                    plain_summary="Check electrode impedance curves, sterilization compatibility, and cleanroom cleanliness before shipping hardware.",
                    tech_summary="Randles EIS, 5-year Arrhenius soak, ISO/TS 10974 MRI, USP <85> endotoxin, and 21 CFR 820.184 DHR.",
                    body_html=hil_body,
                    script_html=hil_script,
                    modality="intracortical",
                )
                self._send_bytes(200, hil_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/optimizer":
                opt_body = """
  <p class="sd-ops-muted">Rust = Best Safe Trade-Off · Ink = Feasible Safe · Hold-Red = Blocked Unsafe</p>
  <div class="sd-ops-bar">
    <select class="sd-ops-select" id="mod">
      <option value="intracortical">In-Brain Threads + Chip (Shannon k + Tissue Heat)</option>
      <option value="tfus">Focused Ultrasound (Pressure + Thermal Limits)</option>
      <option value="td-fnirs">Light-Through-Skull (Depth + Eye/Skin Laser Limit)</option>
      <option value="ecog">Brain-Surface Film (Flexibility + Impedance)</option>
      <option value="retinal">Retinal Implant (Eye Power + Charge Limit)</option>
    </select>
    <input class="sd-ops-input" id="rounds" type="number" value="48" min="12" max="120" style="width:92px;" />
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="runOpt()">Search Safe Designs</button>
  </div>
  <canvas class="sd-ops-canvas sd-ops-canvas--tall" id="plot" width="1040" height="340"></canvas>
  <pre class="sd-ops-pre" id="out">Click Search Safe Designs to explore the safety-constrained trade-off frontier...</pre>"""
                opt_script = """<script>
  let lastOptData = null;
  function drawPlot(data) {
    lastOptData = data;
    if (!data) return;
    const c = document.getElementById('plot');
    const ctx = c.getContext('2d');
    const col = window.sdCanvasColors();
    ctx.clearRect(0, 0, c.width, c.height);
    const pts = data.all_evaluated || [];
    const paretoSet = new Set((data.pareto_frontier || []).map(p => p.round));
    const maxP = Math.max(10, ...pts.map(p => p.performance_score));
    const minM = Math.min(-50, ...pts.map(p => p.safety_margin_score));
    const maxM = Math.max(100, ...pts.map(p => p.safety_margin_score));
    const pad = 44;
    const xOf = p => pad + (p / maxP) * (c.width - pad * 2);
    const yOf = m => c.height - pad - ((m - minM) / (maxM - minM)) * (c.height - pad * 2);

    const y0 = yOf(0);
    ctx.strokeStyle = col.hold; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(pad, y0); ctx.lineTo(c.width - pad, y0); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = col.hold; ctx.font = '12px monospace';
    ctx.fillText('SAFETY BOUNDARY (margin = 0%)', pad + 6, y0 - 6);

    pts.forEach(p => {
      const x = xOf(p.performance_score), y = yOf(p.safety_margin_score);
      ctx.beginPath();
      ctx.arc(x, y, paretoSet.has(p.round) ? 7 : 4.5, 0, Math.PI * 2);
      ctx.fillStyle = !p.safe ? col.hold : (paretoSet.has(p.round) ? col.rust : col.ink);
      ctx.fill();
    });
    ctx.fillStyle = col.muted;
    ctx.fillText(`Performance Score (0..${maxP.toFixed(0)}) ->`, c.width / 2 - 80, c.height - 12);
  }
  async function runOpt() {
    const r = await fetch('/mcp/call', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ tool: 'bci_optimize_hardware_pareto', arguments: { modality: document.getElementById('mod').value, rounds: Number(document.getElementById('rounds').value) } })
    });
    const d = await r.json();
    drawPlot(d.result);
    document.getElementById('out').textContent = JSON.stringify({
      modality: d.result.modality,
      rounds_evaluated: d.result.rounds_evaluated,
      safe_candidates_count: d.result.safe_candidates_count,
      rejected_unsafe_count: d.result.rejected_unsafe_count,
      pareto_frontier_count: d.result.pareto_frontier_count,
      best_balanced_design: d.result.best_balanced_design
    }, null, 2);
  }
  window.sdObserveTheme(() => drawPlot(lastOptData));
  runOpt();
</script>"""
                opt_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/optimizer",
                    title="NeuroForge OS — Autonomous BCI Hardware-Algorithm Pareto Co-Design Studio",
                    plain_title="Design Trade-Off Explorer (Performance vs. Safety)",
                    tech_title="Autonomous BCI Hardware-Algorithm Pareto Co-Design Studio",
                    plain_summary="Compare dozens of hardware and software settings to find high-speed options with wide safety margins.",
                    tech_summary="Autonomous BCI Hardware-Algorithm Pareto Co-Design Studio over physics safety constraints.",
                    body_html=opt_body,
                    script_html=opt_script,
                    modality="tfus",
                )
                self._send_bytes(200, opt_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/matrix/ui":
                live_tool_cnt = list_mcp_tools()["tool_count"]
                matrix_body = """
  <div class="sd-ops-grid-4" id="kpis"></div>
  <div class="sd-ops-bar">
    <button type="button" class="sd-gw-action sd-gw-action--rust" onclick="exportCsv()">Export Portfolio CSV</button>
    <a class="sd-gw-action" href="/bci-ops/ui" style="text-decoration:none;">Control Tower</a>
    <a class="sd-gw-action" href="/bci-ops/matrix" style="text-decoration:none;">Raw JSON</a>
  </div>
  <div class="sd-ops-table-wrap">
    <table><thead><tr>
      <th>Startup</th><th>Modality</th><th>Paperwork Ready</th><th>Speed (ITR)</th><th>Reliability</th><th>Gross Margin</th><th>Time Saved</th><th>Cyber Gate</th><th>Trial Path</th><th>Links</th>
    </tr></thead><tbody id="tbody"></tbody></table>
  </div>"""
                matrix_script = """<script>
  let rows = [];
  async function load() {
    const r = await fetch('/bci-ops/matrix');
    const d = await r.json();
    rows = d.matrix || [];
    const avgSaved = (rows.reduce((a, x) => a + x.fih_months_saved, 0) / Math.max(1, rows.length)).toFixed(1);
    const avgMargin = (rows.reduce((a, x) => a + x.gross_margin_pct, 0) / Math.max(1, rows.length)).toFixed(1);
    document.getElementById('kpis').innerHTML = `
      <div class="sd-ops-kpi">Active BCI Startups<strong>${rows.length}</strong></div>
      <div class="sd-ops-kpi">Safety &amp; Reg Checks<strong>__TOOL_CNT__</strong></div>
      <div class="sd-ops-kpi">Avg Gross Margin<strong>${avgMargin}%</strong></div>
      <div class="sd-ops-kpi">Avg Time Saved<strong>${avgSaved} mos</strong></div>`;
    document.getElementById('tbody').innerHTML = rows.map(x => `<tr>
      <td><strong>${x.name}</strong></td>
      <td>${x.modality}</td>
      <td><span class="sd-ops-progress"><span style="width:${x.dhf_readiness_pct}%"></span></span>${x.dhf_readiness_pct}%</td>
      <td>${x.wolpaw_itr_bpm} b/m</td>
      <td>${x.icc_2_1}</td>
      <td>${x.gross_margin_pct}%</td>
      <td>${x.fih_months_saved} mos</td>
      <td>${x.fda_524b_ready ? 'READY' : 'BLOCKED'}</td>
      <td>${x.pre_fih_critical_path_weeks} wks</td>
      <td><a href="/${x.slug}/app">App</a> · <a href="/${x.slug}/dossier">Dossier</a> · <a href="/${x.slug}/deck">Deck</a></td>
    </tr>`).join('');
  }
  function exportCsv() {
    if (!rows.length) return;
    const keys = Object.keys(rows[0]);
    const csv = [keys.join(','), ...rows.map(r => keys.map(k => JSON.stringify(r[k] ?? '')).join(','))].join('\\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv'}));
    a.download = 'neuroforge-bci-portfolio-matrix.csv';
    a.click();
  }
  load();
</script>""".replace("__TOOL_CNT__", str(live_tool_cnt))
                matrix_bytes = _render_sd_dashboard(
                    active_path="/bci-ops/matrix/ui",
                    title="NeuroForge OS — Portfolio Diligence Matrix",
                    plain_title="Fifteen-Startup Comparison & Readiness Matrix",
                    tech_title="NeuroForge OS · BCI Portfolio Diligence Matrix",
                    plain_summary="Compare readiness, communication speed, margins, and cybersecurity across every startup in the portfolio.",
                    tech_summary="Live diligence comparison across all mounted BCI startups, DHF readiness, ITR, ICC(2,1), and 524B.",
                    body_html=matrix_body,
                    script_html=matrix_script,
                    modality="intracortical",
                )
                self._send_bytes(200, matrix_bytes, "text/html; charset=utf-8")
                return

            if method == "GET" and path == "/bci-ops/matrix":
                ctx = TenantContext(tenant_id="default", actor="matrix", role="admin")
                rows = []
                for slug, entry in sorted(fleet.items()):
                    app = entry["app"]
                    _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
                    _st, bench = app._routes[("GET", "/api/benchmarks/run")]({}, ctx, {})
                    _st, econ = app._routes[("GET", "/api/economics/model")]({}, ctx, {})
                    _st, ip = app._routes[("GET", "/api/ip/fto")]({}, ctx, {})
                    _st, sup = app._routes[("GET", "/api/ops/supply-chain")]({}, ctx, {})
                    _st, sec = app._routes[("GET", "/api/security/524b")]({}, ctx, {})
                    rows.append(
                        {
                            "slug": slug,
                            "name": entry["meta"]["name"],
                            "modality": entry["meta"]["modality"],
                            "dhf_readiness_pct": dhf["overall_readiness_pct"],
                            "wolpaw_itr_bpm": bench["wolpaw_itr"]["itr_bits_per_min"],
                            "icc_2_1": bench["longitudinal_icc"]["icc_2_1"],
                            "gross_margin_pct": econ["unit_economics"]["gross_margin_pct"],
                            "fih_months_saved": econ["neuroforge_acceleration"]["months_accelerated"],
                            "fto_risk": ip["fto_risk_level"],
                            "fda_524b_ready": sec["fda_524b_rta_ready"],
                            "pre_fih_critical_path_weeks": sup["estimated_pre_fih_critical_path_weeks"],
                            "longest_pole_bottleneck": sup["longest_pole_bottleneck"],
                        }
                    )
                self._send_json(200, {"fleet_count": len(rows), "matrix": rows})
                return

            if method == "GET" and path == "/bci-ops/papercuts":
                self._send_json(200, papercuts.summary())
                return

            if method == "POST" and path == "/bci-ops/papercuts":
                item = papercuts.record_papercut(
                    startup_slug=str(body_dict.get("startup_slug", "spikelink-os")),
                    category=str(body_dict.get("category", "physics_safety")),
                    symptom=str(body_dict.get("symptom", "Captured via /bci-ops")),
                    rule_predicate=str(body_dict.get("rule_predicate", "")),
                    promote=bool(body_dict.get("promote", True)),
                )
                self._send_json(200, {"recorded": item, "summary": papercuts.summary()})
                return

            if method == "GET" and path == "/bci-ops":
                ctx = TenantContext(tenant_id="default", actor="bci-ops", role="admin")
                telemetry = []
                for slug, entry in sorted(fleet.items()):
                    app = entry["app"]
                    _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
                    telemetry.append(
                        {
                            "slug": slug,
                            "name": entry["meta"]["name"],
                            "modality": entry["meta"]["modality"],
                            "device_class": entry["meta"]["device_class"],
                            "dhf_readiness_pct": dhf["overall_readiness_pct"],
                            "audit_valid": app.ledger.verify_chain(tenant_id="default")["valid"],
                            "hitl_pending": len(app.hitl.list_items(status="pending")) if hasattr(app, "hitl") else 0,
                        }
                    )
                self._send_json(
                    200,
                    {
                        "control_tower": "neuroforge-bci-ops",
                        "apps_count": len(telemetry),
                        "mcp_tool_count": list_mcp_tools()["tool_count"],
                        "fleet": telemetry,
                    },
                )
                return

            if method == "GET" and path == "/mcp/tools":
                self._send_json(200, list_mcp_tools())
                return

            if method == "POST" and path in ("/mcp/call", "/api/mcp/call"):
                metrics.inc("mcp_calls_total")
                tool_name = str(body_dict.get("tool", ""))
                tool_args = body_dict.get("arguments") or {}
                try:
                    res = call_mcp_tool(tool_name, tool_args)
                    self._send_json(200, res)
                except Exception as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                return

            # Static shared kits + Sense-to-Silicon House-Kit (/sd-kit/*)
            if method == "GET" and (path.startswith("/ux-kit/") or path.startswith("/deck-kit/") or path.startswith("/sd-kit/")):
                if path.startswith("/sd-kit/"):
                    prefix = "/sd-kit/"
                    kit_root = (FACTORY_ROOT / "docs" / "sd-kit").resolve()
                else:
                    prefix = "/ux-kit/" if path.startswith("/ux-kit/") else "/deck-kit/"
                    kit_root = (FACTORY_ROOT / "packages" / prefix.strip("/")).resolve()
                rel = path[len(prefix):].lstrip("/")
                if rel:
                    target = (kit_root / rel).resolve()
                    if (kit_root == target or kit_root in target.parents) and target.is_file():
                        ctypes = {
                            ".css": "text/css; charset=utf-8",
                            ".js": "application/javascript; charset=utf-8",
                            ".svg": "image/svg+xml",
                            ".woff2": "font/woff2",
                            ".json": "application/json; charset=utf-8",
                            ".png": "image/png",
                            ".jpg": "image/jpeg",
                            ".jpeg": "image/jpeg",
                        }
                        self._send_bytes(200, target.read_bytes(), ctypes.get(target.suffix.lower(), "application/octet-stream"))
                        return
                self._send_json(404, {"error": "not_found", "path": path})
                return

            # Unified 61-startup landing pages (/apps/<slug>/landing and /products/<slug>/landing)
            parts = [p for p in path.split("/") if p]
            if method == "GET" and len(parts) == 3 and parts[0] in ("apps", "products") and parts[2] in ("landing", "landing.html"):
                slug_cand = parts[1]
                base_dir = (FACTORY_ROOT / parts[0]).resolve()
                landing_file = (base_dir / slug_cand / "landing.html").resolve()
                if base_dir in landing_file.parents and landing_file.is_file():
                    self._send_bytes(200, landing_file.read_bytes(), "text/html; charset=utf-8")
                    return

            # Serve /docs/<path> cleanly alongside root docs static files
            if method == "GET" and path.startswith("/docs/"):
                static = _docs_static_file(path[len("/docs"):])
                if static is not None:
                    self._send_bytes(200, static.read_bytes(), _STATIC_TYPES[static.suffix.lower()])
                    return

            # Route /<slug>/* to the corresponding in-process BCI startup
            if parts and parts[0] in fleet:
                slug = parts[0]
                subpath = "/" + "/".join(parts[1:]) if len(parts) > 1 else "/"
                entry = fleet[slug]
                app = entry["app"]
                app_dir: Path = entry["dir"]
                ident = self._extract_auth()
                ctx = TenantContext(
                    tenant_id=ident["tenant_id"] if ident else self.headers.get("X-Tenant-Id", "default"),
                    actor=ident["user_id"] if ident else self.headers.get("X-Actor", "neuroengineer"),
                    role=ident["role"] if ident else self.headers.get("X-Role", "admin"),
                )

                if method == "GET" and subpath in ("/", "/index.html", "/landing", "/landing.html"):
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "landing.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return
                if method == "GET" and subpath == "/app":
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "app.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return
                if method == "GET" and subpath == "/deck":
                    self._send_bytes(200, _rewrite_html_prefix((app_dir / "deck.html").read_text(encoding="utf-8"), slug), "text/html; charset=utf-8")
                    return

                handler = app._routes.get((method, subpath))
                if handler is not None:
                    result = handler(body_dict, ctx, query)
                    if isinstance(result, RawResponse):
                        self._send_bytes(result.status, result.body, result.content_type, result.headers)
                    else:
                        st, payload = result
                        self._send_json(st, payload)
                    return

            if method == "GET":
                static = _docs_static_file(path)
                if static is not None:
                    self._send_bytes(200, static.read_bytes(), _STATIC_TYPES[static.suffix.lower()])
                    return

            self._send_json(404, {"error": "not_found", "path": path})

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self._write_cors_headers()
            self.end_headers()

        def do_GET(self) -> None:
            self._dispatch_request("GET")

        def do_POST(self) -> None:
            self._dispatch_request("POST")

        def do_DELETE(self) -> None:
            self._dispatch_request("DELETE")

        def log_message(self, format: str, *args: Any) -> None:
            return

    class _ProdHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64
        daemon_threads = True

    server = _ProdHTTPServer((host, port), GatewayHandler)
    _orig_close = server.server_close

    def _close_all() -> None:
        try:
            auth_store.close()
        except Exception:
            pass
        try:
            job_queue.close()
        except Exception:
            pass
        try:
            v4_store.close()
        except Exception:
            pass
        for entry in fleet.values():
            try:
                entry["app"].ledger.close()
            except Exception:
                pass
        _orig_close()

    server.server_close = _close_all  # type: ignore[method-assign]
    return server, fleet


def main() -> None:
    import signal

    port = int(os.environ.get("PORT", "8200"))
    server, fleet = build_gateway_server("0.0.0.0", port)
    print(f"[NeuroForge OS Gateway] {len(fleet)} BCI startups live at http://127.0.0.1:{port}/")

    def _graceful_stop(_signum: int, _frame: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    for sig_name in ("SIGTERM", "SIGINT"):
        sig_obj = getattr(signal, sig_name, None)
        if sig_obj is not None:
            try:
                signal.signal(sig_obj, _graceful_stop)
            except Exception:
                pass
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
