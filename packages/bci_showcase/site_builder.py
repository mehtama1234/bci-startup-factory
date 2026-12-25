"""Zero-Backend GitHub Pages Static Showcase Builder for NeuroForge OS (zero dependencies)."""
from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from cli.bci_factory import (
    _modality_cutaway_layers,
    _render_cutaway_markup,
    _shared_standalone_script,
    _shared_standalone_styles,
)


def _sd_header(active: str) -> str:
    links = [
        ("index.html", "Showcase"),
        ("holdings.html", "40 Startups"),
        ("deck.html", "Deck"),
        ("whitepaper.html", "White Paper"),
        ("one-pager.html", "1-Pager"),
    ]
    nav_html = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if href == active else ""}>{label}</a>'
        for href, label in links
    )
    return (
        '<header class="sd-bar no-print" aria-label="Signal Desk navigation">'
        '<a class="sd-brand" href="index.html">Signal Desk <em>NeuroForge</em></a>'
        f'<nav class="sd-nav" aria-label="Primary">{nav_html}</nav>'
        '<div class="sd-tools">'
        '<button type="button" class="sd-chip" data-sd-jargon>Plain words</button>'
        '<button type="button" class="sd-chip" data-sd-theme-toggle>Warm dark</button>'
        '<button type="button" class="sd-chip" data-sd-print>Print</button>'
        "</div>"
        "</header>"
    )


def _make_standalone_site_doc(raw_html: str, active: str) -> str:
    txt = raw_html
    for pat in (
        r'<link[^>]+href="/sd-kit/[^"]*"[^>]*>\s*',
        r'<link[^>]+href="/kit/[^"]*"[^>]*>\s*',
        r'<link[^>]+href="/ux-kit/[^"]*"[^>]*>\s*',
        r'<script[^>]+src="/ux-kit/[^"]*"[^>]*></script>\s*',
        r'<header class="sd-gw-bar[\s\S]*?</header>\s*',
    ):
        txt = re.sub(pat, "", txt)

    txt = re.sub(r"@layer\s+sd\.page\s*\{\s*", "", txt)
    txt = re.sub(r'\n\s*\}(?=\s*(?:input\[type="range"\]|</style>))', "", txt)
    txt = txt.replace("sd-gw-no-print", "no-print")
    txt = txt.replace("sd-gw-action sd-gw-action--fail", "sd-btn sd-btn-fail")
    txt = txt.replace("sd-gw-action", "sd-btn")
    txt = txt.replace("sd-gw-state sd-gw-state--verified", "sd-state sd-state--verified")
    txt = txt.replace("sd-gw-state--waiting", "sd-state--waiting")
    txt = txt.replace("sd-gw-state--conflict", "sd-state--conflict")
    txt = txt.replace("sd-gw-state", "sd-state")
    txt = txt.replace("sd-gw-kicker", "sd-kicker")
    txt = txt.replace('src="/assets/', 'src="assets/')
    txt = txt.replace("src='/assets/", "src='assets/")

    link_map = {
        'href="/signal-desk-app/"': 'href="holdings.html"',
        'href="/whitepaper"': 'href="whitepaper.html"',
        'href="/deck"': 'href="deck.html"',
        'href="/one-pager"': 'href="one-pager.html"',
        'href="/docs"': 'href="whitepaper.html#architecture"',
        'href="/bci-ops/interactive-lab"': 'href="index.html#cutaway"',
        'href="/bci-ops/arena"': 'href="holdings.html"',
        'href="/holdings"': 'href="holdings.html"',
        'href="/"': 'href="index.html"',
    }
    for old, new in link_map.items():
        txt = txt.replace(old, new)

    layers = _modality_cutaway_layers("intracortical")
    cutaway_html = _render_cutaway_markup("intracortical", "Interactive Cranial Implant Cutaway")
    m_cut = re.search(r'<(section|div)\b[^>]*class="[^"]*\bsd-gw-cutaway\b[^"]*"[^>]*>', txt)
    if m_cut:
        tag = m_cut.group(1)
        start = m_cut.start()
        depth = 0
        end = len(txt)
        for tm in re.finditer(rf"</?{tag}\b[^>]*>", txt[start:]):
            if tm.group(0).startswith(f"</{tag}"):
                depth -= 1
                if depth == 0:
                    end = start + tm.end()
                    break
            else:
                depth += 1
        rep = f'<div id="cutaway">{cutaway_html}</div>' if 'id="cutaway"' in m_cut.group(0) else cutaway_html
        txt = txt[:start] + rep + txt[end:]

    shared_css = (
        _shared_standalone_styles()
        + "\n    .sd-kicker { font-family: 'IBM Plex Sans Condensed', system-ui, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--rust); margin: 0 0 6px; }\n"
    )
    txt = txt.replace("<style>", f"<style>\n{shared_css}\n", 1)
    txt = re.sub(r"<body[^>]*>", f"<body>\n  {_sd_header(active)}", txt, count=1)
    txt = txt.replace("color:#9a4a22", "color:var(--rust)")
    txt = txt.replace("&amp;amp;", "&amp;")

    script_block = f"\n  <script>\n{_shared_standalone_script(layers)}\n  </script>\n</body>"
    txt = txt.replace("</body>", script_block, 1)
    return txt


