"""IDE-Pilot QMS — NeuroForge OS BCI Startup Server (cmos_afe)."""
from __future__ import annotations

import json
import math
import os
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

APP_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = APP_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.kernel import (
    AuditLedger,
    FactoryAppServer,
    HitlQueue,
    MeteringTracker,
    PolicyGate,
    PolicyRule,
    RawResponse,
    ShadowDiffEngine,
    json_response,
)
from packages.bci_physics import (
    evaluate_biohybrid_construct,
    evaluate_ecog_surface_array,
    evaluate_implant_bioheat,
    evaluate_neural_afe,
    evaluate_retinal_pv_implant,
    evaluate_stimulation_safety,
    evaluate_td_fnirs_dtof,
    evaluate_tfus_protocol,
)
from packages.bci_signals import evaluate_signal_qc, ingest_neural_csv, profile_edge_latency, simulate_neural_epoch, validate_neural_manifest
from packages.bci_decoders import NFM_CATALOG, evaluate_pccp_decoder_update
from packages.bci_regulatory import build_dhf_readiness_report, create_signed_dataroom_zip, create_signed_receipt_zip, generate_qsub_and_sap
from packages.bci_benchmarks import run_modality_benchmark
from packages.bci_economics import model_bci_unit_economics
from packages.bci_ip import analyze_bci_ip_fto
from packages.bci_supply_chain import plan_bci_supply_chain
from packages.bci_security import audit_fda_524b_cybersecurity
from packages.bci_talent import plan_bci_hiring_and_org
from packages.bci_hardware import export_hardware_bridge_config
from packages.bci_clinical import simulate_efs_clinical_trial
from packages.bci_ethics import audit_neurorights_and_ethics
from packages.bci_optimizer import optimize_bci_design_pareto

DEFAULT_PORT = 8208
STARTUP_META: Dict[str, Any] = {
    "slug": 'ide-pilot-qms',
    "name": 'IDE-Pilot QMS',
    "modality": 'cmos_afe',
    "device_class": 'Cross-Modality Regulatory & Preclinical OS (21 CFR 812/820)',
    "indication": 'End-to-end FDA Q-Sub, 21 CFR 812 IDE, ISO 10993/14708-3, and IEC 62304 Class C automation for BCI startups',
    "nfm_id": 'NeuroFlow-FM',
    "standards": ['FDA_21CFR812_IDE', 'ISO_14708_3', 'ISO_10993_1', 'IEC_62304_CLASS_C'],
    "completed_dhf_artifacts": ['q_sub_pre_sub_minutes', 'report_of_prior_investigations_812_27', 'investigational_plan_812_25', 'irb_informed_consent_21cfr50', 'clinical_sap_primary_endpoints', 'pennes_bioheat_thermal_rise_under_2c', 'biological_evaluation_plan_bep', 'software_architecture_and_soup_bom', 'hazard_analysis_iso_14971', 'unit_integration_vv_traceability', 'pccp_adaptive_decoder_envelope', 'cybersecurity_sbom_threat_model'],
    "default_physics_params": {'channels': 512, 'bandwidth_hz': 5000.0, 'supply_v': 1.0, 'bias_current_ua': 1.6, 'housing_surface_area_cm2': 5.0},
}


def _parse_finite_float(
    val: Any,
    name: str,
    *,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
    strict_min: bool = False,
) -> float:
    if isinstance(val, bool) or val is None:
        raise ValueError(f"Parameter '{name}' must be a finite number, not {type(val).__name__}")
    if isinstance(val, (list, dict, tuple, set)):
        raise ValueError(f"Parameter '{name}' must be a finite number, not {type(val).__name__}")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Parameter '{name}' must be a finite number") from exc
    if not math.isfinite(num):
        raise ValueError(f"Parameter '{name}' must be finite (got {val!r})")
    if min_val is not None:
        if strict_min and num <= min_val:
            raise ValueError(f"Parameter '{name}' must be > {min_val} (got {num})")
        if not strict_min and num < min_val:
            raise ValueError(f"Parameter '{name}' must be >= {min_val} (got {num})")
    if max_val is not None and num > max_val:
        raise ValueError(f"Parameter '{name}' must be <= {max_val} (got {num})")
    return num


def _parse_int(
    val: Any,
    name: str,
    *,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
) -> int:
    if isinstance(val, bool) or val is None:
        raise ValueError(f"Parameter '{name}' must be an integer, not {type(val).__name__}")
    if isinstance(val, float):
        if not math.isfinite(val) or not val.is_integer():
            raise ValueError(f"Parameter '{name}' must be a finite integer (got {val!r})")
        num = int(val)
    elif isinstance(val, int):
        num = val
    elif isinstance(val, str):
        s = val.strip()
        try:
            fval = float(s)
        except ValueError as exc:
            raise ValueError(f"Parameter '{name}' must be an integer") from exc
        if not math.isfinite(fval) or not fval.is_integer():
            raise ValueError(f"Parameter '{name}' must be an integer (got {val!r})")
        num = int(fval)
    else:
        raise ValueError(f"Parameter '{name}' must be an integer, not {type(val).__name__}")
    if min_val is not None and num < min_val:
        raise ValueError(f"Parameter '{name}' must be >= {min_val} (got {num})")
    if max_val is not None and num > max_val:
        raise ValueError(f"Parameter '{name}' must be <= {max_val} (got {num})")
    return num


