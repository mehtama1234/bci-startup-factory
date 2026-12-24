"""Standalone Product #2: SignalQC Cloud (studio prototype) - EEG CSV/EDF channel check with PDF/ZIP report. Not a medical device."""
from __future__ import annotations

import base64
import csv
import io
import math
import os
import re
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_bids_drift_cal import simulate_bids_nwb_drift_calibration
from packages.bci_pharma_companion_biomarker import audit_pharma_biomarker_cdx
from packages.bci_storage import SQLiteProjectStore
from products._report_export import build_branded_pdf, build_signed_dossier_zip
from products._shared_saas import build_standalone_product_server

# Example prices only (not live). Planned features are marked "not built yet".
PRICING = [
    {"id": "signalqc_lab", "name": "Lab (example price, not live)", "price_usd_mo": 799, "seats": 10, "features": ["CSV, TSV or EDF file check for flat, overloaded and mains-hum channels", "PDF or ZIP report", "Planned: drift check between sessions. Not built yet."]},
    {"id": "signalqc_pharma", "name": "Clinical trial (example price, not live)", "price_usd_mo": 2999, "seats": 50, "features": ["Planned: checks across many sites. Not built yet.", "Planned: audit trail. Not built yet.", "Planned: biomarker reliability check. Not built yet."]},
]

CHARTER = "Prototype. Not FDA cleared. Not for patient care. Checks channels for flat, overloaded and mains-hum signals only. A trained reviewer must check every recording."

# One flat limit for CSV and EDF: a channel whose typical size (RMS) is below this many microvolts barely moves.
FLAT_RMS_UV = 0.05
SATURATED_UV = 5000.0
LINE_NOISE_RATIO = 0.45
SIMULATED_NOTE = "The drift and biomarker checks are simulated with fixed example numbers. They were not run on your file. Not built yet."


def _safe_export_filename(prefix: str, ds_name: str, suffix: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "_", str(ds_name).lower()).strip("_")
    cleaned = cleaned[:64] or "recording"
    return f"{prefix}_{cleaned}_{suffix}"


def _parse_finite_float(
    body: Dict[str, Any],
    key: str,
    default: float,
    *,
    min_val: float = 0.0,
    max_val: float | None = None,
) -> float:
    raw = body.get(key, default)
    if isinstance(raw, bool) or raw is None or isinstance(raw, (list, dict)):
        raise ValueError(f"invalid_{key}_type")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{key}_number") from exc
    if not math.isfinite(val):
        raise ValueError(f"invalid_{key}_non_finite")
    if val < min_val or (max_val is not None and val > max_val):
        raise ValueError(f"invalid_{key}_out_of_range")
    return val


