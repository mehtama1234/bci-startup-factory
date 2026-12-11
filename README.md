# NeuroForge OS — End-to-End BCI Startup Factory

**NeuroForge OS** composes **`startup-factory`** (Layer 0 Platform Kernel, AI Mesh, Signal Desk UI, Deck Kit), **`ai-for-sciences` (SDL-OS)** (fail-closed safety gates, DNA biosecurity, CMOS AFE sizing, offline-verifiable `.zip` receipts, MCP design), and **`neuro-foundation-platform` (NeuroFlow)** (TD-fNIRS DTOF physics, SNIRF QC, `ICC(2,1)`, `NeuroFlow-FM`) into a zero-dependency vertical factory for building Brain-Computer Interface (BCI) startups end-to-end.

## Key Artifacts & Live Docs
- **[North Star Vision & 2026 SOTA Blueprint](docs/NORTH_STAR_VISION.md)**
- **[12-Slide Master Architecture Deck](docs/NEUROFORGE_DECK.html)** (served live at `/deck`)
- **[1-Page Executive Leave-Behind](docs/ONE_PAGER.html)** (served live at `/one-pager`)
- **[Automated Fleet Audit Report](docs/FLEET_AUDIT_REPORT.md)** · **[Zero-Drift Repository Map](docs/REPO_MAP.md)**
- **[Founder Press-Kit](docs/DEMO_SCRIPT_90S.md)** · **[Plain-English FAQ](docs/FAQ_PLAIN_ENGLISH.md)** · **[Launch Posts](docs/LAUNCH_POSTS.md)**
- **[AI Agent Operating Manual (`SKILL.md`)](skills/neuroforge-bci/SKILL.md)**

## Architecture (~80% Shared BCI Factory / ~20% Modality Moat)
- **42 Layer 3 BCI Packages (`packages/bci_*`) & 50 MCP Tools**: 8 fail-closed physics safety gates, multichannel CSV ingestion + OpenNeuro/DANDI public dataset replay, NFM PCCP governance (`NDT3`, `POYO`, `CBraMod`, `LaBraM`, `NeuroFlow-FM`), Edge-ASIC NFM quantization/SRAM/power compiler, wireless RF/compression/FCC SAR verifier, HIL benchtop (EIS, Arrhenius 5-yr aging, ISO/TS 10974 MRI, IEC 60601-1 CF), cleanroom sterilization & strict CSF endotoxin (≤2.15 EU/device) 21 CFR 820.184 DHR lot release, 21 CFR Part 58 GLP histopathology, clinical site IRB/21 CFR Part 11 SIV readiness, 14-doc signed Data Room `.zip`, FDA 524B cybersecurity/SBOM, post-market 21 CFR Part 803 MDR vigilance, payer ICER/QALY & CMS TCET/NTAP, studio portfolio real-options allocator, and the **10-Gate Master Foundry Capstone Orchestrator**.
- **14 Interactive Web Dashboards & Zero-Restart Launcher**: `/bci-ops/foundry` (Master 10-Gate Capstone), `/bci-ops/studio` (7-Stage Venture Studio), `/bci-ops/hil`, `/bci-ops/telemetry`, `/bci-ops/preclinical`, `/bci-ops/optimizer`, `/bci-ops/federation`, `/bci-ops/redteam/ui`, `/bci-ops/matrix/ui`, `/bci-ops/architecture`, `/bci-ops/strategy`, `/bci-ops/twin`, `/bci-ops/prosthetics`, and `/deck`.
- **Zero Third-Party PyPI Dependencies**: Pure Python 3.12 stdlib for minimal IEC 62304 SOUP & FDA 524B CVE surface.
- **Production Deploy**: Single-entry `gateway.py` + `run_neuroforge.py` + GitHub Pages `site/` + `render.yaml` + `deploy/Dockerfile` + `deploy/docker-compose.prod.yml` + PostgreSQL 17 `NOBYPASSRLS` (`deploy/init-rls.sql`) + GitHub Actions CI.

## Quick Start

```bash
# 1. Run BCIFactoryBench (all 50 MCP tools) + all 8 BCI startup E2E suites (9/9 suites)
python verify_bci_factory.py

# 2. Launch the Unified Control Tower Gateway (8 startups + 14 UIs + 50 MCP tools on :8200)
python run_neuroforge.py

# 3. Run a one-command 10-Gate Master Foundry Audit & export printable HTML/JSON certificate
python cli/bci_master_audit.py --goal "Restore speech in ALS" --name "VoxForge BCI" --out-dir ./audit_out

# 4. Connect Claude / Cursor / Antigravity to all 50 BCI MCP tools over stdio
python cli/bci_mcp_stdio.py --print-config

# 5. Verify any downloaded signed receipt or 14-doc Data Room .zip offline
python cli/bci_verify_receipt.py spikelink-os-dataroom.zip
```

### Use from Python (`NeuroForgeClient`)

```python
from packages.bci_sdk import NeuroForgeClient

with NeuroForgeClient() as sdk:
    audit = sdk.run_master_foundry("Non-invasive focused ultrasound for chronic pain", name="CalmWave")
    print(audit["master_verdict"], audit["gates_passed"], "/", audit["gates_total"])
```

*Truth-in-Evidence Notice: All physics calculations, synthetic epochs, EFS simulations, economics models, and FDA Q-Sub/DHF drafts are in-silico engineering verifications — not physical lab data, clinical efficacy proof, or FDA clearance.*
