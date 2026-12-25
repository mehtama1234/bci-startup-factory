# NeuroReimburse & Payer OS

> **Category:** Clinical & Operations Software
> **Summary:** Audits uploaded insurance claims CSV batches for denial rate and net payment realization, models Medicare hospital margin against implant selling price, and exports fingerprinted PDF and ZIP reports.
> **Primary API Endpoint:** `POST /api/reimburse/upload-claims`
> **Live Path:** /p/neuroreimburse-pro/

## 1. Step-by-step questions behind automated claims audits and hospital margin modeling

- **Why 1 — Why do cleared brain implants stall commercially after FDA approval?** Regulatory clearance allows a company to sell an implant, but it does not force Medicare or private insurers to pay for the surgery. Without predictable insurance payment, hospitals refuse to stock the hardware even when physicians want to prescribe it.
- **Why 2 — Why do hospital Value Analysis Committees block new neurotechnology implants?** Under Medicare's inpatient payment system, a hospital receives a fixed Diagnosis-Related Group base payment for the entire surgical stay. If the implant's selling price consumes almost all of that fixed payment, the hospital loses money on every patient once operating room time, nursing, and recovery beds are counted.
- **Why 3 — Why do high prior-authorization denial rates halt clinical adoption?** Commercial insurers frequently require written prior authorization before covering high-cost neural implants, denying claims as investigational when permanent billing codes or coverage policies are missing. When more than a quarter of submitted claims are denied, clinic billing teams spend weeks writing appeals and surgeons stop scheduling cases.
- **Why 4 — Why does lacking a permanent Category I CPT code create a reimbursement gap?** Temporary tracking codes rarely carry fixed national payment rates, forcing each regional Medicare contractor and private insurer to evaluate medical necessity case by case. Unless a device qualifies for Medicare fast-track coverage or a New Technology Add-on Payment, manufacturers face years of unpaid or underpaid procedures.
- **Why 5 — Why does combining claims-batch auditing with hospital margin math surface market-access risk early?** Measuring actual denial rates and paid-to-billed ratios alongside hospital headroom against a `$5,000` margin floor shows commercial teams whether to lower device pricing, apply for add-on payments, or strengthen payer appeal dossiers before scaling sales.

## 2. Exact limits and pass/hold rules verified by NeuroReimburse & Payer OS

NeuroReimburse & Payer OS exposes two verification endpoints (`POST /api/reimburse/upload-claims` and `POST /api/reimburse/model`) and two binary exports (`GET /api/reimburse/export.pdf` and `GET /api/reimburse/export.zip`), recording a `receipt_sha256` digest in SQLite:

- **Claims CSV batch audit (`POST /api/reimburse/upload-claims`):** Accepts a CSV string up to `5 MB` containing `billed_usd`, `paid_usd`, `status`, and optional `cpt_code` (defaults to `61867`) and `payer` (defaults to `Medicare_MAC`). Calculates `denial_rate_pct = 100 * denied_claims / total_claims` and `net_realization_pct = 100 * total_paid / max(1, total_billed)`. Passes only when `denial_rate_pct <= 25.0%` and `total_paid > 0.0` (rows with status containing `den` or `reject` count as denied; blank or pending statuses count as approved).
- **Hospital payment and coding model (`POST /api/reimburse/model` and chained after upload):** Evaluates `device_asp_usd` (default `$34,000`, allowed `> 0` to `$10,000,000`), `ms_drg_base_payment_usd` (default `$42,000`, allowed `0` to `$10,000,000`), `prior_auth_denial_rate_pct` (default `18.0%`, `0` to `100%`), `fda_breakthrough_designated` (default `true`), `existing_cpt_category_i` (default `true`), and `regions_included` (default `4`, integer `1` to `50`).
- **Pass/hold economic flags:** Triggers `UNDERWATER_DRG` if hospital headroom (`total_hospital_reimb_usd - device_asp_usd`, combining MS-DRG base payment and CMS NTAP add-on) drops below `$5,000` per case; triggers `PRIOR_AUTH_BOTTLENECK` if denial rate exceeds `35.0%`; triggers `REIMBURSEMENT_VALLEY_OF_DEATH` when a device lacks both a permanent Category I CPT code and Medicare fast-track coverage.
- **Report exports:** `GET /api/reimburse/export.pdf` generates a one-page summary and `GET /api/reimburse/export.zip` bundles the PDF, aggregated totals JSON, and SHA-256 checksum for the latest run.

## 3. Where current practice fails and what evidence reviewers require

Early neurotechnology teams routinely estimate reimbursement from optimistic list prices while ignoring regional payer denials and hospital supply budgets. NeuroReimburse & Payer OS is a prototype, not certified coding advice: the CSV upload route assumes FDA Breakthrough status and an existing Category I CPT code without verifying either, omits non-device inpatient stay costs such as operating room and anesthesia overhead, and runs on a test server not configured for HIPAA patient privacy. Real reimbursement readiness requires review by certified medical coders, binding hospital payer-contract fee schedules, formal CMS NTAP or Transitional Coverage for Emerging Technologies filings, and regional Local Coverage Determination evidence packages.

## Plain Definitions for Every Term Used in This Writeup

- **ASP (Average Selling Price):** The net price a hospital pays a manufacturer to purchase one medical device.
- **CMS (Centers for Medicare & Medicaid Services):** The United States federal agency that runs Medicare and sets national hospital payment rules.
- **CPT Category I Code (Current Procedural Terminology):** A permanent five-digit United States billing code describing a standard medical procedure with established payment rates.
- **CSV (Comma-Separated Values):** A plain-text table format where each line is one row and commas separate columns.
- **FDA Breakthrough Device Designation:** A United States Food and Drug Administration status granting priority review to devices treating life-threatening or irreversibly debilitating conditions.
- **HIPAA (Health Insurance Portability and Accountability Act):** The United States federal law setting privacy and security rules for identifiable patient health records.
- **LCD (Local Coverage Determination):** A regional policy written by a Medicare contractor explaining when a procedure is considered medically necessary and payable.
- **MS-DRG (Medicare Severity Diagnosis-Related Group):** A fixed lump-sum payment Medicare pays a hospital for an entire inpatient stay based on the diagnosis and procedure.
- **NTAP (New Technology Add-on Payment):** A temporary extra Medicare payment helping hospitals cover the cost of newly approved, high-cost medical devices.
- **Prior Authorization:** Written approval required from an insurer before a hospital performs an expensive procedure to confirm the insurer will pay.
- **SHA-256:** A tamper-proof hash function that generates a 64-character fingerprint of a report so later edits can be detected.
- **SQLite:** A local single-file database used by the server to store audit runs and receipts.
- **TCET (Transitional Coverage for Emerging Technologies):** A Medicare pathway providing faster national coverage review for eligible FDA Breakthrough devices.
- **VAC (Value Analysis Committee):** A hospital board of clinicians and finance leaders that approves or rejects new medical devices based on clinical benefit and financial impact.
