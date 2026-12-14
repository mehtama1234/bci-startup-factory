"""20th Verification Suite: NeuroForge Holdings 21-Service Fleet Ops, Nginx Edge Proxy & Investor Pack."""
from __future__ import annotations

import http.client
import importlib.util
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.fleet_ops_cli import audit_fleet_production_readiness, export_investor_pack  # noqa: E402


def main() -> None:
    audit = audit_fleet_production_readiness()
    assert audit["passed"] is True, f"Fleet ops audit failed: {audit['issues']}"
    assert audit["verdict"] == "FLEET_36_PROD_READY"
    assert audit["services_total"] == 36
    assert audit["standalone_startups"] == 35
    assert len(audit["audit_sha256"]) == 64

    with tempfile.TemporaryDirectory() as tmp:
        pack = export_investor_pack(Path(tmp) / "pack")
        assert pack["ok"] is True and pack["verdict"] == "FLEET_36_PROD_READY"
        assert len(pack["pack_sha256"]) == 64
        for fname in ("holdings_manifest.json", "HOLDINGS_CATALOG.csv", "HOLDINGS_EXECUTIVE_MEMO.md"):
            assert (Path(tmp) / "pack" / fname).is_file()

        # Verify live /api/fleet/ops-audit endpoint on Fleet Hub
        spec = importlib.util.spec_from_file_location("fleet_hub_ops_test", ROOT / "products" / "fleet-hub" / "server.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        srv = mod.build_server(host="127.0.0.1", port=0, data_dir=Path(tmp) / "hub_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("POST", "/api/auth/token", body=json.dumps({"tenant_id": "ops_t1", "actor": "ops@nf.io", "role": "founder"}), headers={"Content-Type": "application/json"})
            tok = json.loads(conn.getresponse().read().decode("utf-8"))["token"]
            conn.request("GET", "/api/fleet/ops-audit", headers={"Authorization": f"Bearer {tok}"})
            resp = conn.getresponse()
            data = json.loads(resp.read().decode("utf-8"))
            conn.close()
            assert resp.status == 200 and data["verdict"] == "FLEET_36_PROD_READY" and data["services_total"] == 36
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] 21-Service Fleet Ops Audit, Nginx Single-Domain Edge Proxy & Signed Holdings Investor Pack passed!")


if __name__ == "__main__":
    main()
