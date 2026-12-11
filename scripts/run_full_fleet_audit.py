"""Run an end-to-end live portfolio audit across all 8 BCI startups and emit docs/FLEET_AUDIT_REPORT.md."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from gateway import load_fleet_apps
from packages.bci_regulatory import verify_signed_dataroom_zip
from packages.kernel import TenantContext


def run_fleet_audit() -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        fleet = load_fleet_apps()
        ctx = TenantContext(tenant_id="fleet-audit", actor="auditor", role="admin")
        rows = []
        try:
            for slug, entry in sorted(fleet.items()):
                app = entry["app"]
                _st, phys = app._routes[("POST", "/api/physics/evaluate")]({}, ctx, {})
                _st, bench = app._routes[("GET", "/api/benchmarks/run")]({}, ctx, {})
                _st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
                _st, econ = app._routes[("GET", "/api/economics/model")]({}, ctx, {})
                _st, sec = app._routes[("GET", "/api/security/524b")]({}, ctx, {})
                _st, efs = app._routes[("POST", "/api/clinical/simulate-efs")]({}, ctx, {})
                dr_resp = app._routes[("GET", "/api/dataroom.zip")]({}, ctx, {})
                dr_v = verify_signed_dataroom_zip(dr_resp.body)
                rows.append(
                    {
                        "slug": slug,
                        "name": entry["meta"]["name"],
                        "modality": entry["meta"]["modality"],
                        "physics_safe": phys["result"]["safe"],
                        "wolpaw_itr_bpm": bench["wolpaw_itr"]["itr_bits_per_min"],
                        "icc_2_1": bench["longitudinal_icc"]["icc_2_1"],
                        "dhf_readiness_pct": dhf["overall_readiness_pct"],
                        "fda_524b_ready": sec["fda_524b_rta_ready"],
                        "gross_margin_pct": econ["unit_economics"]["gross_margin_pct"],
                        "fih_months_saved": econ["neuroforge_acceleration"]["months_accelerated"],
                        "efs_pivotal_go": efs["pivotal_go_decision"],
                        "dataroom_verified_docs": dr_v.get("verified_documents", 0),
                    }
                )
        finally:
            for entry in fleet.values():
                entry["app"].ledger.close()

    generated_at = datetime.now(timezone.utc).isoformat()
    (FACTORY_ROOT / "docs" / "fleet_audit.json").write_text(
        json.dumps({"generated_at": generated_at, "fleet_count": len(rows), "results": rows}, indent=2),
        encoding="utf-8",
    )

    lines = [
        "# NeuroForge OS — Automated End-to-End BCI Fleet Audit Report",
        "",
        f"> Generated automatically by `scripts/run_full_fleet_audit.py` on `{generated_at}`.",
        "> **Truth-in-Evidence Notice:** All metrics below are deterministic *in-silico* verifications executed against the live codebase — not physical lab data or FDA clearances.",
        "",
        "| Startup | Modality | Physics Gate | Wolpaw ITR | ICC(2,1) | DHF % | FDA 524B | Gross Margin | FIH Saved | EFS Pivotal Go | Signed Data Room |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        lines.append(
            f"| **{r['name']}** | `{r['modality']}` | {'PASS' if r['physics_safe'] else 'BLOCK'} | {r['wolpaw_itr_bpm']} b/m | {r['icc_2_1']} | {r['dhf_readiness_pct']}% | {'READY' if r['fda_524b_ready'] else 'FAIL'} | {r['gross_margin_pct']}% | {r['fih_months_saved']} mos | {'GO' if r['efs_pivotal_go'] else 'HALT'} | `{r['dataroom_verified_docs']}/12` verified |"
        )

    out = FACTORY_ROOT / "docs" / "FLEET_AUDIT_REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    p = run_fleet_audit()
    print(f"Generated {p}")
