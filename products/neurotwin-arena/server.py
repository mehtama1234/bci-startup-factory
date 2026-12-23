"""Standalone Product #36: NeuroTwin Digital Twin & Arena Bench Cloud — Longitudinal Cohort Twin & Modality Arena SaaS."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_arena import run_startup_arena_leaderboard
from packages.bci_digital_twin import simulate_cohort_digital_twin
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {"id": "twin_pro", "name": "Twin Lab Pro", "price_usd_mo": 799, "seats": 10, "features": ["Longitudinal 12-36 Mo Virtual Patient Digital Twin", "Glial Impedance & Kaplan-Meier Survival Simulator", "Planned: side-by-side implant type comparison"]},
    {"id": "twin_enterprise", "name": "Enterprise Arena", "price_usd_mo": 2799, "seats": 50, "features": ["200-Patient Virtual Cohort Sweeps & PCCP Modeling", "Planned: dedicated database and model export files (not for regulator submission)", "Planned: signed run records (not reviewed against any regulation)"]},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/twin/simulate":
        modality = str(body.get("modality", "ecog"))
        cohort_size = int(body.get("cohort_size", 40))
        twin = simulate_cohort_digital_twin(modality=modality, cohort_size=cohort_size, follow_up_months=int(body.get("follow_up_months", 12)))
        arena = run_startup_arena_leaderboard()
        twin_ready = bool(twin["summary"]["km_12m_sae_free_pct"] >= 80.0 and len(arena.get("leaderboard", [])) > 0)
        proj = store.create_project(tid, actor, f"DigitalTwin-{modality}", "digital-twin", "In-Silico Cohort / Arena", cohort_size)
        rec = store.record_run(tid, proj["project_id"], actor, "neurotwin_arena_suite", body, {"twin_ready": twin_ready, "digital_twin": twin["summary"], "arena_count": len(arena.get("leaderboard", []))})
        store.record_usage(tid, actor, "digital_twin_sim", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "twin_ready": twin_ready, "digital_twin": twin["summary"], "arena_champion": arena.get("leaderboard", [{}])[0]}
    return None


def build_server(host: str = "0.0.0.0", port: int = 8336, data_dir: Path | None = None):
    return build_standalone_product_server("neurotwin-arena", "NeuroTwin Digital Twin & Arena Cloud", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8336"))
    srv = build_server(port=p)
    print(f"NeuroTwin Digital Twin & Arena Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
