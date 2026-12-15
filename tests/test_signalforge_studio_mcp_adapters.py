"""30th Verification Suite: Signal Desk App Studio (/studio + ZIP Generator), Auto-MCP (POST /mcp), Production Adapters (deploy --check) & Standalone signalforge-kit Repo Export."""
from __future__ import annotations

import http.client
import io
import json
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402
from scripts.export_signalforge_kit_repo import export_standalone_repo  # noqa: E402
from signalforge.cli import _load_saas_app  # noqa: E402
from signalforge.sdk import SignalForgeClient  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Test /studio & POST /api/studio/generate-zip on the 41-Service Unified Fleet Server
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("GET", "/studio")
            r1 = conn.getresponse()
            html = r1.read().decode("utf-8")
            assert r1.status == 200 and "SignalForge App Studio" in html

            payload = json.dumps({
                "slug": "aerotest-qc",
                "name": "AeroTest QC",
                "template": "telemetry",
                "pass_floor_pct": 90.0,
                "pro_usd": 699,
                "ent_usd": 2499,
            }).encode("utf-8")
            conn.request("POST", "/api/studio/generate-zip", body=payload, headers={"Content-Type": "application/json"})
            r2 = conn.getresponse()
            zraw = r2.read()
            assert r2.status == 200 and "application/zip" in (r2.getheader("Content-Type") or "")
            conn.close()

            zf = zipfile.ZipFile(io.BytesIO(zraw))
            names = set(zf.namelist())
            for req in ("aerotest-qc/app.py", "aerotest-qc/index.html", "aerotest-qc/Dockerfile", "aerotest-qc/render.yaml", "aerotest-qc/openapi.json", "aerotest-qc/sdk/client.py", "aerotest-qc/sdk/client.mjs", "aerotest-qc/sdk/client.d.ts"):
                assert req in names, f"Missing {req} in Studio ZIP"

            # Extract Studio ZIP and boot it to test POST /mcp + deploy --check!
            zf.extractall(tmp_path)
            app_py = tmp_path / "aerotest-qc" / "app.py"
            app = _load_saas_app(app_py)

            # 2. Boot Studio-generated app & verify Auto-MCP (POST /mcp) with X-API-Key
            app_srv = app.build_server(host="127.0.0.1", port=0, data_dir=tmp_path / "aero_data")
            aport = app_srv.server_address[1]
            at = threading.Thread(target=app_srv.serve_forever, daemon=True)
            at.start()
            try:
                client = SignalForgeClient(f"http://127.0.0.1:{aport}")
                client.register("eng@aerotest.io", "AeroSafe!2026")
                k = client.create_api_key("MCP Agent Key")
                client.use_api_key(k["key"]["api_key"])

                init_rpc = client.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                assert init_rpc["result"]["serverInfo"]["name"] == "signalforge-aerotest-qc"

                list_rpc = client.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
                tool_names = [x["name"] for x in list_rpc["result"]["tools"]]
                assert "aerotest_qc_api_audit_upload" in tool_names

                call_rpc = client.call(
                    "POST",
                    "/mcp",
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {"name": "aerotest_qc_api_audit_upload", "arguments": {"csv_text": "id,status\nA1,pass\nA2,pass"}},
                    },
                )
                tool_out = json.loads(call_rpc["result"]["content"][0]["text"])
                assert tool_out["ok"] is True and tool_out["passed"] is True and len(tool_out["receipt_sha256"]) == 64
            finally:
                app_srv.shutdown()
                app_srv.server_close()

            # 3. Verify `signalforge deploy --check`
            p_dep = subprocess.run(
                [sys.executable, "-m", "signalforge", "deploy", "--check", str(app_py.parent)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=True,
            )
            dep_res = json.loads(p_dep.stdout)
            assert dep_res["ok"] is True and dep_res["checks"]["dockerfile_non_root"] is True

            # 4. Export & verify standalone signalforge-kit repository in temp dir
            standalone_dir = tmp_path / "signalforge-kit-test"
            exp = export_standalone_repo(standalone_dir)
            assert exp["ok"] is True
            assert (standalone_dir / "pyproject.toml").is_file()
            assert (standalone_dir / "package.json").is_file()
            assert (standalone_dir / ".github" / "workflows" / "ci.yml").is_file()
            p_st = subprocess.run(
                [sys.executable, str(standalone_dir / "tests" / "test_standalone_kit.py")],
                cwd=str(standalone_dir),
                capture_output=True,
                text=True,
                check=True,
            )
            assert "[PASS] Standalone signalforge-kit verified" in p_st.stdout
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] 30th suite passed: Signal Desk App Studio (/studio + ZIP), Auto-MCP (POST /mcp), deploy --check & standalone signalforge-kit repo verified E2E.")


if __name__ == "__main__":
    main()
