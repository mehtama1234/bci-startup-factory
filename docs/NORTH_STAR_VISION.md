# NeuroForge OS: The End-to-End BCI Startup Factory
### North Star Vision, 2026 State-of-the-Art Research & Unified Platform Architecture

> **One-Sentence Thesis:** Brain-Computer Interface (BCI) startups spend 80% of their capital and 3–5 years reinventing the same biophysical safety checks, neural data plumbing, adaptive decoder governance, and FDA/ISO regulatory dossiers before proving their 20% modality breakthrough. **NeuroForge OS** composes **`startup-factory`**, **`ai-for-sciences` (SDL-OS)**, and **`neuro-foundation-platform` (NeuroFlow)** into a single vertical operating system that takes a BCI startup from scientific thesis and modality physics to a working clinical-grade workbench, FDA early FDA feedback meeting/human safety trial evidence package, and investor deck—with every safety gate enforced fail-closed and every artifact cryptographically signed.

---

## 1. Deep Need Analysis: What the 2026 BCI Hiring & Bottleneck Reality Reveals

In 2026, BCI has crossed the chasm from academic proof-of-concept to clinical-stage and commercial medtech. Yet the talent and infrastructure bottlenecks across the 8 flagship BCI companies highlighted in the BrainMind industry snapshot expose a stark structural truth: **every BCI company is forced to build a vertically integrated fortress from scratch.**

| Flagship Company | Modality & 2026 Milestone | Roles They Are Hiring For | Underlying Structural Bottleneck |
| :--- | :--- | :--- | :--- |
| **Neuralink** | Penetrating flexible threads + surgical robot; FDA **LINK Pivotal Study** (ALS) | Embedded SWE, Next-Gen Neuroengineer, 19 Internships | Real-time low-power firmware, chronic electrode longevity, high-channel decoding at scale |
| **Paradromics** | High-data-rate inside-the-brain array (Connexus); FDA **Connect-One early human safety study** (speech) | Preclinical Research Assistant (animal studies) | certified lab safety large-animal preclinical throughput, surgical/biocompatibility evidence for human safety trial |
| **Precision Neuroscience** | Minimally invasive thin-film subdural surface array (Layer 7); 1-to-2-year US safety review milestones | Senior PM (ML), PhD ML Interns | Intraoperative-to-chronic neural decoding, cross-patient foundation model generalization |
| **Science Corp** | PRIMA subretinal implant (CE-marked in EU, \$400M Series D) + **Biohybrid BCI** | Clinical Research Associate (medical device trial monitoring) | Clinical trial operations, US medical safety rules Part 11 eTMF/EDC compliance, biohybrid cell-silicon integration |
| **Merge Labs** | Molecular / synthetic biology + ultrasound (**sonogenetics**); \$252M seed (Jan 2026) | Research Associate (cell culture, cloning, protein purification) | Wet-lab biosecurity screening, acoustic reporter gene / protein engineering, multi-physics coupling |
| **Nudge** | Non-invasive **focused ultrasound (focused sound waves through skull bone)** deep-brain stim & imaging; \$100M Series A | Human Neuroscientist (fMRI/stim), Ultrasound Imaging Physicist | Transcranial skull phase-aberration modeling, thermal/mechanical safety (MI/TI), human protocol QA |
| **Kernel** | Non-invasive optical **timed light brain-oxygen sensing** (Flow 2) whole-head neuroimaging | Neurotech Operator (brain-recording sessions) | Session-to-session calibration, optical/cardiac signal QC, longitudinal biomarker reliability |
| **CoMind** | Non-invasive infrared laser optical **ICU neuromonitoring** (ICP, blood flow) | Software, Product, Quality (QMS) | ISO 13485 / IEC 62304 QMS from day one, bedside real-time clinical reliability |

