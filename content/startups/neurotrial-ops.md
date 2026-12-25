# NeuroTrial Ops

> **Category:** Clinical & Operations Software
> **Summary:** Checks multi-center brain-implant screening lists, forecasts Last-Patient-In enrollment timing, and audits ClinicalTrials.gov registration and FDA Section 522 post-approval registry thresholds.
> **Primary API Endpoint:** `POST /api/trial/orchestrate` (plus `POST /api/trial/upload-cohort`, `GET /api/trial/export.pdf`, `GET /api/trial/export.zip`)
> **Live Path:** `/p/neurotrial-ops/`

## 1. Step-by-step questions analysis of why multi-center brain-implant trials slip past enrollment and compliance deadlines

- **Why 1 — Why do pivotal brain-implant trials routinely miss their Last-Patient-In target by a year or more?** Sponsors size enrollment timelines around total hospital headcount while ignoring staggered site activation lags and high anatomical or clinical screen-failure rates, so actual monthly accruals fall below plan before the team opens backup hospitals.
- **Why 2 — Why do neurosurgical sites activate months apart instead of on day one?** Each academic hospital requires its own Institutional Review Board (IRB) approval, Clinical Trial Agreement (CTA), surgical suite clearance, and Site Initiation Visit (SIV), creating a staggered ramp centered months after trial launch where only a fraction of sites can screen patients early on.
- **Why 3 — Why does a single missed registry deadline or unreadable patient summary halt trial credibility?** Under FDAAA 801 (42 CFR Part 11), sponsors face statutory penalties and journal publication bars if they register a trial more than 21 days after First-Patient-In, leave primary safety or efficacy endpoints incomplete, fail to maintain an independent Data Safety Monitoring Board (DSMB), or publish results more than 12 months after Primary Completion Date.
- **Why 4 — Why does post-approval surveillance matter before a device even reaches commercial sale?** High-risk Class III brain implants carry mandatory FDA Section 522 (21 CFR 822) Post-Approval Study commitments; if 5-year follow-up retention, explant-free survival, or Unique Device Identification (UDI) traceability drops below floor limits, the FDA can restrict labeling or order corrective action.
- **Why 5 — How does NeuroTrial Ops surface these four failure modes in one repeatable check?** It parses screening CSV files or planning parameters hard-stop, simulates staggered site activation month by month, checks ClinicalTrials.gov PRS and FDA Section 522 thresholds against hard numeric bounds, and stores a SHA-256 receipt with downloadable PDF and ZIP reports.

## 2. Exact limits and pass/hold rules verified by NeuroTrial Ops

- **Screening CSV intake (`POST /api/trial/upload-cohort`):** Accepts UTF-8 CSV files up to 2 MB and 25,000 rows containing `site_id` (or `site`), `arm` (or `implant_arm`), and `eligible` (or `included`). Rejects NUL bytes, empty files, or oversized payloads with HTTP 400. Screen-failure rate equals `100 × (screened − eligible) / screened`; the cohort check passes only when `eligible > 0` and screen-failure rate is `<= 45.0%`.
- **Multi-center enrollment ramp (`POST /api/trial/orchestrate`):** Accepts `target_enrollment` (5 to 500, default 40), `clinical_sites` (1 to 60, default 8), and `target_lpi_months` (1 to 48, default 18). Models staggered hospital activation around 4.0 months (`avg_site_activation_months + (site_index − n_sites / 2) × 0.45`), 1.6 patients screened per active site per month, and a 55.0% model screen-failure rate (0.72 enrolled per active site per month). Passes when `projected_lpi_month <= target_lpi_months`; otherwise returns `ENROLLMENT_SLIP_ADD_SITES` with exact `months_slip`.
- **ClinicalTrials.gov PRS & FDAAA 801 gate:** Checks five rules: registration `<= 21` days from First-Patient-In (input 0 to 365 days), primary safety and efficacy endpoints defined, independent DSMB voting majority, planned results reporting `<= 12` months after Primary Completion Date, and patient lay summary Flesch-Kincaid grade `<= 9.0` (input 1.0 to 20.0). Any breach triggers `CTGOV_COMPLIANCE_HOLD`.
- **FDA Section 522 post-approval registry gate:** Checks five surveillance floors: 5-year follow-up retention `>= 85.0%`, 5-year explant-free device survival `>= 90.0%`, real-world to pivotal serious adverse event (SAE) ratio `<= 1.25×`, UDI/GUDID implant traceability linkage `>= 99.0%` (21 CFR 830), and Post-Approval Study report delay `<= 30` days. Any breach triggers `FDA_522_SURVEILLANCE_HOLD`.
- **Composite verdict:** `trial_ready` is `true` only when every active gate passes. When a user uploads a CSV file, the enrollment target clamps to 20–500 eligible subjects and 6–60 sites, and the PDF report clearly flags that the registry and post-approval panels used default example inputs rather than uploaded columns.

