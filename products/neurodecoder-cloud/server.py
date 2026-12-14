"""Standalone Product #7: NeuroDecoder Cloud — Real-Time BCI Decoder, Continual Learning, Speech Phoneme & NFM Zero-Shot SaaS."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_decoder_continual_learn import verify_continual_decoder_stability
from packages.bci_nfm_multimodal_align import verify_nfm_zero_shot_transfer
from packages.bci_realtime_decoder_sim import run_closed_loop_cursor_sim
from packages.bci_speech_phoneme_eval import evaluate_speech_phoneme_decoder
from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "decoder_pro",
        "name": "Decoder Cloud Pro",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Closed-Loop Fitts's Law & Edge Latency Benchmarks",
            "Nightly Continual-Learning Forgetting & PCCP Guard",
            "Streaming Speech WER/PER & NFM Zero-Shot Audits",
        ],
    },
    {
        "id": "decoder_enterprise",
        "name": "Clinical AI Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Unlimited FDA PCCP / NIST AI RMF Model Card Exports",
            "Dedicated PostgreSQL RLS & CI/CD Model Release Gates",
            "21 CFR Part 11 SHA-256 Signed Benchmark Ledger",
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

    if method == "POST" and path == "/api/decoder/benchmark":
        model_name = str(body.get("model_name", "NeuroForge-NFM-v3"))
        neural_snr_db = float(body.get("neural_snr_db", 14.5))
        edge_latency_ms = float(body.get("edge_latency_ms", 18.0))
        speaking_rate_wpm = float(body.get("speaking_rate_wpm", 72.0))

        cursor = run_closed_loop_cursor_sim(
            neural_snr_db=neural_snr_db,
            cross_day_drift_pct=float(body.get("cross_day_drift_pct", 12.0)),
            edge_latency_ms=edge_latency_ms,
            pccp_abstention_enabled=bool(body.get("pccp_abstention_enabled", True)),
        )
        continual = verify_continual_decoder_stability(
            decoder_id=f"{model_name}-Nightly",
            baseline_accuracy_pct=float(body.get("baseline_accuracy_pct", 91.5)),
            adapted_accuracy_pct=float(body.get("adapted_accuracy_pct", 93.2)),
            prior_task_retention_pct=float(body.get("prior_task_retention_pct", 90.4)),
            weight_kl_divergence=float(body.get("weight_kl_divergence", 0.08)),
        )
        speech = evaluate_speech_phoneme_decoder(
            decoder_name=f"{model_name}-Speech",
            word_error_rate_pct=float(body.get("word_error_rate_pct", 11.4)),
            phoneme_error_rate_pct=float(body.get("phoneme_error_rate_pct", 14.2)),
            speaking_rate_wpm=speaking_rate_wpm,
            streaming_audio_latency_ms=float(body.get("streaming_audio_latency_ms", 110.0)),
        )
        nfm = verify_nfm_zero_shot_transfer(
            model_name=model_name,
            zero_shot_day0_acc_pct=float(body.get("zero_shot_day0_acc_pct", 78.4)),
            few_shot_5min_acc_pct=float(body.get("few_shot_5min_acc_pct", 91.6)),
            edge_latency_ms=min(edge_latency_ms, 24.0),
        )

        decoder_ready = bool(cursor["passed"] and continual["passed"] and speech["passed"] and nfm["passed"])
        kpis = {
            "fitts_throughput_bps": cursor["metrics"]["fitts_throughput_bps"],
            "forgetting_drop_pct": continual["forgetting_drop_pct"],
            "speech_wpm": speech["speaking_rate_wpm"],
            "speech_wer_pct": speech["word_error_rate_pct"],
            "nfm_zero_shot_day0_pct": nfm["transfer_metrics"]["zero_shot_day0_acc_pct"],
            "edge_latency_ms": edge_latency_ms,
        }
        proj = store.create_project(tid, actor, model_name, "neural-decoder-ai", "FDA PCCP / Closed-Loop BCI", 256)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurodecoder_4engine_suite",
            body,
            {"decoder_ready": decoder_ready, "kpis": kpis, "cursor": cursor, "continual": continual, "speech": speech, "nfm": nfm},
        )
        store.record_usage(tid, actor, "decoder_benchmark_suite", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "decoder_ready": decoder_ready,
            "kpis": kpis,
            "closed_loop_cursor": cursor,
            "continual_learning": continual,
            "speech_phoneme": speech,
            "nfm_zero_shot": nfm,
        }

    if method == "GET" and path == "/api/decoder/history":
        projects = store.list_projects(tid)[:20]
        history: List[Dict[str, Any]] = []
        for p in projects:
            runs = store.list_runs(tid, p["project_id"], limit=3)
            for r in runs:
                history.append(
                    {
                        "project_id": p["project_id"],
                        "model_name": p["name"],
                        "run_id": r["run_id"],
                        "passed": r["passed"],
                        "kpis": r["result"].get("kpis", {}),
                        "receipt_sha256": r["receipt_sha256"],
                        "created_at": r["created_at"],
                    }
                )
        return 200, {"ok": True, "tenant_id": tid, "count": len(history), "history": history}

    if method == "GET" and path == "/api/decoder/export-card":
        projects = store.list_projects(tid)
        latest_run = None
        latest_name = "NeuroForge-NFM-v3"
        for p in projects:
            runs = store.list_runs(tid, p["project_id"], limit=1)
            if runs:
                latest_run = runs[0]
                latest_name = p["name"]
                break
        if latest_run is None:
            return 404, {"ok": False, "error": "no_benchmark_runs_found"}
        card_body = {
            "schema": "neuroforge.fda_pccp_model_card.v1",
            "tenant_id": tid,
            "model_name": latest_name,
            "source_run_id": latest_run["run_id"],
            "source_receipt_sha256": latest_run["receipt_sha256"],
            "pccp_release_gate": "PASS" if latest_run["passed"] else "HOLD",
            "kpis": latest_run["result"].get("kpis", {}),
            "regulatory_standards": [
                "FDA Predetermined Change Control Plan (PCCP) for AI/ML-Enabled Device Software Functions",
                "NIST AI RMF 1.0 (Map / Measure / Manage)",
                "IEC 62304 Class C Software Lifecycle & 21 CFR Part 11 Audit Trail",
            ],
            "truth_in_evidence": (
                "Deterministic in-silico neural decoder benchmark & PCCP model card; "
                "does not substitute for locked clinical validation cohorts or FDA PMA/De Novo clearance."
            ),
        }
        card_sha = hashlib.sha256(json.dumps(card_body, sort_keys=True).encode("utf-8")).hexdigest()
        return 200, {"ok": True, "model_card_sha256": card_sha, "model_card": card_body}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8307, data_dir: Path | None = None):
    return build_standalone_product_server(
        product_slug="neurodecoder-cloud",
        product_name="NeuroDecoder Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8307"))
    srv = build_server(port=p)
    print(f"NeuroDecoder Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
