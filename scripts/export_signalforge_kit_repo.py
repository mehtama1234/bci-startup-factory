"""Export `signalforge/` into a standalone, PyPI + npm-ready open-source repository (`signalforge-kit`)."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = FACTORY_ROOT.parent / "signalforge-kit"


def export_standalone_repo(target_dir: Path) -> Dict[str, object]:
    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy signalforge/ package cleanly (skip __pycache__)
    dst_pkg = target_dir / "signalforge"
    if dst_pkg.exists():
        shutil.rmtree(dst_pkg)
    shutil.copytree(FACTORY_ROOT / "signalforge", dst_pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # 2. Standalone pyproject.toml (PyPI-ready, zero runtime dependencies)
    (target_dir / "pyproject.toml").write_text(
        """[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[project]
name = "signalforge-kit"
version = "1.0.0"
description = "Zero-dependency modular regulated SaaS framework: PBKDF2/JWT/X-API-Key auth, SQLite WAL / Postgres RLS, PDF 1.4 & SHA-256 ZIP dossiers, Auto-MCP, Signal Desk UI Kit, Python & ESM JS/TS SDKs, and CLI."
readme = "README.md"
requires-python = ">=3.11"
dependencies = []

[project.scripts]
signalforge = "signalforge.cli:main"

[tool.setuptools.packages.find]
include = ["signalforge*"]
""",
        encoding="utf-8",
    )

    # 3. Standalone package.json (npm-ready for ESM JS/TS SDK + Signal Desk UI assets)
    pkg_json = {
        "name": "@signalforge/kit",
        "version": "1.0.0",
        "description": "Zero-dependency ESM JS/TS SDK and Signal Desk UI Kit for SignalForge SaaS apps.",
        "type": "module",
        "main": "./signalforge/sdk.mjs",
        "types": "./signalforge/sdk.d.ts",
        "exports": {
            ".": {"import": "./signalforge/sdk.mjs", "types": "./signalforge/sdk.d.ts"},
            "./ui/signal-desk.css": "./signalforge/ui/signal-desk.css",
            "./ui/signal-desk.js": "./signalforge/ui/signal-desk.js",
        },
        "files": ["signalforge/sdk.mjs", "signalforge/sdk.d.ts", "signalforge/ui/"],
        "license": "MIT",
    }
    (target_dir / "package.json").write_text(json.dumps(pkg_json, indent=2) + "\n", encoding="utf-8")

    # 4. GitHub Actions CI workflow
    wf_dir = target_dir / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "ci.yml").write_text(
        """name: SignalForge Kit CI
on: [push, pull_request]
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python tests/test_standalone_kit.py
""",
        encoding="utf-8",
    )

    # 5. Scaffold 3 turnkey starter apps in examples/
    ex_dir = target_dir / "examples"
    if ex_dir.exists():
        shutil.rmtree(ex_dir)
    ex_dir.mkdir(parents=True, exist_ok=True)
    starters = [
        ("finaudit-desk", "FinAudit Desk (SOX & AML)", "finance"),
        ("medreg-check", "MedReg Check (FDA & ISO 13485)", "compliance"),
        ("iot-telemetry-qc", "IoT Telemetry QC (Edge Sensors)", "telemetry"),
        ("biotrial-vault", "BioTrial Vault (21 CFR Part 11 Pharma)", "compliance"),
        ("robosafe-gate", "RoboSafe Gate (ISO 10218 Robotics)", "telemetry"),
    ]
    for slug, name, tpl in starters:
        subprocess.run(
            [sys.executable, "-m", "signalforge", "init", slug, "--name", name, "--template", tpl, "--out", str(ex_dir)],
            cwd=str(target_dir),
            check=True,
            capture_output=True,
        )

    # 6. Standalone E2E test suite
    tests_dir = target_dir / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    (tests_dir / "test_standalone_kit.py").write_text(
        """\"\"\"Standalone SignalForge Kit Verification Suite (zero external dependencies).\"\"\"
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    for slug in ("finaudit-desk", "medreg-check", "iot-telemetry-qc", "biotrial-vault", "robosafe-gate"):
        app_py = ROOT / "examples" / slug / "app.py"
        assert app_py.is_file()
        p = subprocess.run([sys.executable, "-m", "signalforge", "verify", str(app_py)], cwd=str(ROOT), capture_output=True, text=True, check=True)
        res = json.loads(p.stdout)
        assert res["ok"] is True and res["verdict"] == "SIGNALFORGE_APP_VERIFIED"

        d = subprocess.run([sys.executable, "-m", "signalforge", "deploy", "--check", str(app_py.parent)], cwd=str(ROOT), capture_output=True, text=True, check=True)
        dres = json.loads(d.stdout)
        assert dres["ok"] is True
    doc = subprocess.run([sys.executable, "-m", "signalforge", "doctor", str(ROOT / ".tmp_doctor_data"), "--min-score", "95"], cwd=str(ROOT), capture_output=True, text=True, check=True)
    assert json.loads(doc.stdout)["grade"] == "A+"
    print("[PASS] Standalone signalforge-kit verified across all 5 vertical showcase apps + 8-pillar `signalforge doctor`.")


if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )

    # 7. README.md
    (target_dir / "README.md").write_text(
        """# SignalForge Kit

Zero-dependency, modular, plug-and-play regulated SaaS framework with **Signal Desk UI**, **PBKDF2/JWT/X-API-Key Auth**, **21 CFR Part 11 SHA-256 Audit Ledger**, **PDF 1.4 & Signed ZIP Dossiers**, **Auto-MCP (`POST /mcp` + stdio)**, **Visual App Studio (`/studio`)**, **Enterprise Developer Console (`/portal`)**, **Python & ESM JS/TS SDKs**, and **Cloud Deploy Preflight**.

## Quickstart
```bash
python -m signalforge init my-saas --name "My SaaS" --template finance --out ./apps
python -m signalforge verify ./apps/my-saas/app.py
python -m signalforge deploy --check ./apps/my-saas
python -m signalforge dev ./apps/my-saas/app.py --port 8400
```

## Included Turnkey Starters (`examples/`)
- `examples/finaudit-desk` — Finance & Claims Verification SaaS
- `examples/medreg-check` — Regulatory Compliance SaaS
- `examples/iot-telemetry-qc` — Hardware & Sensor Telemetry QC SaaS
""",
        encoding="utf-8",
    )

    # 8. Public Signal Desk Documentation Site (GitHub Pages ready: docs/index.html)
    docs_dir = target_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "index.html").write_text(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>SignalForge Kit — Zero-Dependency Regulated AI SaaS Framework</title>
  <style>
    :root { --bg:#f3ede2; --paper:#fbf7f0; --ink:#2b2622; --muted:#6b5f54; --accent:#9a4a22; --line:#d9cebe; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,-apple-system,Segoe UI,sans-serif; line-height:1.55; }
    .wrap { max-width:1080px; margin:0 auto; padding:36px 20px 64px; }
    .eyebrow { font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--accent); font-weight:700; }
    h1 { font-family:Georgia,serif; font-size:38px; margin:8px 0 12px; }
    .lead { color:var(--muted); max-width:780px; font-size:16px; margin-bottom:24px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:16px; margin-bottom:26px; }
    .card { background:var(--paper); border:1px solid var(--line); border-radius:10px; padding:18px; }
    .card h2 { font-family:Georgia,serif; font-size:19px; margin:0 0 8px; }
    pre { background:#f2eadc; border:1px solid var(--line); border-radius:8px; padding:14px; overflow-x:auto; font-family:ui-monospace,Consolas,monospace; font-size:12px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="eyebrow">SignalForge Kit v1.0 · Zero PyPI Runtime Dependencies</div>
    <h1>The Open-Core Framework for Regulated AI SaaS</h1>
    <p class="lead">Ship audit-ready MedTech, Pharma, FinTech, and Robotics SaaS in minutes with PBKDF2/JWT/SSO auth, 21 CFR Part 11 hash-chained audit ledgers, zero-downtime key rotation, data residency, four-eyes approvals, AI agent guardrails, integer-cent PDF 1.4 invoicing, and Signal Desk UI.</p>
    <pre>pip install -e .
signalforge init my-regulated-app --name "My Regulated SaaS" --template compliance --out ./apps
signalforge verify ./apps/my-regulated-app/app.py
signalforge sandbox run --org "Aurora MedTech EU" --region eu-central-1
signalforge policy eval --preset fda-524b-strict --input-json '{"critical_cves":0,"cisa_kev_hits":0,"approvers_count":2,"audit_chain_valid":true,"readiness_score_100":100}'
signalforge doctor ./.data --min-score 95 --out-pdf ./readiness.pdf</pre>
    <div class="grid">
      <div class="card"><h2>5 Vertical Showcases</h2><p>FinAudit Desk (SOX/AML), MedReg Check (FDA/ISO 13485), IoT Telemetry QC, BioTrial Vault (21 CFR Part 11 Pharma), and RoboSafe Gate (ISO 10218 Robotics).</p></div>
      <div class="card"><h2>20 Enterprise Modules</h2><p>Auth/SSO, KeyRing Rotation, Legal Hold &amp; Retention, WAL Backup/DR, Event Outbox/DLQ, Billing Ledger, Atomic Onboarding, Canary Flags, Incidents/CAPA, Dual-Control Approvals, Agent Guard, Data Residency, Artifact Attestation, Autonomous Sentinel, 5-Pack Registry, ROI Proposals, Zero-Trust Federation, 7-Stage Sandbox &amp; Policy-as-Code.</p></div>
      <div class="card"><h2>Auto-MCP &amp; SDKs</h2><p>Every app auto-exposes OpenAPI 3.1, Python &amp; ESM TypeScript SDKs, and policy-governed MCP JSON-RPC 2.0 endpoints.</p></div>
    </div>
  </div>
</body>
</html>
""",
        encoding="utf-8",
    )

    # 9. External Open-Source Release Kit (LICENSE, CHANGELOG, PyPI Trusted Publisher workflow & Launch Checklist)
    (target_dir / "LICENSE").write_text(
        "MIT License\n\nCopyright (c) 2026 SignalForge Labs\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the \"Software\"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software.\n",
        encoding="utf-8",
    )
    (target_dir / "CHANGELOG.md").write_text(
        """# Changelog

## v1.0.0 — Production Regulated AI SaaS Framework
- Zero PyPI runtime dependencies (`python>=3.11` stdlib only)
- 16 Enterprise Modules: `core`, `runtime`, `evidence`, `keys`, `retention`, `backup`, `outbox`, `billing_ledger`, `onboarding`, `flags`, `incidents`, `approvals`, `control_plane`, `agent_guard`, `residency`, `attestation`, `sentinel`, `registry`
- 5 Turnkey Non-BCI Vertical Showcases (`finaudit-desk`, `medreg-check`, `iot-telemetry-qc`, `biotrial-vault`, `robosafe-gate`)
- Signal Desk UI Kit + GitHub Pages Documentation Site (`docs/index.html`)
""",
        encoding="utf-8",
    )
    (wf_dir / "release-pypi.yml").write_text(
        """name: Publish SignalForge Kit to PyPI
on:
  release:
    types: [published]
permissions:
  id-token: write
jobs:
  pypi-publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install build
      - run: python -m build
      - uses: pypa/gh-action-pypi-publish@release/v1
""",
        encoding="utf-8",
    )
    (target_dir / "LAUNCH_CHECKLIST.md").write_text(
        """# SignalForge Kit — External Launch Checklist

## 1. Publish to Public GitHub Repository
```bash
gh repo create signalforge-kit --public --source=. --remote=origin --push
```

## 2. Publish to PyPI
```bash
python -m pip install build twine
python -m build
twine upload dist/*
```

## 3. Enable GitHub Pages
- Repository Settings -> Pages -> Source: `main` branch, `/docs` folder -> live Signal Desk docs site!
""",
        encoding="utf-8",
    )

    return {"ok": True, "target_dir": str(target_dir), "starters": [s[0] for s in starters], "docs_index": str(docs_dir / "index.html")}


def main() -> int:
    ap = argparse.ArgumentParser(description="Export standalone signalforge-kit repository")
    ap.add_argument("--out", default=str(DEFAULT_TARGET), help="Target directory for standalone signalforge-kit repo")
    args = ap.parse_args()
    res = export_standalone_repo(Path(args.out))
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
