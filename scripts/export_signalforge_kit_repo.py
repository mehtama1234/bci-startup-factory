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
version = "1.1.0"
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
        "version": "1.1.0",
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

    # 8. Public Signal Desk Documentation Site (GitHub Pages ready: docs/index.html — Sense-to-Silicon Editorial Standard)
    docs_dir = target_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "index.html").write_text(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>SignalForge Kit — Sense-to-Silicon × Signal Desk Regulated AI SaaS Framework</title>
  <style>
    :root { --bg:#f4ede1; --paper:#fbf8f2; --sand:#ece4d5; --ink:#211a16; --muted:#5a5047; --accent:#9b4019; --espresso:#3a2e26; --peach:#e3b98f; --line:#dccfba; --hatch:#7d7268; }
    [data-theme="dark"] { --bg:#1c1815; --paper:#26211d; --sand:#322b25; --ink:#f4ede1; --muted:#c4b8a8; --line:#4a4038; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,-apple-system,Segoe UI,sans-serif; font-size:15px; line-height:1.58; }
    .appbar { position:sticky; top:0; height:48px; background:var(--espresso); color:#f4ede1; display:flex; align-items:center; justify-content:space-between; padding:0 20px; white-space:nowrap; overflow-x:auto; gap:12px; }
    .appbar a { color:#f4ede1; text-decoration:none; font-size:13px; }
    .appbar a:hover { color:var(--peach); }
    .brand { font-family:Georgia,serif; font-size:16px; font-weight:600; }
    .brand span { color:var(--peach); font-style:italic; font-weight:400; }
    .chip { background:transparent; color:var(--peach); border:1px solid rgba(227,185,143,.45); border-radius:4px; padding:4px 10px; font-family:ui-monospace,Consolas,monospace; font-size:11.5px; cursor:pointer; }
    .wrap { max-width:1080px; margin:0 auto; padding:34px 20px 64px; }
    .hero { border-bottom:3px double var(--line); padding-bottom:22px; margin-bottom:24px; }
    .eyebrow { font-family:ui-monospace,Consolas,monospace; font-size:11.5px; letter-spacing:.12em; text-transform:uppercase; color:var(--accent); font-weight:600; }
    h1 { font-family:Georgia,serif; font-size:clamp(2rem,1.4rem + 2vw,2.9rem); line-height:1.12; margin:8px 0 12px; }
    h1 em { font-style:italic; font-weight:400; color:var(--accent); }
    .lead { font-family:Georgia,serif; color:var(--muted); max-width:68ch; font-size:17px; margin-bottom:18px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(270px,1fr)); gap:16px; margin:22px 0; }
    .card { background:var(--paper); border:1px solid var(--line); border-radius:6px; padding:18px; }
    .card h2 { font-family:Georgia,serif; font-size:19px; margin:0 0 8px; }
    .state-v { display:inline-block; padding:3px 9px; border:1.5px solid var(--ink); font-family:ui-monospace,Consolas,monospace; font-size:12px; font-weight:600; }
    .state-w { display:inline-block; padding:3px 9px; border:1.5px dashed var(--hatch); font-family:ui-monospace,Consolas,monospace; font-size:12px; color:var(--muted); background:var(--sand); }
    pre { background:#231f1c; color:#f4ede1; border-radius:6px; padding:14px; overflow-x:auto; font-family:ui-monospace,Consolas,monospace; font-size:12.5px; }
    .plate { margin:22px 0; padding:16px; background:var(--paper); border:1px solid var(--line); border-top:2px solid var(--ink); border-radius:4px; }
    .boundary { border:1.5px dashed var(--hatch); padding:14px 16px; border-radius:4px; color:var(--muted); margin-top:20px; font-size:14px; }
    @media print { .appbar { display:none; } body { background:#fff; color:#000; } }
  </style>
</head>
<body>
  <header class="appbar">
    <a class="brand" href="#">SignalForge Kit <span>· Sense-to-Silicon UI</span></a>
    <div style="display:flex;gap:14px;align-items:center;">
      <a href="https://github.com/mehtama1234/signalforge-kit">GitHub Repo</a>
      <a href="https://github.com/mehtama1234/signalforge-kit/releases">v1.1.0 Release</a>
      <button class="chip" id="themeBtn" onclick="toggleTheme()">Warm dark</button>
    </div>
  </header>
  <main class="wrap">
    <section class="hero">
      <div class="eyebrow">SignalForge Kit v1.1.0 · Zero PyPI Runtime Dependencies</div>
      <h1>Build regulated AI software <em>that proves its own work.</em></h1>
      <p class="lead">One zero-dependency Python framework and archival Signal Desk UI kit for MedTech, Pharma, FinTech, and Robotics teams — shipping tamper-proof audit ledgers, key rotation, data residency, four-eyes approvals, AI agent guardrails, and print-ready dossiers in 5 minutes.</p>
      <div style="display:flex;gap:10px;flex-wrap:wrap;">
        <span class="state-v">CHECKED BY COMPUTER · ZERO PYPI DEPS</span>
        <span class="state-w">WAITING ON YOUR TEAM · FORMAL DOMAIN REVIEW</span>
      </div>
    </section>

    <figure class="plate">
      <svg viewBox="0 0 920 185" width="100%" role="img" aria-label="SignalForge 4-stage architecture plate" style="display:block;max-width:920px;margin:0 auto;">
        <defs><pattern id="dh" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="8" stroke="#7d7268" stroke-width="1.2" stroke-opacity=".55"/></pattern></defs>
        <rect x="12" y="20" width="192" height="128" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5"/>
        <text x="26" y="48" font-family="ui-monospace,monospace" font-size="14" fill="#5a5047">01 · SCAFFOLD</text>
        <text x="26" y="78" font-family="Georgia,serif" font-size="18" font-weight="600" fill="#211a16">signalforge init</text>
        <text x="26" y="106" font-family="system-ui,sans-serif" font-size="14" fill="#5a5047">App + Landing + Deck</text>
        <line x1="204" y1="84" x2="246" y2="84" stroke="#9b4019" stroke-width="2.5"/><polygon points="246,78 258,84 246,90" fill="#9b4019"/>
        <rect x="258" y="20" width="196" height="128" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="2.2"/>
        <text x="272" y="48" font-family="ui-monospace,monospace" font-size="14" fill="#9b4019">02 · POLICY GATE</text>
        <text x="272" y="78" font-family="Georgia,serif" font-size="18" font-weight="600" fill="#211a16">Fail-Closed Rules</text>
        <text x="272" y="106" font-family="system-ui,sans-serif" font-size="14" fill="#5a5047">OPA-style CI &amp; MCP</text>
        <line x1="454" y1="84" x2="496" y2="84" stroke="#211a16" stroke-width="1.6"/><polygon points="496,79 506,84 496,89" fill="#211a16"/>
        <rect x="506" y="20" width="192" height="128" rx="4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5"/>
        <text x="520" y="48" font-family="ui-monospace,monospace" font-size="13.5" fill="#5a5047">03 &middot; SEALED PROOF</text>
        <text x="520" y="78" font-family="Georgia,serif" font-size="16" font-weight="600" fill="#211a16">SHA-256 + PDF 1.4</text>
        <text x="520" y="106" font-family="system-ui,sans-serif" font-size="14" fill="#5a5047">Hash chain &amp; ZIP</text>
        <line x1="698" y1="84" x2="732" y2="84" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="5 4"/><polygon points="732,79 742,84 732,89" fill="#7d7268"/>
        <rect x="742" y="20" width="168" height="128" rx="4" fill="url(#dh)" stroke="#7d7268" stroke-width="1.6" stroke-dasharray="6 4"/>
        <text x="754" y="48" font-family="ui-monospace,monospace" font-size="13.5" fill="#5a5047">04 &middot; SIGN-OFF</text>
        <text x="754" y="78" font-family="Georgia,serif" font-size="16" font-weight="600" fill="#211a16">Four-Eyes Stamp</text>
        <text x="754" y="106" font-family="system-ui,sans-serif" font-size="14" fill="#211a16">Licensed humans</text>
      </svg>
    </figure>

    <pre>git clone https://github.com/mehtama1234/signalforge-kit.git &amp;&amp; cd signalforge-kit
pip install -e .
signalforge sandbox run --org "Aurora MedTech EU" --region eu-central-1
signalforge init my-regulated-app --name "My Regulated SaaS" --template compliance --out ./apps
signalforge verify ./apps/my-regulated-app/app.py
signalforge doctor ./.data --min-score 95 --out-pdf ./readiness.pdf</pre>

    <div class="grid">
      <div class="card"><h2>5 Vertical Showcases</h2><p>FinAudit Desk (SOX/AML), MedReg Check (FDA/ISO 13485), IoT Telemetry QC, BioTrial Vault (21 CFR Part 11 Pharma), and RoboSafe Gate (ISO 10218 Robotics).</p></div>
      <div class="card"><h2>22 Enterprise Modules</h2><p>Auth/SSO, KeyRing Rotation, Legal Hold, WAL Backup/DR, Event Outbox/DLQ, Billing Ledger, Onboarding, Canary Flags, CAPA Incidents, Four-Eyes Approvals, Agent Guard, Residency, Attestation, Sentinel, Pack Registry, ROI Proposals, Federation, Sandbox, Policy-as-Code, TPRM &amp; Security RFP Responder.</p></div>
      <div class="card"><h2>Zero Green · Archival Print</h2><p>Every Landing Page, 12-Slide Deck, and White Paper uses ink-and-paper hierarchy, Plain-Words &harr; Technical-Codes toggles, and clean print handouts.</p></div>
    </div>

    <div class="boundary"><strong>Truth-in-Evidence Boundary:</strong> SignalForge automates deterministic technical verification and cryptographic evidence packaging; independent SOC 2 / ISO / FDA specialist review remains required.</div>
  </main>
  <script>
    function toggleTheme() {
      const dark = document.documentElement.getAttribute('data-theme') === 'dark';
      if (dark) { document.documentElement.removeAttribute('data-theme'); document.getElementById('themeBtn').textContent = 'Warm dark'; }
      else { document.documentElement.setAttribute('data-theme', 'dark'); document.getElementById('themeBtn').textContent = 'Paper light'; }
    }
  </script>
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
