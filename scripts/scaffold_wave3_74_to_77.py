"""Scaffold Wave 3 Cluster-8 Commercial Software Suite (#74-#77) end-to-end on the NeuroForge
modular platform, including bespoke 30-degree 2.5D house_drawkit drawings and Sense-to-Silicon HTML shells."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from packages.kernel.startup_scaffolder import scaffold_startup  # noqa: E402
from scaffold_wave1_62_to_67 import _draw_25d_scene, _create_html_shells  # noqa: E402

SPECS: List[Dict[str, Any]] = [
    {
        "schema_version": "1.0",
        "slug": "aged-lead-mri-guard",
        "name": "AgedLead MRI Guard",
        "problem": "Hospitals turn long-term implant patients away from routine MRI scans because aged, bent, or partially worn wires can heat past safe limits inside scanner radio waves.",
        "endpoint": "/api/aged_lead_mri_guard/verify",
        "port": 8374,
        "annual_price": 68000,
        "gates": [
            {"key": "lead_tip_temp_rise_c", "label": "Peak wire-tip MRI heating cap", "op": "le", "limit": 2.0, "min": 0.0, "max": 10.0, "unit": "C", "pass_val": 1.1, "fail_val": 3.8},
            {"key": "impedance_drift_pct", "label": "Wire impedance drift from baseline", "op": "le", "limit": 20.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 8.5, "fail_val": 38.0},
            {"key": "mri_b1_rms_ut", "label": "Scanner RF power ceiling (B1+rms)", "op": "le", "limit": 2.0, "min": 0.1, "max": 6.0, "unit": "uT", "pass_val": 1.4, "fail_val": 3.5},
            {"key": "min_bend_radius_mm", "label": "Minimum wire bend radius on X-ray", "op": "ge", "limit": 4.0, "min": 0.5, "max": 25.0, "unit": "mm", "pass_val": 7.5, "fail_val": 1.8},
        ],
        "draw_labels": ("Aged lead X-ray", "bend >= 4 mm", "MRI RF heat cap", "<= 2.0 C rise", "Impedance check", "drift <= 20%", "Hospital MRI", "scan clearance"),
    },
    {
        "schema_version": "1.0",
        "slug": "pccp-drift-verifier",
        "name": "PCCP Drift Verifier",
        "problem": "Brain-decoder makers wait months for regulatory review on every signal-drift update unless automated checks prove each new model stays inside pre-approved FDA safety bounds.",
        "endpoint": "/api/pccp_drift_verifier/verify",
        "port": 8375,
        "annual_price": 75000,
        "gates": [
            {"key": "false_trigger_rate_pct", "label": "Held-out false-trigger rate cap", "op": "le", "limit": 0.5, "min": 0.0, "max": 15.0, "unit": "%", "pass_val": 0.18, "fail_val": 2.4},
            {"key": "subgroup_accuracy_drop_pct", "label": "Worst-case subgroup drop cap", "op": "le", "limit": 3.0, "min": 0.0, "max": 30.0, "unit": "%", "pass_val": 1.1, "fail_val": 8.5},
            {"key": "decoder_latency_ms", "label": "Real-time decoder delay cap", "op": "le", "limit": 120.0, "min": 5.0, "max": 500.0, "unit": "ms", "pass_val": 64.0, "fail_val": 195.0},
            {"key": "charge_density_increase_pct", "label": "Stim charge increase over PCCP", "op": "le", "limit": 0.0, "min": -50.0, "max": 50.0, "unit": "%", "pass_val": 0.0, "fail_val": 8.0},
        ],
        "draw_labels": ("Patient replay", "false <= 0.5%", "PCCP safety lock", "0% stim jump", "Subgroup check", "drop <= 3%", "Home update", "pre-checked"),
    },
    {
        "schema_version": "1.0",
        "slug": "cpt-bridge-simulator",
        "name": "CPT Bridge Simulator",
        "problem": "Implant surgeries freeze overnight when temporary insurance billing codes expire or operating-room costs wipe out hospital margins before permanent Category I codes begin.",
        "endpoint": "/api/cpt_bridge_simulator/verify",
        "port": 8376,
        "annual_price": 58000,
        "gates": [
            {"key": "hospital_margin_pct", "label": "Hospital procedure margin floor", "op": "ge", "limit": 15.0, "min": 0.0, "max": 80.0, "unit": "%", "pass_val": 24.0, "fail_val": 6.5},
            {"key": "or_duration_min", "label": "Operating-room time ceiling", "op": "le", "limit": 90.0, "min": 15.0, "max": 300.0, "unit": "min", "pass_val": 62.0, "fail_val": 145.0},
            {"key": "cpt_bridge_coverage_pct", "label": "CPT bridge center coverage floor", "op": "ge", "limit": 85.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 92.0, "fail_val": 54.0},
            {"key": "prior_auth_days", "label": "Insurer prior-auth turnaround cap", "op": "le", "limit": 14.0, "min": 1.0, "max": 90.0, "unit": "days", "pass_val": 7.0, "fail_val": 32.0},
        ],
        "draw_labels": ("OR cost model", "margin >= 15%", "CPT bridge check", ">= 85% centers", "Prior-auth pace", "<= 14 days", "Hospital CFO", "committee signoff"),
    },
    {
        "schema_version": "1.0",
        "slug": "orphan-escrow-vault",
        "name": "OrphanEscrow Vault",
        "problem": "When an early brain-implant startup runs out of cash, patients are left with unsupported hardware inside their heads unless open firmware, spare chargers, and maintenance reserves sit in escrow.",
        "endpoint": "/api/orphan_escrow_vault/verify",
        "port": 8377,
        "annual_price": 64000,
        "gates": [
            {"key": "escrow_reserve_months", "label": "Funded patient-support reserve", "op": "ge", "limit": 36.0, "min": 0.0, "max": 120.0, "unit": "mo", "pass_val": 48.0, "fail_val": 12.0},
            {"key": "spare_hardware_ratio", "label": "Spare external charger ratio", "op": "ge", "limit": 1.5, "min": 0.0, "max": 5.0, "unit": "x", "pass_val": 2.0, "fail_val": 0.6},
            {"key": "firmware_escrow_age_days", "label": "Open firmware escrow freshness", "op": "le", "limit": 30.0, "min": 0.0, "max": 365.0, "unit": "days", "pass_val": 10.0, "fail_val": 95.0},
            {"key": "restore_drill_pass_pct", "label": "Annual backup restore-drill score", "op": "ge", "limit": 100.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 100.0, "fail_val": 75.0},
        ],
        "draw_labels": ("Support reserve", ">= 36 months", "Open escrow vault", "age <= 30 days", "Spare charger stock", ">= 1.5x active", "IRB & patients", "zero orphan risk"),
    },
]


def main() -> None:
    created = []
    for sp in SPECS:
        slug = sp["slug"]
        scaffold_startup(sp, ROOT / "products" / slug, ROOT / "tests" / "products" / f"test_{slug}_full_suite.py")
        fig_html = _draw_25d_scene(sp)
        _create_html_shells(sp, fig_html)
        created.append({"slug": slug, "port": sp["port"], "endpoint": sp["endpoint"]})
    print(json.dumps({"status": "OK", "wave3_startups_created": created}, indent=2))


if __name__ == "__main__":
    main()
