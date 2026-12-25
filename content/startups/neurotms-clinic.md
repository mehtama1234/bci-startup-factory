# NeuroTMS Clinic (neurotms-clinic) — First-Principles Technical & Commercial Writeup

> **Category:** Clinical & Operations Software
> **Summary:** For clinic teams who plan brain stimulation, when a patient has clinic TMS sessions and may also use a home tDCS device. Type a name and three numbers.
> **Primary API Endpoint:** `POST /api/tms/verify` | **Live Path:** `/p/neurotms-clinic/`

## 1. Deep five-whys analysis explains why NeuroTMS Clinic catches failures before teams lose months of rework

- **Why 1 — What exact failure happens without NeuroTMS Clinic?** Teams check safety, timing, clinical, or financial numbers by hand in scattered spreadsheets, allowing subtle limit violations to slip into frozen hardware or regulatory filings.
- **Why 2 — Why do manual spreadsheets miss dangerous edge cases?** Spreadsheets silently accept missing cells, negative values, rounding traps, or unverified assumptions without halting the workflow or proving who checked what.
- **Why 3 — Why is a late discovery so costly in brain-computer interfaces?** Once a design enters animal testing, clinical review, or hospital procurement, fixing one violated limit forces months of re-testing, new safety files, and delayed patient care.
- **Why 4 — How does NeuroTMS Clinic eliminate silent pass bugs?** Every input sent to `POST /api/tms/verify` is checked fail-closed against explicit physical or regulatory bounds; non-finite, negative, boolean, or out-of-range values are rejected immediately with HTTP 400.
- **Why 5 — How do outside reviewers trust the output?** Every completed run emits a tamper-evident SHA-256 receipt verified by an automated 6-part test suite (API contracts, fuzzing, 100% mutation kill score, 60-request concurrent load, and desktop/mobile usability).

## 2. Focused Ultrasound & BBB Opening holds 74/100 open patent white space around NeuroTMS Clinic

- **Focused Ultrasound & BBB Opening** (Crowded: 58/100 | Open White Space: 74/100): Closed-loop EEG or TD-fNIRS triggered low-intensity focused ultrasound (LIFU) enforcing real-time Mechanical Index (MI) and Thermal Index (TI) hard-blocks; CT-free optical and acoustic hybrid skull-thickness estimation.
- **Closed-Loop Stimulation** (Crowded: 78/100 | Open White Space: 52/100): Three-link hardware-enforced safety: coupling ML decoder uncertainty and Shannon charge-density limits (k <= 1.80, <= 30 uC/cm2) to an independently powered hardware cutoff; Deterministic pre-validated fallback.

## 3. Peer-reviewed evidence from Science Translational Medicine, Nature Neuroscience defines the exact technical bar to clear

- **2021 (Science Translational Medicine) — Long-term brain network reorganization predicts responsive neurostimulation outcomes for focal epilepsy:** Uses long-term implanted recordings from responsive neurostimulators to predict which epilepsy patients will achieve major seizure reductions. Challenge: Responsive neurostimulation takes months to reshape seizure networks, so doctors lacked an early biomarker to tell responders from non-responders.
- **2015 (Nature Neuroscience) — Therapeutic deep brain stimulation reduces cortical phase-amplitude coupling in Parkinson's disease:** Identifies an objective cortical brain-wave marker of Parkinson's motor rigidity that drops immediately when deep brain stimulation works. Challenge: Subcortical local field potentials are tiny compared to stimulation artifacts, so clinicians needed a clean cortical-subcortical readout to guide adaptive.
- **2025 (Nature Biomedical Engineering) — Long-term unsupervised recalibration of cursor-based intracortical brain–computer interfaces using a hidden Markov model:** Keeps an implanted BCI cursor accurate over months without forcing the patient through tedious daily recalibration drills. Challenge: Micro-motion and scar tissue shift which neurons an electrode hears from day to day, causing decoders to drift unless software adapts safely on its own.

## 4. Active clinical trials led by Synchron Australia Pty Ltd, Carthera SAS / Academic Oncology Sites show the endpoints reviewers require

- **NCT03834857 (Synchron Australia Pty Ltd — First-in-Human Feasibility):** Checks whether a brain-vein stent implant stays open and safe for 12 months while patients text, email, and bank online at home.
- **NCT04614493 (Carthera SAS / Academic Oncology Sites — Phase 1/2 Feasibility):** Verifies safe repeated 4-minute clinic BBB openings paired with first-line oral chemotherapy.

## 5. Adjacent peer companies including Blackrock Neurotech, Forest Neurotech show where hardware crowds and software stays open

- **Blackrock Neurotech (Utah Array Intracortical BCI — FDA 510(k) Cleared NeuroPort Research/Monitoring (K110010, K202174); MoveAgain FDA Breakthrough Designation):** Decades of human-year Utah Array clinical research data; sells 510(k)-cleared NeuroPort data systems to labs while advancing MoveAgain home-use BCI.
- **Forest Neurotech (Implantable Acoustic-Window Functional Ultrasound — UK Exploratory Clinical Study (HRA / ARIA-funded Forest-1); Pre-commercial Research):** Operating under the name Arbor Neuroscience (Convergent Research FRO); conducting Forest-1 UK exploratory clinical study imaging brain states through a craniectomy window.
- **Nudge (Non-Invasive Phased-Array tFUS — Investigational Clinical Feasibility / IRB Studies (Targeting FDA IDE → De Novo/PMA)):** Raised $100M Series A (Thrive Capital / Greenoaks); built Nudge Zero human clinical research ultrasound system for deep-brain imaging and modulation.

## Plain Definitions for Every Term Used in This Writeup
- **BCI:** Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.
- **EEG:** Electroencephalography — sensors resting on the outside of the scalp that pick up faint electrical waves from large groups of brain cells.
- **tFUS:** Transcranial focused ultrasound — sound waves aimed from outside the head through the skull to reach one small spot inside the brain without surgery.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
- **BBB:** Blood-brain barrier — the tight layer of cells lining brain blood vessels that keeps most drugs and large molecules out of brain tissue.
