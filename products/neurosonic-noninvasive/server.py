"""Standalone Product #15: NeuroSonic & Non-Invasive Frontier Suite — Phased tFUS, OPM MEG & SWS Memory SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_focused_us_neuromod import verify_phased_tfus_aberration
from packages.bci_sleep_memory_reactivation import verify_sws_memory_bci
from packages.bci_spintronics_meg_opm import verify_opm_spintronic_meg
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "noninvasive_pro",
        "name": "Non-Invasive Pro",
        "price_usd_mo": 799,
        "seats": 10,
        "features": [
            "Phased-Array tFUS Skull Aberration & Standing-Wave Audit",
            "Room-Temp Quantum OPM / Spintronic MEG Noise & Nulling Gate",
            "Closed-Loop Slow-Wave Sleep (SWS) Phase-Lock & REM Safety",
        ],
    },
    {
        "id": "noninvasive_enterprise",
        "name": "Frontier Lab Enterprise",
        "price_usd_mo": 2699,
        "seats": 40,
        "features": [
            "Multi-Modality Non-Invasive Acoustic & Quantum Verification",
            "Dedicated PostgreSQL RLS & FDA 510(k)/De Novo Exports",
            "21 CFR Part 11 SHA-256 Frontier Lab Receipts",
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
    if method == "POST" and path == "/api/noninvasive/verify":
        system = str(body.get("system_name", "SonoQuant-Frontier-v3"))
        tfus = verify_phased_tfus_aberration(
            system_name=f"{system}-tFUS",
            mechanical_index=float(body.get("mechanical_index", 0.95)),
            ispta_mw_cm2=float(body.get("ispta_mw_cm2", 420.0)),
        )
        opm = verify_opm_spintronic_meg(
            system_name=f"{system}-OPM",
            sensor_noise_ft_rthz=float(body.get("sensor_noise_ft_rthz", 9.5)),
            head_motion_tolerance_deg=float(body.get("head_motion_tolerance_deg", 42.0)),
        )
        sws = verify_sws_memory_bci(
            system_name=f"{system}-SWS",
            upstate_phase_lock_pct=float(body.get("upstate_phase_lock_pct", 86.5)),
            rem_preservation_pct=float(body.get("rem_preservation_pct", 96.0)),
        )
        noninvasive_ready = bool(tfus["passed"] and opm["passed"] and sws["passed"])
        proj = store.create_project(tid, actor, system, "non-invasive-frontier", "tFUS / OPM-MEG / SWS", 192)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurosonic_noninvasive_suite",
            body,
            {"noninvasive_ready": noninvasive_ready, "phased_tfus": tfus, "opm_meg": opm, "sws_memory": sws},
        )
        store.record_usage(tid, actor, "noninvasive_verify", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "noninvasive_ready": noninvasive_ready,
            "phased_tfus": tfus,
            "opm_meg": opm,
            "sws_memory": sws,
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8315, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurosonic-noninvasive",
        product_name="NeuroSonic & Non-Invasive Frontier Suite",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8315"))
    srv = build_server(port=p)
    print(f"NeuroSonic & Non-Invasive Frontier Suite live on http://127.0.0.1:{p}/")
    srv.serve_forever()
