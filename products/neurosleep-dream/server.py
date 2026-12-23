"""Standalone Product #22: NeuroSleep, Apnea & REM Cloud — Hypoglossal Apnea Neurostim & REM Sleep BCI SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_hypoglossal_apnea import verify_hypoglossal_apnea_stim
from packages.bci_rem_dream_bci import verify_rem_sleep_bci_protocol
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "sleep_pro",
        "name": "Sleep Neuro Pro",
        "price_usd_mo": 699,
        "seats": 10,
        "features": [
            "Hypoglossal Nerve (XII) AHI Reduction & Sher Criteria Audit",
            "REM-Sleep Staging F1 & Architecture Preservation Verifier",
            "Tachycardia/Parasomnia Abort & Submental Thermal Guard",
        ],
    },
    {
        "id": "sleep_enterprise",
        "name": "Sleep Clinic Enterprise",
        "price_usd_mo": 2499,
        "seats": 50,
        "features": [
            "Multi-Lab Polysomnography & Neurostim QA Suite",
            "Planned, not built: shared run history and exports",
            "Planned, not built: tamper-evident run records (no regulatory compliance claimed)",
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
    if method == "POST" and path == "/api/sleep/verify":
        device = str(body.get("device_name", "BreatheSync-XII"))
        apnea = verify_hypoglossal_apnea_stim(
            device_name=device,
            baseline_ahi=float(body.get("baseline_ahi", 34.0)),
            treated_ahi=float(body.get("treated_ahi", 9.5)),
        )
        rem = verify_rem_sleep_bci_protocol(
            device_name=f"{device}-REM",
            rem_classifier_f1=float(body.get("rem_classifier_f1", 0.88)),
        )
        sleep_ready = bool(apnea["passed"] and rem["passed"])
        proj = store.create_project(tid, actor, device, "sleep-neurostim", "Hypoglossal Apnea / REM", 4)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosleep_suite",
            body,
            {"sleep_ready": sleep_ready, "hypoglossal_apnea": apnea, "rem_bci": rem},
        )
        store.record_usage(tid, actor, "sleep_neuro_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "sleep_ready": sleep_ready,
            "hypoglossal_apnea": apnea,
            "rem_bci": rem,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8322, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosleep-dream",
        product_name="NeuroSleep, Apnea & REM Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8322"))
    srv = build_server(port=p)
    print(f"NeuroSleep, Apnea & REM Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
