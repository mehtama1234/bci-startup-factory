# NeuroForge OS — End-to-End BCI Startup Factory

**NeuroForge OS** composes **`startup-factory`** (Layer 0 Platform Kernel, AI Mesh, Signal Desk UI, Deck Kit), **`ai-for-sciences` (SDL-OS)** (fail-closed safety gate, DNA biosecurity, CMOS AFE sizing, offline-verifiable `.zip` receipts, MCP tools), and **`neuro-foundation-platform` (NeuroFlow)** (TD-fNIRS DTOF physics, SNIRF QC, `NeuroFlow-FM`) into a vertical factory for building Brain-Computer Interface (BCI) startups end-to-end.

Read the complete **[North Star Vision & 2026 SOTA Architecture](docs/NORTH_STAR_VISION.md)**.

## Architecture (~80% Shared BCI Factory / ~20% Modality Moat)

- `packages/kernel/`, `packages/ai_mesh/`, `packages/science_kernel/`, `packages/ux-kit/`, `packages/deck-kit/`: Composed Layer 0/1 foundation (`AuditLedger`, `PolicyGate`, `HitlQueue`, `ShadowDiffEngine`, `MeteringTracker`, `FactoryAppServer`).
- `packages/bci_physics/`: 8 multi-modality fail-closed biophysical safety calculators (`stim_safety.py`, `bioheat.py`, `tfus_acoustics.py`, `optical_dtof.py`, `biohybrid_gate.py`, `cmos_afe.py`, `retinal_pv.py`, `ecog_surface.py`).
- `packages/bci_signals/`: NWB / BIDS / SNIRF / LSL manifest validation, channel impedance/cardiac SNR QC gate, zero-leakage subject/session/chronological splitters, and real-time edge latency profiler.
- `packages/bci_decoders/`: Neural Foundation Model catalog (`NDT3`, `POYO`, `CBraMod`, `LaBraM`, `NeuroFlow-FM`) + FDA PCCP shadow-parity, drift safe abstention, and HMAC-signed `PCCPVerdict`.
- `packages/bci_regulatory/`: 21 CFR 820.30 DHF readiness across FDA 21 CFR 812 IDE, ISO 14708-3, ISO 10993-1, and IEC 62304 Class C + offline-verifiable tamper-evident `.zip` dossier receipts.
- `packages/bci_mcp/`: 12 Model Context Protocol (MCP) tools exposing every physics, QC, anti-leakage, PCCP, and regulatory gate to AI coding & scientific agents (`/mcp/tools`, `/mcp/call`).
- `cli/bci_factory.py`: Zero-dependency `from-vision <spec.json>` BCI startup scaffolder.
- `gateway.py` & `render.yaml` & `deploy/`: Single-entry production HTTP gateway (`/` Control Tower, `/bci-ops`, `/mcp/*`, `/<slug>/*`), Docker + Render blueprint, and PostgreSQL 17 `NOBYPASSRLS` tenant isolation.

## The Full 8-Startup BCI Fleet

| # | Startup | Route / Port | Modality | Regulatory Class | NFM Backbone |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | **SpikeLink OS** | `/spikelink-os/` (`8201`) | Intracortical | Class III (21 CFR 812 IDE / PMA) | `NDT3` |
| 2 | **SonoFocus OS** | `/sonofocus-os/` (`8202`) | Focused Ultrasound (tFUS) | Class II/III (NSR/SR IDE → De Novo) | `CBraMod` |
| 3 | **BioMerge Lab** | `/biomerge-lab/` (`8203`) | Sonogenetic / Biohybrid | Combination (CDRH + CBER) | `POYO` |
| 4 | **OptiNeuro ICU** | `/optineuro-icu/` (`8204`) | TD-fNIRS Optical | Class II (510(k) / De Novo) | `NeuroFlow-FM` |
| 5 | **CortexFilm Studio** | `/cortexfilm-studio/` (`8205`) | Thin-Film Subdural ECoG | Class II/III (510(k) Intraop → IDE) | `CBraMod` |
| 6 | **RetinaPulse Clinical** | `/retinapulse-clinical/` (`8206`) | Subretinal Photovoltaic | Class III (CE Mark / HDE → PMA) | `POYO` |
| 7 | **NeuroASIC Forge** | `/neuroasic-forge/` (`8207`) | Implantable CMOS AFE/ADC | Implantable Subsystem (ISO 14708-3) | `NDT3` |
| 8 | **IDE-Pilot QMS** | `/ide-pilot-qms/` (`8208`) | Cross-Modality QMS & IDE | 21 CFR 812 / 820 / ISO / IEC OS | `NeuroFlow-FM` |

## Quick Start

```bash
# Run BCIFactoryBench (all 8 physics gates, MCP tools, live gateway) + all 8 BCI startup E2E suites
python verify_bci_factory.py

# Audit registered BCI startups
python cli/bci_factory.py list

# Launch the Unified Single-Entry Control Tower Gateway (all 8 startups + MCP on port 8200)
python gateway.py
```

*Truth-in-Evidence Notice: All physics calculations, decoder benchmarks, and DHF readiness reports are in-silico / engineering drafts aligned with FDA/ISO/IEC standards — not FDA clearance or clinical efficacy claims.*
