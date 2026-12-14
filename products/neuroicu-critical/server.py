"""Standalone Product #18: NeuroICU & Home Care Desk — Rapid ICU EEG Triage, Cognitive Pacing & Tele-BCI SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_cognitive_fatigue_load import verify_cognitive_load_pacing
from packages.bci_home_caregiver_ux import audit_home_caregiver_ops
from packages.bci_rapid_icu_eeg import verify_rapid_icu_eeg_triage
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "icu_pro",
        "name": "Critical & Home Care Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Rapid Bedside ICU EEG Seizure Triage & ROI Verifier",
            "Multi-Hour Cognitive Load & NASA-TLX Pacing Auditor",
            "IEC 60601-1-11 Home Caregiver & Tele-BCI Uptime Gate",
        ],
    },
    {
        "id": "icu_enterprise",
        "name": "Hospital System Enterprise",
        "price_usd_mo": 2599,
        "seats": 50,
        "features": [
            "Hospital-Wide ICU & Home Tele-BCI Fleet QA",
            "Dedicated PostgreSQL RLS & Nursing Usability Logs",
            "21 CFR Part 11 SHA-256 Care Ops Receipts",
        ],
    },
]


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/care/audit":
        device = str(body.get("device_name", "RapidEEG-ICU10"))
        icu = verify_rapid_icu_eeg_triage(
            device_name=device,
            setup_to_signal_minutes=float(body.get("setup_to_signal_minutes", 4.2)),
            ncse_sensitivity_pct=float(body.get("ncse_sensitivity_pct", 94.0)),
        )
        cog = verify_cognitive_load_pacing(
            interface_name=f"{device}-UI",
            nasa_tlx_score_0_100=float(body.get("nasa_tlx_score_0_100", 42.0)),
        )
        home = audit_home_caregiver_ops(
            system_name=f"{device}-HomeKit",
            caregiver_donning_minutes=float(body.get("caregiver_donning_minutes", 2.8)),
        )
        care_ready = bool(icu["passed"] and cog["passed"] and home["passed"])
        proj = store.create_project(tid, actor, device, "icu-home-care", "ICU EEG / Cognitive / Home", 10)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neuroicu_care_suite",
            body,
            {"care_ready": care_ready, "icu_eeg": icu, "cognitive_load": cog, "home_caregiver": home},
        )
        store.record_usage(tid, actor, "care_ops_audit", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "care_ready": care_ready,
            "icu_eeg": icu,
            "cognitive_load": cog,
            "home_caregiver": home,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8318, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neuroicu-critical",
        product_name="NeuroICU & Home Care Desk",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8318"))
    srv = build_server(port=p)
    print(f"NeuroICU & Home Care Desk live on http://127.0.0.1:{p}/")
    srv.serve_forever()
