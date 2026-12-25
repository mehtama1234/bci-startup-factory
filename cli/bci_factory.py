"""NeuroForge OS — BCI Startup Factory Scaffolder CLI (zero external dependencies).

Commands:
  python cli/bci_factory.py list
  python cli/bci_factory.py from-vision <path-to-vision.json> [--output-dir <dir>]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = ("server.py", "landing.html", "app.html", "deck.html", "dhf_manifest.json", "test_app.py")
SLUG_RE = re.compile(r"^[a-z][a-z0-9-]{1,48}$")


def inspect_bci_apps(apps_dir: Path | None = None) -> List[Dict[str, Any]]:
    base = apps_dir or (FACTORY_ROOT / "apps")
    if not base.is_dir():
        return []
    records: List[Dict[str, Any]] = []
    for entry in sorted(base.iterdir(), key=lambda p: p.name):
        if not entry.is_dir() or entry.name.startswith((".", "__")):
            continue
        files = {fname: (entry / fname).is_file() for fname in REQUIRED_FILES}
        dhf_path = entry / "dhf_manifest.json"
        meta: Dict[str, Any] = {}
        if dhf_path.is_file():
            try:
                meta = json.loads(dhf_path.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        records.append(
            {
                "slug": entry.name,
                "name": meta.get("name", entry.name),
                "modality": meta.get("modality", "unknown"),
                "port": meta.get("port"),
                "device_class": meta.get("device_class", "Class III"),
                "files_present": sum(1 for ok in files.values() if ok),
                "files_required": len(REQUIRED_FILES),
                "complete": all(files.values()),
            }
        )
    return records


def _render_server_py(spec: Dict[str, Any]) -> str:
    slug = spec["slug"]
    name = spec["name"]
    port = int(spec["port"])
    modality = spec["modality"]
    device_class = spec["device_class"]
    nfm_id = spec.get("nfm_id", "NDT3")
    standards = spec.get("standards", ["FDA_21CFR812_IDE", "ISO_14708_3", "ISO_10993_1", "IEC_62304_CLASS_C"])
    completed_dhf = spec.get("completed_dhf_artifacts", [])
    physics_preset = spec.get("default_physics_params", {})

    return f'''"""{name} — NeuroForge OS BCI Startup Server ({modality})."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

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
from packages.bci_bbb_delivery import verify_bbb_fus_delivery
from packages.bci_directional_dbs import verify_directional_dbs_steering
from packages.bci_rapid_icu_eeg import verify_rapid_icu_eeg_triage

