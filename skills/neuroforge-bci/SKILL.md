---
name: neuroforge-bci
description: Instructions for AI coding and scientific agents using NeuroForge OS (BCI Startup Factory) to design, safety-verify, benchmark, and scaffold Brain-Computer Interface startups across all 6 modalities.
---

# NeuroForge OS — AI Agent Operating Manual

When designing, auditing, or simulating a Brain-Computer Interface (BCI) device or clinical protocol with NeuroForge OS, every agent must run the fail-closed physical safety checks, signal anti-leakage audits, and decoder update gates before producing any recommendation or artifact.

## Connect an agent to the 17 BCI MCP verification tools

Print the local JSON-RPC 2.0 Model Context Protocol (MCP) configuration in one command:

```bash
python cli/bci_mcp_stdio.py --print-config
```

## Run safety, signal, decoder, and regulatory tools in fixed order

1. **Biophysical pre-flight gate (choose the matching modality tool):**
   - Cortical or deep-brain electrical stimulation: run `bci_check_shannon_stim` (Shannon charge limit `k <= 1.85`) and `bci_check_bioheat_iso14708` (brain tissue temperature rise `<= 2.0 °C`).
   - Focused ultrasound through skull bone: run `bci_check_tfus_acoustics` (Mechanical Index `MI <= 1.9` and spatial-peak temporal-average intensity `I_SPTA <= 720 mW/cm^2`).
   - Timed-light brain-oxygen sensing: run `bci_check_td_fnirs_dtof` (ANSI Z136.1 skin exposure limit `<= 200 mW/cm^2`).
   - Sonogenetic or biohybrid molecular interfaces: run `bci_check_biohybrid_dna` (rejects ambiguous IUPAC DNA bases `Y`, `R`, `N` and thermally unstable protein folding energy `DeltaDeltaG`).
   - Subretinal photovoltaic implants: run `bci_check_retinal_pv` (eye exposure limit plus Shannon charge limit `k <= 1.85`).
   - Thin-film subdural surface arrays: run `bci_check_ecog_surface` (mechanical conformability and high-gamma Nyquist electrode spacing).
   - Implantable amplifier silicon: run `bci_check_cmos_afe` (power dissipation coupled directly to Pennes bioheat tissue heating).
2. **Signal quality and data-leakage audit:**
   - Call `bci_signal_qc_and_manifest` and `bci_audit_split_leakage` to verify that training and test splits are strictly separated by person, recording session, and calendar time before reporting any decoding score.
3. **Adaptive decoder software update gate:**
   - Call `bci_evaluate_pccp_decoder` against pre-approved software update bounds; whenever `abstain_live_actuation` returns `true`, stop live device output and route the update to clinician human-in-the-loop review.
4. **Regulatory file, FDA feedback package, reliability, and receipt:**
   - Call `bci_compute_icc_reliability`, `bci_generate_qsub_sap`, `bci_model_unit_economics`, and `bci_dhf_and_signed_receipt` to generate an offline-verifiable `.zip` evidence bundle.
5. **Failure tracking:**
   - Log every safety violation or workflow failure with `bci_record_papercut` so it enters the `BCIFactoryBench` regression suite.

## Label every computed output honestly as simulated engineering data

Every physics calculation, synthetic neural waveform, design history file draft, and FDA Pre-Submission statistical plan produced by these tools is an in-silico engineering verification. Never claim FDA clearance, clinical efficacy, or physical bench proof unless measured laboratory or clinical data with verified provenance is attached.

## Plain definitions for every technical term in this manual

- **MCP (Model Context Protocol):** A local JSON-RPC interface allowing an AI agent to call deterministic Python safety calculators.
- **Shannon limit (`k <= 1.85`):** An electrochemical boundary relating electrical charge per pulse and charge density so electrodes do not damage brain tissue.
- **ISO 14708-3 bioheat cap (`<= 2.0 °C`):** The medical implant standard limiting outer-surface heating to two degrees Celsius above body temperature.
- **PCCP (Predetermined Change Control Plan):** An FDA framework defining pre-approved boundaries for updating adaptive medical software without a new clearance.
- **DHF (Design History File) and Q-Sub SAP:** The formal engineering safety record and statistical analysis plan prepared for early FDA review meetings.
