"""VagusPulse Bio — NeuroForge OS BCI Startup Server (bioelectronic_vns)."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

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
from packages.bci_endovascular import verify_endovascular_bci
from packages.bci_wireless_power import verify_battery_free_wireless_power
from packages.bci_seizure_closed_loop import verify_closed_loop_seizure_rns
from packages.bci_vagus_bioelec import verify_vagus_bioelectronic_therapy

DEFAULT_PORT = 8212
STARTUP_META: Dict[str, Any] = {
    "slug": 'vaguspulse-bio',
    "name": 'VagusPulse Bio',
    "modality": 'bioelectronic_vns',
    "device_class": 'Class III (21 CFR 812 IDE / PMA)',
    "indication": 'Rheumatoid arthritis in adults whose drugs have stopped working (untested idea, not tried in people)',
    "nfm_id": 'CBraMod',
    "standards": ['FDA 21 CFR 812 (IDE / PMA)', 'ISO 14708-3 (Active Implantable Neurostimulators)', 'ISO 10993-6 (Peripheral Nerve Biocompatibility)', 'IEC 62304 Class C'],
    "completed_dhf_artifacts": ['q_sub_pre_sub_minutes', 'biophysical_safety_verification', 'pccp_decoder_protocol', 'cybersecurity_sbom_524b'],
    "default_physics_params": {'nerve_diameter_mm': 2.4, 'cuff_inner_diameter_mm': 3.1, 'stim_current_ma': 1.25, 'pulse_width_us': 250.0, 'min_heart_rate_bpm': 56.0, 'off_target_c_fiber_pct': 6.5, 'duty_cycle_pct': 10.0},
}


def _parse_finite_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"INVALID_PARAM:{name} must be a finite number")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"INVALID_PARAM:{name} must be a finite number") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"NON_FINITE_PARAM:{name} must be finite (no NaN/Infinity)")
    return parsed


def _parse_strict_int(
    value: Any,
    name: str,
    *,
    min_val: int | None = None,
    max_val: int | None = None,
) -> int:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"INVALID_PARAM:{name} must be an integer")
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ValueError(f"INVALID_PARAM:{name} must be an integer")
        parsed = int(value)
    elif isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = int(value.strip())
        except ValueError as exc:
            raise ValueError(f"INVALID_PARAM:{name} must be an integer") from exc
    else:
        raise ValueError(f"INVALID_PARAM:{name} must be an integer")
    if min_val is not None and parsed < min_val:
        raise ValueError(f"OUT_OF_RANGE:{name} must be >= {min_val}")
    if max_val is not None and parsed > max_val:
        raise ValueError(f"OUT_OF_RANGE:{name} must be <= {max_val}")
    return parsed


def _evaluate_vns_fail_closed(params: Dict[str, Any]) -> Dict[str, Any]:
    defaults = STARTUP_META["default_physics_params"]
    parse_errors: List[str] = []
    parsed: Dict[str, float] = {}
    for key, default_val in defaults.items():
        raw = params[key] if key in params else default_val
        try:
            parsed[key] = _parse_finite_float(raw, key)
        except ValueError as exc:
            parse_errors.append(str(exc))

    if parse_errors:
        return {
            "safe": False,
            "schema": "neuroforge.vagus_bioelectronic.v1",
            "device_name": STARTUP_META["name"],
            "cuff_to_nerve_ratio": 0.0,
            "charge_per_phase_uc": 0.0,
            "min_heart_rate_bpm": 0.0,
            "off_target_c_fiber_pct": 0.0,
            "duty_cycle_pct": 0.0,
            "passed": False,
            "verdict": "BIOELECTRONIC_VNS_SAFETY_BLOCK",
            "violations": parse_errors,
            "reasons": parse_errors,
        }

    extra_violations: List[str] = []
    if parsed["nerve_diameter_mm"] <= 0.0:
        extra_violations.append(f"INVALID_GEOMETRY: nerve_diameter_mm={parsed['nerve_diameter_mm']} must be > 0.")
    if parsed["cuff_inner_diameter_mm"] <= 0.0:
        extra_violations.append(f"INVALID_GEOMETRY: cuff_inner_diameter_mm={parsed['cuff_inner_diameter_mm']} must be > 0.")
    if parsed["stim_current_ma"] <= 0.0 or parsed["stim_current_ma"] > 3.5:
        extra_violations.append(f"STIM_CURRENT_LIMIT: stim_current_ma={parsed['stim_current_ma']} outside (0, 3.5] mA.")
    if parsed["pulse_width_us"] <= 0.0 or parsed["pulse_width_us"] > 1000.0:
        extra_violations.append(f"PULSE_WIDTH_LIMIT: pulse_width_us={parsed['pulse_width_us']} outside (0, 1000] us.")
    if parsed["min_heart_rate_bpm"] <= 0.0:
        extra_violations.append(f"VAGAL_BRADYCARDIA_HALT: min_heart_rate_bpm={parsed['min_heart_rate_bpm']} must be > 0.")
    if not (0.0 <= parsed["off_target_c_fiber_pct"] <= 100.0):
        extra_violations.append(f"C_FIBER_OUT_OF_BOUNDS: off_target_c_fiber_pct={parsed['off_target_c_fiber_pct']} outside [0, 100]%.")
    if not (0.0 <= parsed["duty_cycle_pct"] <= 100.0):
        extra_violations.append(f"DUTY_CYCLE_OUT_OF_BOUNDS: duty_cycle_pct={parsed['duty_cycle_pct']} outside [0, 100]%.")

    res = verify_vagus_bioelectronic_therapy(
        device_name=STARTUP_META["name"],
        nerve_diameter_mm=parsed["nerve_diameter_mm"],
        cuff_inner_diameter_mm=parsed["cuff_inner_diameter_mm"],
        stim_current_ma=parsed["stim_current_ma"],
        pulse_width_us=parsed["pulse_width_us"],
        min_heart_rate_bpm=parsed["min_heart_rate_bpm"],
        off_target_c_fiber_pct=parsed["off_target_c_fiber_pct"],
        duty_cycle_pct=parsed["duty_cycle_pct"],
    )
    if float(res.get("charge_per_phase_uc", 0.0)) > 2.5:
        extra_violations.append(f"CHARGE_PER_PHASE_LIMIT: {res['charge_per_phase_uc']} uC > 2.5 uC cap.")

    all_violations = list(res.get("violations", [])) + extra_violations
    passed = bool(res.get("passed", False)) and len(extra_violations) == 0
    return {
        **res,
        "safe": passed,
        "passed": passed,
        "verdict": "BIOELECTRONIC_VNS_SAFE_PASS" if passed else "BIOELECTRONIC_VNS_SAFETY_BLOCK",
        "violations": all_violations,
        "reasons": all_violations,
    }


def run_modality_physics(modality: str, params: Dict[str, Any]) -> Dict[str, Any]:
    mod = modality.lower()
    if mod == "intracortical":
        stim = evaluate_stimulation_safety(
            current_ua=float(params.get("current_ua", 35.0)),
            pulse_width_us=float(params.get("pulse_width_us", 200.0)),
            electrode_area_um2=float(params.get("electrode_area_um2", 1200.0)),
            material=str(params.get("material", "SIROF")),
            biphasic_balanced=bool(params.get("biphasic_balanced", True)),
        )
        heat = evaluate_implant_bioheat(
            asic_power_mw=float(params.get("asic_power_mw", 22.0)),
            rf_wireless_loss_mw=float(params.get("rf_wireless_loss_mw", 8.0)),
            housing_surface_area_cm2=float(params.get("housing_surface_area_cm2", 4.5)),
        )
        return {
            "safe": stim.safe and heat.safe,
            "modality": mod,
            "evidence_tier": "in-silico (Shannon stim + Pennes bioheat coupled gate)",
            "stimulation": stim.to_dict(),
            "bioheat": heat.to_dict(),
            "reasons": stim.reasons + heat.reasons,
        }
    if mod == "endovascular":
        res = verify_endovascular_bci(
            device_name=STARTUP_META["name"],
            vessel_diameter_mm=float(params.get("vessel_diameter_mm", 4.2)),
            stent_strut_obstruction_pct=float(params.get("stent_strut_obstruction_pct", 11.5)),
            dapt_protocol_days=int(params.get("dapt_protocol_days", 180)),
            radial_force_safety_factor=float(params.get("radial_force_safety_factor", 2.8)),
            fluoroscopy_skin_dose_gy=float(params.get("fluoroscopy_skin_dose_gy", 0.85)),
        )
        return {"safe": res["passed"], **res}
    if mod == "wireless_me":
        res = verify_battery_free_wireless_power(
            device_name=STARTUP_META["name"],
            link_modality=str(params.get("link_modality", "magnetoelectric")),
            tx_power_mw=float(params.get("tx_power_mw", 120.0)),
            implant_depth_mm=float(params.get("implant_depth_mm", 12.0)),
            lateral_misalignment_mm=float(params.get("lateral_misalignment_mm", 3.0)),
            implant_load_mw=float(params.get("implant_load_mw", 4.5)),
            distributed_nodes=int(params.get("distributed_nodes", 4)),
            tdma_sync_jitter_us=float(params.get("tdma_sync_jitter_us", 45.0)),
        )
        return {"safe": res["passed"], **res}
    if mod == "closed_loop_rns":
        res = verify_closed_loop_seizure_rns(
            device_name=STARTUP_META["name"],
            detection_latency_ms=float(params.get("detection_latency_ms", 62.0)),
            seizure_sensitivity_pct=float(params.get("seizure_sensitivity_pct", 95.4)),
            false_stim_per_day=float(params.get("false_stim_per_day", 0.8)),
            battery_capacity_mah=float(params.get("battery_capacity_mah", 1200.0)),
            quiescent_current_ua=float(params.get("quiescent_current_ua", 9.5)),
            stim_avg_current_ua=float(params.get("stim_avg_current_ua", 4.2)),
        )
        return {"safe": res["passed"], **res}
    if mod == "bioelectronic_vns":
        return _evaluate_vns_fail_closed(params)
    if mod == "tfus":
        res = evaluate_tfus_protocol(
            frequency_mhz=float(params.get("frequency_mhz", 0.5)),
            free_field_pnp_mpa=float(params.get("free_field_pnp_mpa", 1.2)),
            duty_cycle_pct=float(params.get("duty_cycle_pct", 10.0)),
            skull_thickness_mm=float(params.get("skull_thickness_mm", 6.5)),
            pulse_duration_s=float(params.get("pulse_duration_s", 0.5)),
        )
        return res.to_dict()
    if mod == "td-fnirs":
        res = evaluate_td_fnirs_dtof(
            rho_mm=float(params.get("rho_mm", 30.0)),
            mu_a_mm_inv=float(params.get("mu_a_mm_inv", 0.015)),
            mu_sp_mm_inv=float(params.get("mu_sp_mm_inv", 1.0)),
            delta_od_690=float(params.get("delta_od_690", 0.04)),
            delta_od_850=float(params.get("delta_od_850", 0.06)),
            laser_power_mw_cm2=float(params.get("laser_power_mw_cm2", 120.0)),
        )
        return res.to_dict()
    if mod == "ecog":
        res = evaluate_ecog_surface_array(
            film_thickness_um=float(params.get("film_thickness_um", 12.0)),
            electrode_diameter_um=float(params.get("electrode_diameter_um", 50.0)),
            site_pitch_um=float(params.get("site_pitch_um", 400.0)),
        )
        return res.to_dict()
    if mod == "retinal":
        res = evaluate_retinal_pv_implant(
            nir_irradiance_mw_mm2=float(params.get("nir_irradiance_mw_mm2", 3.5)),
            duty_cycle_pct=float(params.get("duty_cycle_pct", 15.0)),
            pulse_width_ms=float(params.get("pulse_width_ms", 4.0)),
            pixel_pitch_um=float(params.get("pixel_pitch_um", 100.0)),
        )
        return res.to_dict()
    if mod == "biohybrid":
        res = evaluate_biohybrid_construct(
            dna_sequence=str(params.get("dna_sequence", "ATGGCTAGCAAAGGTGAAGAACTGTTCACC")),
            mutation_ddg_kcal_mol=float(params.get("mutation_ddg_kcal_mol", -0.6)),
            target_ultrasound_pressure_kpa=float(params.get("target_ultrasound_pressure_kpa", 320.0)),
            gv_collapse_threshold_kpa=float(params.get("gv_collapse_threshold_kpa", 550.0)),
        )
        return res.to_dict()
    res = evaluate_neural_afe(
        channels=int(params.get("channels", 1024)),
        bandwidth_hz=float(params.get("bandwidth_hz", 7500.0)),
        supply_v=float(params.get("supply_v", 1.0)),
        bias_current_ua=float(params.get("bias_current_ua", 1.8)),
        housing_surface_area_cm2=float(params.get("housing_surface_area_cm2", 4.5)),
    )
    return res.to_dict()


def build_app() -> FactoryAppServer:
    data_dir = Path(os.environ.get("SF_DATA_DIR", str(APP_DIR / ".data")))
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = data_dir / f"{STARTUP_META['slug']}.sqlite3"

    ledger = AuditLedger(db_path=str(db_path))
    with ledger._lock:
        ledger._conn.execute("PRAGMA journal_mode=WAL")
        ledger._conn.execute("PRAGMA synchronous=NORMAL")
        ledger._conn.execute("PRAGMA busy_timeout=5000")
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
    server.hitl = hitl  # type: ignore[attr-defined]
    server.shadow = shadow  # type: ignore[attr-defined]

    def api_meta(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, {
            **STARTUP_META,
            "nfm_profile": NFM_CATALOG.get(STARTUP_META["nfm_id"], {}),
            "truth_notice": "All physics, decoder, and DHF outputs are in-silico / draft verifications — not FDA-cleared clinical claims.",
        }

    def api_physics(body: Dict[str, Any], ctx: Any, _q: Any):
        merged = {**STARTUP_META["default_physics_params"], **(body or {})}
        result = run_modality_physics(STARTUP_META["modality"], merged)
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
            total_channels = _parse_strict_int(body.get("total_channels", 128), "total_channels", min_val=1, max_val=65536)
            bad_channels = _parse_strict_int(body.get("bad_channels", 4), "bad_channels", min_val=0, max_val=total_channels)
            median_impedance_kohm = _parse_finite_float(body.get("median_impedance_kohm", 32.0), "median_impedance_kohm")
            cardiac_snr_db = _parse_finite_float(body.get("cardiac_snr_db", 8.5), "cardiac_snr_db")
            line_noise_ratio = _parse_finite_float(body.get("line_noise_ratio", 0.04), "line_noise_ratio")
            motion_burst_pct = _parse_finite_float(body.get("motion_burst_pct", 2.0), "motion_burst_pct")
            budget_p95_ms = _parse_finite_float(body.get("budget_p95_ms", 20.0), "budget_p95_ms")
            if median_impedance_kohm < 0 or line_noise_ratio < 0 or not (0.0 <= motion_burst_pct <= 100.0) or budget_p95_ms <= 0:
                raise ValueError("Signal QC parameters out of physical range")
            raw_samples = body.get("latency_samples_ms") or [10.2, 11.4, 12.1, 13.0, 14.2, 15.8]
            if not isinstance(raw_samples, list) or not raw_samples:
                raise ValueError("latency_samples_ms must be a non-empty list")
            latency_samples = [_parse_finite_float(s, "latency_samples_ms") for s in raw_samples]
        except ValueError as exc:
            return 400, {"error": "invalid_signal_qc_params", "detail": str(exc)}
        qc = evaluate_signal_qc(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            total_channels=total_channels,
            bad_channels=bad_channels,
            median_impedance_kohm=median_impedance_kohm,
            cardiac_snr_db=cardiac_snr_db,
            line_noise_ratio=line_noise_ratio,
            motion_burst_pct=motion_burst_pct,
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
        latency = profile_edge_latency(
            latency_samples,
            budget_p95_ms=budget_p95_ms,
        )
        return 200, {"qc": qc.to_dict(), "manifest": manifest_check, "latency": latency}

    def api_pccp(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        try:
            drift_zscore = _parse_finite_float(body.get("drift_zscore", 1.1), "drift_zscore")
            baseline_bitrate_bps = _parse_finite_float(body.get("baseline_bitrate_bps", 8.5), "baseline_bitrate_bps")
            candidate_bitrate_bps = _parse_finite_float(body.get("candidate_bitrate_bps", 9.4), "candidate_bitrate_bps")
            latency_p95_ms = _parse_finite_float(body.get("latency_p95_ms", 14.5), "latency_p95_ms")
            safety_regressions = _parse_strict_int(body.get("safety_regressions", 0), "safety_regressions", min_val=0, max_val=1000)
            if baseline_bitrate_bps < 0 or candidate_bitrate_bps < 0 or latency_p95_ms <= 0:
                raise ValueError("PCCP parameters out of valid range")
        except ValueError as exc:
            return 400, {"error": "invalid_pccp_params", "detail": str(exc)}
        verdict = evaluate_pccp_decoder_update(
            model_id=str(body.get("model_id", STARTUP_META["nfm_id"])),
            candidate_version=str(body.get("candidate_version", "v2.1-adapt")),
            drift_zscore=drift_zscore,
            baseline_bitrate_bps=baseline_bitrate_bps,
            candidate_bitrate_bps=candidate_bitrate_bps,
            latency_p95_ms=latency_p95_ms,
            safety_regressions=safety_regressions,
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
        decision_str = str(body.get("status", "approved")).strip()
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
            n_samples = _parse_strict_int(body.get("n_samples", 120), "n_samples", min_val=1, max_val=10000)
        except ValueError as exc:
            return 400, {"error": "invalid_simulate_params", "detail": str(exc)}
        return 200, simulate_neural_epoch(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            n_samples=n_samples,
            inject_artifact=bool(body.get("inject_artifact", False)),
        )

    def api_benchmarks(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, run_modality_benchmark(STARTUP_META["modality"])

    def api_signals_ingest(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {}
        csv_text = str(body.get("csv_text", "")).strip()
        if not csv_text:
            return 400, {"error": "csv_text is required"}
        try:
            sampling_rate_hz = _parse_finite_float(body.get("sampling_rate_hz", 250.0), "sampling_rate_hz")
            if sampling_rate_hz <= 0.0:
                raise ValueError("sampling_rate_hz must be > 0")
        except ValueError as exc:
            return 400, {"error": "invalid_ingest_params", "detail": str(exc)}
        res = ingest_neural_csv(
            csv_text=csv_text,
            modality=str(body.get("modality", STARTUP_META["modality"])),
            sampling_rate_hz=sampling_rate_hz,
            source_name=str(body.get("source_name", "recording.csv")),
        )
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
            n_subjects = _parse_strict_int(body.get("n_subjects", 10), "n_subjects", min_val=1, max_val=500)
            months = _parse_strict_int(body.get("months", 12), "months", min_val=1, max_val=120)
        except ValueError as exc:
            return 400, {"error": "invalid_clinical_params", "detail": str(exc)}
        res = simulate_efs_clinical_trial(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            n_subjects=n_subjects,
            months=months,
            inject_sae_cluster=bool(body.get("inject_sae_cluster", False)),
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
            rounds = _parse_strict_int(body.get("rounds", 36), "rounds", min_val=1, max_val=200)
        except ValueError as exc:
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
    <div><a href="/">Landing</a><a href="/app">Workbench</a><a href="/deck">Deck</a></div>
    <div style="display:flex;gap:6px;">
      <button type="button" class="sd-chip" data-sd-jargon onclick="toggleDossierJargon(this)">Plain words</button>
      <button type="button" class="sd-chip" id="themeBtn" onclick="toggleDossierTheme()">Warm dark</button>
      <button type="button" class="sd-chip" onclick="window.print()">Print / Save PDF</button>
    </div>
  </header>
  <main class="wrap">
  <div class="hdr">
    <div><h1 style="margin:0;font-family:Fraunces,Georgia,serif;">{STARTUP_META['name']}</h1><div style="color:var(--muted);" data-plain="Approach: {STARTUP_META['modality']} · {STARTUP_META['device_class']}" data-tech="Modality: {STARTUP_META['modality']} · {STARTUP_META['device_class']}">Approach: {STARTUP_META['modality']} · {STARTUP_META['device_class']}</div></div>
    <button class="sd-btn no-print" onclick="window.print()">Print / Save PDF</button>
  </div>
  <div class="notice"><strong>Truth-in-Evidence Notice:</strong> All biophysical checks, benchmarks, and FDA Q-Sub/DHF drafts in this report are <em>in-silico</em> engineering records — not FDA clearance or clinical efficacy claims.</div>
  <div class="kpi-grid">
    <div class="kpi"><span data-plain="Pulse settings check (our calculation)" data-tech="Physics Gate">Pulse settings check (our calculation)</span><strong>{'INSIDE LIMITS' if physics['safe'] else 'BLOCKED'}</strong></div>
    <div class="kpi"><span data-plain="Shared model score, not set for this device" data-tech="Wolpaw ITR">Shared model score, not set for this device</span><strong>{bench['wolpaw_itr']['itr_bits_per_min']} b/m</strong></div>
    <div class="kpi"><span data-plain="Repeat score (our calculation, not measured)" data-tech="Longitudinal ICC(2,1)">Repeat score (our calculation, not measured)</span><strong>{bench['longitudinal_icc']['icc_2_1']}</strong></div>
    <div class="kpi"><span data-plain="Paperwork Readiness" data-tech="DHF Readiness">Paperwork Readiness</span><strong>{dhf['overall_readiness_pct']}%</strong></div>
  </div>
  <h2>1. Clinical Study Design &amp; Statistical Power (FDA Q-Sub Draft)</h2>
  <p><strong>Indication:</strong> {STARTUP_META['indication']}<br/>
     <strong>Design:</strong> {qsub['study_design']}<br/>
     <strong>Recommended EFS Sample Size:</strong> N = {qsub['statistical_power']['recommended_sample_size_n']} (alpha=0.05, power=80%, +20% attrition buffer)<br/>
     <strong>DSMB Stopping Rule:</strong> {qsub['dsmb_stopping_rule']}</p>
  <h2>2. Biophysical Safety &amp; Benchmark Summary</h2>
  <pre>{json.dumps({"physics": physics, "benchmark": bench}, indent=2)}</pre>
  <h2>3. Example Money for Planning (not a forecast)</h2>
  <p><em>Example for planning, not a forecast. Shared model, not set for this device. No sales exist.</em></p>
  <p><strong>Payer Pathway:</strong> {econ['payer_pathway']}<br/>
     <strong>Gross Margin:</strong> {econ['unit_economics']['gross_margin_pct']}% · <strong>Annual Break-Even:</strong> {econ['unit_economics']['annual_breakeven_units']} units<br/>
     <strong>Example time and cost to first test in people (not a forecast):</strong> ~${econ['neuroforge_acceleration']['estimated_capital_saved_m']}M and ~{econ['neuroforge_acceleration']['months_accelerated']} months less than starting from nothing, in our calculation.</p>
  <h2>4. Cryptographic Audit Ledger Provenance</h2>
  <p>Audit record chain intact (SHA-256 check): <strong>{chain['valid']}</strong> · Entries Audited: <strong>{chain.get('checked', 0)}</strong></p>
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

    _orig_build_http_server = server.build_http_server

    def _build_http_server_with_backlog(host: str = "127.0.0.1", port: int = 0):
        from http.server import ThreadingHTTPServer

        ThreadingHTTPServer.request_queue_size = max(getattr(ThreadingHTTPServer, "request_queue_size", 5), 128)
        httpd = _orig_build_http_server(host, port)
        httpd.daemon_threads = True
        return httpd

    server.build_http_server = _build_http_server_with_backlog  # type: ignore[method-assign]

    return server


if __name__ == "__main__":
    app = build_app()
    port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    httpd = app.build_http_server("0.0.0.0", port)
    print(f"[{STARTUP_META['name']}] listening on http://127.0.0.1:{port}/")
    httpd.serve_forever()
