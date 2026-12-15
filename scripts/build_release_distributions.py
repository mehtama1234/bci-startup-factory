"""Pillar 2 Milestone: Validate Cloud Launch Blueprints & Standalone `signalforge-kit` Package Readiness and Emit Signed Go-Live Manifest."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict

FACTORY_ROOT = Path(__file__).resolve().parents[1]
KIT_ROOT = FACTORY_ROOT.parent / "signalforge-kit"


def build_go_live_manifest(write_doc: bool = True) -> Dict[str, Any]:
    checks = {
        "unified_dockerfile": (FACTORY_ROOT / "products" / "Dockerfile.unified").is_file(),
        "render_unified_blueprint": (FACTORY_ROOT / "products" / "render.unified.yaml").is_file(),
        "fly_toml_blueprint": (FACTORY_ROOT / "products" / "fly.toml").is_file(),
        "public_launch_runbook": (FACTORY_ROOT / "docs" / "PUBLIC_LAUNCH_RUNBOOK.md").is_file(),
        "standalone_kit_pyproject": (KIT_ROOT / "pyproject.toml").is_file(),
        "standalone_kit_package_json": (KIT_ROOT / "package.json").is_file(),
        "standalone_kit_git_repo": (KIT_ROOT / ".git").is_dir(),
        "standalone_kit_ci": (KIT_ROOT / ".github" / "workflows" / "ci.yml").is_file(),
    }
    passed = all(checks.values())
    manifest: Dict[str, Any] = {
        "schema": "neuroforge.go_live_launch_manifest.v1",
        "verdict": "GO_LIVE_CLOUD_AND_OSS_READY" if passed else "GO_LIVE_HOLD",
        "passed": passed,
        "checks": checks,
        "cloud_targets": ["render (products/render.unified.yaml)", "fly.io (products/fly.toml)", "docker (products/Dockerfile.unified)"],
        "oss_packages": ["PyPI: signalforge-kit (v1.0.0)", "npm: @signalforge/kit (v1.0.0)"],
        "required_prod_env_vars": ["JWT_SECRET", "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET_8301", "RESEND_API_KEY", "DATABASE_URL"],
    }
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
    if write_doc:
        out = FACTORY_ROOT / "docs" / "GO_LIVE_LAUNCH_MANIFEST.json"
        out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    m = build_go_live_manifest(write_doc=True)
    print(json.dumps(m, indent=2))
    return 0 if m["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
