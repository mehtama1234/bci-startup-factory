# IDE-Pilot QMS

> **Category:** Hardware Engineering Studio
> **Summary:** Cross-modality FDA 21 CFR 812/820 Design History File and Investigational Device Exemption traceability engine with tamper-proof SHA-256 audit sealing.
> **Primary API Endpoint:** `GET /api/regulatory/dhf`
> **Live Path:** `/apps/ide-pilot-qms`

## 1. Step-by-step questions on why brain-device startups stall before first-in-human trials and why requirements need tamper-proof sealing

- **Why 1 — Why do promising brain-computer interface startups routinely lose 12 to 24 months between bench prototypes and their first human clinical trial?** Securing an FDA Investigational Device Exemption (IDE) under 21 CFR 812 requires proving that every safety requirement, bench test, animal histology study, software verification run, and cybersecurity control traces cleanly into a unified Design History File (DHF).
- **Why 2 — Why do standard software issue trackers and general document folders fail during an FDA Q-Sub or IDE review?** Implantable neurotechnology spans four overlapping regulatory frameworks at once: clinical trial rules (`21 CFR 812`), active implantable electrical and thermal safety (`ISO 14708-3`), permanent tissue biocompatibility (`ISO 10993-1`), and Class C life-critical software lifecycle controls (`IEC 62304`), and generic tools do not enforce cross-standard completeness or block missing evidence.
- **Why 3 — Why does a single broken link between a hardware specification and its bench test trigger an FDA clinical hold?** If an engineer updates a chip power limit, stimulation pulse width, or adaptive decoder parameter without re-running the linked safety calculation and recording a named reviewer sign-off, the submitted dossier contains contradictory safety claims that regulators must halt.
- **Why 4 — Why is manual spreadsheet auditing insufficient for small neurotech quality teams?** Small teams iterate rapidly on hardware revisions and machine-learning decoders; manual checklists drift out of sync with the actual engineering files, and retroactive reconstruction before submission cannot prove when a test was executed or whether a record was altered afterward.
- **Why 5 — Why does IDE-Pilot QMS thread every requirement to its physics gate, human sign-off, and SHA-256 sealed receipt bundle?** Chaining every verification event into a tamper-proof hash ledger and computing DHF readiness deterministically makes any missing artifact or post-hoc edit immediately visible before an external regulatory advisor or the FDA ever reviews the bundle.

## 2. Exact physical and regulatory limits verified by IDE-Pilot QMS

`IDE-Pilot QMS` combines repeatable DHF completeness auditing (`GET /api/regulatory/dhf`), FDA Q-Sub and Statistical Analysis Plan drafting (`GET /api/regulatory/qsub`), hard-stop reference hardware checks (`POST /api/physics/evaluate`), and signed archive exports (`GET /api/regulatory/receipt.zip` and `GET /api/dataroom.zip`).

- **Four-standard DHF artifact matrix (18 required artifacts):** `build_dhf_readiness_report` scores exact artifact coverage across `FDA_21CFR812_IDE` (5 artifacts: Q-Sub minutes, 812.27 prior investigations, 812.25 investigational plan, 21 CFR 50 IRB consent, clinical SAP), `ISO_14708_3` (4 artifacts: Shannon charge trace, Pennes bioheat under `2.0 °C`, hermeticity aging, RF/EMC coexistence), `ISO_10993_1` (4 artifacts: BEP, cytotoxicity/sensitization, chronic CNS histology, chemical extractables), and `IEC_62304_CLASS_C` (5 artifacts: software architecture/SOUP BOM, ISO 14971 hazard analysis, unit/integration V&V, PCCP decoder envelope, cybersecurity SBOM).
- **Strict 100% submission readiness rule:** `ide_submission_ready` evaluates to `True` only when `overall_readiness_pct == 100.0`. The studio ships with 12 completed reference artifacts (`66.7%` readiness) so missing items remain visibly flagged.
- **Reference CMOS AFE physics and bioheat gate:** On the default `cmos_afe` reference profile (`channels = 512`, `bandwidth_hz = 5000.0`, `supply_v = 1.0`, `bias_current_ua = 1.6`, `housing_surface_area_cm2 = 5.0`), the server verifies input-referred noise `<= 5.0 uV_rms`, steady-state cortical heating `<= 2.0 °C` above `37.0 °C`, and surface heat flux `<= 40.0 mW/cm^2`. Any non-finite numeric output forces `safe = False` via `_assert_finite_result`.
- **Tamper-proof audit and HITL sign-off:** Every physics gate, PCCP decoder check, CSV ingestion, and human-in-the-loop decision (`approved`, `rejected`, `pending`, or `escalated`) appends a SHA-256 hash-chained entry to SQLite WAL-backed `AuditLedger` verified via `ledger.verify_chain`.

## 3. Where current research stands and what still blocks clinical adoption

Electronic Quality Management Systems (eQMS) are widely used by mature medical device manufacturers, and the FDA's 2021 Implanted BCI Non-Clinical and Clinical Guidance plus 2024 Predetermined Change Control Plan (PCCP) guidance define clear expectations for early feasibility studies. However, IDE-Pilot QMS is currently an untested software concept with no paying customers and no FDA review or 21 CFR Part 11 validation audit. Moving to commercial deployment requires independent Part 11 electronic signature validation, confirming whether automated physics-to-DHF tooling triggers Software as a Medical Device (SaMD) classification, and testing the sealed bundle daily steps with real early-stage BCI quality leaders and regulatory consultants.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 812 and 21 CFR 820:** US federal regulations governing Investigational Device Exemptions (human clinical testing of unapproved devices) and Quality System Regulations (design controls and manufacturing records).
- **21 CFR Part 11:** FDA rules defining when electronic records and electronic signatures are considered trustworthy and equivalent to paper signatures.
- **Design History File (DHF):** The complete compilation of records proving that a medical device was designed according to its approved plan and safety requirements.
- **Early Feasibility Study (EFS):** A small initial human clinical trial (often 5 to 15 participants) used to evaluate basic safety and proof of concept for a novel medical device.
- **Human-in-the-Loop (HITL) queue:** A daily steps gate that pauses automated actions until a named qualified engineer or clinician explicitly reviews and signs off.
- **IEC 62304 Class C:** The highest safety tier of the international medical device software standard, applied when software failure could cause death or serious injury.
- **ISO 10993-1:** The international standard for testing whether device materials are biologically safe in contact with human tissue.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, including electrical, mechanical, and thermal limits.
- **Predetermined Change Control Plan (PCCP):** An FDA-approved plan specifying how an AI or adaptive decoder may be safely updated after deployment without filing a new regulatory submission each time.
- **Q-Submission (Q-Sub):** A formal pre-submission meeting where a medical device sponsor asks the FDA for early written feedback on test plans before filing an IDE.
- **SBOM and SOUP:** Software Bill of Materials (a complete inventory of software components for cybersecurity) and Software of Unknown Provenance (third-party code libraries requiring risk tracking).
- **SQLite WAL (Write-Ahead Logging):** A database storage mode that prevents corruption and allows safe concurrent reads and writes across audit logs.
- **BCI:** Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
- **CMOS:** Complementary metal-oxide-semiconductor — the standard silicon chip manufacturing process used to build low-power microchips.
- **QMS:** Quality management system — the documented rules a medical company follows to design, test, manufacture, and track every unit safely.
