"""Automated Cloud Deployment Verification Check — validates Dockerfile.gateway, render.yaml,
fly.toml, docs/CLOUD_DEPLOYMENT_GUIDE.md, and live /api/v1/health readiness."""
from __future__ import annotations

import json
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    required = [
        "Dockerfile.gateway",
        "render.yaml",
        "fly.toml",
        "docs/CLOUD_DEPLOYMENT_GUIDE.md",
        "docs/BCI_NORTH_STAR_COMMAND_CENTER.html",
        "docs/BCI_WORKSPACE_PORTAL.html",
        "docs/PILOT_KIT_HOSPITAL_AND_VC.md",
    ]
    missing = [f for f in required if not (ROOT / f).is_file()]
    assert not missing, f"Missing cloud deployment files: {missing}"

    dockerfile = (ROOT / "Dockerfile.gateway").read_text(encoding="utf-8")
    assert "EXPOSE 8200" in dockerfile and "HEALTHCHECK" in dockerfile and "USER neuroforge" in dockerfile

    render_yaml = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "healthCheckPath: /api/v1/health" in render_yaml and "mountPath: /data" in render_yaml

    fly_toml = (ROOT / "fly.toml").read_text(encoding="utf-8")
    assert "internal_port = 8200" in fly_toml and "/api/v1/health" in fly_toml

    import gateway  # noqa: E402

    built = gateway.build_gateway_server(host="127.0.0.1", port=0)
    srv = built[0] if isinstance(built, tuple) else built
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/api/v1/health", timeout=15) as r:
            health = json.loads(r.read().decode("utf-8"))
        assert health.get("ok") is True and health.get("db_ready") is True
        with opener.open(f"http://127.0.0.1:{port}/docs/BCI_NORTH_STAR_COMMAND_CENTER.html", timeout=15) as r2:
            assert r2.status == 200
        print(json.dumps({
            "status": "PASS",
            "cloud_targets_verified": ["Render (render.yaml)", "Fly.io (fly.toml)", "Google Cloud Run (Dockerfile.gateway)"],
            "non_root_docker_user": True,
            "persistent_sqlite_mount": "/data/sense_silicon_prod.db",
            "live_health_endpoint": health,
        }, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    main()
