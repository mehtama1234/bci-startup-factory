"""End-to-End Verification Suite for All 16 Standalone Market-Ready NeuroForge SaaS Products."""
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
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> None:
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
    assert (ROOT / "products" / "docker-compose.products.yml").is_file()
    assert (ROOT / "products" / "README.md").is_file()
    print("[PASS] All 16 standalone market-ready SaaS products passed E2E (UI, Health, Pricing, Stripe Checkout/Webhook, JWT, Live Engine, PCCP Model Card & Usage Metering)!")


if __name__ == "__main__":
    main()