def _parse_bool(val: Any, name: str) -> bool:
    if not isinstance(val, bool):
        raise ValueError(f"Parameter '{name}' must be a boolean, not {type(val).__name__}")
    return val


def _assert_finite_result(res: Dict[str, Any]) -> Dict[str, Any]:
    """Fail-closed guard: if any numeric field in a physics output is non-finite, force safe=False."""
    non_finite = []
    for k, v in res.items():
        if isinstance(v, float) and not math.isfinite(v):
            non_finite.append(k)
    if non_finite:
        res["safe"] = False
        reasons = list(res.get("reasons", []))
        reasons.append(f"Non-finite biophysical output detected in fields: {', '.join(non_finite)}")
        res["reasons"] = reasons
    return res


def run_modality_physics(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(params, dict):
        raise ValueError("Physics parameters must be a JSON object")
    mod = str(modality).lower()
    if mod == "intracortical":
        stim = evaluate_stimulation_safety(
            current_ua=_parse_finite_float(params.get("current_ua", 35.0), "current_ua", min_val=0.0, strict_min=True),
            pulse_width_us=_parse_finite_float(params.get("pulse_width_us", 200.0), "pulse_width_us", min_val=0.0, strict_min=True),
            electrode_area_um2=_parse_finite_float(params.get("electrode_area_um2", 1200.0), "electrode_area_um2", min_val=0.0, strict_min=True),
            material=str(params.get("material", "SIROF")),
            biphasic_balanced=_parse_bool(params.get("biphasic_balanced", True), "biphasic_balanced"),
        )
        heat = evaluate_implant_bioheat(
            asic_power_mw=_parse_finite_float(params.get("asic_power_mw", 22.0), "asic_power_mw", min_val=0.0),
            rf_wireless_loss_mw=_parse_finite_float(params.get("rf_wireless_loss_mw", 8.0), "rf_wireless_loss_mw", min_val=0.0),
            housing_surface_area_cm2=_parse_finite_float(params.get("housing_surface_area_cm2", 4.5), "housing_surface_area_cm2", min_val=0.0, strict_min=True),
        )
        return _assert_finite_result({
            "safe": bool(stim.safe and heat.safe),
            "modality": mod,
            "evidence_tier": "in-silico (Shannon stim + Pennes bioheat coupled gate)",
            "stimulation": stim.to_dict(),
            "bioheat": heat.to_dict(),
            "reasons": stim.reasons + heat.reasons,
        })
    if mod == "tfus":
        res = evaluate_tfus_protocol(
            frequency_mhz=_parse_finite_float(params.get("frequency_mhz", 0.5), "frequency_mhz", min_val=0.0, strict_min=True),
            free_field_pnp_mpa=_parse_finite_float(params.get("free_field_pnp_mpa", 1.2), "free_field_pnp_mpa", min_val=0.0, strict_min=True),
            duty_cycle_pct=_parse_finite_float(params.get("duty_cycle_pct", 10.0), "duty_cycle_pct", min_val=0.0, max_val=100.0),
            skull_thickness_mm=_parse_finite_float(params.get("skull_thickness_mm", 6.5), "skull_thickness_mm", min_val=0.0, strict_min=True),
            pulse_duration_s=_parse_finite_float(params.get("pulse_duration_s", 0.5), "pulse_duration_s", min_val=0.0, strict_min=True),
        )
        return _assert_finite_result(res.to_dict())
    if mod == "td-fnirs":
        res = evaluate_td_fnirs_dtof(
            rho_mm=_parse_finite_float(params.get("rho_mm", 30.0), "rho_mm", min_val=0.0, strict_min=True),
            mu_a_mm_inv=_parse_finite_float(params.get("mu_a_mm_inv", 0.015), "mu_a_mm_inv", min_val=0.0, strict_min=True),
            mu_sp_mm_inv=_parse_finite_float(params.get("mu_sp_mm_inv", 1.0), "mu_sp_mm_inv", min_val=0.0, strict_min=True),
            delta_od_690=_parse_finite_float(params.get("delta_od_690", 0.04), "delta_od_690"),
            delta_od_850=_parse_finite_float(params.get("delta_od_850", 0.06), "delta_od_850"),
            laser_power_mw_cm2=_parse_finite_float(params.get("laser_power_mw_cm2", 120.0), "laser_power_mw_cm2", min_val=0.0),
        )
        return _assert_finite_result(res.to_dict())
    if mod == "ecog":
        res = evaluate_ecog_surface_array(
            film_thickness_um=_parse_finite_float(params.get("film_thickness_um", 12.0), "film_thickness_um", min_val=0.0, strict_min=True),
            electrode_diameter_um=_parse_finite_float(params.get("electrode_diameter_um", 50.0), "electrode_diameter_um", min_val=0.0, strict_min=True),
            site_pitch_um=_parse_finite_float(params.get("site_pitch_um", 400.0), "site_pitch_um", min_val=0.0, strict_min=True),
        )
        return _assert_finite_result(res.to_dict())
    if mod == "retinal":
        res = evaluate_retinal_pv_implant(
            nir_irradiance_mw_mm2=_parse_finite_float(params.get("nir_irradiance_mw_mm2", 3.5), "nir_irradiance_mw_mm2", min_val=0.0, strict_min=True),
            duty_cycle_pct=_parse_finite_float(params.get("duty_cycle_pct", 15.0), "duty_cycle_pct", min_val=0.0, max_val=100.0),
            pulse_width_ms=_parse_finite_float(params.get("pulse_width_ms", 4.0), "pulse_width_ms", min_val=0.0, strict_min=True),
            pixel_pitch_um=_parse_finite_float(params.get("pixel_pitch_um", 100.0), "pixel_pitch_um", min_val=0.0, strict_min=True),
        )
        return _assert_finite_result(res.to_dict())
    if mod == "biohybrid":
        res = evaluate_biohybrid_construct(
            dna_sequence=str(params.get("dna_sequence", "ATGGCTAGCAAAGGTGAAGAACTGTTCACC")),
            mutation_ddg_kcal_mol=_parse_finite_float(params.get("mutation_ddg_kcal_mol", -0.6), "mutation_ddg_kcal_mol"),
            target_ultrasound_pressure_kpa=_parse_finite_float(params.get("target_ultrasound_pressure_kpa", 320.0), "target_ultrasound_pressure_kpa", min_val=0.0, strict_min=True),
            gv_collapse_threshold_kpa=_parse_finite_float(params.get("gv_collapse_threshold_kpa", 550.0), "gv_collapse_threshold_kpa", min_val=0.0, strict_min=True),
        )
        return _assert_finite_result(res.to_dict())
    res = evaluate_neural_afe(
        channels=_parse_int(params.get("channels", 1024), "channels", min_val=1, max_val=1_000_000),
        bandwidth_hz=_parse_finite_float(params.get("bandwidth_hz", 7500.0), "bandwidth_hz", min_val=0.0, strict_min=True, max_val=1e9),
        supply_v=_parse_finite_float(params.get("supply_v", 1.0), "supply_v", min_val=0.0, strict_min=True, max_val=100.0),
        bias_current_ua=_parse_finite_float(params.get("bias_current_ua", 1.8), "bias_current_ua", min_val=0.0, strict_min=True, max_val=1e6),
        housing_surface_area_cm2=_parse_finite_float(params.get("housing_surface_area_cm2", 4.5), "housing_surface_area_cm2", min_val=0.0, strict_min=True, max_val=1e4),
    )
    return _assert_finite_result(res.to_dict())


def _enable_sqlite_wal(conn: Any, lock: Any = None) -> None:
    if conn is None:
        return
    try:
        if lock is not None:
            with lock:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.execute("PRAGMA busy_timeout=15000")
        else:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=15000")
    except Exception:
        pass


def build_app() -> FactoryAppServer:
    data_dir = Path(os.environ.get("SF_DATA_DIR", str(APP_DIR / ".data")))
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / f"{STARTUP_META['slug']}.sqlite3"

    # Harden Windows ThreadingHTTPServer socket listen backlog for concurrent bursts
    ThreadingHTTPServer.request_queue_size = 128
    ThreadingHTTPServer.daemon_threads = True

    ledger = AuditLedger(db_path=str(db_path))
    _enable_sqlite_wal(getattr(ledger, "_conn", None), getattr(ledger, "_lock", None))
    hitl = HitlQueue()
    shadow = ShadowDiffEngine()
    metering = MeteringTracker()
    policy = PolicyGate(
        rules=[
            PolicyRule(
                rule_id="bci-physics-fail-closed",
                description="Block any BCI protocol failing biophysical safety checks",
                severity="block",
                predicate=lambda ctx: not bool(ctx.get("physics_safe", False)),
            )
        ]
    )

    server = FactoryAppServer(
        app_name=STARTUP_META["slug"],
        app_dir=APP_DIR,
        factory_root=FACTORY_ROOT,
        ledger=ledger,
        metering=metering,
    )
    _enable_sqlite_wal(getattr(server.tenants, "_conn", None), getattr(server.tenants, "_lock", None))
    _enable_sqlite_wal(getattr(server.jobs, "_conn", None), getattr(server.jobs, "_lock", None))
    server.hitl = hitl  # type: ignore[attr-defined]
    server.shadow = shadow  # type: ignore[attr-defined]

    def api_meta(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, {
            **STARTUP_META,
            "nfm_profile": NFM_CATALOG.get(STARTUP_META["nfm_id"], {}),
            "truth_notice": "All physics, decoder, and DHF outputs are in-silico / draft verifications — not FDA-cleared clinical claims.",
        }

    def api_physics(body: Dict[str, Any], ctx: Any, _q: Any):
        if body is not None and not isinstance(body, dict):
            return 400, {"error": "invalid_physics_params", "detail": "Request body must be a JSON object", "result": {"safe": False, "reasons": ["Request body must be a JSON object"]}}
        merged = {**STARTUP_META["default_physics_params"], **(body or {})}
        try:
            result = run_modality_physics(STARTUP_META["modality"], merged)
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_physics_params", "detail": str(exc), "result": {"safe": False, "reasons": [str(exc)]}}
        decision = policy.evaluate({"physics_safe": result["safe"]})
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain=STARTUP_META["modality"],
            actor=ctx.actor,
            action="physics_safety_gate",
            resource_id=STARTUP_META["slug"],
            payload={"safe": result["safe"], "reasons": result.get("reasons", [])},
        )
        if not result["safe"]:
            hitl.enqueue(
                tenant_id=ctx.tenant_id,
                domain=STARTUP_META["modality"],
                title=f"{STARTUP_META['name']} Physics Safety Block",
                summary="; ".join(result.get("reasons", ["Biophysical limit exceeded"])),
                severity="high",
                payload=result,
            )
        return 200, {"result": result, "policy_decision": decision.to_dict() if hasattr(decision, "to_dict") else str(decision)}

    def api_signals_qc(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {}
        try:
            total_ch = _parse_int(body.get("total_channels", 128), "total_channels", min_val=1, max_val=1_000_000)
            bad_ch = _parse_int(body.get("bad_channels", 4), "bad_channels", min_val=0, max_val=total_ch)
            imp = _parse_finite_float(body.get("median_impedance_kohm", 32.0), "median_impedance_kohm", min_val=0.0)
            snr = _parse_finite_float(body.get("cardiac_snr_db", 8.5), "cardiac_snr_db")
            lnr = _parse_finite_float(body.get("line_noise_ratio", 0.04), "line_noise_ratio", min_val=0.0, max_val=1.0)
            mbp = _parse_finite_float(body.get("motion_burst_pct", 2.0), "motion_burst_pct", min_val=0.0, max_val=100.0)
            budget = _parse_finite_float(body.get("budget_p95_ms", 20.0), "budget_p95_ms", min_val=0.0, strict_min=True)
            raw_lat = body.get("latency_samples_ms")
            if raw_lat is None:
                lat_samples = [10.2, 11.4, 12.1, 13.0, 14.2, 15.8]
            elif isinstance(raw_lat, list) and len(raw_lat) > 0:
                lat_samples = [_parse_finite_float(v, "latency_samples_ms[]", min_val=0.0) for v in raw_lat]
            else:
                raise ValueError("Parameter 'latency_samples_ms' must be a non-empty list of non-negative numbers")
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_signal_qc_params", "detail": str(exc)}
        qc = evaluate_signal_qc(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            total_channels=total_ch,
            bad_channels=bad_ch,
            median_impedance_kohm=imp,
            cardiac_snr_db=snr,
            line_noise_ratio=lnr,
            motion_burst_pct=mbp,
        )
        manifest_check = validate_neural_manifest(
            str(body.get("format", "NWB" if STARTUP_META["modality"] == "intracortical" else "SNIRF")),
            body.get("manifest") or {
                "identifier": f"{STARTUP_META['slug']}-session-001",
                "session_description": "Calibration run",
                "session_start_time": "2026-12-10T10:00:00Z",
                "format_version": "1.1",
                "wavelengths_nm": [690, 850],
                "source_pos_3d": [[0, 0, 0]],
                "detector_pos_3d": [[30, 0, 0]],
                "sampling_rate_hz": 1000,
                "channel_count": 128,
            },
        )
        latency = profile_edge_latency(lat_samples, budget_p95_ms=budget)
        return 200, {"qc": qc.to_dict(), "manifest": manifest_check, "latency": latency}

    def api_pccp(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        try:
            drift = _parse_finite_float(body.get("drift_zscore", 1.1), "drift_zscore", min_val=0.0)
            base_br = _parse_finite_float(body.get("baseline_bitrate_bps", 8.5), "baseline_bitrate_bps", min_val=0.0)
            cand_br = _parse_finite_float(body.get("candidate_bitrate_bps", 9.4), "candidate_bitrate_bps", min_val=0.0)
            lat_p95 = _parse_finite_float(body.get("latency_p95_ms", 14.5), "latency_p95_ms", min_val=0.0, strict_min=True)
            safety_reg = _parse_int(body.get("safety_regressions", 0), "safety_regressions", min_val=0)
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_pccp_params", "detail": str(exc)}
        verdict = evaluate_pccp_decoder_update(
            model_id=str(body.get("model_id", STARTUP_META["nfm_id"])),
            candidate_version=str(body.get("candidate_version", "v2.1-adapt")),
            drift_zscore=drift,
            baseline_bitrate_bps=base_br,
            candidate_bitrate_bps=cand_br,
            latency_p95_ms=lat_p95,
            safety_regressions=safety_reg,
        )
        shadow.record(
            case_id=f"{STARTUP_META['slug']}-{verdict.candidate_version}",
            live_decision="v1-locked",
            shadow_decision=verdict.verdict,
            live_confidence=0.92,
            shadow_confidence=0.95 if verdict.verdict == "promote" else 0.55,
            live_latency_ms=13.5,
            shadow_latency_ms=verdict.latency_p95_ms,
            safety_regression=verdict.safety_regressions > 0,
        )
        if verdict.abstain_live_actuation or verdict.verdict != "promote":
            hitl.enqueue(
                tenant_id=ctx.tenant_id,
                domain="pccp_decoder",
                title=f"PCCP {verdict.verdict.upper()} — {verdict.model_id}",
                summary="; ".join(verdict.reasons) or "Decoder update held for clinician review",
                severity="high" if verdict.verdict == "block" else "medium",
                payload=verdict.to_dict(),
            )
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain="pccp_decoder",
            actor=ctx.actor,
            action="decoder_pccp_verdict",
            resource_id=verdict.candidate_version,
            payload=verdict.to_dict(),
        )
        return 200, verdict.to_dict()

    def api_dhf(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, build_dhf_readiness_report(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            completed_artifacts=STARTUP_META["completed_dhf_artifacts"],
            standards=STARTUP_META["standards"],
        )

    def api_qsub(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, generate_qsub_and_sap(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            indication=STARTUP_META["indication"],
        )

    def api_hitl_list(_body: Dict[str, Any], ctx: Any, q: Any):
        status = q.get("status", [None])[0] if isinstance(q, dict) else None
        return 200, {"items": hitl.list_items(tenant_id=ctx.tenant_id, status=status)}

    def api_hitl_decide(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        item_id = str(body.get("item_id", "")).strip()
        if not item_id:
            return 400, {"error": "invalid_hitl_request", "detail": "item_id is required"}
        decision_str = str(body.get("status", "approved")).strip().lower()
        if decision_str not in {"approved", "rejected", "pending", "escalated"}:
            return 400, {"error": "invalid_hitl_status", "detail": f"Unsupported status: {decision_str}"}
        note = str(body.get("note", "Reviewed by qualified clinical neuroengineer")).strip()
        updated = hitl.decide(item_id=item_id, new_status=decision_str, actor=ctx.actor, note=note)
        if updated is None:
            return 404, {"error": "hitl_item_not_found", "item_id": item_id}
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain="hitl_signoff",
            actor=ctx.actor,
            action=f"hitl_{decision_str}",
            resource_id=item_id,
            payload={"status": decision_str, "note": note},
        )
        return 200, {"item": updated.to_dict() if hasattr(updated, "to_dict") else str(updated), "audit_valid": ledger.verify_chain(tenant_id=ctx.tenant_id)["valid"]}

    def api_receipt_zip(_body: Dict[str, Any], ctx: Any, _q: Any, **_kwargs: Any) -> RawResponse:
        physics = run_modality_physics(STARTUP_META["modality"], STARTUP_META["default_physics_params"])
        dhf = build_dhf_readiness_report(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            completed_artifacts=STARTUP_META["completed_dhf_artifacts"],
            standards=STARTUP_META["standards"],
        )
        qsub = generate_qsub_and_sap(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            indication=STARTUP_META["indication"],
        )
        raw_zip, _manifest = create_signed_receipt_zip(
            startup_slug=STARTUP_META["slug"],
            dossier_payload={
                "startup": STARTUP_META,
                "physics_verification": physics,
                "dhf_readiness": dhf,
                "qsub_clinical_sap": qsub,
                "ledger_integrity": ledger.verify_chain(tenant_id=ctx.tenant_id),
            },
        )
        return RawResponse(
            status=200,
            body=raw_zip,
            content_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{STARTUP_META["slug"]}-receipt.zip"'},
        )

    def api_signals_simulate(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {}
        try:
            n_samples = _parse_int(body.get("n_samples", 120), "n_samples", min_val=1, max_val=10_000)
            inject_artifact = _parse_bool(body.get("inject_artifact", False), "inject_artifact")
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_simulate_params", "detail": str(exc)}
        return 200, simulate_neural_epoch(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            n_samples=n_samples,
            inject_artifact=inject_artifact,
        )

    def api_benchmarks(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, run_modality_benchmark(STARTUP_META["modality"])

    def api_signals_ingest(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        csv_text = str(body.get("csv_text", "")).strip()
        if not csv_text:
            return 400, {"error": "csv_text is required"}
        try:
            sr = _parse_finite_float(body.get("sampling_rate_hz", 250.0), "sampling_rate_hz", min_val=0.0, strict_min=True, max_val=1e6)
            res = ingest_neural_csv(
                csv_text=csv_text,
                modality=str(body.get("modality", STARTUP_META["modality"])),
                sampling_rate_hz=sr,
                source_name=str(body.get("source_name", "recording.csv")),
            )
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_csv_ingest", "detail": str(exc)}
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain="signal_ingestion",
            actor=ctx.actor,
            action="neural_csv_ingested",
            resource_id=res["dataset_sha256"][:16],
            payload={"source": res["source_name"], "sha256": res["dataset_sha256"], "qc_passed": res["qc"]["passed"]},
        )
        return 200, res

    def api_ip_fto(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, analyze_bci_ip_fto(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            custom_moat=STARTUP_META.get("indication", ""),
        )

    def api_supply_chain(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, plan_bci_supply_chain(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
        )

    def api_security_524b(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, audit_fda_524b_cybersecurity(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
        )

    def api_hiring_plan(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, plan_bci_hiring_and_org(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
        )

    def api_clinical_efs(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        try:
            n_subjects = _parse_int(body.get("n_subjects", 10), "n_subjects", min_val=1, max_val=10_000)
            months = _parse_int(body.get("months", 12), "months", min_val=1, max_val=240)
            inject_sae = _parse_bool(body.get("inject_sae_cluster", False), "inject_sae_cluster")
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_clinical_params", "detail": str(exc)}
        res = simulate_efs_clinical_trial(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            n_subjects=n_subjects,
            months=months,
            inject_sae_cluster=inject_sae,
        )
        if res["dsmb_halted"]:
            hitl.enqueue(
                tenant_id=ctx.tenant_id,
                domain="clinical_dsmb",
                title=f"{STARTUP_META['name']} DSMB Trial Halt",
                summary=res["halt_reason"],
                severity="high",
                payload=res,
            )
        return 200, res

    def api_optimizer_run(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {}
        try:
            rounds = _parse_int(body.get("rounds", 36), "rounds", min_val=1, max_val=500)
        except (ValueError, TypeError) as exc:
            return 400, {"error": "invalid_optimizer_params", "detail": str(exc)}
        return 200, optimize_bci_design_pareto(STARTUP_META["modality"], rounds=rounds)

    def api_ethics_neurorights(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, audit_neurorights_and_ethics(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
        )

    def api_hardware_export(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, export_hardware_bridge_config(
            device_name=STARTUP_META["name"],
            slug=STARTUP_META["slug"],
            modality=STARTUP_META["modality"],
            physics_params=STARTUP_META["default_physics_params"],
        )

    def api_dataroom_zip(_body: Dict[str, Any], ctx: Any, _q: Any, **_kwargs: Any) -> RawResponse:
        docs = {
            "01_physics_safety.json": run_modality_physics(STARTUP_META["modality"], STARTUP_META["default_physics_params"]),
            "02_signal_simulation_qc.json": simulate_neural_epoch(STARTUP_META["modality"], n_samples=120, inject_artifact=False),
            "03_benchmarks_icc_itr.json": run_modality_benchmark(STARTUP_META["modality"]),
            "04_dhf_readiness.json": build_dhf_readiness_report(
                device_name=STARTUP_META["name"],
                modality=STARTUP_META["modality"],
                device_class=STARTUP_META["device_class"],
                completed_artifacts=STARTUP_META["completed_dhf_artifacts"],
                standards=STARTUP_META["standards"],
            ),
            "05_fda_qsub_clinical_sap.json": generate_qsub_and_sap(
                device_name=STARTUP_META["name"],
                modality=STARTUP_META["modality"],
                device_class=STARTUP_META["device_class"],
                indication=STARTUP_META["indication"],
            ),
            "06_fda_524b_cybersecurity_sbom.json": audit_fda_524b_cybersecurity(STARTUP_META["name"], STARTUP_META["modality"]),
            "07_unit_economics_cpt.json": model_bci_unit_economics(STARTUP_META["modality"]),
            "08_ip_fto_whitespace.json": analyze_bci_ip_fto(STARTUP_META["name"], STARTUP_META["modality"], STARTUP_META.get("indication", "")),
            "09_supply_chain_glp_plan.json": plan_bci_supply_chain(STARTUP_META["name"], STARTUP_META["modality"]),
            "10_hiring_org_plan.json": plan_bci_hiring_and_org(STARTUP_META["name"], STARTUP_META["modality"]),
            "11_hardware_simulator_bridge.json": export_hardware_bridge_config(
                STARTUP_META["name"], STARTUP_META["slug"], STARTUP_META["modality"], STARTUP_META["default_physics_params"]
            ),
            "12_efs_clinical_trial_sim.json": simulate_efs_clinical_trial(STARTUP_META["name"], STARTUP_META["modality"]),
            "13_neurorights_privacy_charter.json": audit_neurorights_and_ethics(STARTUP_META["name"], STARTUP_META["modality"]),
            "14_autonomous_pareto_optimization.json": optimize_bci_design_pareto(STARTUP_META["modality"], rounds=24),
        }
        raw_zip, _manifest = create_signed_dataroom_zip(STARTUP_META["slug"], docs)
        return RawResponse(
            status=200,
            body=raw_zip,
            content_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{STARTUP_META["slug"]}-dataroom.zip"'},
        )

    def api_economics(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, model_bci_unit_economics(STARTUP_META["modality"])

    def api_dossier_html(_body: Dict[str, Any], ctx: Any, _q: Any, **_kwargs: Any) -> RawResponse:
        physics = run_modality_physics(STARTUP_META["modality"], STARTUP_META["default_physics_params"])
        bench = run_modality_benchmark(STARTUP_META["modality"])
        dhf = build_dhf_readiness_report(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            completed_artifacts=STARTUP_META["completed_dhf_artifacts"],
            standards=STARTUP_META["standards"],
        )
        qsub = generate_qsub_and_sap(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            device_class=STARTUP_META["device_class"],
            indication=STARTUP_META["indication"],
        )
        econ = model_bci_unit_economics(STARTUP_META["modality"])
        chain = ledger.verify_chain(tenant_id=ctx.tenant_id)
        doc = f"""<!doctype html>
<html lang="en" data-theme="research-light"><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1" /><title>{STARTUP_META['name']} — Printable Signed BCI Dossier</title>
<style>
  :root, [data-theme="research-light"] {{ --page: #f3ede2; --paper: #fbf7f0; --sand: #ece4d5; --line: #d9cdba; --control-border: #8f7d69; --ink: #2b2622; --muted: #5a5047; --rust: #9a4a22; --espresso: #3a2e26; --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #8b2e1f; --hold-wash: #f4e1d8; color-scheme: light; }}
  [data-theme="research-dark"], [data-theme="dark"] {{ --page: #3b2f28; --paper: #46382f; --sand: #30261f; --line: #5a4a3e; --control-border: #b3a291; --ink: #f3ece1; --muted: #dccfbe; --rust: #e3b98f; --espresso: #30261f; --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #f2a48f; --hold-wash: #4a2a22; color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--page); color: var(--ink); font-family: "Source Serif 4", Georgia, serif; line-height: 1.55; }}
  .sd-bar {{ position: sticky; top: 0; height: 48px; background: var(--espresso); color: var(--on-espresso); display: flex; align-items: center; justify-content: space-between; padding: 0 16px; gap: 10px; white-space: nowrap; overflow-x: auto; }}
  .sd-bar a {{ color: var(--on-espresso); text-decoration: none; font-family: sans-serif; font-size: 13.5px; font-weight: 600; margin-right: 10px; }}
  .sd-chip {{ min-height: 36px; padding: 4px 10px; background: transparent; color: var(--peach); border: 1px solid #5a4a3e; border-radius: 4px; font-family: monospace; font-size: 12.5px; cursor: pointer; }}
  .wrap {{ max-width: 880px; margin: 24px auto; padding: 0 20px 44px; }}
  .hdr {{ border-bottom: 3px double var(--ink); padding-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 10px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 18px 0; }}
  .kpi {{ border: 1px solid var(--line); border-top: 2px solid var(--ink); border-radius: 6px; padding: 12px; background: var(--paper); font-size: 13.5px; color: var(--muted); }}
  .kpi strong {{ display: block; font-family: Fraunces, Georgia, serif; font-size: 22px; color: var(--rust); margin-top: 4px; }}
  .notice {{ background: var(--hold-wash); border-left: 4px solid var(--hold); border-radius: 4px; padding: 12px 14px; font-size: 13.5px; margin: 16px 0; color: var(--ink); }}
  .sd-btn {{ min-height: 44px; padding: 8px 14px; border: 1.5px solid var(--ink); background: var(--paper); color: var(--ink); border-radius: 4px; font-weight: 600; cursor: pointer; }}
  pre {{ background: var(--sand); color: var(--ink); border: 1px solid var(--line); padding: 12px; border-radius: 6px; font-size: 12px; overflow-x: auto; }}
  @media print {{ .no-print, .sd-bar {{ display: none !important; }} body {{ background: #ffffff !important; color: #000000 !important; }} }}
</style></head><body>
  <header class="sd-bar no-print">
    <div><a href="/">Overview</a><a href="/app">Studio workbench</a><a href="/deck">Short slides</a></div>
    <div style="display:flex;gap:6px;">
      <button type="button" class="sd-chip" data-sd-jargon onclick="toggleDossierJargon(this)">Plain words</button>
      <button type="button" class="sd-chip" id="themeBtn" onclick="toggleDossierTheme()">Warm dark</button>
      <button type="button" class="sd-chip" onclick="window.print()">Print / Save PDF</button>
    </div>
  </header>
  <main class="wrap">
  <div class="hdr">
    <div><h1 style="margin:0;font-family:Fraunces,Georgia,serif;">{STARTUP_META['name']}</h1><div style="color:var(--muted);" data-plain="Studio record for a made-up implant program · our idea, not tested" data-tech="Model: {STARTUP_META['modality']} · {STARTUP_META['device_class']}">Studio record for a made-up implant program · our idea, not tested</div></div>
    <button class="sd-btn no-print" onclick="window.print()">Print / Save PDF</button>
  </div>
  <div class="notice"><strong>What this record does not show:</strong> every check and figure here is our calculation on a made-up implant, not measured. The US regulator (FDA) has not reviewed IDE-Pilot QMS. No contact address exists for this idea yet.</div>
  <div class="kpi-grid">
    <div class="kpi"><span data-plain="Example heat check" data-tech="Physics gate (our calculation)">Example heat check</span><strong>{'PASSED' if physics['safe'] else 'BLOCKED'}</strong></div>
    <div class="kpi"><span data-plain="Model control speed (our calculation)" data-tech="Wolpaw ITR (our calculation)">Model control speed (our calculation)</span><strong>{bench['wolpaw_itr']['itr_bits_per_min']} b/m</strong></div>
    <div class="kpi"><span data-plain="Model repeatability (our calculation)" data-tech="ICC(2,1) (our calculation)">Model repeatability (our calculation)</span><strong>{bench['longitudinal_icc']['icc_2_1']}</strong></div>
    <div class="kpi"><span data-plain="Design history documents counted" data-tech="DHF readiness (our calculation)">Design history documents counted</span><strong>{dhf['overall_readiness_pct']}%</strong></div>
  </div>
  <h2>1. The shared planner's study draft for the made-up implant (not ours; IDE-Pilot QMS runs no study)</h2>
  <p><strong>Indication:</strong> {STARTUP_META['indication']}<br/>
     <strong>Design:</strong> {qsub['study_design']}<br/>
     <strong>Planner's first-study size:</strong> N = {qsub['statistical_power']['recommended_sample_size_n']} (alpha=0.05, power=80%, +20% attrition buffer)<br/>
     <strong>DSMB Stopping Rule:</strong> {qsub['dsmb_stopping_rule']}</p>
  <h2>2. Made-up implant: checks and model benchmark (our calculation, not measured)</h2>
  <pre>{json.dumps({"physics": physics, "benchmark": bench}, indent=2)}</pre>
  <h2>3. Money: example prices only</h2>
  <p>The shared money model was built for a chip maker (its route: {econ['payer_pathway']}), so we do not use its figures.<br/>
     <strong>Example prices, not live:</strong> $2,500 to $6,000 a month per device program. Nobody has paid. Example for planning, not a forecast.</p>
  <h2>4. Studio log: each entry is meant to carry a SHA-256 fingerprint of the one before (not checked from outside)</h2>
  <p>Chain check on this server: <strong>{'passed' if chain['valid'] else 'failed'}</strong> · Entries checked: <strong>{chain.get('entries_checked', chain.get('checked', 0))}</strong></p>
  </main>
  <script>
    var tech = false;
    function setT(t) {{
      var n = (t === 'research-dark' || t === 'dark') ? 'research-dark' : 'research-light';
      document.documentElement.setAttribute('data-theme', n);
      try {{ localStorage.setItem('sd_theme', n); }} catch (_) {{}}
      var b = document.getElementById('themeBtn'); if (b) b.textContent = n === 'research-dark' ? 'Paper light' : 'Warm dark';
    }}
    function toggleDossierTheme() {{
      var c = document.documentElement.getAttribute('data-theme');
      setT(c === 'research-dark' ? 'research-light' : 'research-dark');
    }}
    function toggleDossierJargon(btn) {{
      tech = !tech; btn.textContent = tech ? 'Technical codes' : 'Plain words';
      document.querySelectorAll('[data-plain][data-tech]').forEach(function (el) {{
        el.textContent = tech ? el.getAttribute('data-tech') : el.getAttribute('data-plain');
      }});
    }}
    try {{ setT(localStorage.getItem('sd_theme') || 'research-light'); }} catch (_) {{}}
  </script>
</body></html>"""
        return RawResponse(status=200, body=doc.encode("utf-8"), content_type="text/html; charset=utf-8")

    server.route("GET", "/api/meta", api_meta)
    server.route("POST", "/api/physics/evaluate", api_physics)
    server.route("POST", "/api/signals/qc", api_signals_qc)
    server.route("POST", "/api/signals/simulate", api_signals_simulate)
    server.route("POST", "/api/signals/ingest", api_signals_ingest)
    server.route("POST", "/api/decoders/pccp", api_pccp)
    server.route("GET", "/api/regulatory/dhf", api_dhf)
    server.route("GET", "/api/regulatory/qsub", api_qsub)
    server.route("GET", "/api/benchmarks/run", api_benchmarks)
    server.route("GET", "/api/economics/model", api_economics)
    server.route("GET", "/api/ip/fto", api_ip_fto)
    server.route("GET", "/api/ops/supply-chain", api_supply_chain)
    server.route("GET", "/api/security/524b", api_security_524b)
    server.route("GET", "/api/org/hiring-plan", api_hiring_plan)
    server.route("GET", "/api/hardware/export", api_hardware_export)
    server.route("POST", "/api/clinical/simulate-efs", api_clinical_efs)
    server.route("GET", "/api/ethics/neurorights", api_ethics_neurorights)
    server.route("POST", "/api/optimizer/run", api_optimizer_run)
    server.route("GET", "/api/hitl", api_hitl_list)
    server.route("POST", "/api/hitl/decide", api_hitl_decide)
    server.raw_route("GET", "/dossier", api_dossier_html)
    server.raw_route("GET", "/api/regulatory/receipt.zip", api_receipt_zip)
    server.raw_route("GET", "/api/dataroom.zip", api_dataroom_zip)

    return server


if __name__ == "__main__":
    app = build_app()
    port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    httpd = app.build_http_server("0.0.0.0", port)
    print(f"[{STARTUP_META['name']}] listening on http://127.0.0.1:{port}/")
    httpd.serve_forever()
