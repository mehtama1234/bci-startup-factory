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

    def api_receipt_zip(_body: Dict[str, Any], ctx: Any, _q: Any) -> RawResponse:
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

    def api_dataroom_zip(_body: Dict[str, Any], ctx: Any, _q: Any) -> RawResponse:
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

    def api_dossier_html(_body: Dict[str, Any], ctx: Any, _q: Any) -> RawResponse:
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
<html lang="en"><head><meta charset="utf-8" /><title>{{STARTUP_META['name']}} — Printable Signed BCI Dossier</title>
<style>
  body {{{{ font-family: Georgia, serif; max-width: 860px; margin: 28px auto; padding: 0 20px; color: #0f172a; line-height: 1.5; }}}}
  .hdr {{{{ border-bottom: 2px solid #0f172a; padding-bottom: 12px; display: flex; justify-content: space-between; align-items: baseline; }}}}
  .kpi-grid {{{{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 18px 0; }}}}
  .kpi {{{{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; background: #f8fafc; }}}}
  .kpi strong {{{{ display: block; font-size: 20px; color: #0369a1; }}}}
  .notice {{{{ background: #fef3c7; border-left: 4px solid #d97706; padding: 10px 14px; font-size: 13px; margin: 16px 0; }}}}
  pre {{{{ background: #f1f5f9; padding: 10px; border-radius: 6px; font-size: 11px; overflow-x: auto; }}}}
  @media print {{{{ .no-print {{{{ display: none; }}}} }}}}
</style></head><body>
  <div class="hdr">
    <div><h1 style="margin:0;">{{STARTUP_META['name']}}</h1><div>Modality: <strong>{{STARTUP_META['modality']}}</strong> · {{STARTUP_META['device_class']}}</div></div>
    <button class="no-print" onclick="window.print()" style="padding:8px 14px;cursor:pointer;">Print / Save PDF</button>
  </div>
  <div class="notice"><strong>Truth-in-Evidence Notice:</strong> All biophysical checks, benchmarks, and FDA Q-Sub/DHF drafts in this report are <em>in-silico</em> engineering records — not FDA clearance or clinical efficacy claims.</div>
  <div class="kpi-grid">
    <div class="kpi">Physics Gate<strong>{{'SAFE' if physics['safe'] else 'BLOCKED'}}</strong></div>
    <div class="kpi">Wolpaw ITR<strong>{{bench['wolpaw_itr']['itr_bits_per_min']}} b/m</strong></div>
    <div class="kpi">Longitudinal ICC(2,1)<strong>{{bench['longitudinal_icc']['icc_2_1']}}</strong></div>
    <div class="kpi">DHF Readiness<strong>{{dhf['overall_readiness_pct']}}%</strong></div>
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


def _render_landing_html(spec: Dict[str, Any]) -> str:
    name = html.escape(spec["name"])
    tagline = html.escape(spec["tagline"])
    modality = html.escape(spec["modality"])
    device_class = html.escape(spec["device_class"])
    nfm = html.escape(spec.get("nfm_id", "NDT3"))
    moat = html.escape(spec["moat"])
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — NeuroForge OS BCI Startup</title>
  <link rel="stylesheet" href="/ux-kit/tokens.css" />
  <style>
    :root {{ --bg: #f3ede2; --surface: #fbf7f0; --surface-alt: #ece4d5; --ink: #2b2622; --ink-muted: #5a4b41; --border: #d8cfc0; --accent: #9a4a22; --accent-strong: #7b3919; --danger: #7c2d23; --danger-soft: #f2e4e0; }}
    body {{ font-family: "Inter", system-ui, -apple-system, sans-serif; margin: 0; background: var(--bg); color: var(--ink); line-height: 1.55; }}
    .wrap {{ max-width: 980px; margin: 0 auto; padding: 48px 24px; }}
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 999px; background: var(--surface-alt); border: 1px solid var(--border); color: var(--accent-strong); font-size: 12px; font-weight: 700; margin-right: 8px; }}
    .hero h1 {{ font-family: "Newsreader", Georgia, serif; font-size: 42px; font-weight: 600; margin: 16px 0 10px; }}
    .hero p {{ font-size: 17.5px; color: var(--ink-muted); max-width: 720px; line-height: 1.55; }}
    .cta {{ display: flex; gap: 12px; margin-top: 24px; flex-wrap: wrap; }}
    .btn {{ padding: 11px 18px; border-radius: 9px; text-decoration: none; font-weight: 600; font-size: 14px; }}
    .btn-primary {{ background: var(--accent); color: #fbf7f0; }}
    .btn-ghost {{ border: 1px solid var(--border); background: var(--surface); color: var(--ink); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-top: 34px; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: 0 2px 10px rgba(43,38,34,0.05); }}
    .card h3 {{ font-family: "Newsreader", Georgia, serif; margin-top: 0; font-size: 20px; }}
    .notice {{ margin-top: 28px; padding: 14px 16px; border-radius: 10px; background: var(--danger-soft); border-left: 4px solid var(--danger); font-size: 13px; color: var(--ink); }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <span class="badge">Modality: {modality}</span>
      <span class="badge">Regulatory: {device_class}</span>
      <span class="badge">NFM: {nfm}</span>
      <h1>{name}</h1>
      <p>{tagline}</p>
      <div class="cta">
        <a class="btn btn-primary" href="/app">Open Live BCI Workbench</a>
        <a class="btn btn-ghost" href="/deck">View 10-Slide Investor &amp; FDA Deck</a>
        <a class="btn btn-ghost" href="/api/regulatory/receipt.zip">Download Signed .zip Receipt</a>
      </div>
    </div>
    <div class="grid">
      <div class="card"><h3>20% Custom Domain Moat</h3><p>{moat}</p></div>
      <div class="card"><h3>Fail-Closed Physics Gate</h3><p>Every stimulation, acoustic, optical, thermal, or DNA construct check runs deterministic biophysical validation before execution.</p></div>
      <div class="card"><h3>FDA PCCP &amp; 21 CFR 820 DHF</h3><p>Shadow-mode neural decoder parity, drift abstention, clinician HITL sign-off, and tamper-evident SHA-256/HMAC audit trails.</p></div>
    </div>
    <div class="notice"><strong>Truth-in-Evidence Notice:</strong> Physics calculations, decoder benchmarks, and DHF drafts shown here are <em>in-silico</em> engineering verifications, not FDA clearance or clinical trial efficacy claims.</div>
  </div>
</body>
</html>
"""


def _render_app_html(spec: Dict[str, Any]) -> str:
    name = html.escape(spec["name"])
    modality = html.escape(spec["modality"])
    default_params_json = json.dumps(spec.get("default_physics_params", {}), indent=2)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — Live BCI Signal Desk Workbench</title>
  <style>
    :root {{ --bg: #f3ede2; --surface: #fbf7f0; --surface-alt: #ece4d5; --ink: #2b2622; --ink-muted: #5a4b41; --border: #d8cfc0; --accent: #9a4a22; --danger: #7c2d23; --danger-soft: #f2e4e0; }}
    body {{ font-family: "Inter", system-ui, -apple-system, sans-serif; margin: 0; background: var(--bg); color: var(--ink); }}
    header {{ display: flex; justify-content: space-between; align-items: center; padding: 14px 24px; background: var(--surface); border-bottom: 1px solid var(--border); flex-wrap: wrap; gap: 10px; }}
    .wrap {{ max-width: 1220px; margin: 0 auto; padding: 24px; display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 18px; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px; box-shadow: 0 2px 10px rgba(43,38,34,0.05); }}
    .card h3 {{ font-family: "Newsreader", Georgia, serif; font-size: 19px; }}
    .status-pill {{ display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; background: var(--surface-alt); color: var(--accent); border: 1px solid var(--border); }}
    .status-ok {{ background: #e6f2ec; color: #166534; border-color: #86efac; }}
    .status-block {{ background: var(--danger-soft); color: var(--danger); border-color: var(--danger); }}
    button {{ background: var(--accent); color: #fbf7f0; border: 0; padding: 8px 13px; border-radius: 8px; font-weight: 600; cursor: pointer; margin-right: 8px; margin-top: 8px; font-size: 12.5px; }}
    button.danger {{ background: var(--danger); color: #fbf7f0; }}
    button.ghost {{ background: var(--surface-alt); color: var(--ink); border: 1px solid var(--border); }}
    textarea {{ width: 100%; box-sizing: border-box; background: var(--bg); color: var(--ink); border: 1px solid var(--border); border-radius: 8px; padding: 10px; font-family: monospace; font-size: 12px; min-height: 92px; }}
    pre {{ background: var(--surface-alt); padding: 12px; border-radius: 10px; border: 1px solid var(--border); overflow-x: auto; font-size: 12px; max-height: 240px; color: var(--ink); }}
    canvas {{ width: 100%; height: 190px; background: #1c1815; border-radius: 10px; border: 1px solid var(--border); display: block; margin-top: 10px; }}
    .hitl-row {{ background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 10px; margin-top: 8px; font-size: 12px; }}
    a {{ color: var(--accent); text-decoration: none; font-weight: 600; }}
  </style>
</head>
<body>
  <header>
    <div><strong style="font-family:Georgia,serif;font-size:18px;">{name}</strong> · Signal Desk BCI Workbench ({modality})</div>
    <div><a href="/">Landing</a> · <a href="/deck">10-Slide Deck</a> · <a href="/dossier">Printable Dossier</a> · <a href="/api/dataroom.zip">14-Doc Data Room .zip</a> · <a href="/api/regulatory/receipt.zip">Signed .zip Receipt</a></div>
  </header>
  <div class="wrap">
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <h3 style="margin:0;">1. Pre-Flight Biophysical Safety Gate</h3>
        <span id="phys-pill" class="status-pill">READY</span>
      </div>
      <canvas id="cortex-canvas" width="440" height="190"></canvas>
      <p style="font-size:12px;color:#9fb0d4;margin:8px 0 4px;">Edit modality parameters (JSON) or test hard-block:</p>
      <textarea id="phys-params">{default_params_json}</textarea>
      <div>
        <button onclick="runPhysics(false)">Evaluate Parameters</button>
        <button class="danger" onclick="runPhysics(true)">Test Unsafe Hard-Block</button>
      </div>
      <pre id="out-physics">Click Evaluate to run fail-closed biophysical safety gate...</pre>
    </div>

    <div class="card">
      <h3>2. Clinician HITL Sign-Off Queue</h3>
      <p style="font-size:13px;color:#9fb0d4;">Blocked physics runs &amp; high-drift PCCP holds route here for qualified sign-off logged to SHA-256 AuditLedger.</p>
      <button class="ghost" onclick="loadHitl()">Refresh HITL Queue</button>
      <div id="hitl-list">No pending HITL items yet. Trigger an unsafe block or high-drift PCCP update to test.</div>
    </div>

    <div class="card">
      <h3>3. Live Neural Oscilloscope, Signal QC &amp; PCCP</h3>
      <canvas id="wave-canvas" width="440" height="120" style="height:120px;"></canvas>
      <div>
        <button onclick="simWave(false)">Simulate Clean Epoch</button>
        <button class="danger" onclick="simWave(true)">Inject Artifact Burst</button>
        <button class="ghost" onclick="runPCCP(1.1, 0)">PCCP Promote</button>
        <button class="danger" onclick="runPCCP(4.1, 0)">High Drift (Abstain)</button>
      </div>
      <pre id="out-pccp">Click Simulate Clean Epoch or PCCP to inspect neural stream...</pre>
    </div>

    <div class="card">
      <h3>4. 21 CFR 820 DHF &amp; FDA Q-Sub / Clinical SAP</h3>
      <p style="font-size:13px;color:#9fb0d4;">Live regulatory readiness across FDA 21 CFR 812, ISO 14708-3, ISO 10993-1, IEC 62304 &amp; EFS statistical power.</p>
      <button onclick="loadDHF()">DHF Readiness</button>
      <button class="ghost" onclick="loadQSub()">FDA Q-Sub &amp; SAP</button>
      <button class="ghost" onclick="loadEcon()">Unit Economics &amp; CPT</button>
      <button class="ghost" onclick="loadIP()">IP / FTO White-Space</button>
      <button class="ghost" onclick="loadSupply()">Cleanroom &amp; GLP CRO</button>
      <button class="ghost" onclick="loadSec()">FDA 524B Cyber &amp; SBOM</button>
      <button class="ghost" onclick="loadHiring()">Talent &amp; Hiring Plan</button>
      <pre id="out-dhf">Loading regulatory readiness...</pre>
    </div>
  </div>
  <script>
    function drawCortex(safeState) {{
      const c = document.getElementById('cortex-canvas');
      const ctx = c.getContext('2d');
      ctx.clearRect(0, 0, c.width, c.height);
      const color = safeState === null ? '#38bdf8' : (safeState ? '#34d399' : '#f87171');
      // Draw MNI-152 axial cortical silhouette
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(220, 95, 130, 74, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(220, 22); ctx.lineTo(220, 168);
      ctx.strokeStyle = '#1e293b'; ctx.stroke();
      // Target node + acoustic/optical/electrode field rings
      const tx = 165, ty = 78;
      for (let r = 14; r <= 42; r += 14) {{
        ctx.beginPath();
        ctx.arc(tx, ty, r, 0, Math.PI * 2);
        ctx.strokeStyle = color;
        ctx.globalAlpha = 0.55 - r * 0.008;
        ctx.stroke();
      }}
      ctx.globalAlpha = 1.0;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(tx, ty, 6, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#cbd5e1';
      ctx.font = '12px monospace';
      ctx.fillText('MNI-152 Target · Modality: {modality}', 14, 20);
      ctx.fillStyle = color;
      ctx.fillText(safeState === null ? 'STATUS: STANDBY' : (safeState ? 'GATE: SAFE (WITHIN LIMITS)' : 'GATE: HARD-BLOCKED -> HITL'), 14, 178);
    }}
    drawCortex(null);

    async function runPhysics(unsafe) {{
      let payload = {{}};
      if (unsafe) {{
        payload = {{ current_ua: 900, pulse_width_us: 800, biphasic_balanced: false, free_field_pnp_mpa: 12.0, duty_cycle_pct: 60.0, laser_power_mw_cm2: 450, dna_sequence: "ATGYNNCCGG", film_thickness_um: 65.0, nir_irradiance_mw_mm2: 25.0, channels: 8192, bias_current_ua: 15.0 }};
      }} else {{
        try {{ payload = JSON.parse(document.getElementById('phys-params').value); }} catch (e) {{ payload = {{}}; }}
      }}
      const r = await fetch('/api/physics/evaluate', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload) }});
      const data = await r.json();
      const safe = data.result && data.result.safe === true;
      const pill = document.getElementById('phys-pill');
      pill.textContent = safe ? 'SAFE' : 'BLOCKED';
      pill.className = 'status-pill ' + (safe ? 'status-ok' : 'status-block');
      drawCortex(safe);
      document.getElementById('out-physics').textContent = JSON.stringify(data, null, 2);
      loadHitl();
    }}

    function drawWave(samples, passed) {{
      const c = document.getElementById('wave-canvas');
      if (!c) return;
      const ctx = c.getContext('2d');
      ctx.clearRect(0, 0, c.width, c.height);
      ctx.strokeStyle = passed ? '#38bdf8' : '#f87171';
      ctx.lineWidth = 2;
      ctx.beginPath();
      const maxv = Math.max(1.5, ...samples.map(Math.abs));
      samples.forEach((v, i) => {{
        const x = (i / Math.max(1, samples.length - 1)) * c.width;
        const y = c.height / 2 - (v / maxv) * (c.height * 0.42);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }});
      ctx.stroke();
    }}

    async function simWave(injectArtifact) {{
      const r = await fetch('/api/signals/simulate', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ inject_artifact: injectArtifact }}) }});
      const data = await r.json();
      drawWave(data.samples || [], data.qc && data.qc.passed);
      document.getElementById('out-pccp').textContent = JSON.stringify({{ snr_db: data.estimated_snr_db, spikes: data.spike_count, qc: data.qc, edge_latency: data.edge_latency }}, null, 2);
    }}

    async function runQC() {{
      const r = await fetch('/api/signals/qc', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{}}) }});
      document.getElementById('out-pccp').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function runPCCP(drift, reg) {{
      const r = await fetch('/api/decoders/pccp', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ drift_zscore: drift, safety_regressions: reg }}) }});
      document.getElementById('out-pccp').textContent = JSON.stringify(await r.json(), null, 2);
      loadHitl();
    }}

    async function loadHitl() {{
      const r = await fetch('/api/hitl');
      const data = await r.json();
      const items = data.items || [];
      const box = document.getElementById('hitl-list');
      if (!items.length) {{ box.innerHTML = '<p style="font-size:12px;color:#64748b;">Queue empty.</p>'; return; }}
      box.innerHTML = items.slice(0, 6).map(it => `
        <div class="hitl-row">
          <div><strong>${{it.title}}</strong> <span class="status-pill">${{it.status}}</span></div>
          <div style="color:#94a3b8;margin:4px 0;">${{it.summary}}</div>
          ${{it.status === 'pending' ? `<button onclick="decideHitl('${{it.item_id}}','approved')">Approve</button><button class="danger" onclick="decideHitl('${{it.item_id}}','rejected')">Reject</button>` : ''}}
        </div>`).join('');
    }}

    async function decideHitl(id, status) {{
      await fetch('/api/hitl/decide', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ item_id: id, status: status, note: 'Signed via Signal Desk Workbench' }}) }});
      loadHitl();
    }}

    async function loadDHF() {{
      const r = await fetch('/api/regulatory/dhf');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadQSub() {{
      const r = await fetch('/api/regulatory/qsub');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadEcon() {{
      const r = await fetch('/api/economics/model');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadIP() {{
      const r = await fetch('/api/ip/fto');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadSupply() {{
      const r = await fetch('/api/ops/supply-chain');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadSec() {{
      const r = await fetch('/api/security/524b');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

    async function loadHiring() {{
      const r = await fetch('/api/org/hiring-plan');
      document.getElementById('out-dhf').textContent = JSON.stringify(await r.json(), null, 2);
    }}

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
        f'<section class="slide"><h2>{html.escape(t)}</h2><p>{html.escape(b)}</p></section>' for t, b in slides
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{name} — 10-Slide Investor &amp; FDA Q-Sub Deck</title>
  <style>
    body {{ font-family: "Inter", system-ui, -apple-system, sans-serif; margin: 0; background: #f3ede2; color: #2b2622; padding: 28px; }}
    .slide {{ max-width: 960px; aspect-ratio: 16/9; margin: 0 auto 24px; background: #fbf7f0; border: 1px solid #d8cfc0; border-radius: 14px; padding: 48px; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; box-shadow: 0 4px 16px rgba(43,38,34,0.06); page-break-after: always; }}
    h2 {{ font-family: "Newsreader", Georgia, serif; font-size: 34px; color: #9a4a22; margin: 0 0 16px; font-weight: 600; }}
    p {{ font-size: 19px; line-height: 1.55; color: #5a4b41; }}
  </style>
</head>
<body>{slide_divs}</body>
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
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