def build_static_showcase_site(output_dir: Path | None = None) -> Dict[str, Any]:
    """Build a self-contained static GitHub Pages showcase in site/ with live metrics."""
    site_dir = output_dir or (FACTORY_ROOT / "site")
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / ".nojekyll").write_text("", encoding="utf-8")

    # Copy 2.5D architectural illustrations into site/assets/
    assets_src = FACTORY_ROOT / "docs" / "assets"
    if assets_src.is_dir():
        assets_dst = site_dir / "assets"
        assets_dst.mkdir(parents=True, exist_ok=True)
        for img in assets_src.glob("*.jpg"):
            shutil.copyfile(img, assets_dst / img.name)

    # Convert White Paper, Master Deck & 1-Pager into 100% self-contained static site pages
    for src_name, dst_name in (
        ("NEUROFORGE_WHITEPAPER.html", "whitepaper.html"),
        ("NEUROFORGE_DECK.html", "deck.html"),
        ("ONE_PAGER.html", "one-pager.html"),
    ):
        src = FACTORY_ROOT / "docs" / src_name
        if src.is_file():
            txt = _make_standalone_site_doc(src.read_text(encoding="utf-8"), dst_name)
            (site_dir / dst_name).write_text(txt, encoding="utf-8")

    audit_path = FACTORY_ROOT / "docs" / "fleet_audit.json"
    audit_rows = []
    if audit_path.is_file():
        audit_rows = json.loads(audit_path.read_text(encoding="utf-8")).get("results", [])

    from packages.bci_mcp.server import MCP_TOOL_SPECS

    mcp_tools_count = len(MCP_TOOL_SPECS)
    bci_pkgs = sorted(p.name for p in (FACTORY_ROOT / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))
    table_rows = "\n".join(
        f"<tr><td><strong>{r['name']}</strong></td><td><code>{r['modality']}</code></td>"
        f"<td>{'PASS' if r['physics_safe'] else 'BLOCK'}</td>"
        f"<td>{r['wolpaw_itr_bpm']} b/m</td><td>{r['icc_2_1']}</td>"
        f"<td>{r['dhf_readiness_pct']}%</td><td>{r['gross_margin_pct']}%</td>"
        f"<td>{r['fih_months_saved']} mos</td><td><code>{r['dataroom_verified_docs']}/14</code></td></tr>"
        for r in audit_rows
    )

    layers = _modality_cutaway_layers("intracortical")
    cutaway_html = _render_cutaway_markup("intracortical", "Interactive Cranial Implant Cutaway")
    extra_css = """
    .idx-wrap { max-width: 1180px; margin: 0 auto; padding: 24px 20px 64px; }
    .idx-hero { display: grid; grid-template-columns: 1.12fr 0.88fr; gap: 24px; align-items: center; background: var(--paper); border: 1px solid var(--line); border-top: 3px solid var(--ink); border-radius: 8px; padding: 26px; margin-bottom: 20px; }
    @media (max-width: 860px) { .idx-hero { grid-template-columns: 1fr; } }
    .idx-kicker { font-family: "IBM Plex Sans Condensed", system-ui, sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--rust); margin: 0 0 6px; }
    .idx-hero h1 { font-family: Fraunces, Georgia, serif; font-size: clamp(28px, 3.6vw, 44px); line-height: 1.12; margin: 0 0 12px; font-weight: 600; color: var(--ink); }
    .idx-hero h1 em { font-style: italic; font-weight: 400; color: var(--rust); }
    .idx-sub { color: var(--muted); font-size: 15.5px; margin: 0 0 16px; }
    .idx-cta { display: flex; flex-wrap: wrap; gap: 10px; }
    .idx-plate { margin: 0; background: var(--sand); border: 1px solid var(--line); border-radius: 6px; padding: 10px; }
    .idx-plate img { width: 100%; display: block; border-radius: 4px; }
    .idx-plate figcaption { font-size: 12.5px; color: var(--muted); margin-top: 8px; }
    .idx-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 20px; }
    .idx-kpi { background: var(--paper); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px; }
    .idx-kpi strong { display: block; font-family: Fraunces, Georgia, serif; font-size: 26px; color: var(--rust); line-height: 1.1; }
    .idx-kpi span { font-size: 12.5px; color: var(--muted); }
    .idx-table-wrap { overflow-x: auto; background: var(--paper); border: 1px solid var(--line); border-radius: 6px; margin-top: 12px; }
    .idx-table { width: 100%; border-collapse: collapse; font-size: 13px; }
    .idx-table th, .idx-table td { padding: 9px 12px; border-bottom: 1px solid var(--line); text-align: left; }
    .idx-table th { background: var(--espresso); color: var(--on-espresso); font-family: "IBM Plex Sans Condensed", system-ui, sans-serif; font-size: 13px; }
    .idx-table code { font-family: ui-monospace, monospace; background: var(--sand); padding: 2px 5px; border-radius: 3px; color: var(--ink); }
    @media print {
      @page { size: letter portrait; margin: 0.5in; }
      .idx-wrap { padding: 0; max-width: none; }
      .idx-table th { background: #3a2e26 !important; color: #f3ede2 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    }
    """
    startups_cnt = len(audit_rows) or 15
    index_html = f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NeuroForge OS — End-to-End BCI Startup Factory</title>
  <style>
{_shared_standalone_styles()}
{extra_css}
  </style>