### The Five "Silent Killers" of BCI Startups
1. **The Multi-Physics Safety Wall:** Whether sizing charge-injection limits on platinum-iridium electrodes (safe electric-charge $k$-limit), keeping implant/ultrasound brain heating $\Delta T < 2^\circ\text{C}$ (international implant heat-safety law (max +2 °C)), modeling skull aberration for focused sound waves through skull bone, or screening synthetic DNA/protein constructs for sonogenetics, a single unverified physics assumption can invalidate 18 months of hardware or animal work.
2. **Data & Signal Plumbing Fragmentation:** Raw neural streams arrive in incompatible formats (NWB, BIDS, SNIRF, LSL, vendor binary). Without automated electrical resistance/cardiac SNR QC gates and strict subject- and session-disjoint splitters, ML teams routinely publish leaky models that fail on Day 2 of human trials.
3. **Cross-Day Drift & Adaptive Decoder Regulation:** Neural recordings drift over hours and days due to micromotion, gliosis, or cap placement. Neural Foundation Models (self-updating brain-reading software, POYO, CBraMod, NeuroFlow-FM) slash recalibration from hours to minutes—but the FDA traditionally regulates *locked* software. Startups lack **Predetermined Change Control Plan (pre-approved software update rules)** infrastructure and shadow-mode evaluation to update decoders safely without triggering a new human safety trial/permanent-implant approval.
4. **The Regulatory & QMS Tax (US human-trial safety rules / 820 / ISO 13485 / IEC 62304 / ISO 10993):** Transitioning from an academic prototype to an FDA Investigational Device Exemption (human safety trial) requires Design History Files (design safety record folder), traceability matrices, biocompatibility plans (BEP/BER), electrical/thermal bench evidence, and Class C software validation. Building this ad hoc burns \$3M–\$10M and 18+ months of runway.
5. **The Hardware-to-Clinic Valley of Death:** Founders with high-standard neuroscience or physics lack turnkey software infrastructure for clinical trial protocols (SAPs), HIPAA + US medical safety rules Part 11 audit trails, operator workflows, and reimbursement/existing hospital billing code economic modeling.

---

## 2. 2026 State-of-the-Art (SOTA) Across the 6 BCI Modality Pillars

NeuroForge OS must be **modality-agnostic at the kernel** and **physics-grounded per modality**. The 2026 BCI landscape spans six distinct technical pillars:

| Modality Pillar | Representative Leaders | Spatial / Temporal Resolution | Typical Regulatory Path | Core Physics & Simulation SOTA | Key 2026 Bottleneck |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Inside-the-brain Penetrating** | Neuralink, Paradromics, Blackrock | Single-neuron (~10 µm) / <1 ms | Class III (human safety trial → early human safety study → Pivotal → permanent-implant approval) | Charge injection (safe electric-charge limit), FEM electric field, Pennes bioheat, micro-motion mechanics | Chronic gliosis, hermeticity, surgical scale, wireless power/heat |
| **2. Subdural / Cortical Surface & Blood-vein** | Precision Neuroscience, Synchron | fine brain-surface thin sheet (0.5–2 mm) / 1–5 ms | Class II/III (1-to-2-year US safety review intraop → human safety trial/permanent-implant approval chronic) | Thin-film polyimide electrical resistance, cortical folding FEM, vascular hemodynamics | High-bandwidth decoding from LFP/high-gamma without spikes |
| **3. Non-Invasive Optical & Electrical** | Kernel, CoMind, Neurable | 5–15 mm / 1–100 ms (EEG–fNIRS) | Wellness / Class II (1-to-2-year US safety review / 3-to-4-year new-device safety review) | timed light brain-oxygen sensing DTOF photon diffusion Green's function, 690/850 nm HbO/HbR inversion, EEG forward head models | Skull/hair optical coupling, motion artifacts, SNR vs. wearability |
| **4. Non-Invasive Focused Ultrasound (focused sound waves through skull bone/LIFU)** | Nudge, Forest Neurotech | 1–3 mm (including deep brain) / 10–100 ms | Class II/III (NSR/SR human safety trial → 3-to-4-year new-device safety review / permanent-implant approval) | k-Wave pseudospectral acoustic wave propagation, CT/MRI skull phase-aberration correction, MI & TI thermal limits | Skull heterogeneity aberration, real-time closed-loop targeting |
| **5. Molecular, Sonogenetic & Biohybrid** | Merge Labs, Science Corp (Biohybrid) | Cell-type specific / ms–s | Combination Product (US device and living-cell safety reviewers / IND + human safety trial) | Gas vesicle (GV) acoustic resonance, AAV/gene delivery, protein stability ($\Delta\Delta G$), DNA biosecurity screening | Safe gene/cell delivery, immune response, dual US medical device reviewers+US living-cell therapy reviewers regulation |
| **6. Sensory & Retinal Prosthetics** | Science Corp (PRIMA), Cortical Sight | Retinal/cortical phosphene / 10–50 ms | Class III (CE Mark, FDA HDE / permanent-implant approval) | Photovoltaic NIR optical-to-current coupling, charge-balanced zero-balance two-way stimulation | High-acuity form vision, long-term perceptual stability |