## 3. Where current practice fails and what evidence reviewers require

- **Unlinked operational silos:** Clinical operations teams track screening logs in local spreadsheets while regulatory affairs tracks ClinicalTrials.gov PRS deadlines and medical safety tracks post-approval registries separately, so an early screen-failure spike never triggers a site-addition or budget review until months of runway are gone.
- **Required real-world evidence beyond this prototype:** NeuroTrial Ops is a repeatable computer model using fixed screening and activation assumptions. Real trial execution still requires hospital-by-hospital IRB approval, an executed independent DSMB charter, formal FDA Investigational Device Exemption (IDE) authorization before enrolling patients, direct submission through the National Library of Medicine PRS portal, and live Electronic Data Capture (EDC) adjudication for Section 522 reporting.

## Plain Definitions for Every Term Used in This Writeup

- **CSV:** Comma-Separated Values — a plain-text spreadsheet format with one patient record per line and columns separated by commas.
- **CTA:** Clinical Trial Agreement — the legal contract between a trial sponsor and a hospital covering budget, liability, and data ownership.
- **DSMB:** Data Safety Monitoring Board — an independent committee of doctors and statisticians that reviews trial safety data and can pause a study.
- **EDC:** Electronic Data Capture — validated clinical software used by hospitals to record and lock patient trial data.
- **FDA:** U.S. Food and Drug Administration — the federal agency that regulates medical device trials and market clearance in the United States.
- **FDAAA 801 / 42 CFR Part 11:** The U.S. law and federal regulation requiring clinical trials to register on ClinicalTrials.gov within 21 days of first enrollment and post summary results within 12 months of completion.
- **Flesch-Kincaid Grade:** A readability score estimating the U.S. school grade level needed to understand a piece of text.
- **FPI:** First-Patient-In — the calendar date when the first participant enrolls in a clinical study.
- **GUDID:** Global Unique Device Identification Database — the public FDA database storing identification records for cleared and approved medical devices.
- **IDE:** Investigational Device Exemption — formal FDA permission required before testing a high-risk medical device in people.
- **IRB:** Institutional Review Board — a hospital or independent ethics committee that reviews study protocols to protect human participants.
- **LPI:** Last-Patient-In — the calendar month when the final target participant enrolls in a clinical trial.
- **PAS / FDA Section 522 (21 CFR 822):** Post-Approval Study — a mandatory multi-year study tracking real-world safety and durability after a high-risk device reaches commercial sale.
- **PCD:** Primary Completion Date — the date the final participant is examined or receives an intervention for the study's main outcome measure.
- **PRS:** Protocol Registration and Results System — the online submission portal used to list trials and post results on ClinicalTrials.gov.
- **RWE:** Real-World Evidence — clinical safety and performance evidence gathered from routine commercial hospital care outside a controlled trial.
- **SAE:** Serious Adverse Event — a medical complication that causes death, life-threatening harm, hospitalization, disability, or surgical explant.
- **SHA-256:** A 64-character mathematical fingerprint computed from a run record; changing one digit alters the entire fingerprint.
- **SIV:** Site Initiation Visit — the final training and readiness check performed before a hospital can begin screening patients.
- **UDI (21 CFR 830):** Unique Device Identification — a standardized barcode and numeric identifier linking every implanted device to its manufacturing and safety record.
