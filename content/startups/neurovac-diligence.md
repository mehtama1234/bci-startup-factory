# NeuroVAC Diligence Desk (neurovac-diligence) — First-Principles Technical & Commercial Writeup

> **Category:** Clinical & Operations Software
> **Summary:** A quick first-pass check of a brain-device startup's ownership and cash, for investors and hospital buyers.
> **Primary API Endpoint:** `POST /api/diligence/evaluate` | **Live Path:** `/p/neurovac-diligence/`

## 1. Deep five-whys analysis explains why NeuroVAC Diligence Desk catches failures before teams lose months of rework

- **Why 1 — What exact failure happens without NeuroVAC Diligence Desk?** Teams check safety, timing, clinical, or financial numbers by hand in scattered spreadsheets, allowing subtle limit violations to slip into frozen hardware or regulatory filings.
- **Why 2 — Why do manual spreadsheets miss dangerous edge cases?** Spreadsheets silently accept missing cells, negative values, rounding traps, or unverified assumptions without halting the workflow or proving who checked what.
- **Why 3 — Why is a late discovery so costly in brain-computer interfaces?** Once a design enters animal testing, clinical review, or hospital procurement, fixing one violated limit forces months of re-testing, new safety files, and delayed patient care.
- **Why 4 — How does NeuroVAC Diligence Desk eliminate silent pass bugs?** Every input sent to `POST /api/diligence/evaluate` is checked fail-closed against explicit physical or regulatory bounds; non-finite, negative, boolean, or out-of-range values are rejected immediately with HTTP 400.
- **Why 5 — How do outside reviewers trust the output?** Every completed run emits a tamper-evident SHA-256 receipt verified by an automated 6-part test suite (API contracts, fuzzing, 100% mutation kill score, 60-request concurrent load, and desktop/mobile usability).

## 2. Focused Ultrasound & BBB Opening holds 74/100 open patent white space around NeuroVAC Diligence Desk

- **Focused Ultrasound & BBB Opening** (Crowded: 58/100 | Open White Space: 74/100): Closed-loop EEG or TD-fNIRS triggered low-intensity focused ultrasound (LIFU) enforcing real-time Mechanical Index (MI) and Thermal Index (TI) hard-blocks; CT-free optical and acoustic hybrid skull-thickness estimation.
- **Low-Power CMOS AFE & Neural Decoders** (Crowded: 62/100 | Open White Space: 72/100): Bioheat-coupled dynamic bias and channel throttling that scales front-end power to hold cortical delta-T below 2.0 C across process-voltage-temperature corners; Predetermined Change Control Plan (PCCP) bounded neural.

## 3. Peer-reviewed evidence from The Lancet Neurology, North American Neuromodulation Society (NANS) defines the exact technical bar to clear

- **2020 (The Lancet Neurology) — Subthalamic nucleus deep brain stimulation with a multiple independent constant current-controlled device in Parkinson's disease (INTREPID): a multicentre, double-blind, randomised, sham-controlled study:** Improves Parkinson's motor-on time without dyskinesia by giving each DBS contact an independent constant-current source to shape the electric field. Challenge: Brain tissue impedance varies around the lead, so older single-source voltage stimulators leak current into nearby fiber tracts and cause speech or tingling.
- **2026 (North American Neuromodulation Society (NANS)) — NANS Annual Meeting — Biomarkers, Closed-Loop & Neural Engineering Clinical Tracks:** Translates closed-loop neural sensing—such as evoked compound action potentials (ECAPs) and local field potentials—into billable hospital pain, epilepsy, and DBS therapies. Challenge: Even accurate closed-loop devices stall in clinics if surgical workflow time increases or if hospital value committees cannot justify reimbursement.
- **2025 (Nature Biomedical Engineering) — Holographic transcranial ultrasound neuromodulation enhances stimulation efficacy by cooperatively recruiting distributed brain circuits:** Shapes transcranial ultrasound waves across multiple deep brain nodes at once so non-invasive stimulation hits distributed networks cleanly. Challenge: Human skull bone scatters and bends sound waves differently in every person, making single-spot targeting imprecise without phase-aberration modeling.

## 4. Active clinical trials led by Synchron Australia Pty Ltd, Carthera SAS / Academic Oncology Sites show the endpoints reviewers require

- **NCT03834857 (Synchron Australia Pty Ltd — First-in-Human Feasibility):** Checks whether a brain-vein stent implant stays open and safe for 12 months while patients text, email, and bank online at home.
- **NCT04614493 (Carthera SAS / Academic Oncology Sites — Phase 1/2 Feasibility):** Verifies safe repeated 4-minute clinic BBB openings paired with first-line oral chemotherapy.

## 5. Adjacent peer companies including Inbrain Neuroelectronics, CorTec show where hardware crowds and software stays open

- **Inbrain Neuroelectronics (Nanoporous Graphene Cortical & Subcortical Interface — FDA Breakthrough Device Designation (Parkinson's); First-in-Human Clinical Brain Mapping Trial):** Completed world's first human graphene BCI brain-mapping procedure in neuro-oncology; holds FDA Breakthrough Device designation for Parkinson's network modulation.
- **CorTec (Bidirectional Implantable Cortical BCI (Brain Interchange) — FDA IDE Approved (UW/UCLA Stroke Rehab Trial), FDA Breakthrough Designation & TAP Program):** Freiburg/US neurotech company conducting first-in-human FDA IDE clinical study of its fully implantable bidirectional Brain Interchange system for chronic stroke recovery.
- **Paradromics (High-Data-Rate Intracortical Microwire BCI — Class III IDE (Connect-One EFS); FDA Breakthrough Device Designation; Not FDA Approved):** Completed first-in-human Connexus BCI implantation and real-time speech demonstration; FDA approved recruitment expansion across three U.S. academic centers.

## Plain Definitions for Every Term Used in This Writeup
- **BCI:** Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.
- **EEG:** Electroencephalography — sensors resting on the outside of the scalp that pick up faint electrical waves from large groups of brain cells.
- **DBS:** Deep brain stimulation — a thin wire placed inside a deep brain region that sends timed electrical pulses to calm abnormal firing.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **PCCP:** Predetermined Change Control Plan — a pre-approved FDA rulebook stating how software may update itself safely after approval without a brand-new review.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
- **CMOS:** Complementary metal-oxide-semiconductor — the standard silicon chip manufacturing process used to build low-power microchips.
- **BBB:** Blood-brain barrier — the tight layer of cells lining brain blood vessels that keeps most drugs and large molecules out of brain tissue.
