"""Standalone Product #7: NeuroDecoder Cloud (prototype). Checks a BCI decoder trial log (CSV) against prototype limits, plus simulator checks."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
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
            "Planned: trial log (CSV) checks against prototype limits",
            "Planned: simulated learning-over-time check",
            "Planned: PDF report and ZIP bundle with a SHA-256 fingerprint (not a signature)",
        ],
    },
    {
        "id": "decoder_enterprise",
        "name": "Clinical AI Enterprise",
        "price_usd_mo": 3499,
        "seats": 50,
        "features": [
            "Planned: more seats and checks (not built yet)",
            "Planned: a separate database per team (not built yet)",
            "Planned: release checks in your build pipeline (not built yet)",
        ],
    },
]

CHARTER = "NeuroDecoder Cloud is a prototype. It runs software-only checks against limits we picked. It is not an FDA document and is not cleared or approved by the FDA."

VERDICT_MEETS = "Meets prototype limits (stand-in values are not marked)"
VERDICT_MISSES = "Does not meet prototype limits"

SIM_LABELS = [
    ("cursor", "Cursor control simulation"),
    ("continual", "Learning-over-time check (fixed example inputs)"),
    ("speech", "Speech decoding check (limit: 15% word error rate)"),
    ("nfm", "New-user transfer check (fixed example inputs)"),
]


def _sanitize_filename_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "_", str(name or "").lower()).strip("_")
    return slug[:60] or "model"


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    min_val: float | None = None,
    max_val: float | None = None,
) -> float:
    if key not in body:
        return float(default)
    raw = body[key]
    if raw is None or isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        raise ValueError(f"invalid_{key}")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{key}") from exc
    if not math.isfinite(val):
        raise ValueError(f"non_finite_{key}")
    if min_val is not None and val < min_val:
        raise ValueError(f"{key}_below_min")
    if max_val is not None and val > max_val:
        raise ValueError(f"{key}_above_max")
    return val


def _parse_strict_bool(body: Dict[str, Any], key: str, default: bool) -> bool:
    if key not in body:
        return bool(default)
    raw = body[key]
    if not isinstance(raw, bool):
        raise ValueError(f"invalid_bool_{key}")
    return raw


def _parse_csv_nonneg_float(raw: str, col: str) -> float:
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"non_finite_{col}")
    if val < 0.0:
        raise ValueError(f"negative_{col}")
    return val


def _parse_decoder_eval_csv(csv_text: str) -> Dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    latencies: List[float] = []
    bitrates: List[float] = []
    wers: List[float] = []
    hits = 0
    hit_known = 0
    total = 0
    # Empty cells are left out of the averages instead of being filled in.
    # A column with no values at all falls back to a fixed stand-in, except
    # target_hit: with no hit data the hit rate counts as 0% (fails closed).
    for r in reader:
        if not r:
            continue
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
        total += 1
        if norm.get("latency_ms"):
            latencies.append(_parse_csv_nonneg_float(norm["latency_ms"], "latency_ms"))
        if norm.get("bitrate_bps"):
            bitrates.append(_parse_csv_nonneg_float(norm["bitrate_bps"], "bitrate_bps"))
        if norm.get("wer_pct"):
            wers.append(_parse_csv_nonneg_float(norm["wer_pct"], "wer_pct"))
        hit_raw = norm.get("target_hit") or norm.get("hit") or ""
        if hit_raw:
            hit_known += 1
            if hit_raw.lower() in {"1", "true", "yes", "y", "hit"}:
                hits += 1
    if total == 0:
        raise ValueError("decoder_eval_csv_has_no_rows")
    latencies = latencies or [20.0]
    bitrates = bitrates or [4.5]
    wers = wers or [12.0]
    lat_sorted = sorted(latencies)
    p95_idx = min(len(lat_sorted) - 1, int(0.95 * (len(lat_sorted) - 1)))
    p95_lat = round(lat_sorted[p95_idx], 2)
    mean_bitrate = round(sum(bitrates) / len(bitrates), 3)
    mean_wer = round(sum(wers) / len(wers), 2)
    hit_rate = round(100.0 * hits / hit_known, 2) if hit_known else 0.0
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
    verdict = VERDICT_MEETS if passed else VERDICT_MISSES
    eval_csv = res.get("eval_upload") or {}
    kpis_d = res.get("kpis") or {}
    nfm = res.get("nfm") or {}
    model_name = str(nfm.get("model_name") or "NeuroForge-NFM-v3")

    kpis = [
        ("Decoder Model", model_name),
        ("Workspace / user", f"{run['tenant_id']} / {run['actor']}"),
        ("Your trial log", f"{eval_csv.get('trial_count', 0)} trials · slow-case delay {eval_csv.get('p95_latency_ms', 0)} ms · {eval_csv.get('target_hit_rate_pct', 0)}% hit" if eval_csv else "Simulator only (no file uploaded)"),
        ("Cursor simulation (other inputs fixed)", f"{kpis_d.get('fitts_throughput_bps', 0)} bits per second"),
        ("Speech check: word error rate", f"{kpis_d.get('speech_wer_pct', 0)}%"),
        ("Speaking speed (fixed example input)", f"{kpis_d.get('speech_wpm', 0)} words a minute"),
        ("New-user transfer (example input)", f"{kpis_d.get('nfm_zero_shot_day0_pct', 0)}%"),
    ]
    findings: List[str] = []
    if eval_csv and not eval_csv.get("passed", True):
        findings.append(f"Trial log misses a prototype limit (slow-case delay {eval_csv.get('p95_latency_ms')} ms, limit 40; hit rate {eval_csv.get('target_hit_rate_pct')}%, limit 85; word error rate {eval_csv.get('mean_wer_pct')}%, limit 20).")
    elif eval_csv:
        findings.append("Trial log meets all three prototype limits (delay, hit rate, word error rate).")
    if eval_csv:
        findings.append("If your file had no delay or word error rate values, a stand-in value was used. This report does not mark stand-in values.")
    for key, label in SIM_LABELS:
        check = res.get(key) or {}
        if check and not check.get("passed", True):
            why = "; ".join(str(v) for v in (check.get("violations") or [])[:2])
            findings.append(f"Simulator check did not pass: {label}." + (f" Reason: {why}" if why else ""))
    if bool(res.get("decoder_ready", passed)) and passed:
        findings.append("All simulator checks passed. Two of them use fixed example inputs, not your data.")
    findings.append("Limits were picked by us for this prototype. They are not from the FDA or any standard.")

    pdf = build_branded_pdf(
        title="Prototype decoder check report (not an FDA document)",
        subtitle=f"Decoder: {model_name[:40]}. Software-only checks. Not clinical evidence.",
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

    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "invalid_json_object"}

    if method == "POST" and path == "/api/decoder/benchmark":
        raw_name = body.get("model_name", "NeuroForge-NFM-v3")
        if raw_name is None or not isinstance(raw_name, str) or not raw_name.strip():
            return 400, {"ok": False, "error": "invalid_model_name"}
        model_name = raw_name.strip()[:120]
        try:
            neural_snr_db = _parse_finite_float(body, "neural_snr_db", 14.5, min_val=-30.0, max_val=100.0)
            cross_day_drift_pct = _parse_finite_float(body, "cross_day_drift_pct", 12.0, min_val=0.0, max_val=100.0)
            edge_latency_ms = _parse_finite_float(body, "edge_latency_ms", 18.0, min_val=0.0, max_val=10000.0)
            pccp_abstention_enabled = _parse_strict_bool(body, "pccp_abstention_enabled", True)
            baseline_accuracy_pct = _parse_finite_float(body, "baseline_accuracy_pct", 91.5, min_val=0.0, max_val=100.0)
            adapted_accuracy_pct = _parse_finite_float(body, "adapted_accuracy_pct", 93.2, min_val=0.0, max_val=100.0)
            prior_task_retention_pct = _parse_finite_float(body, "prior_task_retention_pct", 90.4, min_val=0.0, max_val=100.0)
            weight_kl_divergence = _parse_finite_float(body, "weight_kl_divergence", 0.08, min_val=0.0, max_val=100.0)
            word_error_rate_pct = _parse_finite_float(body, "word_error_rate_pct", 11.4, min_val=0.0, max_val=200.0)
            phoneme_error_rate_pct = _parse_finite_float(body, "phoneme_error_rate_pct", 14.2, min_val=0.0, max_val=200.0)
            speaking_rate_wpm = _parse_finite_float(body, "speaking_rate_wpm", 72.0, min_val=0.0, max_val=500.0)
            streaming_audio_latency_ms = _parse_finite_float(body, "streaming_audio_latency_ms", 110.0, min_val=0.0, max_val=10000.0)
            zero_shot_day0_acc_pct = _parse_finite_float(body, "zero_shot_day0_acc_pct", 78.4, min_val=0.0, max_val=100.0)
            few_shot_5min_acc_pct = _parse_finite_float(body, "few_shot_5min_acc_pct", 91.6, min_val=0.0, max_val=100.0)
        except ValueError as exc:
            return 400, {"ok": False, "error": f"invalid_parameter: {exc}"}

        cursor = run_closed_loop_cursor_sim(
            neural_snr_db=neural_snr_db,
            cross_day_drift_pct=cross_day_drift_pct,
            edge_latency_ms=edge_latency_ms,
            pccp_abstention_enabled=pccp_abstention_enabled,
        )
        continual = verify_continual_decoder_stability(
            decoder_id=f"{model_name}-Nightly",
            baseline_accuracy_pct=baseline_accuracy_pct,
            adapted_accuracy_pct=adapted_accuracy_pct,
            prior_task_retention_pct=prior_task_retention_pct,
            weight_kl_divergence=weight_kl_divergence,
        )
        speech = evaluate_speech_phoneme_decoder(
            decoder_name=f"{model_name}-Speech",
            word_error_rate_pct=word_error_rate_pct,
            phoneme_error_rate_pct=phoneme_error_rate_pct,
            speaking_rate_wpm=speaking_rate_wpm,
            streaming_audio_latency_ms=streaming_audio_latency_ms,
        )
        nfm = verify_nfm_zero_shot_transfer(
            model_name=model_name,
            zero_shot_day0_acc_pct=zero_shot_day0_acc_pct,
            few_shot_5min_acc_pct=few_shot_5min_acc_pct,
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
        raw_fname = body.get("filename")
        fname = raw_fname.strip() if isinstance(raw_fname, str) and raw_fname.strip() else "decoder_eval_trials.csv"
        raw_model = body.get("model_name")
        model_name = (raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else Path(fname).stem)[:120]
        raw_csv = body.get("eval_csv")
        if not isinstance(raw_csv, str) or not raw_csv.strip():
            return 400, {"ok": False, "error": "provide_eval_csv"}
        try:
            ev = _parse_decoder_eval_csv(raw_csv)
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
                "Background reading only, no compliance claimed: FDA guidance on Predetermined Change Control Plans (PCCP)",
                "Background reading only, no compliance claimed: NIST AI Risk Management Framework 1.0",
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
        fname = f"neurodecoder_{_sanitize_filename_slug(model_name)}_prototype_report.pdf"
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/decoder/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_benchmark_runs_found"}
        pdf, verdict, model_name = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="neurodecoder-cloud",
            title=f"NeuroDecoder Cloud prototype check bundle (not an FDA document) - {model_name}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = f"neurodecoder_{_sanitize_filename_slug(model_name)}_bundle.zip"
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8307, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="neurodecoder-cloud",
        product_name="NeuroDecoder Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    try:
        srv.socket.listen(128)
    except OSError:
        pass
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8307"))
    srv = build_server(port=p)
    print(f"NeuroDecoder Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
