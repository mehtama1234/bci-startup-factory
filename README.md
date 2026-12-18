# NeuroForge OS — End-to-End BCI Startup Factory

**NeuroForge OS** composes **`startup-factory`** (Layer 0 Platform Kernel, AI Mesh, Signal Desk UI, Deck Kit), **`ai-for-sciences` (SDL-OS)** (fail-closed safety gates, DNA biosecurity, CMOS AFE sizing, offline-verifiable `.zip` receipts, MCP design), and **`neuro-foundation-platform` (NeuroFlow)** (TD-fNIRS DTOF physics, SNIRF QC, `ICC(2,1)`, a neural foundation model) into a zero-dependency vertical factory for building Brain-Computer Interface (BCI) startups end-to-end.

## Key Artifacts & Live Docs
- **[6-Layer BCI Venture, Patent, Science, Clinical Trials, FDA/Billing &amp; Capital/M&amp;A Atlas](docs/BCI_INTELLIGENCE_ATLAS.html)** (served live at `/atlas` + on-demand 6-layer diligence memos at `/atlas/memo/<startup_id>` — 15 NeuroForge startups &amp; 23 real-world peers, 6 patent layers, 14 journals/conferences, 22 verified ClinicalTrials.gov NCT trials, 5 FDA pathways + 9 CMS codes, 9 IPO/private capital comps + 6 strategic acquirers, 8 interactive SVG charts, Head-to-Head Comparator, 60-Month Portfolio Capital Simulator, `scripts/refresh_bci_atlas.py`, and `scripts/export_diligence_memo.py`)
- **[All 15 BCI Startups — Plain-English Business, Pricing & Distribution Playbooks](docs/BCI_STARTUP_PLAYBOOKS.html)** (served live at `/playbooks` — problem space, why it is hard, unique value, monetization & distribution channels for all 15 startups)
- **[Signal Desk Interactive App (`@mehtama1234/signal-desk-ui` v0.5.0)](docs/signal-desk-app/index.html)** (served live at `/signal-desk-app/` with Paper Light & Warm Dark `research-dark` themes)
- **[Technical White Paper Monograph (Archival Paper HTML/PDF)](docs/NEUROFORGE_WHITEPAPER.html)** (served live at `/whitepaper`)
- **[Signal Desk Research & Foundry UI](docs/SIGNAL_DESK.html)** (served live at `/signal-desk`)
- **[14-Slide Master Architecture & Vision Deck](docs/NEUROFORGE_DECK.html)** (served live at `/deck`)
- **[1-Page Executive Leave-Behind](docs/ONE_PAGER.html)** (served live at `/one-pager`)
- **[Companion Platform: SignalForge Kit v2.2.0](https://mehtama1234.github.io/signalforge-kit/)** (12-page SignalForge Studio · 5 Regulated Verticals · Postgres 16 RLS)
- **[North Star Vision & 2026 SOTA Blueprint](docs/NORTH_STAR_VISION.md)**
- **[Automated Fleet Audit Report](docs/FLEET_AUDIT_REPORT.md)** · **[Zero-Drift Repository Map](docs/REPO_MAP.md)**
- **[Founder Press-Kit](docs/DEMO_SCRIPT_90S.md)** · **[Plain-English FAQ](docs/FAQ_PLAIN_ENGLISH.md)** · **[Launch Posts](docs/LAUNCH_POSTS.md)**
- **[AI Agent Operating Manual (`SKILL.md`)](skills/neuroforge-bci/SKILL.md)**

## Architecture (~80% Shared BCI Factory / ~20% Modality Moat)
- **74 Layer 3 BCI Packages (`packages/bci_*`) & 82 MCP Tools**: 8 fail-closed physics safety gates, live SSE closed-loop oscilloscope, NFM PCCP governance (five neural foundation-model decoders), Edge-ASIC NFM compiler, wireless RF/SAR, HIL benchtop (EIS/Arrhenius/MRI/CF), cleanroom sterilization & CSF endotoxin DHR, GLP histopathology, clinical site IRB/SIV, 21 CFR 50.25 ICF, IEC 62366-1 human factors, implant materials CIC, multi-modal sensor fusion, pediatric & sleep BCI, endovascular Stentrode, speech BCI privacy, FDA DEPICT diversity, wearable quantum OPM-MEG, Brain-Spine Interface BSI, Hebbian neuro-rehab, USPTO provisional patent outliner, 90-day founder onboarding wizard, Hospital VAC ROI, clinical trial insurance & explant escrow, supply-chain dual-sourcing resilience, strategic M&A exit modeler, Investor Pitch-Room CLI, OpenAPI 3.1.0, zero-drift portal QA, post-market 21 CFR 803 MDR, 14-doc signed Data Room `.zip`, and the **Release Certifier** (MCP #70).
- **24 Interactive Web Dashboards & Zero-Restart Launcher**: `/bci-ops/onboarding`, `/bci-ops/vac`, `/bci-ops/quantum-spine`, `/bci-ops/pitchroom`, `/bci-ops/exits`, `/bci-ops/live-monitor`, `/bci-ops/foundry`, `/bci-ops/studio`, `/bci-ops/speech-vascular`, `/bci-ops/frontier`, `/bci-ops/materials`, `/bci-ops/hil`, `/bci-ops/telemetry`, `/bci-ops/preclinical`, `/docs`, `/bci-ops/optimizer`, `/bci-ops/federation`, `/bci-ops/redteam/ui`, `/bci-ops/matrix/ui`, `/bci-ops/architecture`, `/bci-ops/strategy`, `/bci-ops/twin`, `/bci-ops/prosthetics`, and `/deck`.
- **Zero Third-Party PyPI Dependencies**: Pure Python 3.12 stdlib for minimal IEC 62304 SOUP & FDA 524B CVE surface.
- **Production Deploy**: Single-entry `gateway.py` + `run_neuroforge.py` + GitHub Pages `site/` + `render.yaml` + `deploy/Dockerfile` + `deploy/docker-compose.prod.yml` + PostgreSQL 17 `NOBYPASSRLS` (`deploy/init-rls.sql`) + GitHub Actions CI.

## Quick Start

```bash
# 1. Run BCIFactoryBench + all 57 BCI startup, safety-gate & UX suites (57 / 57 passing)
python verify_bci_factory.py

# 2. Launch the Unified Control Tower Gateway (9 startups + 24 UIs + 82 MCP tools on :8200; S2S UX at /ux, one sheet per startup at /s2s/)
python run_neuroforge.py

# 3. Export a complete Investor Pitch-Room (HTML + JSON) or 10-Gate Master Certificate
python cli/bci_launch_studio.py --goal "Restore speech in ALS" --name "VoxForge BCI" --out-dir ./pitch_out
python cli/bci_master_audit.py --goal "Restore speech in ALS" --name "VoxForge BCI" --out-dir ./audit_out

# 4. Connect Claude / Cursor / Antigravity to all 82 BCI MCP tools over stdio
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
