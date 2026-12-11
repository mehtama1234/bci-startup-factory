# NeuroForge OS — End-to-End BCI Startup Factory

**NeuroForge OS** composes **`startup-factory`** (Layer 0 Platform Kernel, AI Mesh, Signal Desk UI, Deck Kit), **`ai-for-sciences` (SDL-OS)** (fail-closed safety gates, DNA biosecurity, CMOS AFE sizing, offline-verifiable `.zip` receipts, MCP design), and **`neuro-foundation-platform` (NeuroFlow)** (TD-fNIRS DTOF physics, SNIRF QC, `ICC(2,1)`, `NeuroFlow-FM`) into a zero-dependency vertical factory for building Brain-Computer Interface (BCI) startups end-to-end.

## Key Artifacts & Live Docs
- **[North Star Vision & 2026 SOTA Blueprint](docs/NORTH_STAR_VISION.md)**
- **[12-Slide Master Architecture Deck](docs/NEUROFORGE_DECK.html)** (served live at `/deck`)
- **[1-Page Executive Leave-Behind](docs/ONE_PAGER.html)** (served live at `/one-pager`)
- **[Automated Fleet Audit Report](docs/FLEET_AUDIT_REPORT.md)** · **[Zero-Drift Repository Map](docs/REPO_MAP.md)**
- **[AI Agent Operating Manual (`SKILL.md`)](skills/neuroforge-bci/SKILL.md)**

## Architecture (~80% Shared BCI Factory / ~20% Modality Moat)
- **16 Layer 3 BCI Packages (`packages/bci_*`)**: 8 fail-closed physics safety gates, multichannel CSV ingestion + waveform simulator, NFM PCCP governance (`NDT3`, `POYO`, `CBraMod`, `LaBraM`, `NeuroFlow-FM`), 21 CFR 820 DHF + FDA Q-Sub/SAP + 13-doc signed Data Room `.zip`, FDA 524B cybersecurity/SBOM, Wolpaw ITR / Fitts / `ICC(2,1)` benchmarks, CPT unit economics, IP/FTO white-space, cleanroom/GLP CRO supply-chain planner, 2026 talent/hiring blueprints, EFS clinical trial & DSMB watchdog, neurorights/privacy auditor, modality advisor, hardware/simulator bridges, self-improving Paper-Cuts loop, 25-tool MCP server, and `NeuroForgeClient` Python SDK.
- **Zero-Restart Goal-to-Startup Launcher**: Describe any BCI goal in plain English at `/bci-ops/ui` (or `POST /bci-ops/advisor` → `POST /bci-ops/launch`) to scaffold and hot-mount a live BCI startup in-process.
- **Production Deploy**: Single-entry `gateway.py` + `render.yaml` + `deploy/Dockerfile` + `deploy/docker-compose.prod.yml` + PostgreSQL 17 `NOBYPASSRLS` (`deploy/init-rls.sql`) + GitHub Actions CI.

## Quick Start

```bash
# 1. Run BCIFactoryBench + all 8 BCI startup E2E suites (9/9 suites)
python verify_bci_factory.py

# 2. Launch the Unified Control Tower Gateway (all 8 startups + /deck + /bci-ops/ui + 25 MCP tools on :8200)
python gateway.py

# 3. Connect Claude / Cursor / Antigravity to all 25 BCI MCP tools over stdio
python cli/bci_mcp_stdio.py --print-config

# 4. Verify any downloaded signed receipt or 13-doc Data Room .zip offline
python cli/bci_verify_receipt.py spikelink-os-dataroom.zip
```

### Use from Python (`NeuroForgeClient`)

```python
from packages.bci_sdk import NeuroForgeClient

with NeuroForgeClient() as sdk:
    rec = sdk.advise("Non-invasive focused ultrasound for chronic pain", name="CalmWave")
    check = sdk.call_tool("bci_check_tfus_acoustics", frequency_mhz=0.5, free_field_pnp_mpa=0.85, duty_cycle_pct=5.0)
```

*Truth-in-Evidence Notice: All physics calculations, synthetic epochs, EFS simulations, economics models, and FDA Q-Sub/DHF drafts are in-silico engineering verifications — not physical lab data, clinical efficacy proof, or FDA clearance.*
