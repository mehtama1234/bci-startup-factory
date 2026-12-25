"""One-Command Master 10-Gate BCI Foundry Audit & Printable Executive Certificate Exporter.

Usage:
    python cli/bci_master_audit.py --goal "Restore speech in ALS" --name "VoxForge BCI" --out-dir ./audit_out
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_orchestrator import run_master_foundry_audit


def render_certificate_html(audit: dict) -> str:
    rows = "\n".join(
        f"<tr><td><strong>Gate {g['gate']}/10</strong></td><td>{html.escape(g['name'])}</td>"
        f"<td style='color:{'#059669' if g['passed'] else '#dc2626'};font-weight:700;'>{'PASS' if g['passed'] else 'BLOCK'}</td>"
        f"<td>{html.escape(g['summary'])}</td></tr>"
        for g in audit["gates"]
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>NeuroForge OS — Master 10-Gate BCI Foundry Certificate ({html.escape(audit['startup_name'])})</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 960px; margin: 28px auto; padding: 0 20px; color: #0f172a; line-height: 1.45; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 3px solid #0f172a; padding-bottom: 12px; }}
  .pill {{ background: {'#059669' if audit['all_gates_passed'] else '#dc2626'}; color: #fff; padding: 6px 12px; border-radius: 999px; font-weight: 700; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 13px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; }}
  th {{ background: #0f172a; color: #fff; }}
  .sha {{ margin-top: 14px; font-family: monospace; font-size: 12px; background: #f1f5f9; padding: 10px 12px; border-radius: 8px; }}
  .notice {{ margin-top: 16px; font-size: 12px; color: #475569; border-left: 4px solid #f59e0b; padding: 8px 12px; background: #fffbeb; }}
  @media (max-width: 640px) {{ .hdr {{ flex-wrap: wrap; gap: 8px; }} table {{ display: block; max-width: 100%; overflow-x: auto; }} code, .sha {{ overflow-wrap: anywhere; }} }}
  @media print {{ .no-print {{ display: none; }} }}
</style></head><body>
  <div class="hdr">
    <div>
      <h1 style="margin:0;font-size:26px;">NeuroForge OS · Master 10-Gate Foundry Certificate</h1>
      <div>Startup: <strong>{html.escape(audit['startup_name'])}</strong> · Modality: <code>{html.escape(audit['recommended_modality'])}</code></div>
    </div>
    <div>
      <span class="pill">{html.escape(audit['master_verdict'])} ({audit['gates_passed']}/{audit['gates_total']})</span>
      <button class="no-print" onclick="window.print()" style="margin-left:8px;padding:6px 10px;cursor:pointer;">Print PDF</button>
    </div>
  </div>
  <table>
    <thead><tr><th>Gate</th><th>Lifecycle Stage</th><th>Verdict</th><th>In-Silico Verification Summary</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <div class="sha"><strong>SHA-256 Master Certificate Digest:</strong> {html.escape(audit['master_certificate_sha256'])}</div>
  <div class="notice"><strong>Truth-in-Evidence Charter:</strong> {html.escape(audit['truth_in_evidence'])}</div>
</body></html>"""


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run NeuroForge OS Master 10-Gate BCI Foundry Audit & export certificate.")
    parser.add_argument("--goal", default="Restore high-bandwidth speech and cursor control in ALS patients")
    parser.add_argument("--name", default="VoxForge BCI")
    parser.add_argument("--rounds", type=int, default=24)
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args(argv)

    audit = run_master_foundry_audit(goal_description=args.goal, proposed_name=args.name, optimizer_rounds=args.rounds)
    if args.out_dir:
        out_path = Path(args.out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "master_foundry_certificate.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        (out_path / "master_foundry_certificate.html").write_text(render_certificate_html(audit), encoding="utf-8")

    print(
        json.dumps(
            {
                "startup_name": audit["startup_name"],
                "recommended_modality": audit["recommended_modality"],
                "master_verdict": audit["master_verdict"],
                "gates_passed": audit["gates_passed"],
                "gates_total": audit["gates_total"],
                "master_certificate_sha256": audit["master_certificate_sha256"],
                "out_dir": args.out_dir or None,
            },
            indent=2,
        )
    )
    return 0 if audit["all_gates_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
