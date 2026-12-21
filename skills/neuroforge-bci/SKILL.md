---
name: neuroforge-bci
description: Instructions for AI coding and scientific agents using NeuroForge OS (BCI Startup Factory) to design, safety-verify, benchmark, and scaffold Brain-Computer Interface startups across all 6 modalities.
---

# NeuroForge OS — AI Agent Operating Manual

When building, auditing, or simulating a Brain-Computer Interface (BCI) startup or neurotech protocol with **NeuroForge OS**, you **MUST NEVER SKIP** the fail-closed biophysical safety, signal anti-leakage, or pre-approved software update rules decoder governance gates.

## 1. Connect to the 17 BCI MCP Tools (30 Seconds)
Print your ready-to-paste JSON-RPC 2.0 MCP config:
```bash
python cli/bci_mcp_stdio.py --print-config
```

## 2. Mandatory Safety-First Tool Order
1. **Biophysical Pre-Flight Gate (Pick Modality Tool):**
   - Inside-the-brain / cortical stimulation: `bci_check_shannon_stim` ($k \le 1.85$) + `bci_check_bioheat_iso14708` ($\Delta T \le 2.0^\circ\text{C}$).
   - Non-invasive focused ultrasound (focused sound waves through skull bone): `bci_check_tfus_acoustics` ($\text{MI} \le 1.9$, $I_{\text{SPTA}} \le 720\text{ mW/cm}^2$).
   - Non-invasive optical (timed light brain-oxygen sensing): `bci_check_td_fnirs_dtof` (ANSI Z136.1 skin MPE $\le 200\text{ mW/cm}^2$).
   - Sonogenetic / biohybrid molecular BCI: `bci_check_biohybrid_dna` (blocks disguised IUPAC bases `Y/R/N` & unstable $\Delta\Delta G$).
   - Subretinal photovoltaic: `bci_check_retinal_pv` (ocular MPE + safe electric-charge $k$).
   - Thin-film subdural brain-surface thin sheet: `bci_check_ecog_surface` (conformability + high-gamma Nyquist pitch).
   - Implantable listening amplifier silicon: `bci_check_cmos_afe` (coupled to Pennes bioheat).
2. **Signal QC & Zero-Leakage Audit:**
   - Call `bci_signal_qc_and_manifest` and `bci_audit_split_leakage` (subject/session/chronological disjoint) before claiming any decoding accuracy.
3. **Adaptive Decoder pre-approved software update rules Governance:**
   - Call `bci_evaluate_pccp_decoder`; if `abstain_live_actuation` is `true`, halt live actuation and route to clinician HITL review.
4. **Regulatory design safety record folder, early FDA feedback meeting/SAP, Benchmarks & Unit Economics:**
   - Call `bci_compute_icc_reliability`, `bci_generate_qsub_sap`, `bci_model_unit_economics`, and `bci_dhf_and_signed_receipt` to mint an offline-verifiable `.zip` receipt.
5. **Log Paper-Cuts:**
   - Whenever a safety or operational failure occurs, log it via `bci_record_papercut` so it promotes into `BCIFactoryBench`.

## 3. Radical Honesty Rule
Always label computed physics, synthetic waveforms, and design safety record folder/early FDA feedback meeting drafts as **in-silico engineering verifications** — never claim FDA clearance, clinical efficacy, or physical bench proof without measured provenance.
