"""NeuroForge OS Python SDK — Zero-dependency client for local in-process or HTTP gateway usage.

Example:
    from packages.bci_sdk import NeuroForgeClient

    with NeuroForgeClient() as sdk:
        rec = sdk.advise("Non-invasive focused ultrasound for chronic pain", name="CalmWave")
        res = sdk.call_tool("bci_check_tfus_acoustics", frequency_mhz=0.5, free_field_pnp_mpa=0.85, duty_cycle_pct=5.0)
"""
from __future__ import annotations

import http.client
import json
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_advisor import recommend_bci_modality_and_vision
from packages.bci_regulatory import verify_signed_dataroom_zip, verify_signed_receipt_zip


class NeuroForgeClient:
    """Ergonomic Python SDK supporting in-process direct execution or remote HTTP gateway calls."""

    def __init__(self, base_url: Optional[str] = None, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/") if base_url else None
        self.timeout = timeout

    def __enter__(self) -> "NeuroForgeClient":
        return self

    def __exit__(self, *_args: Any) -> None:
        return None

    def _http_json(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        assert self.base_url is not None
        parsed = urlparse(self.base_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
        conn = cls(host, port, timeout=self.timeout)
        try:
            payload = json.dumps(body).encode("utf-8") if body is not None else None
            headers = {"Content-Type": "application/json"} if payload is not None else {}
            conn.request(method, path, body=payload, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8")
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status} from {method} {path}: {raw}")
            return json.loads(raw)
        finally:
            conn.close()

    def list_tools(self) -> Dict[str, Any]:
        if self.base_url:
            return self._http_json("GET", "/mcp/tools")
        return list_mcp_tools()

    def call_tool(self, tool_name: str, **arguments: Any) -> Dict[str, Any]:
        if self.base_url:
            return self._http_json("POST", "/mcp/call", {"tool": tool_name, "arguments": arguments})
        return call_mcp_tool(tool_name, arguments)

    def advise(self, goal_description: str, name: str = "") -> Dict[str, Any]:
        if self.base_url:
            return self._http_json("POST", "/bci-ops/advisor", {"goal_description": goal_description, "proposed_name": name})
        return recommend_bci_modality_and_vision(goal_description, proposed_name=name)

    def launch_from_goal(self, goal_description: str, name: str = "") -> Dict[str, Any]:
        """Recommend optimal modality & vision, then hot-launch it on the live HTTP gateway."""
        if not self.base_url:
            raise RuntimeError("launch_from_goal requires a live HTTP gateway base_url")
        rec = self.advise(goal_description, name=name)
        launched = self._http_json("POST", "/bci-ops/launch", rec["ready_to_launch_vision"])
        return {"recommendation": rec, "launched": launched}

    def fleet_matrix(self) -> Dict[str, Any]:
        if not self.base_url:
            raise RuntimeError("fleet_matrix requires a live HTTP gateway base_url")
        return self._http_json("GET", "/bci-ops/matrix")

    def optimize_design(self, modality: str, rounds: int = 36) -> Dict[str, Any]:
        """Run N-round safety-constrained Pareto co-design optimization."""
        return self.call_tool("bci_optimize_hardware_pareto", modality=modality, rounds=rounds)["result"]

    def run_venture_pipeline(self, goal_description: str, name: str = "", optimizer_rounds: int = 32) -> Dict[str, Any]:
        """Execute the full 7-stage Autonomous BCI Venture Studio pipeline."""
        return self.call_tool(
            "bci_run_autonomous_venture_pipeline",
            goal_description=goal_description,
            proposed_name=name,
            optimizer_rounds=optimizer_rounds,
        )["result"]

    def run_federation(self, modality: str = "intracortical", num_sites: int = 4, rounds: int = 8, dp_epsilon: float = 2.0) -> Dict[str, Any]:
        """Run zero-raw-data DP-FedAvg multi-site clinical NFM federation."""
        return self.call_tool(
            "bci_run_federated_nfm_round",
            modality=modality,
            num_sites=num_sites,
            rounds=rounds,
            dp_epsilon=dp_epsilon,
        )["result"]

    def run_redteam(self) -> Dict[str, Any]:
        """Run the 8-attack adversarial BCI safety & security red-team gauntlet."""
        return self.call_tool("bci_run_adversarial_redteam_gauntlet")["result"]

    def compare_global_regulatory(self, modality: str = "intracortical") -> Dict[str, Any]:
        """Compare US FDA, EU MDR, UK MHRA, and China NMPA regulatory pathways."""
        return self.call_tool("bci_compare_global_regulatory_paths", modality=modality)["result"]

    def forecast_scaling_laws(self, modality: str = "intracortical", available_hours: float = 100.0) -> Dict[str, Any]:
        """Forecast neural foundation model scaling laws and data-efficiency multiplier."""
        return self.call_tool("bci_forecast_nfm_scaling_laws", modality=modality, available_hours=available_hours)["result"]

    def plan_surgical_trajectory(self, modality: str = "intracortical", target_region: str = "M1_HAND_KNOB", vascular_clearance_mm: float = 2.4) -> Dict[str, Any]:
        """Validate 3D MNI-152 BCI surgical or acoustic targeting trajectory."""
        return self.call_tool(
            "bci_plan_surgical_trajectory",
            modality=modality,
            target_region=target_region,
            vascular_clearance_mm=vascular_clearance_mm,
        )["result"]

    def model_fundraising(self, modality: str = "intracortical") -> Dict[str, Any]:
        """Simulate Seed-to-Series-C BCI fundraising and founder equity retention."""
        return self.call_tool("bci_model_venture_fundraising", modality=modality)["result"]

    def simulate_patient_twin(self, modality: str = "intracortical", days: int = 365, pccp_auto_adapt: bool = True) -> Dict[str, Any]:
        """Simulate a 365-day longitudinal BCI patient digital twin."""
        return self.call_tool("bci_simulate_patient_digital_twin", modality=modality, days=days, pccp_auto_adapt=pccp_auto_adapt)["result"]

    def export_fhir_p2731(self, device_name: str = "OptiNeuro ICU", modality: str = "td-fnirs") -> Dict[str, Any]:
        """Export HL7 FHIR R4 Bundle and IEEE P2731 descriptor."""
        return self.call_tool("bci_export_fhir_and_ieee_p2731", device_name=device_name, modality=modality)["result"]

    def verify_prosthetic_loop(self, modality: str = "intracortical", decoder_latency_ms: float = 15.0, inject_confidence_drop: bool = False) -> Dict[str, Any]:
        """Verify closed-loop BCI-to-robot prosthetic reach trajectory & ISO/TS 15066 safety."""
        return self.call_tool(
            "bci_verify_prosthetic_control_loop",
            modality=modality,
            decoder_latency_ms=decoder_latency_ms,
            inject_confidence_drop=inject_confidence_drop,
        )["result"]

    def benchmark_vs_leaders(self, startup_name: str = "SpikeLink OS", modality: str = "intracortical") -> Dict[str, Any]:
        """Benchmark a BCI startup head-to-head against the 8 flagship 2026 BCI leaders."""
        return self.call_tool("bci_benchmark_vs_2026_leaders", startup_name=startup_name, modality=modality)["result"]

    def verify_closed_loop_neuromod(self, modality: str = "tfus", refractory_lockout_ms: float = 1000.0) -> Dict[str, Any]:
        """Verify responsive closed-loop neuromodulation lockout & daily dose bounds."""
        return self.call_tool("bci_verify_closed_loop_neuromod", modality=modality, refractory_lockout_ms=refractory_lockout_ms)["result"]

    def build_payer_dossier(self, modality: str = "intracortical", qalys_gained_5yr: float = 1.85) -> Dict[str, Any]:
        """Compute 5-year ICER ($/QALY) and CMS TCET/NTAP payer coverage dossier."""
        return self.call_tool("bci_build_payer_evidence_dossier", modality=modality, qalys_gained_5yr=qalys_gained_5yr)["result"]

    def replay_public_dataset(self, dataset_id: str = "openneuro_ds006545") -> Dict[str, Any]:
        """Validate and replay an OpenNeuro/DANDI public neurotech dataset benchmark."""
        return self.call_tool("bci_replay_public_dataset_benchmark", dataset_id=dataset_id)["result"]

    def run_hil_bench(self, modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Run Hardware-in-the-Loop (HIL) EIS, Arrhenius 5-yr soak, MRI, and IEC 60601-1 CF verification."""
        return self.call_tool("bci_run_hil_bench_verification", modality=modality, **kwargs)["result"]

    def verify_cleanroom_dhr(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Verify sterilization, CSF endotoxin (<=2.15 EU/device), ISO 14644-1 cleanroom, and 21 CFR 820.184 DHR release."""
        return self.call_tool("bci_verify_cleanroom_dhr_release", device_name=device_name, modality=modality, **kwargs)["result"]

    def verify_wireless_rf_power(self, modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Verify RF link margin, on-chip compression, battery autonomy, inductive charging bioheat, and FCC SAR."""
        return self.call_tool("bci_verify_wireless_rf_and_power", modality=modality, **kwargs)["result"]

    def run_postmarket_vigilance(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Run post-market BCI fleet surveillance and FDA 21 CFR Part 803 MDR / CAPA triage."""
        return self.call_tool("bci_run_postmarket_vigilance", device_name=device_name, modality=modality, **kwargs)["result"]

    def design_glp_preclinical(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Verify FDA 21 CFR Part 58 GLP large-animal study & ISO 10993-6 histopathology."""
        return self.call_tool("bci_design_glp_preclinical_study", device_name=device_name, modality=modality, **kwargs)["result"]

    def verify_clinical_site(self, site_name: str = "UCSF Parnassus Neuro-OR", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Verify hospital SIV/FPI clinical site readiness (IRB, 21 CFR 11 eCRF, OR dry-runs)."""
        return self.call_tool("bci_verify_clinical_site_readiness", site_name=site_name, modality=modality, **kwargs)["result"]

    def compile_edge_nfm(self, nfm_backbone: str = "NDT3", target_silicon: str = "IMPLANT_22NM_FDSOI", **kwargs: Any) -> Dict[str, Any]:
        """Verify distilled/quantized NFM fits target BCI edge silicon SRAM, latency, and power bounds."""
        return self.call_tool("bci_compile_edge_nfm_budget", nfm_backbone=nfm_backbone, target_silicon=target_silicon, **kwargs)["result"]

    def optimize_studio_portfolio(self, fund_size_usd_m: float = 100.0, **kwargs: Any) -> Dict[str, Any]:
        """Optimize multi-modality BCI venture studio fund allocation & real-options TVPI."""
        return self.call_tool("bci_optimize_studio_portfolio", fund_size_usd_m=fund_size_usd_m, **kwargs)["result"]

    def run_master_foundry(self, goal_description: str, name: str = "VoxForge BCI", optimizer_rounds: int = 24) -> Dict[str, Any]:
        """Run the Master 10-Gate End-to-End BCI Foundry Audit (Idea -> Post-Market) in one call."""
        return self.call_tool("bci_run_master_foundry_audit", goal_description=goal_description, proposed_name=name, optimizer_rounds=optimizer_rounds)["result"]

    def verify_human_factors(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Verify IEC 62366-1 & FDA Human Factors summative usability gate."""
        return self.call_tool("bci_verify_iec62366_human_factors", device_name=device_name, modality=modality, **kwargs)["result"]

    def export_openapi_spec(self, server_url: str = "http://127.0.0.1:8200") -> Dict[str, Any]:
        """Export OpenAPI 3.1.0 specification covering the NeuroForge OS Gateway & all MCP tools."""
        return self.call_tool("bci_export_openapi_spec", server_url=server_url)["result"]

    def verify_implant_materials(self, device_name: str = "SpikeLink-1024", **kwargs: Any) -> Dict[str, Any]:
        """Verify implant cytotoxicity, coating CIC, thin-film bending stiffness, and WVTR barrier."""
        return self.call_tool("bci_verify_implant_materials", device_name=device_name, **kwargs)["result"]

    def verify_multimodal_fusion(self, primary_stream: str = "ecog", auxiliary_stream: str = "imu", **kwargs: Any) -> Dict[str, Any]:
        """Verify multi-modal BCI sensor fusion LSL/PTP clock sync, SNR gain, and graceful fallback."""
        return self.call_tool("bci_verify_multimodal_sensor_fusion", primary_stream=primary_stream, auxiliary_stream=auxiliary_stream, **kwargs)["result"]

    def verify_pediatric_safety(self, device_name: str = "OptiNeuro NICU", modality: str = "td-fnirs", **kwargs: Any) -> Dict[str, Any]:
        """Verify pediatric/neonatal BCI skull scaling, thermal margin, growth slack, and 21 CFR 50 Subpart D."""
        return self.call_tool("bci_verify_pediatric_bci_safety", device_name=device_name, modality=modality, **kwargs)["result"]

    def verify_sleep_phase_lock(self, device_name: str = "SonoSleep Closed-Loop", **kwargs: Any) -> Dict[str, Any]:
        """Verify closed-loop slow-wave sleep up-state phase locking and overnight safety."""
        return self.call_tool("bci_verify_sleep_phase_lock", device_name=device_name, **kwargs)["result"]

    def verify_endovascular(self, device_name: str = "VenoLink Stent-16", **kwargs: Any) -> Dict[str, Any]:
        """Verify endovascular stent-electrode venous patency, DAPT window, and cath-lab safety."""
        return self.call_tool("bci_verify_endovascular_bci", device_name=device_name, **kwargs)["result"]

    def verify_speech_bci(self, device_name: str = "VoxForge Speech BCI", **kwargs: Any) -> Dict[str, Any]:
        """Verify streaming speech BCI latency, WER, and inner-speech mental privacy gate."""
        return self.call_tool("bci_verify_speech_bci_pipeline", device_name=device_name, **kwargs)["result"]

    def verify_fda_depict_diversity(self, device_name: str = "OptiNeuro ICU", modality: str = "td-fnirs", **kwargs: Any) -> Dict[str, Any]:
        """Verify FDA DEPICT Act Diversity Action Plan and Fitzpatrick I-VI optical SNR equity."""
        return self.call_tool("bci_verify_fda_depict_diversity", device_name=device_name, modality=modality, **kwargs)["result"]

    def generate_factory_scorecard(self) -> Dict[str, Any]:
        """Emit a live, cryptographically signed NeuroForge OS Factory Scorecard."""
        return self.call_tool("bci_generate_factory_scorecard")["result"]

    def stream_closed_loop_telemetry(self, modality: str = "intracortical", frames: int = 20, inject_fault: str = "none") -> Dict[str, Any]:
        """Generate closed-loop BCI telemetry frames with live fail-closed safety interlock verification."""
        return self.call_tool("bci_stream_closed_loop_telemetry", modality=modality, frames=frames, inject_fault=inject_fault)["result"]

    def generate_informed_consent(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Generate and audit a plain-English FDA 21 CFR 50.25 BCI Informed Consent Form."""
        return self.call_tool("bci_generate_informed_consent_pack", device_name=device_name, modality=modality, **kwargs)["result"]

    def run_cross_modality_stress_test(self) -> Dict[str, Any]:
        """Run 8 paired nominal-pass + adversarial-block cross-modality boundary stress tests."""
        return self.call_tool("bci_run_cross_modality_stress_test")["result"]

    def model_strategic_exit(self, startup_name: str = "SpikeLink OS", modality: str = "intracortical", current_stage: str = "efs_complete") -> Dict[str, Any]:
        """Model MedTech/NeuroTech strategic acquirer fit and milestone exit valuation."""
        return self.call_tool("bci_model_strategic_exit_fit", startup_name=startup_name, modality=modality, current_stage=current_stage)["result"]

    def audit_supply_resilience(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Audit BCI BOM dual-sourcing, battery safety stock, and ISO 13485 supplier readiness."""
        return self.call_tool("bci_audit_supply_chain_resilience", device_name=device_name, modality=modality, **kwargs)["result"]

    def generate_pitch_room(self, goal_description: str, name: str = "VoxForge BCI", optimizer_rounds: int = 20) -> Dict[str, Any]:
        """Synthesize a complete BCI Investor Pitch-Room & Diligence Q&A pack."""
        return self.call_tool("bci_generate_investor_pitch_room", goal_description=goal_description, proposed_name=name, optimizer_rounds=optimizer_rounds)["result"]

    def verify_opm_meg(self, device_name: str = "QuantumHalo OPM-64", **kwargs: Any) -> Dict[str, Any]:
        """Verify wearable quantum OPM-MEG magnetic nulling, scalp thermal insulation, and noise floor."""
        return self.call_tool("bci_verify_opm_meg_wearable", device_name=device_name, **kwargs)["result"]

    def verify_brain_spine_bridge(self, device_name: str = "SpineBridge BSI", **kwargs: Any) -> Dict[str, Any]:
        """Verify Brain-Spine Interface gait latency, spinal charge density, and autonomic dysreflexia watchdog."""
        return self.call_tool("bci_verify_brain_spine_bridge", device_name=device_name, **kwargs)["result"]

    def model_trial_insurance(self, device_name: str = "SpikeLink-1024", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Model IRB clinical trial liability insurance and ring-fenced explant escrow."""
        return self.call_tool("bci_model_clinical_trial_insurance", device_name=device_name, modality=modality, **kwargs)["result"]

    def certify_foundry_release(self) -> Dict[str, Any]:
        """Run the master NeuroForge OS release certification sweep."""
        return self.call_tool("bci_certify_foundry_release")["result"]

    def audit_portal_qa(self) -> Dict[str, Any]:
        """Audit gateway portal links, MCP count sync, and Truth-in-Evidence banner."""
        return self.call_tool("bci_audit_portal_and_routes")["result"]

    def model_hospital_vac_roi(self, device_name: str = "SpikeLink-1024", **kwargs: Any) -> Dict[str, Any]:
        """Model Hospital Value Analysis Committee (VAC) per-case contribution margin & adoption ROI."""
        return self.call_tool("bci_model_hospital_vac_roi", device_name=device_name, **kwargs)["result"]

    def design_neurorehab(self, device_name: str = "CortexFilm Rehab", **kwargs: Any) -> Dict[str, Any]:
        """Verify Hebbian closed-loop neuro-rehabilitation latency, dosage, and FMA-UE MCID gain."""
        return self.call_tool("bci_design_neurorehab_protocol", device_name=device_name, **kwargs)["result"]

    def generate_provisional_patent(self, startup_name: str = "SpikeLink OS", modality: str = "intracortical", **kwargs: Any) -> Dict[str, Any]:
        """Generate USPTO provisional patent claim architecture and trade-secret split."""
        return self.call_tool("bci_generate_provisional_patent_outline", startup_name=startup_name, modality=modality, **kwargs)["result"]

    def generate_onboarding_plan(self, goal_description: str, name: str = "VoxForge BCI") -> Dict[str, Any]:
        """Generate a 90-day Day-1-to-FDA-Pre-Sub BCI founder execution playbook."""
        return self.call_tool("bci_generate_founder_onboarding_plan", goal_description=goal_description, proposed_name=name)["result"]

    def run_startup_arena(self, focus_weight: str = "balanced") -> Dict[str, Any]:
        """Run the head-to-head 8-startup BCI Venture Arena Leaderboard."""
        return self.call_tool("bci_run_startup_arena_leaderboard", focus_weight=focus_weight)["result"]

    def verify_iec62304_firmware(self, firmware_version: str = "v1.4.2-classC", **kwargs: Any) -> Dict[str, Any]:
        """Verify IEC 62304 Class C embedded BCI firmware MC/DC, WCET, WDT, and SOUP CVEs."""
        return self.call_tool("bci_verify_iec62304_firmware", firmware_version=firmware_version, **kwargs)["result"]

    def run_empirical_open_dataset_bench(self) -> Dict[str, Any]:
        """Run end-to-end empirical 8-channel motor-imagery CSV ingestion, QC, anti-leakage, ICC, and PCCP benchmark."""
        return self.call_tool("bci_run_empirical_open_dataset_bench")["result"]

    @staticmethod
    def verify_receipt(zip_bytes_or_path: bytes | Path) -> Dict[str, Any]:
        return verify_signed_receipt_zip(zip_bytes_or_path)

    @staticmethod
    def verify_dataroom(zip_bytes_or_path: bytes | Path) -> Dict[str, Any]:
        return verify_signed_dataroom_zip(zip_bytes_or_path)