### Four Frontier Inflection Points Defining 2026
1. **Neural Foundation Models (NFMs) as the New Moat:** Hardware is steadily standardizing around high-channel arrays and wearable optical/ultrasound transducers. Competitive differentiation has shifted to **pre-trained neural decoders**—**self-updating brain-reading software** (2,000+ hours of motor cortex spikes), **POYO** (arbitrary electrode layouts), **LaBraM** and **CBraMod** (criss-cross spatial-temporal EEG transformers), and **NeuroFlow-FM** (multimodal timed light brain-oxygen sensing + EEG with trait/state disentanglement).
2. **Standardized Neural Data Ecosystems:** **NWB** (Neurodata Without Borders), **BIDS** (Brain Imaging Data Structure), **SNIRF** (Shared Near Infrared Spectroscopy Format), and **LSL** (Lab Streaming Layer) now form the universal data backbone enabling multi-center pre-training and reproducible clinical benchmarks.
3. **Non-Invasive Deep-Brain & Molecular Interfaces:** The arrival of **Nudge** (\$100M Series A, focused ultrasound) and **Merge Labs** (\$252M seed, molecules + ultrasound) proves that the next decade of BCI is not just silicon needles—it merges **synthetic biology, acoustics, photonics, and AI**.
4. **Edge Real-Time Inference & pre-approved software update rules Governance:** Closed-loop BCIs demand deterministic sub-20 ms latency on constrained edge/implantable compute (ASIC + edge GPU/Holoscan) paired with FDA-compliant **Predetermined Change Control Plans (PCCPs)** so adaptive decoders can recalibrate safely in the field.

---

## 3. North Star Vision: Composing Your Existing Stack into NeuroForge OS

Rather than building from zero, **NeuroForge OS** directly unifies and extends three battle-tested platforms already in your ecosystem:
1. **`startup-factory`** — Layer 0 Platform Kernel, Enterprise Governance, AI Mesh, Signal Desk UI, Deck Kit, Single-Entry Gateway, and `from-vision` Startup Scaffolder.
2. **`ai-for-sciences` (SDL-OS)** — Layer 1 Scientific Safety Gate, 100 MCP Tools, 40 Calibrated Science Calculators (low-power silicon circuits, DNA biosecurity, protein stability, PDEs, robotics sim-to-real), and Offline-Verifiable Tamper-Evident `.zip` Lab Receipts.
3. **`neuro-foundation-platform` (NeuroFlow v0.2)** — Layer 2 Neural Physics & Foundation Model Backbone (timed light brain-oxygen sensing DTOF diffusion solver, `.snirf` + OpenNeuro ingestion, MNI-152 canonicalizer, Criss-Cross + Sparse MoE `NeuroFlow-FM`, `ICC(2,1)` reliability suite, 3D WebGL Cortical Atlas).