def _analyze_recording_csv(csv_text: str) -> Dict[str, Any]:
    if not isinstance(csv_text, str) or not csv_text.strip():
        raise ValueError("csv_requires_header_and_samples")
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = [r for r in reader if r]
    if len(rows) < 3:
        raise ValueError("csv_requires_header_and_samples")
    headers = [h.strip() for h in rows[0]]
    # Drop time column if first column is named time/t/timestamp
    start_col = 1 if headers[0].lower() in ("time", "t", "timestamp", "time_s", "sample") else 0
    ch_names = headers[start_col:]
    if not ch_names:
        raise ValueError("no_signal_channels_found")

    cols: List[List[float]] = [[] for _ in ch_names]
    skipped: List[int] = [0 for _ in ch_names]
    for row in rows[1:]:
        if len(row) < start_col + len(ch_names):
            continue
        for idx in range(len(ch_names)):
            try:
                val = float(row[start_col + idx])
            except ValueError:
                skipped[idx] += 1
                continue
            if not math.isfinite(val):
                skipped[idx] += 1
                continue
            cols[idx].append(val)

    ch_stats: List[Dict[str, Any]] = []
    flatline_channels = 0
    saturated_channels = 0
    bad_channels = 0
    for name, vals, n_skip in zip(ch_names, cols, skipped):
        if not vals:
            flatline_channels += 1
            bad_channels += 1
            ch_stats.append({"channel": name, "samples": 0, "rms_uv": 0.0, "dc_offset_uv": 0.0, "flatline": True, "saturated": False, "no_numbers": True, "non_numeric_skipped": n_skip})
            continue
        mean_v = sum(vals) / len(vals)
        var_v = sum((v - mean_v) ** 2 for v in vals) / max(1, len(vals))
        rms = math.sqrt(var_v)
        peak = max(abs(v) for v in vals)
        if not (math.isfinite(mean_v) and math.isfinite(rms) and math.isfinite(peak)):
            flatline_channels += 1
            bad_channels += 1
            ch_stats.append({"channel": name, "samples": len(vals), "rms_uv": 0.0, "dc_offset_uv": 0.0, "flatline": True, "saturated": True, "no_numbers": False, "non_numeric_skipped": n_skip})
            continue
        is_flat = rms < FLAT_RMS_UV
        is_sat = peak > SATURATED_UV
        if is_flat:
            flatline_channels += 1
        if is_sat:
            saturated_channels += 1
        if is_flat or is_sat:
            bad_channels += 1
        ch_stats.append({"channel": name, "samples": len(vals), "rms_uv": round(rms, 3), "dc_offset_uv": round(mean_v, 3), "flatline": is_flat, "saturated": is_sat, "non_numeric_skipped": n_skip})

    usable_pct = round(100.0 * (len(ch_names) - bad_channels) / max(1, len(ch_names)), 1)
    usable_pct = max(0.0, min(100.0, usable_pct))
    return {
        "format": "CSV_MULTICHANNEL_EEG",
        "channel_count": len(ch_names),
        "samples_per_channel": max((c["samples"] for c in ch_stats), default=0),
        "flatline_channels": flatline_channels,
        "saturated_channels": saturated_channels,
        "usable_channels_pct": usable_pct,
        "passed": usable_pct >= 85.0,
        "channels": ch_stats[:16],
    }


def _goertzel_power(samples: List[float], target_hz: float, fs_hz: float) -> float:
    """Pure-Python Goertzel DFT power at target_hz (for 50/60 Hz powerline noise QC)."""
    n = len(samples)
    if n < 8 or fs_hz <= 0 or target_hz >= fs_hz / 2.0:
        return 0.0
    k = int(round(0.5 + (n * target_hz) / fs_hz))
    w = (2.0 * math.pi * k) / n
    coeff = 2.0 * math.cos(w)
    s0 = s1 = s2 = 0.0
    for x in samples:
        s0 = x + coeff * s1 - s2
        s2, s1 = s1, s0
    return max(0.0, s1 * s1 + s2 * s2 - coeff * s1 * s2) / (n * n)


