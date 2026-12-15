"""29th Verification Suite: SignalForge Kit — Zero-Coupling Boundary, CLI Scaffolder (init/verify/export-sdk), Signal Desk UI Kit & Live /portal Developer Console."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def main() -> None:
    # 1. Enforce strict zero-BCI-coupling inside signalforge/
    sf_dir = ROOT / "signalforge"
    assert sf_dir.is_dir()
    for py_file in sf_dir.rglob("*.py"):
        txt = py_file.read_text(encoding="utf-8")
        assert "packages.bci_" not in txt, f"BCI coupling leaked into {py_file}"

    # 2. Dogfood `signalforge init`, `signalforge verify`, and `signalforge export-sdk` on a non-BCI vertical SaaS app
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        p_init = subprocess.run(
            [sys.executable, "-m", "signalforge", "init", "finaudit-desk", "--name", "FinAudit Desk", "--template", "finance", "--out", str(tmp_path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        init_res = json.loads(p_init.stdout)
        assert init_res["ok"] is True and init_res["slug"] == "finaudit-desk"
        app_py = tmp_path / "finaudit-desk" / "app.py"
        assert app_py.is_file()
        assert (tmp_path / "finaudit-desk" / "index.html").is_file()
        assert (tmp_path / "finaudit-desk" / "Dockerfile").is_file()
        assert (tmp_path / "finaudit-desk" / "render.yaml").is_file()

        p_vfy = subprocess.run(
            [sys.executable, "-m", "signalforge", "verify", str(app_py)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        vfy_res = json.loads(p_vfy.stdout)
        assert vfy_res["ok"] is True and vfy_res["verdict"] == "SIGNALFORGE_APP_VERIFIED"

        sdk_out = tmp_path / "sdk_out"
        p_sdk = subprocess.run(
            [sys.executable, "-m", "signalforge", "export-sdk", str(app_py), "--out", str(sdk_out)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        sdk_res = json.loads(p_sdk.stdout)
        assert sdk_res["ok"] is True and sdk_res["openapi_paths"] >= 16
        for fn in ("openapi.json", "client.py", "client.mjs", "client.d.ts"):
            assert (sdk_out / fn).is_file(), f"Missing exported SDK file: {fn}"

        # 3. Verify live /portal and /ui/signal-desk.{css,js} mounted on the 41-service Unified Fleet Server
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=tmp_path / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
            conn.request("GET", "/portal")
            r1 = conn.getresponse()
            portal_html = r1.read().decode("utf-8")
            assert r1.status == 200 and "Signal Desk Enterprise Developer Console" in portal_html

            conn.request("GET", "/ui/signal-desk.css")
            r2 = conn.getresponse()
            css = r2.read().decode("utf-8")
            assert r2.status == 200 and "--sf-bg: #f3ede2" in css

            conn.request("GET", "/ui/signal-desk.js")
            r3 = conn.getresponse()
            js = r3.read().decode("utf-8")
            assert r3.status == 200 and "mountAuthBar" in js
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()

    print("[PASS] 29th suite passed: SignalForge Kit (zero BCI coupling, CLI init/verify/export-sdk dogfood, Signal Desk UI Kit & live /portal console) verified E2E.")


if __name__ == "__main__":
    main()
