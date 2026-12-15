"""24th Verification Suite: NeuroForge Holdings Python SDK (NeuroForgeHoldingsClient) & Postman v2.1 Collection."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from sdk.neuroforge_holdings_sdk import NeuroForgeHoldingsClient  # noqa: E402


def main() -> None:
    pm_path = ROOT / "products" / "postman_collection.holdings.json"
    assert pm_path.is_file()
    pm = json.loads(pm_path.read_text(encoding="utf-8"))
    assert pm["info"]["schema"].endswith("v2.1.0/collection.json")
    assert len(pm["item"]) == 41, f"Expected 41 folders in Postman collection, got {len(pm['item'])}"

    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            client = NeuroForgeHoldingsClient(f"http://127.0.0.1:{port}")
            hz = client.healthz()
            assert hz["status"] == "ok" and hz["services"] == 41

            cat = client.list_startups()
            assert cat["fleet_count"] == 40

            arr = client.simulate_arr(pro_customers_per_product=8, ent_customers_per_product=2)
            assert arr["fleet_ready"] is True and arr["summary"]["arr_total_usd"] > 0

            aud = client.ops_audit()
            assert aud["verdict"] == "FLEET_41_PROD_READY" and aud["services_total"] == 41

            co = client.create_checkout("neuroreg-copilot", "regops_pro", "buyer@sdk.io")
            assert co["checkout_session_id"].startswith("cs_live_")

            # Invoke startups across Cohorts 1, 2, 6 & 9 via 1-line SDK call_startup
            r1 = client.call_startup("neuroreg-copilot", "/api/audit/bundle", {"device_name": "SDK-Implant-1"})
            assert r1["all_passed"] is True and len(r1["receipt_sha256"]) == 64

            r2 = client.call_startup("neurodecoder-cloud", "/api/decoder/benchmark", {"model_name": "SDK-NFM"})
            assert r2["decoder_ready"] is True and len(r2["receipt_sha256"]) == 64

            r3 = client.call_startup("neurodrug-bbb", "/api/bbb/verify", {"device_name": "SDK-BBB"})
            assert r3["bbb_ready"] is True and len(r3["receipt_sha256"]) == 64

            r4 = client.call_startup("neuroboardroom-vc", "/api/boardroom/memo", {"startup_name": "SDK-Venture"})
            assert r4["ic_ready"] is True and len(r4["receipt_sha256"]) == 64

            # Verify SDK register/login + binary PDF/ZIP downloads
            reg = client.register("neuroreg-copilot", "sdk_user@bci.io", "SdkStrong!2026")
            assert reg.get("token")
            lg = client.login("neuroreg-copilot", "sdk_user@bci.io", "SdkStrong!2026")
            assert lg.get("token")
            r_up = client.call_startup("neuroreg-copilot", "/api/audit/bundle", {"device_name": "SDK-PDF-Device"})
            assert r_up["all_passed"] is True
            pdf_raw = client.download_bytes("neuroreg-copilot", "/api/audit/export.pdf")
            assert pdf_raw.startswith(b"%PDF-1.4") and pdf_raw.endswith(b"%%EOF\n")
            zip_raw = client.download_bytes("neuroreg-copilot", "/api/audit/export.zip")
            assert zip_raw.startswith(b"PK\x03\x04")
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] NeuroForge Holdings Python SDK (41 services) & Postman v2.1 Collection (41 folders) passed E2E!")


if __name__ == "__main__":
    main()
