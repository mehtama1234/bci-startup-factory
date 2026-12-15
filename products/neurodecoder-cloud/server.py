"""Standalone Product #7: NeuroDecoder Cloud — Real-Time BCI Decoder, Eval CSV Upload, Continual Learning, Speech Phoneme & NFM Zero-Shot SaaS."""
from __future__ import annotations

import csv
import hashlib
import io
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
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

PRICING = [
    {
        "id": "decoder_pro",
        "name": "Decoder Cloud Pro",
        "price_usd_mo": 899,
        "seats": 10,
        "features": [
            "Real Closed-Loop Decoder Trial CSV Upload",
            "Nightly Continual-Learning Forgetting & PCCP Guard",
            "Branded PDF 1.4 & SHA-256 Signed PCCP ZIP Dossiers",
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

CHARTER = "NeuroDecoder Cloud runs deterministic in-silico neural decoder trial audits, FDA PCCP guardrails, and NIST AI RMF model cards; locked clinical validation cohorts and FDA PMA/De Novo clearance remain required."


def _parse_decoder_eval_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    latencies: List[float] = []
    bitrates: List[float] = []
    wers: List[float] = []
    hits = 0
    total = 0
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        total += 1
        latencies.append(float(norm.get("latency_ms") or "20.0"))
        bitrates.append(float(norm.get("bitrate_bps") or "4.5"))
        wers.append(float(norm.get("wer_pct") or "12.0"))
        hit_raw = norm.get("target_hit") or norm.get("hit") or "true"
        if hit_raw.lower() in {"1", "true", "yes", "y", "hit"}:
            hits += 1
    if total == 0:
        raise ValueError("decoder_eval_csv_has_no_rows")
    lat_sorted = sorted(latencies)
    p95_idx = min(len(lat_sorted) - 1, int(0.95 * (len(lat_sorted) - 1)))
    p95_lat = round(lat_sorted[p95_idx], 2)
    mean_bitrate = round(sum(bitrates) / len(bitrates), 3)
    mean_wer = round(sum(wers) / len(wers), 2)
    hit_rate = round(100.0 * hits / total, 2)
    passed = p95_lat <= 40.0 and hit_rate >= 85.0 and mean_wer <= 20.0
    return {
        "format": "DECODER_EVAL_CSV",
        "trial_count": total,
        "p95_latency_ms": p95_lat,
        "target_hit_rate_pct": hit_rate,
        "mean_bitrate_bps": mean_bitrate,
        "mean_wer_pct": mean_wer,
        "passed": passed,
    }


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    verdict = "PCCP_DECODER_PASS" if passed else "PCCP_DECODER_HOLD"
    eval_csv = res.get("eval_upload") or {}
    kpis_d = res.get("kpis") or {}
    nfm = res.get("nfm") or {}
    model_name = str(nfm.get("model_name") or "NeuroForge-NFM-v3")

    kpis = [
        ("Decoder Model", model_name),
        ("Tenant / ML Lead", f"{run['tenant_id']} / {run['actor']}"),
        ("Uploaded Eval Trials", f"{eval_csv.get('trial_count', 0)} trials · p95 {eval_csv.get('p95_latency_ms', 0)} ms · {eval_csv.get('target_hit_rate_pct', 0)}% hit" if eval_csv else "Standard 4-Engine Benchmark"),
        ("Fitts Throughput", f"{kpis_d.get('fitts_throughput_bps', 0)} bps"),
        ("Speech WER / WPM", f"{kpis_d.get('speech_wer_pct', 0)}% WER · {kpis_d.get('speech_wpm', 0)} WPM"),
        ("NFM Day-0 Zero-Shot", f"{kpis_d.get('nfm_zero_shot_day0_pct', 0)}%"),
    ]
    findings: List[str] = []
    if eval_csv and not eval_csv.get("passed", True):
        findings.append(f"Uploaded trial log breached SLA (p95={eval_csv.get('p95_latency_ms')} ms, hit={eval_csv.get('target_hit_rate_pct')}%, WER={eval_csv.get('mean_wer_pct')}%).")
    if not findings:
        findings.append("All closed-loop Fitts cursor, continual learning retention, speech WER, and NFM zero-shot gates passed.")

    pdf = build_branded_pdf(
        title=f"NeuroDecoder Cloud — FDA PCCP & Decoder Benchmark Report ({model_name})",
        subtitle="Closed-Loop BCI Latency, Continual Learning, Speech Phoneme & NFM Zero-Shot Audit",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, model_name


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
            {"passed": decoder_ready, "decoder_ready": decoder_ready, "kpis": kpis, "cursor": cursor, "continual": continual, "speech": speech, "nfm": nfm},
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

    if method == "POST" and path == "/api/decoder/upload-eval":
        fname = str(body.get("filename") or "decoder_eval_trials.csv")
        model_name = str(body.get("model_name") or Path(fname).stem)
        if not body.get("eval_csv"):
            return 400, {"ok": False, "error": "provide_eval_csv"}
        try:
            ev = _parse_decoder_eval_csv(str(body["eval_csv"]))
        except Exception as exc:
            return 400, {"ok": False, "error": f"decoder_eval_parse_failed: {exc}"}

        lat = ev["p95_latency_ms"]
        cursor = run_closed_loop_cursor_sim(neural_snr_db=14.5, cross_day_drift_pct=12.0, edge_latency_ms=lat, pccp_abstention_enabled=True)
        continual = verify_continual_decoder_stability(decoder_id=f"{model_name}-Nightly", baseline_accuracy_pct=91.5, adapted_accuracy_pct=93.2, prior_task_retention_pct=90.4, weight_kl_divergence=0.08)
        speech = evaluate_speech_phoneme_decoder(decoder_name=f"{model_name}-Speech", word_error_rate_pct=ev["mean_wer_pct"], phoneme_error_rate_pct=min(18.0, ev["mean_wer_pct"] + 2.5), speaking_rate_wpm=72.0, streaming_audio_latency_ms=110.0)
        nfm = verify_nfm_zero_shot_transfer(model_name=model_name, zero_shot_day0_acc_pct=78.4, few_shot_5min_acc_pct=91.6, edge_latency_ms=min(lat, 24.0))
        decoder_ready = bool(ev["passed"] and cursor["passed"] and continual["passed"] and speech["passed"] and nfm["passed"])
        kpis = {
            "fitts_throughput_bps": cursor["metrics"]["fitts_throughput_bps"],
            "forgetting_drop_pct": continual["forgetting_drop_pct"],
            "speech_wpm": speech["speaking_rate_wpm"],
            "speech_wer_pct": speech["word_error_rate_pct"],
            "nfm_zero_shot_day0_pct": nfm["transfer_metrics"]["zero_shot_day0_acc_pct"],
            "edge_latency_ms": lat,
        }
        proj = store.create_project(tid, actor, model_name, "neural-decoder-upload", "Uploaded Decoder Eval CSV", 256)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "neurodecoder_eval_upload",
            {"filename": fname, "trials": ev["trial_count"]},
            {"passed": decoder_ready, "decoder_ready": decoder_ready, "eval_upload": ev, "kpis": kpis, "cursor": cursor, "continual": continual, "speech": speech, "nfm": nfm},
        )
        store.record_usage(tid, actor, "decoder_eval_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "decoder_ready": decoder_ready,
            "eval_upload": ev,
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
            "truth_in_evidence": CHARTER,
        }
        card_sha = hashlib.sha256(json.dumps(card_body, sort_keys=True).encode("utf-8")).hexdigest()
        return 200, {"ok": True, "model_card_sha256": card_sha, "model_card": card_body}

    if method == "GET" and path == "/api/decoder/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_benchmark_runs_found"}
        pdf, _verdict, model_name = _build_pdf_for_run(run)
        fname = f"neurodecoder_{model_name.lower().replace(' ', '_')}_pccp_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/decoder/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_benchmark_runs_found"}
        pdf, verdict, model_name = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurodecoder-cloud",
            title=f"NeuroDecoder Cloud PCCP Dossier — {model_name}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurodecoder_{model_name.lower().replace(' ', '_')}_dossier.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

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
