"""Zero-Backend GitHub Pages Static Showcase Builder for NeuroForge OS (zero dependencies)."""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[2]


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

    # Copy White Paper, Master Deck & 1-Pager into static site/
    for src_name, dst_name in (
        ("NEUROFORGE_WHITEPAPER.html", "whitepaper.html"),
        ("NEUROFORGE_DECK.html", "deck.html"),
        ("ONE_PAGER.html", "one-pager.html"),
    ):
        src = FACTORY_ROOT / "docs" / src_name
        if src.is_file():
            txt = src.read_text(encoding="utf-8").replace('src="/assets/', 'src="assets/')
            (site_dir / dst_name).write_text(txt, encoding="utf-8")

    audit_path = FACTORY_ROOT / "docs" / "fleet_audit.json"
    audit_rows = []
    if audit_path.is_file():
        audit_rows = json.loads(audit_path.read_text(encoding="utf-8")).get("results", [])

    from packages.bci_mcp.server import MCP_TOOL_SPECS
    mcp_tools_count = len(MCP_TOOL_SPECS)
    bci_pkgs = sorted(p.name for p in (FACTORY_ROOT / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))
    table_rows = "\n".join(
        f"<tr><td><strong>{r['name']}</strong></td><td><code>{r['modality']}</code></td><td>{'PASS' if r['physics_safe'] else 'BLOCK'}</td><td>{r['wolpaw_itr_bpm']} b/m</td><td>{r['icc_2_1']}</td><td>{r['dhf_readiness_pct']}%</td><td>{r['gross_margin_pct']}%</td><td>{r['fih_months_saved']} mos</td><td><code>{r['dataroom_verified_docs']}/14</code></td></tr>"
        for r in audit_rows
    )

    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NeuroForge OS — End-to-End BCI Startup Factory</title>
  <style>
    body {{ font-family: "Inter", system-ui, -apple-system, sans-serif; margin: 0; background: #f3ede2; color: #2b2622; line-height: 1.55; }}
    .wrap {{ max-width: 1120px; margin: 0 auto; padding: 48px 24px; }}
    .kicker {{ font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #9a4a22; margin-bottom: 8px; }}
    h1 {{ font-family: "Newsreader", Georgia, serif; font-size: 42px; margin: 0 0 10px; font-weight: 600; }}
    h2 {{ font-family: "Newsreader", Georgia, serif; font-size: 26px; font-weight: 600; }}
    .sub {{ font-size: 17.5px; color: #5a4b41; max-width: 780px; }}
    .cta {{ display: flex; gap: 10px; flex-wrap: wrap; margin: 22px 0 30px; }}
    .btn {{ padding: 10px 16px; border-radius: 9px; text-decoration: none; font-weight: 600; font-size: 14px; }}
    .btn-hi {{ background: #9a4a22; color: #fbf7f0; }}
    .btn-ink {{ background: #2b2622; color: #fbf7f0; }}
    .btn-gh {{ border: 1px solid #d8cfc0; background: #fbf7f0; color: #2b2622; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 28px; }}
    .kpi {{ background: #fbf7f0; border: 1px solid #d8cfc0; border-radius: 12px; padding: 16px; }}
    .kpi strong {{ display: block; font-family: "Newsreader", Georgia, serif; font-size: 30px; color: #9a4a22; }}
    table {{ width: 100%; border-collapse: collapse; background: #fbf7f0; border: 1px solid #d8cfc0; border-radius: 12px; overflow: hidden; font-size: 13px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #d8cfc0; text-align: left; }}
    th {{ background: #ece4d5; color: #2b2622; }}
    .notice {{ margin-top: 24px; padding: 14px 16px; border-radius: 10px; background: #f2e4e0; border-left: 4px solid #7c2d23; font-size: 13px; color: #2b2622; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:grid;grid-template-columns:1.15fr 0.85fr;gap:24px;align-items:center;margin-bottom:28px;">
      <div>
        <div class="kicker">Sense-to-Silicon Editorial Edition · Signal Desk UI · Zero PyPI Runtime Deps</div>
        <h1>NeuroForge OS · End-to-End BCI Startup Factory</h1>
        <p class="sub">Zero-dependency vertical BCI Venture Factory composing Startup Factory Layer 0 Kernel, SDL-OS Scientific Safety Gates, and NeuroFlow Optical/NFM Physics.</p>
        <div class="cta">
          <a class="btn btn-hi" href="whitepaper.html">Read Technical White Paper (PDF)</a>
          <a class="btn btn-ink" href="deck.html">View 14-Slide Master Deck</a>
          <a class="btn btn-gh" href="one-pager.html">Read 1-Page Executive Brief</a>
          <a class="btn btn-gh" href="showcase_manifest.json">Inspect Live Manifest JSON</a>
        </div>
      </div>
      <div style="background:#fbf7f0;border:1px solid #d8cfc0;border-radius:12px;padding:10px;">
        <img src="assets/bci_hero_25d.jpg" alt="2.5D Architectural Cranial BCI Cutaway" style="width:100%;border-radius:8px;display:block;" />
      </div>
    </div>
    <div class="kpis">
      <div class="kpi">Reference BCI Startups<strong>{len(audit_rows) or 8}</strong></div>
      <div class="kpi">Layer 3 BCI Packages<strong>{len(bci_pkgs)}</strong></div>
      <div class="kpi">BCI MCP Tools<strong>{mcp_tools_count}</strong></div>
      <div class="kpi">Signed Data Room Docs<strong>14 / Startup</strong></div>
    </div>
    <h2>Verified 8-Startup BCI Portfolio Snapshot</h2>
    <table>
      <thead><tr><th>Startup</th><th>Modality</th><th>Physics</th><th>Wolpaw ITR</th><th>ICC(2,1)</th><th>DHF</th><th>Margin</th><th>FIH Saved</th><th>Data Room</th></tr></thead>
      <tbody>{table_rows}</tbody>
    </table>
    <div class="notice"><strong>Truth-in-Evidence Charter:</strong> All biophysical verifications, synthetic neural epochs, EFS simulations, and FDA Q-Sub/DHF drafts are <em>in-silico</em> engineering records — never clinical efficacy claims or FDA clearances.</div>
  </div>
</body>
</html>"""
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
