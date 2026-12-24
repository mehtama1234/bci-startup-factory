"""End-to-End Verification Suite for All 20 Standalone SaaS Startups + Fleet Hub (21 Services)."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import importlib.util
import json
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _req(port: int, method: str, path: str, body: Dict[str, Any] | None = None, headers: Dict[str, str] | None = None) -> Tuple[int, Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        hdrs = dict(headers or {})
        if raw is not None:
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        try:
            return resp.status, json.loads(data)
        except Exception:
            return resp.status, data
    finally:
        conn.close()


def _verify_product(slug: str, api_path: str, api_body: Dict[str, Any], pass_key: str) -> None:
    srv_file = ROOT / "products" / slug / "server.py"
    spec = importlib.util.spec_from_file_location(f"prod_{slug.replace('-', '_')}", srv_file)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as tmp:
        srv = mod.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html = _req(port, "GET", "/")
            assert st == 200 and "Truth-in-Evidence Charter" in html

            st, hz = _req(port, "GET", "/api/healthz")
            assert st == 200 and hz["product"] == slug

            st, pr = _req(port, "GET", "/api/pricing")
            assert st == 200 and len(pr["tiers"]) == 2

            # Unauthenticated call rejected with 401
            st, _ = _req(port, "POST", api_path, api_body)
            assert st == 401

            # Stripe checkout + HMAC webhook verification
            st, co = _req(port, "POST", "/api/billing/checkout", {"plan_id": pr["tiers"][0]["id"], "email": "buyer@neuro.io"})
            assert st == 201 and co["checkout_session_id"].startswith("cs_live_")

            wh_body = {"type": "checkout.session.completed", "id": "evt_test_1"}
            wh_bytes = json.dumps(wh_body).encode("utf-8")
            sig = hmac.new(f"whsec_dev_{slug}".encode("utf-8"), wh_bytes, hashlib.sha256).hexdigest()
            st, wh = _req(port, "POST", "/api/billing/webhook", wh_body, {"X-Stripe-Signature": sig})
            assert st == 200 and wh["received"] is True
            st, _ = _req(port, "POST", "/api/billing/webhook", wh_body, {"X-Stripe-Signature": "bad_sig"})
            assert st == 400

            # Auth + live product execution + SHA-256 receipt + usage metering
            st, tok = _req(port, "POST", "/api/auth/token", {"tenant_id": f"{slug}_t1", "actor": "ceo@startup.bio", "role": "founder"})
            assert st == 201 and tok["token"]
            st, res = _req(port, "POST", api_path, api_body, {"Authorization": f"Bearer {tok['token']}"})
            assert st == 200 and res["ok"] is True and res[pass_key] is True and len(res["receipt_sha256"]) == 64

            st, usg = _req(port, "GET", "/api/usage", headers={"Authorization": f"Bearer {tok['token']}"})
            assert st == 200 and usg["usage"]["total_units"] == 1

            # Extra NeuroDecoder Cloud PCCP Model Card & History endpoints
            if slug == "neurodecoder-cloud":
                st, hist = _req(port, "GET", "/api/decoder/history", headers={"Authorization": f"Bearer {tok['token']}"})
                assert st == 200 and hist["ok"] is True and hist["count"] >= 1
                st, card = _req(port, "GET", "/api/decoder/export-card", headers={"Authorization": f"Bearer {tok['token']}"})
                assert st == 200 and card["ok"] is True and len(card["model_card_sha256"]) == 64
                assert card["model_card"]["pccp_release_gate"] == "PASS"
            # Extra Fleet Hub catalog check
            if slug == "fleet-hub":
                st, cat = _req(port, "GET", "/api/fleet/catalog", headers={"Authorization": f"Bearer {tok['token']}"})
                assert st == 200 and cat["ok"] is True and cat["fleet_count"] == 40
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> None:
    _verify_product("fleet-hub", "/api/fleet/simulate-arr", {"pro_customers_per_product": 8, "ent_customers_per_product": 2}, "fleet_ready")
    _verify_product("neuroreg-copilot", "/api/audit/bundle", {"device_name": "SpikeLink-1024"}, "all_passed")
    _verify_product("signalqc-cloud", "/api/qc/analyze", {"dataset_name": "sub-01_ses-day90_ieeg"}, "all_passed")
    _verify_product("neurovac-diligence", "/api/diligence/evaluate", {"startup_name": "VenoLink Stent-16"}, "investable")
    _verify_product("venolink-clinical-suite", "/api/venolink/verify", {}, "clinical_ready")
    _verify_product("neurotrial-ops", "/api/trial/orchestrate", {"trial_name": "VenoLink Pivotal IDE", "target_enrollment": 40, "clinical_sites": 8}, "trial_ready")
    _verify_product("neurosafety-bench", "/api/safety/verify", {"device_name": "SpikeLink-1024", "field_strength_tesla": 3.0, "conductor_material": "MP35N_COIL"}, "hardware_safe")
    _verify_product("neurodecoder-cloud", "/api/decoder/benchmark", {"model_name": "NeuroForge-NFM-v3", "neural_snr_db": 14.5, "edge_latency_ms": 18.0}, "decoder_ready")
    _verify_product("neurofab-yield", "/api/fab/release", {"lot_id": "WAFER-PI-2026-042", "device_name": "SpikeLink-2048", "channel_count": 2048}, "lot_release_ready")
    _verify_product("neuroreimburse-pro", "/api/reimburse/model", {"device_name": "VenoLink Stent-16", "device_asp_usd": 34000, "ms_drg_base_payment_usd": 42000}, "market_access_ready")
    _verify_product("neuroethics-shield", "/api/ethics/audit", {"product_name": "VoxStream Speech BCI", "implanted_patients": 40, "escrow_reserve_usd": 2400000}, "governance_compliant")
    _verify_product("neurosurgical-sim", "/api/surgical/rehearse", {"robot_name": "NeuroForge-MicroThread-R3", "device_name": "SpikeLink-1024", "threads_planned": 64}, "surgical_ready")
    _verify_product("neurostim-closedloop", "/api/stim/audit", {"program_name": "NeuroStim-Adaptive-v4", "biomarker_auc": 0.87, "patient_age_years": 9}, "therapy_safe")
    _verify_product("neurovision-sensory", "/api/sensory/verify", {"device_name": "CortiSight-V1-256", "discriminable_phosphenes": 96, "charge_per_phase_nc": 16.0}, "sensory_safe")
    _verify_product("neurorehab-mobility", "/api/rehab/evaluate", {"system_name": "NeuroRehab-Suite-v2", "intent_to_actuation_ms": 125.0, "emergency_stop_latency_ms": 140.0}, "rehab_ready")
    _verify_product("neurosonic-noninvasive", "/api/noninvasive/verify", {"system_name": "SonoQuant-Frontier-v3", "mechanical_index": 0.95, "sensor_noise_ft_rthz": 9.5}, "noninvasive_ready")
    _verify_product("neurowear-wetware", "/api/frontier/verify", {"platform_name": "FrontierLab-v4", "gesture_accuracy_pct": 96.4, "viable_firing_days": 60}, "frontier_ready")
    _verify_product("neurobio-autonomic", "/api/autonomic/verify", {"system_name": "VagoLoop-Bioelectronic", "stim_duty_cycle_pct": 12.0, "nerve_cuff_pressure_mmhg": 8.5}, "bioelec_safe")
    _verify_product("neuroicu-critical", "/api/care/audit", {"device_name": "RapidEEG-ICU10", "setup_to_signal_minutes": 4.2, "nasa_tlx_score_0_100": 42.0}, "care_ready")
    _verify_product("neuroforensics-capa", "/api/forensics/audit", {"case_id": "EXPLANT-2026-009", "eis_impedance_drift_ratio": 1.45, "capa_age_days": 22}, "vigilance_clear")
    _verify_product("neuroos-interop", "/api/interop/certify", {"os_bridge_name": "NeuroForge-HID-P2731-Bridge", "hid_bridge_latency_ms": 8.2, "supported_os_targets": 4}, "interop_certified")
    _verify_product("neurodrug-bbb", "/api/bbb/verify", {"device_name": "BarrierSonix-9", "mechanical_index_mi": 0.55, "test_retest_icc": 0.88}, "bbb_ready")
    _verify_product("neurosleep-dream", "/api/sleep/verify", {"device_name": "BreatheSync-XII", "baseline_ahi": 34.0, "treated_ahi": 9.5}, "sleep_ready")
    _verify_product("neurosterile-hil", "/api/sterile/verify", {"device_name": "VenoLink Stent-16", "astm_f1980_shelf_life_months": 24.0, "target_years": 10}, "preclin_ready")
    _verify_product("neurochem-ecap", "/api/neurochem/verify", {"program_name": "DopaOpto-v2", "sensitivity_retention_90d_pct": 78.5, "optical_irradiance_mw_mm2": 4.2}, "translational_safe")
    _verify_product("neurotms-clinic", "/api/tms/verify", {"system_name": "RapidNav-iTBS", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.2}, "clinic_ready")
    _verify_product("neuroxr-rehab", "/api/xr/verify", {"device_name": "SpatialVox AR-BCI", "ssvep_flicker_hz": 34.0, "vr_motion_to_photon_ms": 14.5}, "xr_ready")
    _verify_product("neuroecap-spine", "/api/ecap/verify", {"device_name": "EvokeShield-ECAP16", "blanking_recovery_us": 110.0, "time_in_ecap_window_pct": 94.2}, "ecap_ready")
    _verify_product("neuromicro-robot", "/api/micro/verify", {"robot_name": "Bionaut-M1", "propulsion_speed_mm_s": 1.2, "target_vta_overlap_pct": 82.0}, "precision_safe")
    _verify_product("neuroscale-bench", "/api/scale/codesign", {"species": "ovine_sheep", "channel_count": 1024, "asic_power_mw": 12.0}, "scale_ready")
    _verify_product("neuroexit-ip", "/api/exit/audit", {"startup_name": "SpikeLink OS", "modality": "intracortical", "eu_mdr_class": "Class III"}, "exit_ready")
    _verify_product("neurobaro-cardio", "/api/baro/verify", {"device_name": "BaroSync-CPG", "systolic_bp_drop_mmhg": 18.0}, "cardio_safe")
    _verify_product("neurocochlear-hear", "/api/cochlear/verify", {"device_name": "AuriLink-CI24", "insertion_peak_force_mn": 18.5}, "auditory_safe")
    _verify_product("neuroseizure-guard", "/api/seizure/verify", {"device_name": "NeuroShield RNS-4", "detection_latency_ms": 62.0}, "seizure_ready")
    _verify_product("neurowellness-claims", "/api/wellness/audit", {"product_name": "FocusHalo Consumer EEG"}, "launch_clear")
    _verify_product("neurohdtcs-fem", "/api/hdtcs/verify", {"system_name": "StarMontage-HD32", "target_efield_v_m": 0.48}, "modeling_ready")
    _verify_product("neurotwin-arena", "/api/twin/simulate", {"modality": "ecog", "cohort_size": 40}, "twin_ready")
    _verify_product("neurospike-edge", "/api/edge/compile", {"probe_name": "NeuroPixel-384x4", "channel_count": 1536}, "edge_ready")
    _verify_product("neuroredteam-sec", "/api/redteam/run", {"modality": "intracortical", "encrypted_telemetry": "yes", "hardware_kill_switch": "yes", "signed_ota": "yes"}, "defense_passed")
    _verify_product("neurofederate-data", "/api/federate/run", {"modality": "intracortical", "num_sites": 4}, "consortium_ready")
    _verify_product("neuroboardroom-vc", "/api/boardroom/memo", {"startup_name": "VenoLink Stent-16"}, "ic_ready")
    assert (ROOT / "products" / "docker-compose.products.yml").is_file()
    assert (ROOT / "products" / "README.md").is_file()
    print("[PASS] All 40 standalone SaaS startups + Fleet Hub (41 services) passed E2E (UI, Health, Pricing, Stripe Checkout/Webhook, JWT, Live Engine, PCCP Model Card, ARR Sim & Usage Metering)!")


if __name__ == "__main__":
    main()
