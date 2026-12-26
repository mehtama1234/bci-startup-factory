"""Scaffold Wave 4 Cluster-8 Commercial Software Suite (#78-#79) end-to-end on the NeuroForge
modular platform, completing 9/9 unsolved white-space problems with bespoke 2.5D house_drawkit drawings."""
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
        "slug": "caregiver-setup-check",
        "name": "CaregiverSetup Check",
        "problem": "Home brain-device systems end up unused in drawers when spouses lose 30 to 45 minutes every morning aligning connectors, checking wire contact, and restarting frozen decoders.",
        "endpoint": "/api/caregiver_setup_check/verify",
        "port": 8378,
        "annual_price": 54000,
        "gates": [
            {"key": "morning_setup_sec", "label": "Untrained caregiver morning setup", "op": "le", "limit": 120.0, "min": 5.0, "max": 1800.0, "unit": "sec", "pass_val": 75.0, "fail_val": 640.0},
            {"key": "first_try_contact_pct", "label": "First-try connector contact pass", "op": "ge", "limit": 95.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 98.0, "fail_val": 72.0},
            {"key": "auto_cal_duration_sec", "label": "Daily decoder auto-calibration time", "op": "le", "limit": 45.0, "min": 1.0, "max": 600.0, "unit": "sec", "pass_val": 22.0, "fail_val": 180.0},
            {"key": "monthly_reboot_calls", "label": "Monthly troubleshooting calls cap", "op": "le", "limit": 1.0, "min": 0.0, "max": 30.0, "unit": "calls", "pass_val": 0.5, "fail_val": 6.0},
        ],
        "draw_labels": ("Magnetic snap", ">= 95% first try", "Auto-calibration", "<= 45 sec wake", "Morning setup", "<= 120 sec total", "Home living room", "zero drawer risk"),
    },
    {
        "schema_version": "1.0",
        "slug": "explant-failure-lab",
        "name": "ExplantFailure Lab",
        "problem": "Removed brain and nerve implants get thrown away or locked in legal vaults, forcing engineers across the field to repeat the same coating-peel, wire-fatigue, and moisture-leak mistakes.",
        "endpoint": "/api/explant_failure_lab/verify",
        "port": 8379,
        "annual_price": 66000,
        "gates": [
            {"key": "intake_delay_hours", "label": "Post-removal sterile intake window", "op": "le", "limit": 24.0, "min": 0.5, "max": 240.0, "unit": "hr", "pass_val": 10.0, "fail_val": 72.0},
            {"key": "coating_delam_pct", "label": "Electrode coating peel ceiling", "op": "le", "limit": 5.0, "min": 0.0, "max": 100.0, "unit": "%", "pass_val": 1.8, "fail_val": 19.5},
            {"key": "seal_moisture_ppm", "label": "Hermetic seal moisture ceiling", "op": "le", "limit": 5000.0, "min": 10.0, "max": 50000.0, "unit": "ppm", "pass_val": 1400.0, "fail_val": 14500.0},
            {"key": "root_cause_report_days", "label": "Anonymized root-cause turnaround", "op": "le", "limit": 14.0, "min": 1.0, "max": 120.0, "unit": "days", "pass_val": 8.0, "fail_val": 42.0},
        ],
        "draw_labels": ("OR sterile kit", "intake <= 24 hr", "Microscopy & seal", "<= 5000 ppm H2O", "Coating audit", "peel <= 5%", "Shared durability", "14-day report"),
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
    print(json.dumps({"status": "OK", "wave4_startups_created": created}, indent=2))


if __name__ == "__main__":
    main()