```mermaid
flowchart TB
    subgraph L4["Layer 4: BCI Startup Fleet & Control Tower (/bci-ops)"]
        S1["SpikeLink OS\n(Intracortical Decoder)"]
        S2["CortexFilm Studio\n(Thin-Film ECoG)"]
        S3["SonoFocus OS\n(tFUS Neuromodulation)"]
        S4["BioMerge Lab\n(Sonogenetics / Biohybrid)"]
        S5["OptiNeuro ICU\n(TD-fNIRS / Optical)"]
        S6["RetinaPulse Clinical\n(Sensory / Trial Ops)"]
        S7["NeuroASIC Forge\n(Implantable AFE/ADC)"]
        S8["IDE-Pilot QMS\n(FDA IDE / DHF Engine)"]
    end

    subgraph L3["Layer 3: NeuroForge BCI Domain Factory (NEW — ~80% Shared BCI Moat)"]
        M1["bci_physics/\nShannon Limit, Bioheat dT,\ntFUS Acoustic/MI/TI, Optical DTOF"]
        M2["bci_signals/\nNWB / BIDS / SNIRF / LSL Bus,\nImpedance/SNR QC, Anti-Leakage Splits"]
        M3["bci_decoders/\nNFM Hub (NDT3/POYO/CBraMod/NeuroFlow),\nShadow Parity, Drift & PCCP Gate"]
        M4["bci_regulatory/\n21 CFR 812 IDE, 820.30 DHF,\nISO 10993 / 14708-3 / IEC 62304"]
        M5["bci_cli/\nfrom-vision Scaffolder\n(App + Physics + DHF + Deck + Tests)"]
    end

    subgraph L2["Layer 2: NeuroFlow Backbone (neuro-foundation-platform)"]
        NF1["TD-fNIRS DTOF Physics & SNIRF QC"]
        NF2["3D MNI-152 Canonicalizer & WebGL Atlas"]
        NF3["NeuroFlow-FM v0.2 & ICC(2,1) Suite"]
    end

    subgraph L1["Layer 1: SDL-OS Scientific Guardrails (ai-for-sciences-gh)"]
        SDL1["Fail-Closed Safety Gate & Signed .zip Receipts"]
        SDL2["DNA Biosecurity & Protein ddG (Biohybrid)"]
        SDL3["CMOS Analog Circuits & Robotics Sim2Real"]
        SDL4["100 MCP Tools & 21 CFR Part 11 Records"]
    end

    subgraph L0["Layer 0: Startup Factory Kernel (startup-factory)"]
        SF1["AuditLedger (SHA-256/HMAC) & PG17-RLS"]
        SF2["PolicyGate, HitlQueue (409 Halt), ShadowDiff"]
        SF3["ReleaseEvalGate, AI Mesh, Canonical Contracts"]
        SF4["Signal Desk UX Kit, 16:9 Deck Kit, Gateway"]
    end

    L4 --> L3
    L3 --> L2 & L1
    L2 & L1 --> L0
```

### Radical Honesty & Boundary Charter (Inherited from SDL-OS)
Every startup generated by NeuroForge OS enforces a strict **Truth-in-Evidence** banner across its UI, API receipts, and investor/FDA dossiers:
- **Computed / Simulated (`in-silico`)**: Physics solvers (safe electric-charge limits, Pennes bioheat, acoustic propagation, DTOF), neural decoder offline benchmarks, and low-power silicon PVT sizing are *deterministic computational verifications*, never substitutes for physical bench or certified lab safety animal data.
- **Measured (`in-vitro` / `in-vivo` / `clinical`)**: Only data cryptographically ingested with provenance hashes from real bench instruments, OpenNeuro/DANDI public datasets, or hospital ethics review board-approved clinical sites can be tagged as measured evidence.
- **Regulatory Status**: Generated design safety record folder, early FDA feedback meeting, and US human-trial safety rules human safety trial bundles are *submission-ready engineering drafts* aligned with FDA/ISO/IEC standards—never a claim of FDA clearance or notified-body certification until formally audited.

---

## 4. Detailed Architecture of the 5 New BCI Factory Modules (Layer 3)