def _analyze_edf_header_b64(edf_b64: str) -> Dict[str, Any]:
    if not isinstance(edf_b64, str) or not edf_b64.strip():
        raise ValueError("edf_base64_required")
    raw = base64.b64decode(edf_b64.strip(), validate=True)
    if len(raw) < 256:
        raise ValueError("edf_header_too_short_min_256_bytes")
    version = raw[0:8].decode("ascii", "replace").strip()
    patient = raw[8:88].decode("ascii", "replace").strip()
    header_bytes = int(raw[184:192].decode("ascii", "replace").strip() or "256")
    num_records = int(raw[236:244].decode("ascii", "replace").strip() or "0")
    rec_duration_s = float(raw[244:252].decode("ascii", "replace").strip() or "1.0")
    num_signals = int(raw[252:256].decode("ascii", "replace").strip() or "0")

    if header_bytes < 256:
        raise ValueError("invalid_edf_header_bytes")
    if num_records < 0:
        raise ValueError("invalid_edf_num_records")
    if num_signals < 0 or num_signals > 1024:
        raise ValueError("invalid_edf_num_signals")
    if not math.isfinite(rec_duration_s) or rec_duration_s <= 0.0:
        raise ValueError("invalid_edf_record_duration")

    base_res: Dict[str, Any] = {
        "format": "EDF_BINARY_HEADER",
        "edf_version": version,
        "patient_id_masked": patient[:24] if patient else "ANONYMIZED",
        "channel_count": num_signals,
        "data_records": num_records,
        "record_duration_s": rec_duration_s,
        "usable_channels_pct": 100.0 if num_signals > 0 else 0.0,
        "passed": version == "0" and num_signals > 0,
        # Only the header was read: no channel signal was checked. The page shows "Not checked".
        "signals_checked": False,
    }

    # Full 16-bit binary EDF signal + ADC sample decoding when full EDF payload is provided
    sig_hdr_end = 256 + 256 * num_signals
    if num_signals > 0 and num_records > 0 and len(raw) >= max(header_bytes, sig_hdr_end):
        off = 256
        labels = [raw[off + i * 16 : off + (i + 1) * 16].decode("ascii", "replace").strip() or f"CH{i+1}" for i in range(num_signals)]
        off += 16 * num_signals + 80 * num_signals + 8 * num_signals
        phys_min = [float(raw[off + i * 8 : off + (i + 1) * 8].decode("ascii", "replace").strip() or "-500") for i in range(num_signals)]
        off += 8 * num_signals
        phys_max = [float(raw[off + i * 8 : off + (i + 1) * 8].decode("ascii", "replace").strip() or "500") for i in range(num_signals)]
        off += 8 * num_signals
        dig_min = [float(raw[off + i * 8 : off + (i + 1) * 8].decode("ascii", "replace").strip() or "-32768") for i in range(num_signals)]
        off += 8 * num_signals
        dig_max = [float(raw[off + i * 8 : off + (i + 1) * 8].decode("ascii", "replace").strip() or "32767") for i in range(num_signals)]
        off += 8 * num_signals + 80 * num_signals
        nsamp = [int(raw[off + i * 8 : off + (i + 1) * 8].decode("ascii", "replace").strip() or "0") for i in range(num_signals)]

        for ci in range(num_signals):
            if not (math.isfinite(phys_min[ci]) and math.isfinite(phys_max[ci]) and math.isfinite(dig_min[ci]) and math.isfinite(dig_max[ci])):
                raise ValueError("invalid_edf_channel_calibration_non_finite")
            if dig_max[ci] <= dig_min[ci] or phys_max[ci] < phys_min[ci]:
                raise ValueError("invalid_edf_channel_calibration_range")
            if nsamp[ci] < 0:
                raise ValueError("invalid_edf_channel_samples")

        rec_samples_total = sum(nsamp)
        data_offset = max(header_bytes, sig_hdr_end)
        if rec_samples_total > 0 and len(raw) >= data_offset + rec_samples_total * 2:
            per_ch: List[List[float]] = [[] for _ in range(num_signals)]
            pos = data_offset
            max_recs = min(num_records, 4)
            for _ in range(max_recs):
                if pos + rec_samples_total * 2 > len(raw):
                    break
                for ci in range(num_signals):
                    n = nsamp[ci]
                    if n <= 0:
                        continue
                    digs = struct.unpack_from(f"<{n}h", raw, pos)
                    pos += n * 2
                    d_span = max(1.0, dig_max[ci] - dig_min[ci])
                    p_span = phys_max[ci] - phys_min[ci]
                    per_ch[ci].extend(((d - dig_min[ci]) * p_span / d_span) + phys_min[ci] for d in digs)

            ch_stats: List[Dict[str, Any]] = []
            bad_ch = 0
            for ci, vals in enumerate(per_ch):
                if not vals:
                    bad_ch += 1
                    continue
                mean_v = sum(vals) / len(vals)
                var_v = sum((v - mean_v) ** 2 for v in vals) / len(vals)
                rms = math.sqrt(var_v)
                peak = max(abs(v) for v in vals)
                fs = (nsamp[ci] / rec_duration_s) if rec_duration_s > 0 else 256.0
                centred = [v - mean_v for v in vals]
                p60 = _goertzel_power(centred, 60.0, fs)
                p50 = _goertzel_power(centred, 50.0, fs)
                line_ratio = round(p60 / max(1e-6, var_v), 3) if var_v > 1e-6 else 0.0
                line50_ratio = round(p50 / max(1e-6, var_v), 3) if var_v > 1e-6 else 0.0
                is_flat = rms < FLAT_RMS_UV
                is_sat = peak > SATURATED_UV
                is_noisy = max(line_ratio, line50_ratio) > LINE_NOISE_RATIO
                if is_flat or is_sat or is_noisy:
                    bad_ch += 1
                ch_stats.append({
                    "channel": labels[ci],
                    "samples": len(vals),
                    "fs_hz": round(fs, 1),
                    "rms_uv": round(rms, 3),
                    "dc_offset_uv": round(mean_v, 3),
                    "line60_ratio": line_ratio,
                    "line50_ratio": line50_ratio,
                    "flatline": is_flat,
                    "saturated": is_sat,
                    "line_noise_flag": is_noisy,
                })
            usable_pct = round(100.0 * (num_signals - bad_ch) / num_signals, 1)
            base_res.update({
                "format": "EDF_FULL_16BIT_ADC",
                "decoded_samples_per_channel": max((c["samples"] for c in ch_stats), default=0),
                "usable_channels_pct": max(0.0, usable_pct),
                "passed": version == "0" and usable_pct >= 85.0,
                "signals_checked": True,
                "channels": ch_stats[:16],
            })

    return base_res