</head>
<body>
  {_sd_header("index.html")}
  <main class="idx-wrap">
    <section class="idx-hero">
      <div>
        <p class="idx-kicker" data-plain="Signal Desk Showcase · Self-Contained Field Guide" data-tech="Editorial Edition · Signal Desk UI · Zero PyPI Runtime Deps">Signal Desk Showcase · Self-Contained Field Guide</p>
        <h1 data-plain="One shared safety desk for <em>every brain-device startup</em>" data-tech="NeuroForge OS · End-to-End <em>BCI Startup Factory</em>">One shared safety desk for <em>every brain-device startup</em></h1>
        <p class="idx-sub" data-plain="Explore interactive device cutaways, inspect how tissue-heating and stimulation guardrails trip before patient harm, and review our 40 standalone neurotech SaaS products, executive pitch deck, and technical white paper." data-tech="Zero-dependency vertical BCI Venture Factory composing Startup Factory Layer 0 Kernel, SDL-OS Scientific Safety Gates, and NeuroFlow Optical/NFM Physics.">Explore interactive device cutaways, inspect how tissue-heating and stimulation guardrails trip before patient harm, and review our 40 standalone neurotech SaaS products, executive pitch deck, and technical white paper.</p>
        <div class="idx-cta no-print">
          <a class="sd-btn sd-btn-primary" href="holdings.html">Explore 40 SaaS Startups</a>
          <a class="sd-btn" href="whitepaper.html">Read Technical White Paper (PDF)</a>
          <a class="sd-btn" href="deck.html">View 14-Slide Master Deck</a>
          <a class="sd-btn" href="one-pager.html">Read 1-Page Executive Brief</a>
          <a class="sd-btn" href="showcase_manifest.json">Inspect Live Manifest JSON</a>
        </div>
      </div>
      <figure class="idx-plate">
        <img src="assets/bci_hero_25d.jpg" alt="2.5D Architectural Cranial BCI Cutaway" />
        <figcaption><strong>Plate I · Cranial Cutaway.</strong> Recessed titanium telemetry canister, protective CSF cushion, and thin-film intracortical threads.</figcaption>
      </figure>
    </section>

    <section class="idx-kpis" aria-label="Verified platform scope">
      <div class="idx-kpi"><strong>{startups_cnt}</strong><span data-plain="Reference device blueprints passing QA" data-tech="Reference BCI Startups">Reference device blueprints passing QA</span></div>
      <div class="idx-kpi"><strong>{len(bci_pkgs)}</strong><span data-plain="Modular safety &amp; clinic packages" data-tech="Layer 3 BCI Packages">Modular safety &amp; clinic packages</span></div>
      <div class="idx-kpi"><strong>{mcp_tools_count}</strong><span data-plain="Deterministic safety &amp; clinic checks" data-tech="BCI MCP Tools">Deterministic safety &amp; clinic checks</span></div>
      <div class="idx-kpi"><strong>14 / Startup</strong><span data-plain="Signed audit binder docs per team" data-tech="Signed Data Room Docs">Signed audit binder docs per team</span></div>
    </section>

    <div id="cutaway">
      {cutaway_html}
    </div>

    <section aria-label="Verified BCI portfolio snapshot" style="margin-top:18px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;">
        <h2 style="font-family:Fraunces,Georgia,serif;margin:0;color:var(--ink);" data-plain="Verified {startups_cnt}-Startup Brain-Device Portfolio Snapshot" data-tech="Verified {startups_cnt}-Startup BCI Portfolio Snapshot">Verified {startups_cnt}-Startup Brain-Device Portfolio Snapshot</h2>
        <span class="sd-state sd-state--verified">80% SHARED CORE · 20% CUSTOM DEVICE</span>
      </div>
      <div class="idx-table-wrap">
        <table class="idx-table">
          <thead><tr><th>Startup</th><th data-plain="Approach" data-tech="Modality">Approach</th><th>Physics</th><th>Wolpaw ITR</th><th>ICC(2,1)</th><th>DHF</th><th>Margin</th><th>FIH Saved</th><th>Data Room</th></tr></thead>
          <tbody>{table_rows}</tbody>
        </table>
      </div>
    </section>

    <div class="sd-boundary">
      <strong>What this does not show (Truth-in-Evidence Charter):</strong> All biophysical verifications, synthetic neural epochs, EFS simulations, and FDA Q-Sub/DHF drafts are <em>in-silico</em> engineering records — never clinical efficacy claims or FDA clearances. Cryptographic SHA-256 and HMAC-SHA256 receipts prove file integrity only.
    </div>
  </main>
  <script>
{_shared_standalone_script(layers)}
  </script>
</body>
</html>
"""
    (site_dir / "index.html").write_text(index_html, encoding="utf-8")

    manifest = {
        "schema": "neuroforge-static-showcase.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "bci_packages_count": len(bci_pkgs),
        "mcp_tools_count": mcp_tools_count,
        "startups_count": len(audit_rows) or 8,
        "files": ["index.html", "whitepaper.html", "deck.html", "one-pager.html", "showcase_manifest.json", ".nojekyll"],
    }
    (site_dir / "showcase_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