### 4.1 `packages/bci_physics/` — Multi-Modality Biophysical & Safety Engine
Extends SDL-OS's calibrated science calculators and NeuroFlow's `dtof.py` into a fail-closed **Pre-Flight Biophysical Safety Gate** ("nothing skips the physics safety gate"):
- **Electrochemical & Stimulation Safety (`stim_safety.py`)**: Computes charge per phase ($Q$), charge density ($D$), and safe electric-charge safety parameter ($k = \log(D) + \log(Q)$), blocking stimulation protocols exceeding $k > 1.85$ or water-window voltage limits for PtIr, TiN, and PEDOT:PSS electrodes.
- **Thermal & Bioheat Guard (`bioheat.py`)**: Solves steady-state and transient Pennes bioheat equations for implanted ASIC power dissipation, wireless inductive RF heating, and focused ultrasound absorption—hard-blocking designs exceeding $\Delta T > 2.0^\circ\text{C}$ (international implant heat-safety law (max +2 °C)).
- **Transcranial Ultrasound Acoustic Planner (`tfus_acoustics.py`)**: Computes skull signal weakening, phase-aberration budgets, Mechanical Index ($\text{MI} \le 1.9$), Thermal Index ($\text{TI}$), and spatial-peak pulse-average intensity ($I_{\text{SPPA}}$ / $I_{\text{SPTA}}$) for Nudge/Merge-style focused sound waves through skull bone systems, with export hooks to k-Wave.
- **Optical DTOF & Hemodynamic Engine (reused from `neuroflow.physics.dtof`)**: Picosecond photon diffusion Green's function, IRF convolution, moments ($m_0, m_1, m_2$), and 690/850 nm HbO/HbR chromophore inversion for Kernel/CoMind-style systems.
- **Implantable low-power brain recording chip/ADC & Biohybrid Bridges (reused from `sdl_registry`)**: Direct integration of SDL-OS's `analog_mixed_signal` PVT circuit sizer (input-referred noise $\mu\text{V}_{\text{rms}}$, CMRR, $\mu\text{W}/\text{channel}$) and `genetics`/`proteins` calculators (IUPAC DNA biosecurity screening + $\Delta\Delta G$ protein/gas-vesicle stability for Merge Labs / Science Biohybrid).