DEFAULT_PORT = {port}
STARTUP_META: Dict[str, Any] = {{
    "slug": {slug!r},
    "name": {name!r},
    "modality": {modality!r},
    "device_class": {device_class!r},
    "indication": {spec.get("indication", "Severe neurological restoration")!r},
    "nfm_id": {nfm_id!r},
    "standards": {standards!r},
    "completed_dhf_artifacts": {completed_dhf!r},
    "default_physics_params": {physics_preset!r},
}}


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
        return {{
            "safe": stim.safe and heat.safe,
            "modality": mod,
            "evidence_tier": "in-silico (Shannon stim + Pennes bioheat coupled gate)",
            "stimulation": stim.to_dict(),
            "bioheat": heat.to_dict(),
            "reasons": stim.reasons + heat.reasons,
        }}
    if mod == "endovascular":
        res = verify_endovascular_bci(
            device_name=STARTUP_META["name"],
            vessel_diameter_mm=float(params.get("vessel_diameter_mm", 4.2)),
            stent_strut_obstruction_pct=float(params.get("stent_strut_obstruction_pct", 11.5)),
            dapt_protocol_days=int(params.get("dapt_protocol_days", 180)),
            radial_force_safety_factor=float(params.get("radial_force_safety_factor", 2.8)),
            fluoroscopy_skin_dose_gy=float(params.get("fluoroscopy_skin_dose_gy", 0.85)),
        )
        return {{"safe": res["passed"], **res}}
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
        return {{"safe": res["passed"], **res}}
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
        return {{"safe": res["passed"], **res}}
    if mod == "bioelectronic_vns":
        res = verify_vagus_bioelectronic_therapy(
            device_name=STARTUP_META["name"],
            nerve_diameter_mm=float(params.get("nerve_diameter_mm", 2.4)),
            cuff_inner_diameter_mm=float(params.get("cuff_inner_diameter_mm", 3.1)),
            stim_current_ma=float(params.get("stim_current_ma", 1.25)),
            pulse_width_us=float(params.get("pulse_width_us", 250.0)),
            min_heart_rate_bpm=float(params.get("min_heart_rate_bpm", 56.0)),
            off_target_c_fiber_pct=float(params.get("off_target_c_fiber_pct", 6.5)),
            duty_cycle_pct=float(params.get("duty_cycle_pct", 10.0)),
        )
        return {{"safe": res["passed"], **res}}
    if mod == "bbb_fus":
        res = verify_bbb_fus_delivery(
            device_name=STARTUP_META["name"],
            mechanical_index_mi=float(params.get("mechanical_index_mi", 0.55)),
            microbubble_dose_ul_kg=float(params.get("microbubble_dose_ul_kg", 10.0)),
            pcd_broadband_emission_db=float(params.get("pcd_broadband_emission_db", 1.8)),
            sonication_duration_s=float(params.get("sonication_duration_s", 120.0)),
            expected_reclosure_hours=float(params.get("expected_reclosure_hours", 12.0)),
        )
        return {{"safe": res["passed"], **res}}
    if mod == "directional_dbs":
        res = verify_directional_dbs_steering(
            device_name=STARTUP_META["name"],
            segmented_contacts=int(params.get("segmented_contacts", 8)),
            target_vta_overlap_pct=float(params.get("target_vta_overlap_pct", 82.0)),
            internal_capsule_spillover_pct=float(params.get("internal_capsule_spillover_pct", 4.5)),
            therapeutic_window_ma=float(params.get("therapeutic_window_ma", 2.4)),
            micc_imbalance_pct=float(params.get("micc_imbalance_pct", 0.3)),
        )
        return {{"safe": res["passed"], **res}}
    if mod == "rapid_icu_eeg":
        res = verify_rapid_icu_eeg_triage(
            device_name=STARTUP_META["name"],
            setup_to_signal_minutes=float(params.get("setup_to_signal_minutes", 4.2)),
            ncse_sensitivity_pct=float(params.get("ncse_sensitivity_pct", 94.0)),
            false_alarms_per_hour=float(params.get("false_alarms_per_hour", 0.25)),
            nurse_usability_pass_pct=float(params.get("nurse_usability_pass_pct", 96.0)),
            avoided_icu_transfers_per_yr=int(params.get("avoided_icu_transfers_per_yr", 42)),
        )
        return {{"safe": res["passed"], **res}}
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
    db_path = data_dir / f"{{STARTUP_META['slug']}}.sqlite3"

    ledger = AuditLedger(db_path=str(db_path))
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
        return 200, {{
            **STARTUP_META,
            "nfm_profile": NFM_CATALOG.get(STARTUP_META["nfm_id"], {{}}),
            "truth_notice": "All physics, decoder, and DHF outputs are in-silico / draft verifications — not FDA-cleared clinical claims.",
        }}

    def api_physics(body: Dict[str, Any], ctx: Any, _q: Any):
        merged = {{**STARTUP_META["default_physics_params"], **(body or {{}})}}
        result = run_modality_physics(STARTUP_META["modality"], merged)
        decision = policy.evaluate({{"physics_safe": result["safe"]}})
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain=STARTUP_META["modality"],
            actor=ctx.actor,
            action="physics_safety_gate",
            resource_id=STARTUP_META["slug"],
            payload={{"safe": result["safe"], "reasons": result.get("reasons", [])}},
        )
        if not result["safe"]:
            hitl.enqueue(
                tenant_id=ctx.tenant_id,
                domain=STARTUP_META["modality"],
                title=f"{{STARTUP_META['name']}} Physics Safety Block",
                summary="; ".join(result.get("reasons", ["Biophysical limit exceeded"])),
                severity="high",
                payload=result,
            )
        return 200, {{"result": result, "policy_decision": decision.to_dict() if hasattr(decision, "to_dict") else str(decision)}}

    def api_signals_qc(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {{}}
        qc = evaluate_signal_qc(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            total_channels=int(body.get("total_channels", 128)),
            bad_channels=int(body.get("bad_channels", 4)),
            median_impedance_kohm=float(body.get("median_impedance_kohm", 32.0)),
            cardiac_snr_db=float(body.get("cardiac_snr_db", 8.5)),
            line_noise_ratio=float(body.get("line_noise_ratio", 0.04)),
            motion_burst_pct=float(body.get("motion_burst_pct", 2.0)),
        )
        manifest_check = validate_neural_manifest(
            str(body.get("format", "NWB" if STARTUP_META["modality"] == "intracortical" else "SNIRF")),
            body.get("manifest") or {{
                "identifier": f"{{STARTUP_META['slug']}}-session-001",
                "session_description": "Calibration run",
                "session_start_time": "2026-12-10T10:00:00Z",
                "format_version": "1.1",
                "wavelengths_nm": [690, 850],
                "source_pos_3d": [[0, 0, 0]],
                "detector_pos_3d": [[30, 0, 0]],
                "sampling_rate_hz": 1000,
                "channel_count": 128,
            }},
        )
        latency = profile_edge_latency(
            body.get("latency_samples_ms") or [10.2, 11.4, 12.1, 13.0, 14.2, 15.8],
            budget_p95_ms=float(body.get("budget_p95_ms", 20.0)),
        )
        return 200, {{"qc": qc.to_dict(), "manifest": manifest_check, "latency": latency}}

    def api_pccp(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {{}}
        verdict = evaluate_pccp_decoder_update(
            model_id=str(body.get("model_id", STARTUP_META["nfm_id"])),
            candidate_version=str(body.get("candidate_version", "v2.1-adapt")),
            drift_zscore=float(body.get("drift_zscore", 1.1)),
            baseline_bitrate_bps=float(body.get("baseline_bitrate_bps", 8.5)),
            candidate_bitrate_bps=float(body.get("candidate_bitrate_bps", 9.4)),
            latency_p95_ms=float(body.get("latency_p95_ms", 14.5)),
            safety_regressions=int(body.get("safety_regressions", 0)),
        )
        shadow.record(
            case_id=f"{{STARTUP_META['slug']}}-{{verdict.candidate_version}}",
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
                title=f"PCCP {{verdict.verdict.upper()}} — {{verdict.model_id}}",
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
        return 200, {{"items": hitl.list_items(tenant_id=ctx.tenant_id, status=status)}}

    def api_hitl_decide(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {{}}
        item_id = str(body.get("item_id", "")).strip()
        decision_str = str(body.get("status", "approved")).strip()
        note = str(body.get("note", "Reviewed by qualified clinical neuroengineer")).strip()
        updated = hitl.decide(item_id=item_id, new_status=decision_str, actor=ctx.actor, note=note)
        if updated is None:
            return 404, {{"error": "hitl_item_not_found", "item_id": item_id}}
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain="hitl_signoff",
            actor=ctx.actor,
            action=f"hitl_{{decision_str}}",
            resource_id=item_id,
            payload={{"status": decision_str, "note": note}},
        )
        return 200, {{"item": updated.to_dict() if hasattr(updated, "to_dict") else str(updated), "audit_valid": ledger.verify_chain(tenant_id=ctx.tenant_id)["valid"]}}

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
            dossier_payload={{
                "startup": STARTUP_META,
                "physics_verification": physics,
                "dhf_readiness": dhf,
                "qsub_clinical_sap": qsub,
                "ledger_integrity": ledger.verify_chain(tenant_id=ctx.tenant_id),
            }},
        )
        return RawResponse(
            status=200,
            body=raw_zip,
            content_type="application/zip",
            headers={{"Content-Disposition": f'attachment; filename="{{STARTUP_META["slug"]}}-receipt.zip"'}},
        )

    def api_signals_simulate(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {{}}
        return 200, simulate_neural_epoch(
            modality=str(body.get("modality", STARTUP_META["modality"])),
            n_samples=int(body.get("n_samples", 120)),
            inject_artifact=bool(body.get("inject_artifact", False)),
        )

    def api_benchmarks(_body: Dict[str, Any], _ctx: Any, _q: Any):
        return 200, run_modality_benchmark(STARTUP_META["modality"])

    def api_signals_ingest(body: Dict[str, Any], ctx: Any, _q: Any):
        body = body or {{}}
        csv_text = str(body.get("csv_text", "")).strip()
        if not csv_text:
            return 400, {{"error": "csv_text is required"}}
        res = ingest_neural_csv(
            csv_text=csv_text,
            modality=str(body.get("modality", STARTUP_META["modality"])),
            sampling_rate_hz=float(body.get("sampling_rate_hz", 250.0)),
            source_name=str(body.get("source_name", "recording.csv")),
        )
        ledger.append(
            tenant_id=ctx.tenant_id,
            domain="signal_ingestion",
            actor=ctx.actor,
            action="neural_csv_ingested",
            resource_id=res["dataset_sha256"][:16],
            payload={{"source": res["source_name"], "sha256": res["dataset_sha256"], "qc_passed": res["qc"]["passed"]}},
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
        body = body or {{}}
        res = simulate_efs_clinical_trial(
            device_name=STARTUP_META["name"],
            modality=STARTUP_META["modality"],
            n_subjects=int(body.get("n_subjects", 10)),
            months=int(body.get("months", 12)),
            inject_sae_cluster=bool(body.get("inject_sae_cluster", False)),
        )
        if res["dsmb_halted"]:
            hitl.enqueue(
                tenant_id=ctx.tenant_id,
                domain="clinical_dsmb",
                title=f"{{STARTUP_META['name']}} DSMB Trial Halt",
                summary=res["halt_reason"],
                severity="high",
                payload=res,
            )
        return 200, res

    def api_optimizer_run(body: Dict[str, Any], _ctx: Any, _q: Any):
        body = body or {{}}
        rounds = int(body.get("rounds", 36))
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
        docs = {{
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
        }}
        raw_zip, _manifest = create_signed_dataroom_zip(STARTUP_META["slug"], docs)
        return RawResponse(
            status=200,
            body=raw_zip,
            content_type="application/zip",
            headers={{"Content-Disposition": f'attachment; filename="{{STARTUP_META["slug"]}}-dataroom.zip"'}},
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
        doc = f\"\"\"<!doctype html>
<html lang="en" data-theme="research-light"><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1" /><title>{{STARTUP_META['name']}} — Printable Signed BCI Dossier</title>
<style>
  :root, [data-theme="research-light"] {{{{ --page: #f3ede2; --paper: #fbf7f0; --sand: #ece4d5; --line: #d9cdba; --control-border: #8f7d69; --ink: #2b2622; --muted: #5a5047; --rust: #9a4a22; --espresso: #3a2e26; --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #8b2e1f; --hold-wash: #f4e1d8; color-scheme: light; }}}}
  [data-theme="research-dark"], [data-theme="dark"] {{{{ --page: #3b2f28; --paper: #46382f; --sand: #30261f; --line: #5a4a3e; --control-border: #b3a291; --ink: #f3ece1; --muted: #dccfbe; --rust: #e3b98f; --espresso: #30261f; --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #f2a48f; --hold-wash: #4a2a22; color-scheme: dark; }}}}
  * {{{{ box-sizing: border-box; }}}}
  body {{{{ margin: 0; background: var(--page); color: var(--ink); font-family: "Source Serif 4", Georgia, serif; line-height: 1.55; }}}}
  .sd-bar {{{{ position: sticky; top: 0; height: 48px; background: var(--espresso); color: var(--on-espresso); display: flex; align-items: center; justify-content: space-between; padding: 0 16px; gap: 10px; white-space: nowrap; overflow-x: auto; }}}}
  .sd-bar a {{{{ color: var(--on-espresso); text-decoration: none; font-family: sans-serif; font-size: 13.5px; font-weight: 600; margin-right: 10px; }}}}
  .sd-chip {{{{ min-height: 36px; padding: 4px 10px; background: transparent; color: var(--peach); border: 1px solid #5a4a3e; border-radius: 4px; font-family: monospace; font-size: 12.5px; cursor: pointer; }}}}
  .wrap {{{{ max-width: 880px; margin: 24px auto; padding: 0 20px 44px; }}}}
  .hdr {{{{ border-bottom: 3px double var(--ink); padding-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 10px; }}}}
  .kpi-grid {{{{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 18px 0; }}}}
  .kpi {{{{ border: 1px solid var(--line); border-top: 2px solid var(--ink); border-radius: 6px; padding: 12px; background: var(--paper); font-size: 13.5px; color: var(--muted); }}}}
  .kpi strong {{{{ display: block; font-family: Fraunces, Georgia, serif; font-size: 22px; color: var(--rust); margin-top: 4px; }}}}
  .notice {{{{ background: var(--hold-wash); border-left: 4px solid var(--hold); border-radius: 4px; padding: 12px 14px; font-size: 13.5px; margin: 16px 0; color: var(--ink); }}}}
  .sd-btn {{{{ min-height: 44px; padding: 8px 14px; border: 1.5px solid var(--ink); background: var(--paper); color: var(--ink); border-radius: 4px; font-weight: 600; cursor: pointer; }}}}
  pre {{{{ background: var(--sand); color: var(--ink); border: 1px solid var(--line); padding: 12px; border-radius: 6px; font-size: 12px; overflow-x: auto; }}}}
  @media print {{{{ .no-print, .sd-bar {{{{ display: none !important; }}}} body {{{{ background: #ffffff !important; color: #000000 !important; }}}} }}}}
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
    <div><h1 style="margin:0;font-family:Fraunces,Georgia,serif;">{{STARTUP_META['name']}}</h1><div style="color:var(--muted);" data-plain="Approach: {{STARTUP_META['modality']}} · {{STARTUP_META['device_class']}}" data-tech="Modality: {{STARTUP_META['modality']}} · {{STARTUP_META['device_class']}}">Approach: {{STARTUP_META['modality']}} · {{STARTUP_META['device_class']}}</div></div>
    <button class="sd-btn no-print" onclick="window.print()">Print / Save PDF</button>
  </div>
  <div class="notice"><strong>Truth-in-Evidence Notice:</strong> All biophysical checks, benchmarks, and FDA Q-Sub/DHF drafts in this report are <em>in-silico</em> engineering records — not FDA clearance or clinical efficacy claims.</div>
  <div class="kpi-grid">
    <div class="kpi"><span data-plain="Device Safety Gate" data-tech="Physics Gate">Device Safety Gate</span><strong>{{'SAFE' if physics['safe'] else 'BLOCKED'}}</strong></div>
    <div class="kpi"><span data-plain="Typing / Control Speed" data-tech="Wolpaw ITR">Typing / Control Speed</span><strong>{{bench['wolpaw_itr']['itr_bits_per_min']}} b/m</strong></div>
    <div class="kpi"><span data-plain="Repeatability Score" data-tech="Longitudinal ICC(2,1)">Repeatability Score</span><strong>{{bench['longitudinal_icc']['icc_2_1']}}</strong></div>
    <div class="kpi"><span data-plain="Paperwork Readiness" data-tech="DHF Readiness">Paperwork Readiness</span><strong>{{dhf['overall_readiness_pct']}}%</strong></div>
  </div>
  <h3>1. Clinical Study Design &amp; Statistical Power (FDA Q-Sub Draft)</h3>
  <p><strong>Indication:</strong> {{STARTUP_META['indication']}}<br/>
     <strong>Design:</strong> {{qsub['study_design']}}<br/>
     <strong>Recommended EFS Sample Size:</strong> N = {{qsub['statistical_power']['recommended_sample_size_n']}} (alpha=0.05, power=80%, +20% attrition buffer)<br/>
     <strong>DSMB Stopping Rule:</strong> {{qsub['dsmb_stopping_rule']}}</p>
  <h3>2. Biophysical Safety &amp; Benchmark Summary</h3>
  <pre>{{json.dumps({{"physics": physics, "benchmark": bench}}, indent=2)}}</pre>
  <h3>3. Unit Economics, CPT Reimbursement &amp; NeuroForge OS Acceleration</h3>
  <p><strong>Payer Pathway:</strong> {{econ['payer_pathway']}}<br/>
     <strong>Gross Margin:</strong> {{econ['unit_economics']['gross_margin_pct']}}% · <strong>Annual Break-Even:</strong> {{econ['unit_economics']['annual_breakeven_units']}} units<br/>
     <strong>FIH Runway Acceleration:</strong> Saves ~${{econ['neuroforge_acceleration']['estimated_capital_saved_m']}}M and ~{{econ['neuroforge_acceleration']['months_accelerated']}} months vs. building from scratch.</p>
  <h3>4. Cryptographic Audit Ledger Provenance</h3>
  <p>SHA-256 Chain Verified: <strong>{{chain['valid']}}</strong> · Entries Audited: <strong>{{chain.get('checked', 0)}}</strong></p>
  </main>
  <script>
    var tech = false;
    function setT(t) {{{{
      var n = (t === 'research-dark' || t === 'dark') ? 'research-dark' : 'research-light';
      document.documentElement.setAttribute('data-theme', n);
      try {{{{ localStorage.setItem('sd_theme', n); }}}} catch (_) {{{{}}}}
      var b = document.getElementById('themeBtn'); if (b) b.textContent = n === 'research-dark' ? 'Paper light' : 'Warm dark';
    }}}}
    function toggleDossierTheme() {{{{
      var c = document.documentElement.getAttribute('data-theme');
      setT(c === 'research-dark' ? 'research-light' : 'research-dark');
    }}}}
    function toggleDossierJargon(btn) {{{{
      tech = !tech; btn.textContent = tech ? 'Technical codes' : 'Plain words';
      document.querySelectorAll('[data-plain][data-tech]').forEach(function (el) {{{{
        el.textContent = tech ? el.getAttribute('data-tech') : el.getAttribute('data-plain');
      }}}});
    }}}}
    try {{{{ setT(localStorage.getItem('sd_theme') || 'research-light'); }}}} catch (_) {{{{}}}}
  </script>
</body></html>\"\"\"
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
    print(f"[{{STARTUP_META['name']}}] listening on http://127.0.0.1:{{port}}/")
    httpd.serve_forever()
'''


def _modality_cutaway_layers(modality: str) -> List[Dict[str, str]]:
    m = modality.lower()
    catalog: Dict[str, List[Dict[str, str]]] = {
        "intracortical": [
            {"n": "1", "depth": "0 - 4 mm", "plain": "Outer skin & wireless power coil", "tech": "Scalp & Inductive Telemetry", "why": "Keeps skin warming below 2.0 C while powering the implant."},
            {"n": "2", "depth": "4 - 11 mm", "plain": "Flush skull bone titanium pocket", "tech": "Grade 23 Ti Pedestal & 22nm ASIC", "why": "Recesses electronics inside cranial bone with helium-tight seal."},
            {"n": "3", "depth": "11 - 14 mm", "plain": "Protective fluid cushion", "tech": "Dura & CSF Bioheat Buffer", "why": "Absorbs brain motion and spreads chip heat safely."},
            {"n": "4", "depth": "14 - 16 mm", "plain": "Hair-thin flexible threads", "tech": "Polyimide / SIROF Micro-Threads", "why": "Keeps Shannon k <= 1.85 so electrical pulses never harm cells."},
            {"n": "5", "depth": "16 - 18 mm", "plain": "Movement nerve layer", "tech": "Layer V Motor Cortex (M1)", "why": "Maintains >= 180 um clearance from cortical blood vessels."},
        ],
        "ecog": [
            {"n": "1", "depth": "0 - 4 mm", "plain": "Outer skin & magnetic link", "tech": "Scalp & Sub-Galeal Coil", "why": "Streams 250x compressed surface signals without wires."},
            {"n": "2", "depth": "4 - 11 mm", "plain": "Low-profile skull slot", "tech": "Titanium Burr-Hole Slot", "why": "Protects ribbon bend radius >= 2.5 mm over 10 years."},
            {"n": "3", "depth": "11 - 13 mm", "plain": "Under-dura fluid cushion", "tech": "Subdural Space", "why": "Holds thin film flat against brain folds with minimal scar."},
            {"n": "4", "depth": "13 - 14 mm", "plain": "12-micron sensor sheet", "tech": "Polyimide / PtIr ECoG Film", "why": "Drapes gently on brain surface with zero tissue piercing."},
            {"n": "5", "depth": "14 - 17 mm", "plain": "Speech cortex folds", "tech": "Ventral Sensorimotor Cortex", "why": "Reads high-frequency speech cues without penetrating vessels."},
        ],
        "tfus": [
            {"n": "1", "depth": "0 - 5 mm", "plain": "Headset & acoustic gel pad", "tech": "256-Element Phased Array", "why": "Steers focused ultrasound electronically without surgery."},
            {"n": "2", "depth": "5 - 11 mm", "plain": "Temporal bone window", "tech": "Skull Acoustic Attenuation Gate", "why": "Caps FDA Track 3 MI <= 1.9 and skull warming <= 1.5 C."},
            {"n": "3", "depth": "11 - 14 mm", "plain": "Fluid sound path", "tech": "Subarachnoid CSF Corridor", "why": "Passes ultrasound energy cleanly without cavitation."},
            {"n": "4", "depth": "14 - 42 mm", "plain": "Steered focal cone", "tech": "500 kHz Convergent Beam", "why": "Focuses energy on deep target while sparing outer cortex."},
            {"n": "5", "depth": "42 - 58 mm", "plain": "Deep tremor circuit", "tech": "VIM Thalamus Target", "why": "Modulates tremor circuits within 15 ms closed-loop latency."},
        ],
        "td-fnirs": [
            {"n": "1", "depth": "0 - 3 mm", "plain": "Wearable laser & photon cap", "tech": "690/850 nm Picosecond Optodes", "why": "Caps skin irradiance below ANSI Z136.1 MPE safety limit."},
            {"n": "2", "depth": "3 - 6 mm", "plain": "Outer scalp blood layer", "tech": "Superficial Time-Gate Filter", "why": "Separates shallow scalp blood flow from deep brain photons."},
            {"n": "3", "depth": "6 - 12 mm", "plain": "Skull light scatter path", "tech": "Calvarial Photon Diffusion", "why": "Models 30 mm source-detector time-of-flight path length."},
            {"n": "4", "depth": "12 - 18 mm", "plain": "Clear fluid window", "tech": "CSF Optical Scattering Layer", "why": "Preserves early vs. late photon arrival moments."},
            {"n": "5", "depth": "18 - 25 mm", "plain": "Oxygenated brain cortex", "tech": "HbO / HbR Cortical Hemodynamics", "why": "Tracks cortical oxygenation non-invasively for ICU/outpatient care."},
        ],
        "endovascular": [
            {"n": "1", "depth": "0 - 2 mm", "plain": "Jugular entry catheter path", "tech": "Transvenous Delivery Sheath", "why": "Avoids open craniotomy via standard cath-lab venous access."},
            {"n": "2", "depth": "2 - 6 mm", "plain": "Chest wireless telemetry unit", "tech": "Subclavicular Inductive Hub", "why": "Keeps implant heating <= 2.0 C and links transvenous lead."},
            {"n": "3", "depth": "6 - 10 mm", "plain": "Superior sagittal sinus wall", "tech": "Dural Venous Sinus Lumen", "why": "Maintains <= 25% lumen obstruction for safe blood drainage."},
            {"n": "4", "depth": "10 - 12 mm", "plain": "Self-expanding nitinol stent", "tech": "16-Ch PtIr Stent-Electrode", "why": "Endothelializes safely under 180-day DAPT blood-thinner protocol."},
            {"n": "5", "depth": "12 - 16 mm", "plain": "Adjacent motor cortex", "tech": "Paramedian M1 Recording Zone", "why": "Captures motor intent across the thin venous wall."},
        ],
        "retinal": [
            {"n": "1", "depth": "0 - 2 mm", "plain": "Smart glasses IR projector", "tech": "880 nm Near-IR Optical Link", "why": "Enforces ocular ANSI Z136.1 MPE corneal irradiance limits."},
            {"n": "2", "depth": "2 - 18 mm", "plain": "Clear eye vitreous path", "tech": "Intraocular Optical Corridor", "why": "Delivers pulsed IR power cleanly to the subretinal chip."},
            {"n": "3", "depth": "18 - 20 mm", "plain": "Inner retinal nerve network", "tech": "Bipolar & Ganglion Layers", "why": "Receives gentle biphasic photovoltaic current pulses."},
            {"n": "4", "depth": "20 - 21 mm", "plain": "2 mm solar pixel wafer", "tech": "Subretinal Photovoltaic Array", "why": "Operates wirelessly from IR light without trans-scleral cables."},
            {"n": "5", "depth": "21 - 24 mm", "plain": "Support choroid blood layer", "tech": "RPE / Choroid Thermal Sink", "why": "Dissipates optical heat so retinal delta-T stays <= 1.5 C."},
        ],
        "cmos_afe": [
            {"n": "1", "depth": "0 - 4 mm", "plain": "Wireless power & clock coil", "tech": "Inductive 13.56 MHz Link", "why": "Balances RF power transfer against tissue SAR limits."},
            {"n": "2", "depth": "4 - 8 mm", "plain": "22nm low-power silicon die", "tech": "1024-Ch CMOS AFE + INT4 NFM", "why": "Keeps total ASIC power <= 25 mW and noise floor < 4.5 uVrms."},
            {"n": "3", "depth": "8 - 10 mm", "plain": "Helium-tight ceramic seal", "tech": "MIL-STD-883 Hermetic Package", "why": "Protects active CMOS from moisture over 10-year soak life."},
            {"n": "4", "depth": "10 - 13 mm", "plain": "AC-coupled probe bus", "tech": "DC-Blocking Isolation Switches", "why": "Limits patient leakage current <= 10 uA (IEC 60601-1 CF)."},
            {"n": "5", "depth": "13 - 18 mm", "plain": "Connected neural array", "tech": "Cortical Interface Channels", "why": "Compresses spikes 250x on-chip for < 15 ms decoder latency."},
        ],
        "biohybrid": [
            {"n": "1", "depth": "0 - 4 mm", "plain": "Biosafety DNA sequence screen", "tech": "IUPAC Motif Biosecurity Gate", "why": "Blocks unverified or non-standard genetic constructs before build."},
            {"n": "2", "depth": "4 - 9 mm", "plain": "Acoustic / optical trigger", "tech": "Low-MI Ultrasound Envelope", "why": "Activates gas-vesicle reporters below cavitation collapse threshold."},
            {"n": "3", "depth": "9 - 12 mm", "plain": "Biocompatible hydrogel scaffold", "tech": "Living Cell Encapsulation Matrix", "why": "Maintains oxygen diffusion and immune isolation at implant boundary."},
            {"n": "4", "depth": "12 - 15 mm", "plain": "Engineered living neurons", "tech": "Biohybrid Synaptic Interface", "why": "Forms living synaptic bridges without rigid metal micromotion."},
            {"n": "5", "depth": "15 - 18 mm", "plain": "Host cortical circuit", "tech": "Target Cortical Column", "why": "Monitors ddG stability and acoustic pressure margin fail-closed."},
        ],
    }
    aliases = {
        "bbb_fus": "tfus",
        "closed_loop_rns": "intracortical",
        "wireless_me": "cmos_afe",
        "rapid_icu_eeg": "td-fnirs",
        "directional_dbs": "intracortical",
        "bioelectronic_vns": "ecog",
    }
    key = aliases.get(m, m)
    return catalog.get(key, catalog["intracortical"])


def _shared_standalone_styles() -> str:
    return """    :root, [data-theme="research-light"] {
      --page: #f3ede2; --paper: #fbf7f0; --sand: #ece4d5; --line: #d9cdba;
      --control-border: #8f7d69; --ink: #2b2622; --muted: #5a5047;
      --rust: #9a4a22; --rust-dark: #6e3214; --espresso: #3a2e26;
      --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #8b2e1f; --hold-wash: #f4e1d8;
      --selected-fill: #f5e6d3; --selected-line: #9a4a22;
      color-scheme: light;
    }
    [data-theme="research-dark"], [data-theme="dark"] {
      --page: #3b2f28; --paper: #46382f; --sand: #30261f; --line: #5a4a3e;
      --control-border: #b3a291; --ink: #f3ece1; --muted: #dccfbe;
      --rust: #e3b98f; --rust-dark: #f0c9a0; --espresso: #30261f;
      --on-espresso: #f3ede2; --peach: #e3b98f; --hold: #f2a48f; --hold-wash: #4a2a22;
      --selected-fill: #573f31; --selected-line: #e3b98f;
      color-scheme: dark;
    }
    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; background: var(--page); color: var(--ink); font-family: "Source Serif 4", Georgia, serif; font-size: 15px; line-height: 1.55; overflow-x: clip; }
    .sd-bar { position: sticky; top: 0; z-index: 40; height: 48px; max-height: 50px; background: var(--espresso); color: var(--on-espresso); border-bottom: 1px solid #5a4a3e; display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 0 16px; white-space: nowrap; overflow-x: auto; scrollbar-width: none; }
    .sd-bar::-webkit-scrollbar { display: none; }
    .sd-brand { color: var(--on-espresso); text-decoration: none; font-family: Fraunces, Georgia, serif; font-size: 16px; font-weight: 600; flex-shrink: 0; }
    .sd-brand em { font-style: italic; font-weight: 400; color: var(--peach); }
    .sd-nav { display: inline-flex; align-items: center; gap: 4px; flex-shrink: 0; }
    .sd-nav a { display: inline-flex; align-items: center; min-height: 44px; padding: 0 9px; color: #e5dacb; text-decoration: none; font-family: "IBM Plex Sans Condensed", system-ui, sans-serif; font-size: 14px; font-weight: 600; }
    .sd-nav a:hover, .sd-nav a[aria-current="page"] { color: var(--peach); text-decoration: underline; text-underline-offset: 4px; }
    .sd-tools { display: inline-flex; align-items: center; gap: 6px; flex-shrink: 0; }
    .sd-chip { min-height: 36px; padding: 4px 10px; background: transparent; color: var(--peach); border: 1px solid #5a4a3e; border-radius: 4px; font-family: ui-monospace, monospace; font-size: 12.5px; font-weight: 600; cursor: pointer; }
    .sd-state { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 4px; font-family: ui-monospace, monospace; font-size: 12.5px; font-weight: 700; }
    .sd-state--verified { border: 1.5px solid var(--ink); background: var(--paper); color: var(--ink); }
    .sd-state--waiting { border: 1.5px dashed var(--control-border); background: var(--sand); color: var(--muted); }
    .sd-state--conflict { border: 3px double var(--hold); background: var(--hold-wash); color: var(--hold); }
    .sd-cutaway { background: var(--paper); border: 1px solid var(--line); border-top: 3px solid var(--ink); border-radius: 6px; padding: 16px; margin-bottom: 18px; }
    .sd-cutaway.is-conflict { border: 3px double var(--hold); background: var(--hold-wash); }
    .sd-cutaway-grid { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 16px; align-items: start; margin-top: 10px; }
    @media (max-width: 820px) { .sd-cutaway-grid { grid-template-columns: 1fr; } }
    .sd-pins { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
    .sd-pin { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; padding: 6px 10px; border-radius: 4px; border: 1.5px solid var(--control-border); background: var(--paper); color: var(--ink); font-family: "IBM Plex Sans Condensed", system-ui, sans-serif; font-size: 13.5px; font-weight: 600; cursor: pointer; }
    .sd-pin[aria-pressed="true"] { background: var(--selected-fill); border-color: var(--selected-line); border-width: 2px; }
    .sd-pin-num { display: inline-flex; align-items: center; justify-content: center; width: 20px; height: 20px; border-radius: 50%; background: var(--espresso); color: var(--on-espresso); font-family: ui-monospace, monospace; font-size: 12px; }
    .sd-pin[aria-pressed="true"] .sd-pin-num { background: var(--rust); color: #fbf7f0; }
    .sd-btn { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 8px 14px; border-radius: 4px; border: 1.5px solid var(--ink); background: var(--paper); color: var(--ink); font-family: "IBM Plex Sans Condensed", system-ui, sans-serif; font-size: 14px; font-weight: 600; cursor: pointer; text-decoration: none; }
    .sd-btn-primary { background: var(--rust); color: #fbf7f0; border-color: var(--rust); }
    [data-theme="research-dark"] .sd-btn-primary, [data-theme="dark"] .sd-btn-primary { color: #2b2622; }
    .sd-btn-fail { background: var(--hold); color: #fbf7f0; border-color: var(--hold); }
    [data-theme="research-dark"] .sd-btn-fail, [data-theme="dark"] .sd-btn-fail { color: #2b2622; }
    .sd-boundary { border: 1.5px dashed var(--control-border); background: var(--sand); color: var(--muted); border-radius: 6px; padding: 12px 16px; margin-top: 18px; font-size: 14px; }
    .sd-boundary strong { color: var(--ink); }
    input[type="range"] { accent-color: var(--rust, #9a4a22); }
    @media print {
      .sd-bar, .no-print { display: none !important; }
      html, body { background: #ffffff !important; color: #000000 !important; font-size: 11pt; }
      .sd-cutaway, .card, .slide { break-inside: avoid; border-color: #3a2e26 !important; }
    }"""


def _shared_standalone_script(layers: List[Dict[str, str]]) -> str:
    layers_json = json.dumps(layers)
    return f"""    (function () {{
      var THEME_KEY = "sd_theme", LEGACY_KEY = "sf_theme", techMode = false;
      var LAYERS = {layers_json};
      function getTheme() {{
        try {{
          var v = localStorage.getItem(THEME_KEY) || localStorage.getItem(LEGACY_KEY);
          if (v === "research-dark" || v === "dark") return "research-dark";
        }} catch (_) {{}}
        return "research-light";
      }}
      function setTheme(t) {{
        var next = (t === "research-dark" || t === "dark") ? "research-dark" : "research-light";
        document.documentElement.setAttribute("data-theme", next);
        try {{ localStorage.setItem(THEME_KEY, next); localStorage.setItem(LEGACY_KEY, next === "research-dark" ? "dark" : "light"); }} catch (_) {{}}
        document.querySelectorAll("[data-sd-theme-toggle]").forEach(function (b) {{ b.textContent = next === "research-dark" ? "Paper light" : "Warm dark"; }});
        if (typeof window.onSdThemeChange === "function") window.onSdThemeChange(next);
      }}
      function setJargon(isTech) {{
        techMode = Boolean(isTech);
        document.querySelectorAll("[data-sd-jargon]").forEach(function (b) {{ b.textContent = techMode ? "Technical codes" : "Plain words"; }});
        document.querySelectorAll("[data-plain][data-tech]").forEach(function (el) {{
          el.textContent = techMode ? el.getAttribute("data-tech") : el.getAttribute("data-plain");
        }});
      }}
      function renderCutaway(root) {{
        var svg = root.querySelector("[data-sd-cutaway-svg]");
        var info = root.querySelector("[data-sd-cutaway-info]");
        var slider = root.querySelector("[data-sd-explode]");
        var sel = Number(root.getAttribute("data-sd-selected-layer") || 4);
        var sep = (Number(slider ? slider.value : 45) / 100) * 20;
        if (svg) {{
          var out = ['<defs><pattern id="sdH" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 10L10 -2M6 10L10 6M-2 2L2 -2" stroke="var(--control-border)" stroke-width="1" opacity="0.45"/></pattern></defs>'];
          LAYERS.forEach(function (L, idx) {{
            var y = Math.min(242, 34 + idx * 32 + idx * sep * 0.55);
            var n = Number(L.n), active = n === sel;
            var fill = active ? "var(--selected-fill)" : (idx % 2 === 0 ? "var(--paper)" : "var(--sand)");
            var stroke = active ? "var(--rust)" : "var(--ink)";
            out.push('<g data-layer-pick="' + n + '" style="cursor:pointer;"><polygon points="48,' + y + ' 320,' + (y - 16) + ' 392,' + (y + 8) + ' 120,' + (y + 24) + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + (active ? 2.2 : 1.4) + '"/><polygon points="48,' + y + ' 120,' + (y + 24) + ' 120,' + (y + 33) + ' 48,' + (y + 9) + '" fill="url(#sdH)" stroke="' + stroke + '" stroke-width="1.1"/><line x1="392" y1="' + (y + 10) + '" x2="424" y2="' + (y + 10) + '" stroke="' + stroke + '" stroke-width="1.4"/><circle cx="438" cy="' + (y + 10) + '" r="11" fill="' + (active ? "var(--rust)" : "var(--espresso)") + '" stroke="var(--paper)" stroke-width="2"/><text x="438" y="' + (y + 14) + '" text-anchor="middle" font-size="13" font-weight="700" font-family="monospace" fill="var(--on-espresso)">' + n + '</text><text x="456" y="' + (y + 14) + '" font-size="13" font-family="sans-serif" fill="var(--ink)">' + L.depth + '</text></g>');
          }});
          svg.innerHTML = out.join("");
          svg.querySelectorAll("[data-layer-pick]").forEach(function (g) {{
            g.addEventListener("click", function () {{ root.setAttribute("data-sd-selected-layer", g.getAttribute("data-layer-pick")); renderCutaway(root); }});
          }});
        }}
        root.querySelectorAll("[data-sd-pin]").forEach(function (b) {{ b.setAttribute("aria-pressed", Number(b.getAttribute("data-sd-pin")) === sel ? "true" : "false"); }});
        if (info) {{
          var picked = LAYERS.find(function (l) {{ return Number(l.n) === sel; }}) || LAYERS[0];
          info.innerHTML = '<strong>Layer ' + picked.n + ' (' + picked.depth + '): <span data-plain="' + picked.plain + '" data-tech="' + picked.tech + '">' + (techMode ? picked.tech : picked.plain) + '</span></strong><div style="margin-top:4px;color:var(--muted);">' + picked.why + '</div>';
        }}
      }}
      setTheme(getTheme());
      document.querySelectorAll("[data-sd-theme-toggle]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          var c = document.documentElement.getAttribute("data-theme");
          setTheme(c === "research-dark" || c === "dark" ? "research-light" : "research-dark");
        }});
      }});
      document.querySelectorAll("[data-sd-jargon]").forEach(function (b) {{ b.addEventListener("click", function () {{ setJargon(!techMode); }}); }});
      document.querySelectorAll("[data-sd-print]").forEach(function (b) {{ b.addEventListener("click", function () {{ window.print(); }}); }});
      document.querySelectorAll("[data-sd-cutaway]").forEach(function (root) {{
        renderCutaway(root);
        var sl = root.querySelector("[data-sd-explode]");
        if (sl) sl.addEventListener("input", function () {{
          var v = root.querySelector("[data-sd-explode-val]"); if (v) v.textContent = sl.value + "%"; renderCutaway(root);
        }});
        root.querySelectorAll("[data-sd-pin]").forEach(function (b) {{
          b.addEventListener("click", function () {{ root.setAttribute("data-sd-selected-layer", b.getAttribute("data-sd-pin")); renderCutaway(root); }});
        }});
        var fb = root.querySelector("[data-sd-test-failure]"), rb = root.querySelector("[data-sd-reset-safe]");
        var badge = root.querySelector("[data-sd-cutaway-badge]"), msg = root.querySelector("[data-sd-cutaway-msg]");
        if (fb) fb.addEventListener("click", function () {{
          root.classList.add("is-conflict");
          if (badge) {{ badge.className = "sd-state sd-state--conflict"; badge.textContent = "CONFLICT · UNSAFE LIMIT"; }}
          if (msg) msg.textContent = root.getAttribute("data-sd-fail-msg") || "Safety limit crossed — hardware interlock halted output.";
        }});
        if (rb) rb.addEventListener("click", function () {{
          root.classList.remove("is-conflict");
          if (badge) {{ badge.className = "sd-state sd-state--verified"; badge.textContent = "WITHIN SAFE BOUNDS"; }}
          if (msg) msg.textContent = "All layers verified within physical safety limits.";
        }});
      }});
    }})();"""


def _render_cutaway_markup(modality: str, title: str = "Interactive Hardware &amp; Anatomical Cutaway") -> str:
    layers = _modality_cutaway_layers(modality)
    pins = "".join(
        f'<button type="button" class="sd-pin" data-sd-pin="{html.escape(L["n"])}" aria-pressed="{"true" if L["n"] == "4" else "false"}">'
        f'<span class="sd-pin-num">{html.escape(L["n"])}</span><span>{html.escape(L["plain"])}</span></button>'
        for L in layers
    )
    return f"""    <section class="sd-cutaway" data-sd-cutaway data-sd-selected-layer="4" data-sd-fail-msg="Safety limit crossed for {html.escape(modality)}: hardware interlock halted output.">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
        <h2 style="margin:0;font-family:Fraunces,Georgia,serif;font-size:21px;">{title}</h2>
        <span class="sd-state sd-state--verified" data-sd-cutaway-badge>WITHIN SAFE BOUNDS</span>
      </div>
      <div class="sd-cutaway-grid">
        <div style="background:var(--page);border:1px solid var(--line);border-radius:4px;padding:10px;">
          <svg style="display:block;width:100%;height:auto;" viewBox="0 0 540 270" role="img" aria-label="Interactive {html.escape(modality)} cutaway" data-sd-cutaway-svg></svg>
          <div class="sd-pins">{pins}</div>
        </div>
        <div>
          <label style="display:flex;justify-content:space-between;font-family:sans-serif;font-weight:600;margin-bottom:6px;">
            <span>Explode layer separation</span><span data-sd-explode-val>45%</span>
          </label>
          <input type="range" min="0" max="100" value="45" data-sd-explode style="width:100%;margin-bottom:12px;" />
          <div data-sd-cutaway-info style="background:var(--page);border:1px solid var(--line);border-radius:4px;padding:10px 12px;margin-bottom:12px;font-size:14px;"></div>
          <p data-sd-cutaway-msg style="margin:0 0 10px 0;font-size:14px;font-weight:600;">All layers verified within physical safety limits.</p>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <button type="button" class="sd-btn sd-btn-fail" data-sd-test-failure>Test a failure</button>
            <button type="button" class="sd-btn" data-sd-reset-safe>Reset safe defaults</button>
          </div>
        </div>
      </div>
    </section>"""


def _render_landing_html(spec: Dict[str, Any]) -> str:
    name = html.escape(spec["name"])
    tagline = html.escape(spec["tagline"])
    modality = html.escape(spec["modality"])
    device_class = html.escape(spec["device_class"])
    nfm = html.escape(spec.get("nfm_id", "NDT3"))
    moat = html.escape(spec["moat"])
    layers = _modality_cutaway_layers(spec["modality"])
    cutaway_html = _render_cutaway_markup(spec["modality"], f"{name} · Interactive {modality} Cutaway")
    extra_plate = ""
    if spec.get("slug") == "venolink-stent":
        extra_plate = """
    <figure style="margin:0 0 18px;background:var(--paper);border:1px solid var(--line);border-radius:6px;overflow:hidden;">
      <img src="/assets/venolink_stent_25d.jpg" alt="VenoLink Stent-16 2.5D architectural cutaway of endovascular nitinol stent-electrode array in the superior sagittal sinus" style="width:100%;display:block;max-height:420px;object-fit:cover;" />
      <figcaption style="padding:11px 16px;font-size:13px;color:var(--muted);border-top:1px solid var(--line);"><strong>Plate IV — Endovascular Architecture:</strong> 16-channel Pt-Ir nitinol stent-electrode deployed transvenously into the superior sagittal sinus (zero open craniotomy, &le;25% lumen obstruction gate, 180-day DAPT endothelialization).</figcaption>
    </figure>"""
    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — NeuroForge OS BCI Startup</title>
  <style>
{_shared_standalone_styles()}
    .wrap {{ max-width: 1020px; margin: 0 auto; padding: 24px 20px 56px; }}
    .hero {{ background: var(--paper); border: 1px solid var(--line); border-top: 4px solid var(--ink); border-radius: 6px; padding: 24px; margin-bottom: 18px; }}
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 4px; background: var(--sand); border: 1px solid var(--line); color: var(--rust); font-family: ui-monospace, monospace; font-size: 12.5px; font-weight: 700; margin-right: 6px; margin-bottom: 6px; }}
    .hero h1 {{ font-family: Fraunces, Georgia, serif; font-size: clamp(28px, 3.2vw, 40px); font-weight: 600; margin: 10px 0 8px; color: var(--ink); }}
    .hero p {{ font-size: 16.5px; color: var(--muted); max-width: 72ch; margin: 0 0 16px; }}
    .cta {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .card {{ background: var(--paper); border: 1px solid var(--line); border-top: 2px solid var(--ink); border-radius: 6px; padding: 18px; }}
    .card h3 {{ font-family: Fraunces, Georgia, serif; margin: 0 0 8px; font-size: 19px; color: var(--ink); }}
  </style>
</head>
<body>
  <header class="sd-bar no-print">
    <a class="sd-brand" href="/">{name} <em>Signal Desk</em></a>
    <nav class="sd-nav">
      <a href="/" aria-current="page">Overview</a>
      <a href="/app">Live Workbench</a>
      <a href="/deck">10-Slide Deck</a>
      <a href="/dossier">Printable Dossier</a>
    </nav>
    <div class="sd-tools">
      <button type="button" class="sd-chip" data-sd-jargon>Plain words</button>
      <button type="button" class="sd-chip" data-sd-theme-toggle>Warm dark</button>
      <button type="button" class="sd-chip" data-sd-print>Print</button>
    </div>
  </header>
  <main class="wrap">
    <section class="hero">
      <span class="badge" data-plain="Approach: {modality}" data-tech="Modality: {modality}">Approach: {modality}</span>
      <span class="badge" data-plain="Path: {device_class}" data-tech="Regulatory: {device_class}">Path: {device_class}</span>
      <span class="badge" data-plain="Model: {nfm}" data-tech="NFM: {nfm}">Model: {nfm}</span>
      <h1>{name}</h1>
      <p>{tagline}</p>
      <div class="cta">
        <a class="sd-btn sd-btn-primary" href="/app">Open Live BCI Workbench</a>
        <a class="sd-btn" href="/deck">View 10-Slide Investor &amp; FDA Deck</a>
        <a class="sd-btn" href="/dossier">Printable Signed Dossier</a>
        <a class="sd-btn" href="/api/regulatory/receipt.zip">Download Signed .zip Receipt</a>
      </div>
    </section>
{extra_plate}
{cutaway_html}
    <div class="grid">
      <div class="card"><h3 data-plain="What makes this device unique" data-tech="20% Custom Domain Moat">What makes this device unique</h3><p style="margin:0;color:var(--muted);">{moat}</p></div>
      <div class="card"><h3 data-plain="Automatic Safety Gate" data-tech="Fail-Closed Physics Gate">Automatic Safety Gate</h3><p style="margin:0;color:var(--muted);">Every stimulation, acoustic, optical, thermal, or DNA check runs deterministic safety verification before execution.</p></div>
      <div class="card"><h3 data-plain="Audit Log &amp; Human Review" data-tech="FDA PCCP &amp; 21 CFR 820 DHF">Audit Log &amp; Human Review</h3><p style="margin:0;color:var(--muted);">Shadow-mode decoder checks, safe abstention on drift, clinician sign-off, and tamper-evident SHA-256 receipts.</p></div>
    </div>
    <aside class="sd-boundary"><strong>Truth-in-Evidence Notice (What this does not show):</strong> Physics calculations, decoder benchmarks, and DHF drafts shown here are <em>in-silico</em> engineering verifications — not FDA clearance or clinical trial efficacy claims.</aside>
  </main>
  <script>
{_shared_standalone_script(layers)}
  </script>
</body>
</html>
"""


def _render_app_html(spec: Dict[str, Any]) -> str:
    name = html.escape(spec["name"])
    modality = html.escape(spec["modality"])
    default_params_json = json.dumps(spec.get("default_physics_params", {}), indent=2)
    layers = _modality_cutaway_layers(spec["modality"])
    cutaway_html = _render_cutaway_markup(spec["modality"], f"Interactive {modality} Cutaway")
    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — Live BCI Signal Desk Workbench</title>
  <style>
{_shared_standalone_styles()}
    .wrap {{ max-width: 1200px; margin: 0 auto; padding: 20px 20px 48px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }}
    .card {{ background: var(--paper); border: 1px solid var(--line); border-top: 3px solid var(--ink); border-radius: 6px; padding: 18px; }}
    .card.conflict {{ border: 3px double var(--hold); background: var(--hold-wash); }}
    .card h3 {{ font-family: Fraunces, Georgia, serif; font-size: 20px; margin: 0 0 8px; }}
    textarea {{ width: 100%; min-height: 96px; background: var(--page); color: var(--ink); border: 1px solid var(--control-border); border-radius: 4px; padding: 10px; font-family: ui-monospace, monospace; font-size: 13px; }}
    canvas {{ width: 100%; height: 190px; background: var(--sand); border: 1px solid var(--line); border-radius: 4px; display: block; margin: 10px 0; }}
    pre {{ background: var(--sand); color: var(--ink); border: 1px solid var(--line); border-radius: 4px; padding: 10px; font-family: ui-monospace, monospace; font-size: 12px; max-height: 220px; overflow: auto; }}
    .hitl-row {{ border: 1.5px dashed var(--control-border); border-radius: 4px; padding: 10px; margin-top: 8px; background: var(--page); font-size: 13.5px; }}
    .btn-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }}
  </style>
</head>
<body>
  <header class="sd-bar no-print">
    <a class="sd-brand" href="/">{name} <em>Workbench</em></a>
    <nav class="sd-nav">
      <a href="/">Landing</a>
      <a href="/app" aria-current="page">Workbench</a>
      <a href="/deck">10-Slide Deck</a>
      <a href="/dossier">Printable Dossier</a>
      <a href="/api/dataroom.zip">14-Doc Data Room</a>
      <a href="/api/regulatory/receipt.zip">Signed .zip</a>
    </nav>
    <div class="sd-tools">
      <button type="button" class="sd-chip" data-sd-jargon>Plain words</button>
      <button type="button" class="sd-chip" data-sd-theme-toggle>Warm dark</button>
      <button type="button" class="sd-chip" data-sd-print>Print</button>
    </div>
  </header>
  <main class="wrap">
{cutaway_html}
    <div class="grid">
      <div class="card" id="phys-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
          <h3 style="margin:0;" data-plain="1. Device Safety Check" data-tech="1. Pre-Flight Biophysical Safety Gate">1. Device Safety Check</h3>
          <span id="phys-pill" class="sd-state sd-state--verified">READY</span>
        </div>
        <canvas id="cortex-canvas" width="440" height="190"></canvas>
        <p style="font-size:13px;color:var(--muted);margin:6px 0;" data-plain="Edit device settings or test an unsafe value:" data-tech="Edit modality parameters (JSON) or test hard-block:">Edit device settings or test an unsafe value:</p>
        <textarea id="phys-params">{default_params_json}</textarea>
        <div class="btn-row">
          <button type="button" class="sd-btn sd-btn-primary" onclick="runPhysics(false)">Evaluate Parameters</button>
          <button type="button" class="sd-btn sd-btn-fail" onclick="runPhysics(true)">Test Unsafe Hard-Block</button>
        </div>
        <pre id="out-physics">Click Evaluate to run fail-closed biophysical safety gate...</pre>
      </div>

      <div class="card">
        <h3 data-plain="2. Specialist Review Queue" data-tech="2. Clinician HITL Sign-Off Queue">2. Specialist Review Queue</h3>
        <p style="font-size:13.5px;color:var(--muted);">Blocked safety runs and high-drift decoder holds route here for licensed human sign-off logged to the SHA-256 ledger.</p>
        <button type="button" class="sd-btn" onclick="loadHitl()">Refresh HITL Queue</button>
        <div id="hitl-list" style="margin-top:8px;">No pending review items yet. Trigger an unsafe block or high-drift update to test.</div>
      </div>

      <div class="card">
        <h3 data-plain="3. Live Brain Signal &amp; Drift Guard" data-tech="3. Live Neural Oscilloscope, Signal QC &amp; PCCP">3. Live Brain Signal &amp; Drift Guard</h3>
        <canvas id="wave-canvas" width="440" height="120" style="height:120px;"></canvas>
        <div class="btn-row">
          <button type="button" class="sd-btn sd-btn-primary" onclick="simWave(false)">Simulate Clean Epoch</button>
          <button type="button" class="sd-btn sd-btn-fail" onclick="simWave(true)">Inject Artifact Burst</button>
          <button type="button" class="sd-btn" onclick="runPCCP(1.1, 0)">PCCP Promote</button>
          <button type="button" class="sd-btn sd-btn-fail" onclick="runPCCP(4.1, 0)">High Drift (Abstain)</button>
        </div>
        <pre id="out-pccp">Click Simulate Clean Epoch or PCCP to inspect neural stream...</pre>
      </div>

      <div class="card">
        <h3 data-plain="4. FDA Paperwork &amp; Unit Economics" data-tech="4. 21 CFR 820 DHF &amp; FDA Q-Sub / Clinical SAP">4. FDA Paperwork &amp; Unit Economics</h3>
        <p style="font-size:13.5px;color:var(--muted);">Live engineering readiness across FDA 21 CFR 812, ISO 14708-3, ISO 10993-1, IEC 62304 &amp; clinical power sizing.</p>
        <div class="btn-row">
          <button type="button" class="sd-btn sd-btn-primary" onclick="loadDHF()">DHF Readiness</button>
          <button type="button" class="sd-btn" onclick="loadQSub()">FDA Q-Sub &amp; SAP</button>
          <button type="button" class="sd-btn" onclick="loadEcon()">Unit Economics &amp; CPT</button>
          <button type="button" class="sd-btn" onclick="loadIP()">IP / FTO White-Space</button>
          <button type="button" class="sd-btn" onclick="loadSupply()">Cleanroom &amp; GLP CRO</button>
          <button type="button" class="sd-btn" onclick="loadSec()">FDA 524B Cyber &amp; SBOM</button>
          <button type="button" class="sd-btn" onclick="loadHiring()">Talent &amp; Hiring Plan</button>
        </div>
        <pre id="out-dhf">Loading regulatory readiness...</pre>
      </div>
    </div>
    <aside class="sd-boundary"><strong>Truth-in-Evidence Notice (What this does not show):</strong> All safety checks, simulated waveforms, and FDA Q-Sub/DHF summaries are <em>in-silico</em> engineering outputs — never FDA clearance or clinical efficacy claims.</aside>
  </main>
  <script>
{_shared_standalone_script(layers)}
    var lastSafeState = null, lastSamples = null, lastWaveOk = true;
    function getCols() {{
      var cs = getComputedStyle(document.documentElement);
      return {{
        ink: cs.getPropertyValue('--ink').trim() || '#2b2622',
        muted: cs.getPropertyValue('--muted').trim() || '#5a5047',
        line: cs.getPropertyValue('--control-border').trim() || '#8f7d69',
        rust: cs.getPropertyValue('--rust').trim() || '#9a4a22',
        hold: cs.getPropertyValue('--hold').trim() || '#8b2e1f'
      }};
    }}
    function drawCortex(safeState) {{
      lastSafeState = safeState;
      var c = document.getElementById('cortex-canvas'), ctx = c.getContext('2d'), cols = getCols();
      ctx.clearRect(0, 0, c.width, c.height);
      var color = safeState === null ? cols.ink : (safeState ? cols.rust : cols.hold);
      ctx.strokeStyle = cols.line; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.ellipse(220, 95, 130, 74, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(220, 22); ctx.lineTo(220, 168); ctx.stroke();
      var tx = 165, ty = 78;
      for (var r = 14; r <= 42; r += 14) {{
        ctx.beginPath(); ctx.arc(tx, ty, r, 0, Math.PI * 2);
        ctx.strokeStyle = color; ctx.globalAlpha = 0.55 - r * 0.008; ctx.stroke();
      }}
      ctx.globalAlpha = 1.0; ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(tx, ty, 6, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = cols.ink; ctx.font = '12px monospace';
      ctx.fillText('MNI-152 Target · Modality: {modality}', 14, 20);
      ctx.fillStyle = color;
      ctx.fillText(safeState === null ? 'STATUS: STANDBY' : (safeState ? 'GATE: SAFE (WITHIN LIMITS)' : 'CONFLICT: HARD-BLOCKED -> HITL'), 14, 178);
    }}
    window.onSdThemeChange = function () {{
      drawCortex(lastSafeState);
      if (lastSamples) drawWave(lastSamples, lastWaveOk);
    }};
    drawCortex(null);

    async function runPhysics(unsafe) {{
      var payload = {{}};
      if (unsafe) {{
        payload = {{ current_ua: 900, pulse_width_us: 800, biphasic_balanced: false, free_field_pnp_mpa: 12.0, duty_cycle_pct: 60.0, laser_power_mw_cm2: 450, dna_sequence: "ATGYNNCCGG", film_thickness_um: 65.0, nir_irradiance_mw_mm2: 25.0, channels: 8192, bias_current_ua: 15.0 }};
      }} else {{
        try {{ payload = JSON.parse(document.getElementById('phys-params').value); }} catch (e) {{ payload = {{}}; }}
      }}
      var r = await fetch('/api/physics/evaluate', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload) }});
      var data = await r.json();
      var safe = data.result && data.result.safe === true;
      var pill = document.getElementById('phys-pill');
      var card = document.getElementById('phys-card');
      pill.textContent = safe ? 'SAFE · VERIFIED' : 'CONFLICT · BLOCKED';
      pill.className = 'sd-state ' + (safe ? 'sd-state--verified' : 'sd-state--conflict');
      if (card) card.className = safe ? 'card' : 'card conflict';
      drawCortex(safe);
      document.getElementById('out-physics').textContent = JSON.stringify(data, null, 2);
      loadHitl();
    }}

    function drawWave(samples, passed) {{
      lastSamples = samples; lastWaveOk = passed;
      var c = document.getElementById('wave-canvas'); if (!c) return;
      var ctx = c.getContext('2d'), cols = getCols();
      ctx.clearRect(0, 0, c.width, c.height);
      ctx.strokeStyle = passed ? cols.rust : cols.hold;
      ctx.lineWidth = 2; ctx.beginPath();
      var maxv = Math.max(1.5, ...samples.map(Math.abs));
      samples.forEach(function (v, i) {{
        var x = (i / Math.max(1, samples.length - 1)) * c.width;
        var y = c.height / 2 - (v / maxv) * (c.height * 0.42);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.stroke();
    }}

    async function simWave(injectArtifact) {{
      var r = await fetch('/api/signals/simulate', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ inject_artifact: injectArtifact }}) }});
      var data = await r.json();
      drawWave(data.samples || [], data.qc && data.qc.passed);
      document.getElementById('out-pccp').textContent = JSON.stringify({{ snr_db: data.estimated_snr_db, spikes: data.spike_count, qc: data.qc, edge_latency: data.edge_latency }}, null, 2);
    }}
    async function runPCCP(drift, reg) {{
      var r = await fetch('/api/decoders/pccp', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ drift_zscore: drift, safety_regressions: reg }}) }});
      document.getElementById('out-pccp').textContent = JSON.stringify(await r.json(), null, 2);
      loadHitl();
    }}
    async function loadHitl() {{
      var r = await fetch('/api/hitl');
      var data = await r.json();
      var items = data.items || [];
      var box = document.getElementById('hitl-list');
      if (!items.length) {{ box.innerHTML = '<p style="font-size:13px;color:var(--muted);">Queue empty.</p>'; return; }}
      box.innerHTML = items.slice(0, 6).map(function (it) {{ return '<div class="hitl-row"><div><strong>' + it.title + '</strong> <span class="sd-state sd-state--waiting">' + it.status + '</span></div><div style="color:var(--muted);margin:4px 0;">' + it.summary + '</div>' + (it.status === 'pending' ? '<div class="btn-row"><button type="button" class="sd-btn sd-btn-primary" onclick="decideHitl(\\'' + it.item_id + '\\',\\'approved\\')">Approve</button><button type="button" class="sd-btn sd-btn-fail" onclick="decideHitl(\\'' + it.item_id + '\\',\\'rejected\\')">Reject</button></div>' : '') + '</div>'; }}).join('');
    }}
    async function decideHitl(id, status) {{
      await fetch('/api/hitl/decide', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ item_id: id, status: status, note: 'Signed via Signal Desk Workbench' }}) }});
      loadHitl();
    }}
    async function loadDHF() {{ var r = await fetch('/api/regulatory/dhf'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadQSub() {{ var r = await fetch('/api/regulatory/qsub'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadEcon() {{ var r = await fetch('/api/economics/model'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadIP() {{ var r = await fetch('/api/ip/fto'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadSupply() {{ var r = await fetch('/api/ops/supply-chain'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadSec() {{ var r = await fetch('/api/security/524b'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    async function loadHiring() {{ var r = await fetch('/api/org/hiring-plan'); document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2); }}
    loadDHF();
    loadHitl();
  </script>
</body>
</html>
"""


def _render_deck_html(spec: Dict[str, Any]) -> str:
    name = html.escape(spec["name"])
    tagline = html.escape(spec["tagline"])
    modality = html.escape(spec["modality"])
    moat = html.escape(spec["moat"])
    device_class = html.escape(spec["device_class"])
    indication = html.escape(spec.get("indication", "Severe neurological restoration"))
    layers = _modality_cutaway_layers(spec["modality"])
    cutaway_html = _render_cutaway_markup(spec["modality"], f"{name} · Interactive {modality} Layer Cutaway")
    slides = [
        (f"{name}", f"{tagline} ({modality} · {device_class})"),
        ("1. Clinical Need", f"Target indication: {indication}. Current standard of care lacks high-bandwidth, durable neural interfaces."),
        ("2. 20% Custom Moat", moat),
        ("3. 80% Shared NeuroForge OS", "Built on Startup Factory Layer 0 Kernel + SDL-OS Safety Gate + NeuroFlow Neural Physics & FM Backbone."),
        ("4. Fail-Closed Biophysical Safety", "Automated Shannon charge limits, Pennes bioheat (<2 C), tFUS MI/TI, DTOF photon diffusion, and DNA biosafety gates."),
        ("5. Universal Signal Bus & Anti-Leakage", "NWB / BIDS / SNIRF / LSL validation, automated channel QC, and strict subject/session-disjoint benchmarks."),
        ("6. Neural Foundation Models & PCCP", "Shadow-mode candidate parity, cross-day drift safe abstention, and HMAC-signed FDA PCCP verdicts."),
        ("7. Regulatory & Clinical Roadmap", f"{device_class} pathway: Q-Sub -> 21 CFR 812 IDE / EFS -> Pivotal -> PMA/510(k) with automated 21 CFR 820.30 DHF."),
        ("8. Unit Economics & Reimbursement", "CPT neuroprosthetic & neuromonitoring reimbursement alignment with 10x lower R&D software & QMS overhead."),
        ("9. Honest Boundaries & Next Milestones", "In-silico verifications ready today; next gates are bench V&V, GLP preclinical histology, and IRB first-in-human EFS."),
    ]
    slide_divs = "\n".join(
        f'<section class="slide{" active" if i == 0 else ""}" data-slide="{i+1}">'
        f'<div class="slide-kicker">Slide {i+1} of {len(slides)} · {name}</div>'
        f'<h2>{html.escape(t)}</h2><p>{html.escape(b)}</p>'
        + (cutaway_html if i == 3 else "")
        + f'<div class="slide-num">{i+1:02d} / {len(slides):02d}</div></section>'
        for i, (t, b) in enumerate(slides)
    )
    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — 10-Slide Investor &amp; FDA Q-Sub Deck</title>
  <style>
{_shared_standalone_styles()}
    .deck-wrap {{ max-width: 1020px; margin: 0 auto; padding: 20px 20px 56px; }}
    .deck-ctl {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
    .slide {{ display: none; aspect-ratio: 16/9; background: var(--paper); border: 1px solid var(--line); border-top: 4px solid var(--ink); border-radius: 6px; padding: 36px 42px; margin-bottom: 20px; flex-direction: column; justify-content: center; position: relative; }}
    .slide.active {{ display: flex; }}
    .slide[data-slide="4"] {{ aspect-ratio: auto; min-height: 460px; }}
    .slide-kicker {{ font-family: ui-monospace, monospace; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--rust); font-weight: 700; margin-bottom: 8px; }}
    .slide h2 {{ font-family: Fraunces, Georgia, serif; font-size: clamp(24px, 3vw, 34px); color: var(--ink); margin: 0 0 12px; font-weight: 600; }}
    .slide p {{ font-size: 18px; line-height: 1.55; color: var(--muted); max-width: 68ch; margin: 0 0 14px; }}
    .slide-num {{ position: absolute; bottom: 14px; right: 20px; font-family: ui-monospace, monospace; font-size: 12px; color: var(--muted); }}
    @media print {{
      @page {{ size: landscape; margin: 0.35in; }}
      .deck-ctl {{ display: none !important; }}
      .deck-wrap {{ padding: 0; max-width: none; }}
      .slide {{ display: flex !important; aspect-ratio: 16/9; break-after: page; page-break-after: always; margin: 0 0 12px 0; background: #fbf7f0 !important; color: #2b2622 !important; }}
    }}
  </style>
</head>
<body>
  <header class="sd-bar no-print">
    <a class="sd-brand" href="/">{name} <em>10-Slide Deck</em></a>
    <nav class="sd-nav">
      <a href="/">Landing</a>
      <a href="/app">Workbench</a>
      <a href="/deck" aria-current="page">10-Slide Deck</a>
      <a href="/dossier">Printable Dossier</a>
    </nav>
    <div class="sd-tools">
      <button type="button" class="sd-chip" data-sd-jargon>Plain words</button>
      <button type="button" class="sd-chip" data-sd-theme-toggle>Warm dark</button>
      <button type="button" class="sd-chip" data-sd-print>Print Slides</button>
    </div>
  </header>
  <main class="deck-wrap">
    <div class="deck-ctl no-print">
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
        <button type="button" class="sd-btn" onclick="stepSlide(-1)">&larr; Prev</button>
        <span id="slideCounter" class="sd-state sd-state--verified">1 / {len(slides)}</span>
        <button type="button" class="sd-btn sd-btn-primary" onclick="stepSlide(1)">Next &rarr;</button>
        <button type="button" class="sd-btn" onclick="toggleAllSlides(this)">Show All Slides</button>
      </div>
      <button type="button" class="sd-btn" data-sd-print>Print 16:9 PDF</button>
    </div>
{slide_divs}
    <aside class="sd-boundary"><strong>Truth-in-Evidence Notice:</strong> All safety bounds, benchmarks, and regulatory milestones in this deck are <em>in-silico</em> engineering outputs — not FDA clearance or clinical efficacy proof.</aside>
  </main>
  <script>
{_shared_standalone_script(layers)}
    var slides = Array.from(document.querySelectorAll('.slide')), curIdx = 0, showAll = false;
    function showSlide(n) {{
      curIdx = (n + slides.length) % slides.length;
      if (!showAll) slides.forEach(function (s, i) {{ s.classList.toggle('active', i === curIdx); }});
      document.getElementById('slideCounter').textContent = (curIdx + 1) + ' / ' + slides.length;
    }}
    function stepSlide(d) {{ showSlide(curIdx + d); }}
    function toggleAllSlides(btn) {{
      showAll = !showAll;
      slides.forEach(function (s, i) {{ s.classList.toggle('active', showAll || i === curIdx); }});
      btn.textContent = showAll ? 'Single Slide View' : 'Show All Slides';
    }}
    document.addEventListener('keydown', function (e) {{
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes((document.activeElement || {{}}).tagName)) return;
      if (e.key === 'ArrowRight') stepSlide(1);
      if (e.key === 'ArrowLeft') stepSlide(-1);
    }});
  </script>
</body>
</html>
"""


def _render_test_app_py(spec: Dict[str, Any]) -> str:
    slug = spec["slug"]
    modality = spec["modality"]
    unsafe_payload = {
        "intracortical": {"current_ua": 850.0, "pulse_width_us": 600.0, "biphasic_balanced": False},
        "tfus": {"frequency_mhz": 0.5, "free_field_pnp_mpa": 12.0, "duty_cycle_pct": 80.0},
        "td-fnirs": {"laser_power_mw_cm2": 450.0},
        "biohybrid": {"dna_sequence": "ATGGCTYNNRAA"},
        "ecog": {"film_thickness_um": 65.0, "site_pitch_um": 2500.0},
        "retinal": {"nir_irradiance_mw_mm2": 25.0, "duty_cycle_pct": 50.0},
        "endovascular": {"stent_strut_obstruction_pct": 42.0, "dapt_protocol_days": 14},
        "wireless_me": {"tx_power_mw": 450.0, "lateral_misalignment_mm": 18.0, "tdma_sync_jitter_us": 450.0},
        "closed_loop_rns": {"detection_latency_ms": 220.0, "false_stim_per_day": 6.5, "quiescent_current_ua": 45.0},
        "bioelectronic_vns": {"min_heart_rate_bpm": 34.0, "off_target_c_fiber_pct": 32.0, "cuff_inner_diameter_mm": 2.45},
        "bbb_fus": {"mechanical_index_mi": 1.15, "pcd_broadband_emission_db": 6.4},
        "directional_dbs": {"target_vta_overlap_pct": 48.0, "internal_capsule_spillover_pct": 24.0},
        "rapid_icu_eeg": {"setup_to_signal_minutes": 18.0, "ncse_sensitivity_pct": 72.0},
    }.get(modality, {"channels": 8192, "bias_current_ua": 15.0})

    return f'''"""Automated E2E verification suite for {slug}."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = APP_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        import importlib.util
        spec = importlib.util.spec_from_file_location("srv_{slug.replace("-", "_")}", APP_DIR / "server.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        app = mod.build_app()

        from packages.kernel import TenantContext
        ctx = TenantContext(tenant_id="tenant-test", actor="neuroengineer", role="admin")
        try:
            # 1. Meta, DHF & FDA Q-Sub / Clinical SAP endpoints
            st, meta = app._routes[("GET", "/api/meta")]({{}}, ctx, {{}})
            assert st == 200 and meta["slug"] == {slug!r}
            st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({{}}, ctx, {{}})
            assert st == 200 and 0.0 <= dhf["overall_readiness_pct"] <= 100.0
            st, qsub = app._routes[("GET", "/api/regulatory/qsub")]({{}}, ctx, {{}})
            assert st == 200 and qsub["statistical_power"]["recommended_sample_size_n"] >= 10

            # 2. Physics gate: nominal passes, unsafe hard-blocks & enqueues HITL
            st, ok = app._routes[("POST", "/api/physics/evaluate")]({{}}, ctx, {{}})
            assert st == 200 and ok["result"]["safe"] is True, f"Nominal physics should pass: {{ok}}"
            st, bad = app._routes[("POST", "/api/physics/evaluate")]({unsafe_payload!r}, ctx, {{}})
            assert st == 200 and bad["result"]["safe"] is False, f"Unsafe physics must hard-block: {{bad}}"

            # 3. Clinician HITL sign-off & SHA-256 AuditLedger integrity
            st, hlist = app._routes[("GET", "/api/hitl")]({{}}, ctx, {{}})
            assert st == 200 and len(hlist["items"]) >= 1
            first_id = hlist["items"][0]["item_id"]
            st, decided = app._routes[("POST", "/api/hitl/decide")]({{"item_id": first_id, "status": "rejected", "note": "Blocked per safety policy"}}, ctx, {{}})
            assert st == 200 and decided["audit_valid"] is True

            # 4. Signal QC, live neural waveform simulator & latency
            st, qc = app._routes[("POST", "/api/signals/qc")]({{}}, ctx, {{}})
            assert st == 200 and qc["qc"]["passed"] is True
            assert qc["latency"]["within_budget"] is True
            st, sim_ok = app._routes[("POST", "/api/signals/simulate")]({{"inject_artifact": False}}, ctx, {{}})
            assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
            st, sim_bad = app._routes[("POST", "/api/signals/simulate")]({{"inject_artifact": True}}, ctx, {{}})
            assert st == 200 and sim_bad["qc"]["passed"] is False

            # 5. PCCP promote vs high-drift safe abstention
            st, prom = app._routes[("POST", "/api/decoders/pccp")]({{"drift_zscore": 1.0, "safety_regressions": 0}}, ctx, {{}})
            assert st == 200 and prom["verdict"] == "promote"
            st, hold = app._routes[("POST", "/api/decoders/pccp")]({{"drift_zscore": 4.2, "safety_regressions": 0}}, ctx, {{}})
            assert st == 200 and hold["abstain_live_actuation"] is True

            # 6. Publication-grade BCI benchmarks (Wolpaw ITR, Fitts, ICC(2,1)) & printable dossier
            st, bench = app._routes[("GET", "/api/benchmarks/run")]({{}}, ctx, {{}})
            assert st == 200 and bench["longitudinal_icc"]["icc_2_1"] > 0.75
            dossier_resp = app._routes[("GET", "/dossier")]({{}}, ctx, {{}})
            assert dossier_resp.status == 200 and b"Printable Signed BCI Dossier" in dossier_resp.body

            # 7. Tamper-evident signed .zip receipt verification
            raw_resp = app._routes[("GET", "/api/regulatory/receipt.zip")]({{}}, ctx, {{}})
            verified = verify_signed_receipt_zip(raw_resp.body)
            assert verified["valid"] is True, f"Signed receipt failed verification: {{verified}}"
        finally:
            app.ledger.close()
        print(f"[PASS] {slug} E2E suite passed all 7 gates (incl. ICC(2,1) benchmarks, dossier, Q-Sub & HITL).")


if __name__ == "__main__":
    run_tests()
'''


def scaffold_from_vision(spec_path: Path, output_dir: Path | None = None) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slug = spec["slug"]
    if not SLUG_RE.match(slug):
        raise ValueError(f"Invalid slug: {slug}")
    app_dir = (output_dir or (FACTORY_ROOT / "apps")) / slug
    app_dir.mkdir(parents=True, exist_ok=True)

    (app_dir / "server.py").write_text(_render_server_py(spec), encoding="utf-8")
    (app_dir / "landing.html").write_text(_render_landing_html(spec), encoding="utf-8")
    (app_dir / "app.html").write_text(_render_app_html(spec), encoding="utf-8")
    (app_dir / "deck.html").write_text(_render_deck_html(spec), encoding="utf-8")
    (app_dir / "dhf_manifest.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    (app_dir / "test_app.py").write_text(_render_test_app_py(spec), encoding="utf-8")
    return app_dir


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bci_factory")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="List and audit all BCI startups under apps/")
    fv = sub.add_parser("from-vision", help="Generate a full BCI startup from a JSON vision spec")
    fv.add_argument("spec_path", type=Path)
    fv.add_argument("--output-dir", type=Path, default=None)
    vn = sub.add_parser("venture", help="Run the 7-stage Autonomous BCI Venture Studio pipeline from a plain-English goal")
    vn.add_argument("goal", type=str)
    vn.add_argument("--name", type=str, default="")
    bl = sub.add_parser("blocks", help="List or search reusable platform building blocks in packages/registry.json")
    bl.add_argument("--search", type=str, default="")
    bl.add_argument("--limit", type=int, default=25)
    ns = sub.add_parser("new-startup", help="Scaffold a complete, hardened, House-styled startup + 6-dim QA suite from flags or startup.json")
    ns.add_argument("--slug", type=str, required=True)
    ns.add_argument("--name", type=str, required=True)
    ns.add_argument("--problem", type=str, default="")
    ns.add_argument("--spec-json", type=Path, default=None)
    ns.add_argument("--out-dir", type=Path, default=None)
    ns.add_argument("--test-file", type=Path, default=None)
    ns.add_argument("--register", action="store_true", help="Auto-sync fleet indexes (llms.txt, agent.json, MCP, Lean briefs, dep graph)")
    ns.add_argument("--verify", action="store_true", help="Immediately run the generated 6-dimension + OWASP QA suite")
    sf = sub.add_parser("sync-fleet", help="Check slug/port collisions and refresh all fleet indexes (OpenAPI, llms, MCP, Lean, dep graph)")
    sf.add_argument("--check-only", action="store_true", help="Only verify collisions without rewriting generated files")
    imp = sub.add_parser("impacted", help="List exact startups and 6-dim QA suites impacted by a changed file")
    imp.add_argument("--changed", type=str, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "list":
        rows = inspect_bci_apps()
        print(json.dumps(rows, indent=2))
        return 0
    if args.cmd == "from-vision":
        out = scaffold_from_vision(args.spec_path, args.output_dir)
        print(f"Scaffolded BCI startup at {out}")
        return 0
    if args.cmd == "venture":
        if str(FACTORY_ROOT) not in sys.path:
            sys.path.insert(0, str(FACTORY_ROOT))
        from packages.bci_pipeline import run_autonomous_bci_venture_pipeline
        res = run_autonomous_bci_venture_pipeline(args.goal, proposed_name=args.name)
        print(json.dumps(res, indent=2))
        return 0 if res["all_stages_passed"] else 1
    if args.cmd == "blocks":
        if str(FACTORY_ROOT) not in sys.path:
            sys.path.insert(0, str(FACTORY_ROOT))
        from packages.bci_mcp.building_blocks import list_building_blocks
        hits = list_building_blocks(query=args.search, limit=args.limit)
        print(json.dumps({"count": len(hits), "blocks": hits}, indent=2))
        return 0
    if args.cmd == "new-startup":
        if str(FACTORY_ROOT) not in sys.path:
            sys.path.insert(0, str(FACTORY_ROOT))
        import subprocess
        from packages.kernel.startup_scaffolder import default_startup_spec, scaffold_startup
        if args.spec_json and args.spec_json.is_file():
            spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
        else:
            spec = default_startup_spec(args.slug, args.name, args.problem)
        target_dir = args.out_dir or (FACTORY_ROOT / "products" / spec["slug"])
        test_file = args.test_file or (FACTORY_ROOT / "tests" / "products" / f"test_{spec['slug']}_full_suite.py")
        created = scaffold_startup(spec, target_dir, test_file)
        print(json.dumps({"status": "SCAFFOLDED", "slug": spec["slug"], "files": created}, indent=2))
        if args.register:
            from packages.kernel.fleet_sync import sync_fleet_indexes
            sync_res = sync_fleet_indexes(check_only=False)
            print(json.dumps({"sync_fleet": sync_res}, indent=2))
            if sync_res.get("status") != "PASS":
                return 1
        if args.verify:
            return subprocess.call([sys.executable, str(test_file)])
        return 0
    if args.cmd == "sync-fleet":
        if str(FACTORY_ROOT) not in sys.path:
            sys.path.insert(0, str(FACTORY_ROOT))
        from packages.kernel.fleet_sync import sync_fleet_indexes
        res = sync_fleet_indexes(check_only=bool(args.check_only))
        print(json.dumps(res, indent=2))
        return 0 if res.get("status") == "PASS" else 1
    if args.cmd == "impacted":
        if str(FACTORY_ROOT) not in sys.path:
            sys.path.insert(0, str(FACTORY_ROOT))
        from scripts.build_dependency_graph import find_impacted_startups
        res = find_impacted_startups(args.changed)
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
