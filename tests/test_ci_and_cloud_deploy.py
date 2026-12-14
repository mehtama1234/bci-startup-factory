"""22nd Verification Suite: GitHub Actions CI/CD, 1-Container Cloud Blueprints & Signed Holdings Investor Pack."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ci_path = ROOT / ".github" / "workflows" / "neuroforge-ci-cd.yml"
    assert ci_path.is_file()
    ci_txt = ci_path.read_text(encoding="utf-8")
    assert "verify_bci_factory.py" in ci_txt and "Dockerfile.unified" in ci_txt and "/healthz" in ci_txt

    dock_path = ROOT / "products" / "Dockerfile.unified"
    assert dock_path.is_file()
    dock_txt = dock_path.read_text(encoding="utf-8")
    assert "USER 10001" in dock_txt and "unified_fleet_server.py" in dock_txt and "EXPOSE 8380" in dock_txt

    render_path = ROOT / "products" / "render.unified.yaml"
    assert render_path.is_file() and "Dockerfile.unified" in render_path.read_text(encoding="utf-8")

    fly_path = ROOT / "products" / "fly.toml"
    assert fly_path.is_file() and "internal_port = 8380" in fly_path.read_text(encoding="utf-8")

    # Verify committed SHA-256 signed Holdings Investor Pack in docs/holdings_pack/
    pack_dir = ROOT / "docs" / "holdings_pack"
    manifest_path = pack_dir / "holdings_manifest.json"
    assert manifest_path.is_file()
    assert (pack_dir / "HOLDINGS_CATALOG.csv").is_file()
    assert (pack_dir / "HOLDINGS_EXECUTIVE_MEMO.md").is_file()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    recorded_sha = manifest.pop("pack_sha256", "")
    computed_sha = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
    assert recorded_sha == computed_sha, "Holdings Investor Pack SHA-256 integrity mismatch!"
    assert manifest["startup_count"] == 24 and manifest["fleet_verdict"] == "FLEET_25_PROD_READY"

    print("[PASS] GitHub Actions CI/CD, 1-Container Cloud Blueprints (Render/Fly/Docker) & Signed Holdings Investor Pack passed!")


if __name__ == "__main__":
    main()