### 4.2 `packages/bci_signals/` — Universal Neural Data Bus & Anti-Leakage QC
Standardizes ingestion across every BCI hardware modality so startups never write brittle one-off loaders:
- **Canonical Format Adapters**: Unified read/validate layer for **NWB** (spikes/LFP), **BIDS** (EEG/iEEG/fMRI), **SNIRF** (timed light brain-oxygen sensing, reused from NeuroFlow), and **LSL** (real-time streaming sync).
- **Automated Hardware & Physiological QC Gate**: Rejects or flags bad channels before decoding—electrode electrical resistance drift, rail saturation/flatlines, 50/60 Hz line noise, cardiac pulse SNR (0.8–1.8 Hz for optical), and motion artifact bursts.
- **Zero-Leakage Clinical Splitters**: Enforces strict **Subject-Disjoint**, **Session-Disjoint (Cross-Day)**, and **Chronological Block-Disjoint** splits (preventing the #1 ML failure mode in neurotech papers and demos), backed by `packages/ai_mesh/hygiene.py` leakage audits.
- **Real-Time Edge Latency Profiler**: Wraps `LatencyProfiler` to verify end-to-end acquisition → preprocessing → decoding → actuation latency budgets ($p_{95} < 20\text{ ms}$ for motor/speech, $< 100\text{ ms}$ for cognitive/neuromodulation).

### 4.3 `packages/bci_decoders/` — Neural Foundation Model & pre-approved software update rules Governance Hub
Turns neural decoding from a research notebook into a regulated, continuously improving medical software lifecycle:
- **Unified Foundation Model Interface**: Standardized adapter contracts for inside-the-brain spike/LFP models (**self-updating brain-reading software**, **POYO**), surface EEG/brain-surface thin sheet models (**CBraMod**, **LaBraM**), and multimodal optical+EEG models (**NeuroFlow-FM v0.2**).
- **Cross-Day Drift & Safe Abstention Gate**: Monitors real-time embedding shift and decoder entropy; automatically invokes **safe abstention** (zero-actuation hold) and routes to `HitlQueue` / clinician recalibration when signal confidence drops below threshold.
- **Shadow-Mode Decoder Parity (`ShadowDiffEngine`)**: Runs candidate v2 neural decoders silently alongside the locked clinical v1 decoder during live sessions, logging bit-rate (bps), word-error-rate (WER), cursor Fitts's law throughput, and **zero safety regressions** before promotion.
- **FDA pre-approved software update rules (Predetermined Change Control Plan) Envelope**: Encodes allowed adaptation bounds (e.g., unsupervised domain alignment, daily recalibration layer weights) into `ReleaseEvalGate` so every model update emits a cryptographically signed `CertificationVerdict` (`promote` / `hold` / `block`) matching `human-approval-qualification.v1`.

### 4.4 `packages/bci_regulatory/` — Automated QMS, design safety record folder & government human safety trial Dossier Engine
Eliminates 12–18 months of manual regulatory boilerplate by generating live, hash-chained compliance artifacts directly from engineering runs:
- **US medical manufacturing quality rules.30 Design History File (design safety record folder) Traceability**: Automatically links User Needs → Design Inputs → Physics/Software Verification Runs → Clinical Validation into an auditable graph.
- **Standards Evidence Generators**: Structured checklists, gap analyzers, and signed report templates for:
  - **FDA 2021 Implanted BCI Guidance** (early FDA feedback meeting / early FDA feedback meeting briefing book + US human-trial safety rules human safety trial / early human safety study / Pivotal submission outline).
  - **ISO 10993-1** Biocompatibility Evaluation Plan (BEP) matrix by tissue contact duration & CNS category.
  - **international implant heat-safety law (max +2 °C)** Active Implantable Neurostimulator safety bench evidence (waveform traces, thermal rise, hermeticity).
  - **IEC 62304 Class C** Medical Device Software lifecycle (third-party software inventory, hazard analysis, anomaly tracking, cybersecurity threat model).
  - **HIPAA Safe Harbor + US medical safety rules Part 11** (reused from `cliniguard-audit` and SDL-OS) with offline-verifiable `.zip` audit bundles (`AuditLedger` SHA-256 hash chain + HMAC).
- **Clinical Trial Protocol & SAP Generator**: Extends NeuroFlow's `CLINICAL_PROTOCOL_SAP.md` template into modality-aware Early Feasibility Study (early human safety study) protocols, power calculations, and hospital ethics review board-ready informed consent risk summaries.

### 4.5 `cli/bci_factory.py` — End-to-End Spec-to-BCI-Startup Scaffolder
Extends `startup-factory/cli/sf.py from-vision <spec.json>` specifically for BCI startups:
- Given a `bci_vision.json` (modality, target indication, channel count, stimulation/recording parameters, regulatory class, target latency, business model), generates in <60 seconds:
  1. **Live Vertical Workbench (`server.py` + `app.html`)** wired to the relevant `bci_physics`, `bci_signals`, `bci_decoders`, and `HitlQueue` gates, plus a 3D MNI-152 cortical visualization pane.
  2. **Landing Page (`landing.html`)** with WCAG 2.1 AA Signal Desk styling and honest *Measured vs. Simulated* disclosures.
  3. **10-Slide Investor & FDA early FDA feedback meeting Deck (`deck.html`)** with live physics/benchmark metrics, clinical roadmap, and existing hospital billing code reimbursement economics.
  4. **Starter Regulatory design safety record folder & human safety trial Gap Tracker (`dhf_manifest.json`)**.
  5. **Automated E2E & Safety Verification Suite (`test_app.py`)** registered directly into `gateway.py`, `/bci-ops`, and CI (`BCIFactoryBench`).

---

## 5. The 8 Flagship Reference BCI Startups to Build on NeuroForge OS

Just as `startup-factory` proved its Layer 1 kernel by shipping 10 end-to-end startups, NeuroForge OS will ship **8 end-to-end BCI startups** covering every modality in the 2026 landscape plus the critical "picks-and-shovels" infrastructure layer:

| # | Startup Name | Modality / Archetype | Inspired By (2026 Landscape) | 20% Custom Domain Moat |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **SpikeLink OS** | Inside-the-brain Motor & Speech BCI | Neuralink / Paradromics | Spike-sorting + self-updating brain-reading software/POYO cross-day drift adaptation, safe electric-charge charge-limit gate, pre-approved software update rules shadow decoder |
| **2** | **CortexFilm Studio** | Thin-Film Subdural / brain-surface thin sheet Mapping | Precision Neuroscience | High-gamma micro-brain-surface thin sheet intraoperative mapping, cortical 3D MNI registration, 1-to-2-year US safety review surgical workflow |
| **3** | **SonoFocus OS** | Non-Invasive Focused Ultrasound (focused sound waves through skull bone) | Nudge | Transcranial skull signal weakening & phase-aberration planner, MI/TI thermal hard-block, closed-loop deep-brain targeting |
| **4** | **BioMerge Lab** | Molecular / Sonogenetic & Biohybrid BCI | Merge Labs / Science Biohybrid | SDL-OS DNA biosecurity screening + gas-vesicle protein stability ($\Delta\Delta G$) + acoustic-biological coupling verifier |
| **5** | **OptiNeuro ICU** | Non-Invasive Optical Neuromonitoring | Kernel / CoMind | Built directly on **NeuroFlow**: timed light brain-oxygen sensing DTOF physics, bedside cerebral blood flow/ICP alerts, cardiac SNR QC, `ICC(2,1)` reliability |
| **6** | **RetinaPulse Clinical** | Sensory / Retinal Prosthetic & Trial Ops | Science Corp (PRIMA) | Subretinal photovoltaic NIR-to-current safety verifier + CRA clinical trial monitoring & US medical safety rules Part 11 eTMF workbench |
| **7** | **NeuroASIC Forge** | Implantable Mixed-Signal Silicon (Picks & Shovels) | BCI Hardware / listening amplifier Vendors | Built on **SDL-OS low-power silicon**: multi-channel low-noise listening amplifier/ADC PVT sizing, $\mu\text{W}/\text{ch}$ thermal budget ($\Delta T < 2^\circ\text{C}$) |
| **8** | **IDE-Pilot QMS** | BCI Regulatory & Preclinical OS (Picks & Shovels) | Cross-Industry BCI Bottleneck | Automated US human-trial safety rules human safety trial / early FDA feedback meeting builder, ISO 10993 / 14708-3 / IEC 62304 design safety record folder traceability, signed `.zip` FDA audit packages |

---

## 6. Five-Stage BCI Delivery Loop & `BCIFactoryBench`

Adapting `startup-factory`'s self-improving loop to regulated neurotechnology:

1. **Physics & Safety Inner Loop:** Every parameter change (electrode geometry, pulse width, ultrasound frequency, DNA sequence, decoder weights) passes through fail-closed biophysical & biosafety calculators before touching a simulator or dataset.
2. **Anti-Leakage & Shadow Parity PR Loop:** CI executes `BCIFactoryBench`—verifying zero subject/session data leakage, edge latency $p_{95}$, safe abstention under synthetic artifact injection, and zero safety regressions in `ShadowDiffEngine`.
3. **Regulatory & Contract Review Loop:** Automated checks validate canonical schemas (`decision-receipt.v1`, `evidence-claim.v1`, `bci-dhf-record.v1`), WCAG 2.1 AA UI hygiene, and honest *Simulated vs. Measured* labeling.
4. **Clinician / Neuroengineer HITL Approval Loop:** High-risk actions (stimulation parameter increases, pre-approved software update rules decoder promotion, human safety trial dossier freeze) block in `HitlQueue` until signed off by a qualified role (`neuroengineer`, `clinical_pi`, `qa_regulatory`) with HMAC-signed `CertificationVerdict`.
5. **Signed Provenance & Deployment Loop:** Approved releases append to the SHA-256 hash-chained `AuditLedger` / PostgreSQL 17 `NOBYPASSRLS` store, export an offline-verifiable `.zip` regulatory receipt, and deploy via the unified single-entry gateway (`/bci-ops` + `/<slug>/`).

---

## 7. Phased Execution Roadmap

### Phase 1: Core Composition & BCI Domain Kernel (Weeks 1–2)
- Create the unified repository (`C:\Users\mehta\.gemini\antigravity\scratch\bci-startup-factory`) importing/bridging `startup-factory` Layer 0 kernel, SDL-OS safety/receipt primitives, and `neuroflow` physics/QC modules.
- Implement `packages/bci_physics/` (safe electric-charge stim safety, Pennes bioheat, focused sound waves through skull bone MI/TI acoustics, DTOF bridge) and `packages/bci_signals/` (NWB/BIDS/SNIRF/LSL schema validators, QC gate, subject-disjoint splitter).
- Implement `packages/bci_decoders/` (drift detector, safe abstention, `ShadowDiffEngine` pre-approved software update rules gate) and `packages/bci_regulatory/` (design safety record folder traceability graph + US human-trial safety rules / international implant heat-safety law (max +2 °C) / IEC 62304 / ISO 10993 generators + signed `.zip` receipt exporter).
- Build `cli/bci_factory.py` (`list`, `new`, `from-vision`) and `BCIFactoryBench` automated verification suite.

### Phase 2: Flagship Reference Startups — First Wave (Weeks 3–4)
- Ship the first 4 diverse end-to-end startups (each with Landing `/`, Live Workbench `/app`, 10-Slide Deck `/deck`, Regulatory design safety record folder tab, and E2E tests):
  1. **OptiNeuro ICU** (bridging your existing NeuroFlow timed light brain-oxygen sensing + EEG engine).
  2. **SpikeLink OS** (inside-the-brain decoding + safe electric-charge safety + pre-approved software update rules shadow gate).
  3. **SonoFocus OS** (Nudge-style focused sound waves through skull bone acoustic/thermal planner + closed-loop safety gate).
  4. **BioMerge Lab** (Merge Labs-style sonogenetics + SDL-OS DNA/protein screening).

### Phase 3: Full 8-Startup Fleet, `/bci-ops` Control Tower & One-Click Deploy (Weeks 5–6)
- Ship the remaining 4 startups (**CortexFilm Studio**, **RetinaPulse Clinical**, **NeuroASIC Forge**, **IDE-Pilot QMS**).
- Launch the unified **`gateway.py` + `/bci-ops` Control Tower** with aggregated health, chain integrity verification, HITL clinical sign-off queue, and one-click `render.yaml` / Docker Compose + PG17-RLS deployment.
- Expose all BCI physics, QC, decoder-audit, and regulatory checks as **MCP tools** so any coding or scientific AI agent can safely co-build BCI startups without skipping safety gates.

---

## 8. Key Decisions Needed to Begin Building

Before we scaffold `bci-startup-factory` and write code, please confirm your preference on three strategic choices:

1. **Repository Structure:** Should we create a new standalone repo at `C:\Users\mehta\.gemini\antigravity\scratch\bci-startup-factory` that cleanly vendors/imports the reusable kernels from `startup-factory`, `ai-for-sciences-gh`, and `neuro-foundation-platform` (recommended for clean independent deployment & Render blueprint), or add it directly as a workspace module inside `startup-factory`?
2. **First Build Milestone:** Do you want us to immediately build **Phase 1 (Core BCI Kernel + CLI Scaffolder + `BCIFactoryBench`) + Wave 1 (4 flagship BCI startups: OptiNeuro ICU, SpikeLink OS, SonoFocus OS, BioMerge Lab)**, or go straight to all **8 startups + `/bci-ops` Control Tower**?
3. **Priority Modality Depth:** Are there any specific modalities or partner targets (e.g., **Merge Labs / sonogenetics**, **Nudge / focused sound waves through skull bone**, **Kernel / timed light brain-oxygen sensing**, or **Neuralink / Paradromics / Precision / Science**) where you want extra-deep real-dataset benchmarks or live interactive 3D visualizations first?