def _problem_list(rec_qc: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for c in rec_qc.get("channels") or []:
        p = []
        if c.get("no_numbers"):
            p.append("no numbers found")
        elif c.get("flatline"):
            p.append("flat")
        if c.get("saturated"):
            p.append("overloaded")
        if c.get("line_noise_flag"):
            p.append("mains hum")
        if p:
            out.append(f"{c.get('channel')} ({', '.join(p)})")
    return out


def _hidden_channels_note(n_hidden: int, n_shown: int) -> str:
    """Plain words for channels counted in the percentage but not listed."""
    many = n_hidden != 1
    if n_shown < 16:
        # Up to 16 channels are listed, so any missing ones had no data to check.
        return f"{n_hidden} channel{'s' if many else ''} had no data, so {'they count' if many else 'it counts'} as {'problem channels' if many else 'a problem channel'}. {'They are' if many else 'It is'} not listed."
    return f"{n_hidden} more channel{'s' if many else ''} {'are' if many else 'is'} counted in the percentage but not listed. Only the first 16 channels are listed. Channels with no data are not listed either."


def _build_pdf_for_run(run: Dict[str, Any]) -> Tuple[bytes, str, str]:
    res = run["result"]
    passed = bool(run["passed"])
    rec_qc = res.get("recording_qc") or {}
    drift = res.get("drift") or {}
    cdx = res.get("cdx") or {}
    ds_name = str(drift.get("dataset_name") or cdx.get("assay_name") or "EEG Recording")
    header_only = rec_qc.get("format") == "EDF_BINARY_HEADER"

    if not rec_qc:
        verdict = "Needs review (no recording was checked)"
    elif header_only:
        verdict = "Not checked (only the file header was read)"
    elif rec_qc.get("passed"):
        verdict = "Passed this prototype check"
    else:
        verdict = "Needs review"
    problems = _problem_list(rec_qc) if rec_qc else []

    if rec_qc and header_only:
        rec_line = f"EDF header only, {rec_qc.get('channel_count', 0)} channels, none checked"
    elif rec_qc:
        rec_line = f"{rec_qc.get('usable_channels_pct', 0)}% of {rec_qc.get('channel_count', 0)} channels usable"
    else:
        rec_line = "No file uploaded"
    # Short problem row for the summary box. If the list is too long, say how many more there are.
    if rec_qc and not header_only:
        if not problems:
            prob_row = "None found"
        else:
            # The PDF box holds 46 characters, so end a long list with a clear count.
            prob_row = ", ".join(problems)
            if len(prob_row) > 46:
                shown: List[str] = []
                for i, item in enumerate(problems):
                    tail = f" +{len(problems) - i - 1} more, see Findings"
                    if len(", ".join(shown + [item]) + tail) > 46:
                        break
                    shown.append(item)
                left = len(problems) - len(shown)
                prob_row = (", ".join(shown) + f" +{left} more, see Findings") if shown else f"{left} channels, full list in Findings"
    else:
        prob_row = "Not checked"
    kpis = [
        ("Recording", ds_name),
        ("Channel check (run on your file)", rec_line),
        ("Problem channels", prob_row),
        ("Drift check (not built yet)", "Simulated, not run on your file"),
        ("Biomarker check (not built yet)", "Simulated, not run on your file"),
        ("Workspace / user", f"{run['tenant_id']} / {run['actor']}"),
    ]
    findings: List[str] = ["Prototype. Not FDA cleared. Not for patient care."]
    if header_only:
        findings.append("We could only read the file's header, so no channels were checked. The file may be cut short. Try exporting it again.")
    elif rec_qc and not rec_qc.get("passed", True) and rec_qc.get("format") == "EDF_FULL_16BIT_ADC" and str(rec_qc.get("edf_version")) != "0" and float(rec_qc.get("usable_channels_pct") or 0) >= 85.0:
        findings.append("The file's header does not say EDF version 0, so it may not be a standard EDF file. Export it again as plain EDF (EDF version 0), not EDF+ or BDF.")
    elif rec_qc and not rec_qc.get("passed", True):
        findings.append(f"Only {rec_qc.get('usable_channels_pct')}% of channels look usable. The pass mark is 85%.")
    elif rec_qc:
        findings.append(f"{rec_qc.get('usable_channels_pct')}% of channels show no flat, overloaded or mains-hum problem.")
    else:
        findings.append("No recording was uploaded, so no channels were checked.")
    n_all = int(rec_qc.get("channel_count") or 0) if rec_qc and not header_only else 0
    n_shown = len(rec_qc.get("channels") or []) if rec_qc else 0
    n_hidden = max(0, n_all - n_shown)
    if problems:
        # Each finding prints on at most two lines, so split a long list into parts.
        lead = "Problem channels in the list: " if n_hidden else "Problem channels: "
        part: List[str] = []
        for item in problems:
            if part and len(lead + ", ".join(part + [item])) > 150:
                findings.append(lead + ", ".join(part) + ".")
                lead, part = "More problem channels: ", []
            part.append(item)
        findings.append(lead + ", ".join(part) + ".")
    if n_hidden:
        findings.append(_hidden_channels_note(n_hidden, n_shown))
    findings.append(SIMULATED_NOTE)

    pdf = build_branded_pdf(
        title=f"SignalQC Cloud (prototype) EEG check: {ds_name}",
        subtitle="Studio prototype - not a medical device. Checks for flat, overloaded and mains-hum channels.",
        verdict=verdict,
        receipt_sha256=run["receipt_sha256"],
        kpi_rows=kpis,
        findings=findings,
        charter_note=CHARTER,
    )
    return pdf, verdict, ds_name


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and not isinstance(body, dict):
        return 400, {"ok": False, "error": "json_body_must_be_object"}

    if method == "POST" and path == "/api/qc/analyze":
        ds_raw = body.get("dataset_name", "sub-01_ses-day90_task-motor_ieeg")
        if ds_raw is None or isinstance(ds_raw, (bool, list, dict)):
            return 400, {"ok": False, "error": "invalid_dataset_name"}
        ds_name = str(ds_raw).strip() or "sub-01_ses-day90_task-motor_ieeg"
        try:
            rot_deg = _parse_finite_float(body, "manifold_rotation_deg", 28.0, min_val=0.0, max_val=360.0)
            recal_min = _parse_finite_float(body, "recalibration_minutes", 1.8, min_val=0.0, max_val=1440.0)
            icc_val = _parse_finite_float(body, "test_retest_icc", 0.88, min_val=0.0, max_val=1.0)
            cv_pct = _parse_finite_float(body, "cross_site_cv_pct", 4.6, min_val=0.0, max_val=1000.0)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}
        drift = simulate_bids_nwb_drift_calibration(
            dataset_name=ds_name,
            manifold_rotation_deg=rot_deg,
            recalibration_minutes=recal_min,
        )
        cdx = audit_pharma_biomarker_cdx(
            assay_name=ds_name,
            test_retest_icc=icc_val,
            cross_site_cv_pct=cv_pct,
        )
        proj = store.create_project(tid, actor, ds_name, "eeg_ieeg", "Clinical Trial QC", 64)
        rec = store.record_run(tid, proj["project_id"], actor, "signalqc_analyze", body, {"passed": drift["passed"] and cdx["passed"], "drift": drift, "cdx": cdx})
        store.record_usage(tid, actor, "signalqc_analyze", 1)
        return 200, {"ok": True, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"], "all_passed": drift["passed"] and cdx["passed"], "bids_drift": drift, "pharma_cdx": cdx}

    if method == "POST" and path == "/api/qc/upload-recording":
        ds_name = str(body.get("filename") or body.get("dataset_name") or "uploaded_eeg_session.csv")
        edf_val = body.get("edf_base64")
        csv_val = body.get("csv_text")
        try:
            if edf_val is not None:
                if not isinstance(edf_val, str) or not edf_val.strip():
                    return 400, {"ok": False, "error": "invalid_edf_base64"}
                rec_qc = _analyze_edf_header_b64(edf_val)
            elif csv_val is not None:
                if not isinstance(csv_val, str) or not csv_val.strip():
                    return 400, {"ok": False, "error": "provide_csv_text_or_edf_base64"}
                rec_qc = _analyze_recording_csv(csv_val)
            else:
                return 400, {"ok": False, "error": "provide_csv_text_or_edf_base64"}
        except Exception as exc:
            return 400, {"ok": False, "error": f"recording_parse_failed: {exc}"}

        drift = simulate_bids_nwb_drift_calibration(dataset_name=ds_name)
        cdx = audit_pharma_biomarker_cdx(assay_name=ds_name)
        all_ok = bool(rec_qc["passed"] and drift["passed"] and cdx["passed"])
        proj = store.create_project(tid, actor, ds_name, "eeg_upload", "Uploaded Recording QC", int(rec_qc.get("channel_count", 8)))
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "signalqc_recording_upload",
            {"filename": ds_name, "format": rec_qc["format"]},
            {"passed": all_ok, "recording_qc": rec_qc, "drift": drift, "cdx": cdx, "simulated_checks_note": SIMULATED_NOTE, "disclaimer": "Prototype. Not FDA cleared. Not for patient care."},
        )
        store.record_usage(tid, actor, "signalqc_upload", 1)
        return 200, {
            "ok": True,
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "all_passed": all_ok,
            "recording_qc": rec_qc,
            "bids_drift": drift,
            "pharma_cdx": cdx,
        }

    if method == "GET" and path == "/api/qc/export.pdf":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_qc_runs_to_export"}
        pdf, _verdict, ds_name = _build_pdf_for_run(run)
        fname = _safe_export_filename("signalqc", ds_name, "report.pdf")
        return 200, {"_binary": pdf, "_content_type": "application/pdf", "_filename": fname}

    if method == "GET" and path == "/api/qc/export.zip":
        run = store.latest_tenant_run(tid)
        if not run:
            return 404, {"ok": False, "error": "no_qc_runs_to_export"}
        pdf, verdict, ds_name = _build_pdf_for_run(run)
        zbytes = build_signed_dossier_zip(
            product_slug="signalqc-cloud",
            title=f"SignalQC Cloud (prototype) report bundle - {ds_name}",
            verdict=verdict,
            receipt_sha256=run["receipt_sha256"],
            audit_payload=run["result"],
            pdf_bytes=pdf,
            charter_note=CHARTER,
        )
        fname = _safe_export_filename("signalqc", ds_name, "dossier.zip")
        return 200, {"_binary": zbytes, "_content_type": "application/zip", "_filename": fname}

    return None


def build_server(host: str = "0.0.0.0", port: int = 8302, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="signalqc-cloud",
        product_name="SignalQC Cloud",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8302"))
    srv = build_server(port=p)
    print(f"SignalQC Cloud live on http://127.0.0.1:{p}/")
    srv.serve_forever()
