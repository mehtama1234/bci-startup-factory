# NeuroInsure Risk Desk

> **Category:** Clinical & Operations Software
> **Summary:** Counts pass, fail, and unclear rows in a brain implant's pre-clinical bench-test log against a strict 90% pass line and blocks underwriting sign-off when any row is blank or ambiguous.
> **Primary API Endpoint:** `POST /api/neuroinsure-risk/verify`
> **Live Path:** /p/neuroinsure-risk/

## 1. Step-by-step questions behind pre-trial bench-test auditing for implant insurers

- **Why 1 — Why do clinical trial insurers struggle to underwrite first-in-human brain implant studies?** A single surgical explant or revision operation after an implant failure can cost $150,000 to $500,000 in neurosurgical fees, intensive care stays, and liability claims. Underwriters must judge whether hardware will survive inside the skull before any human patient is enrolled.
- **Why 2 — Why can insurers not rely on a startup's summary slide deck?** Early-stage implant companies often report headline bench-test pass rates while leaving failed fatigue runs, skipped moisture soaks, or pending magnetic-resonance heating tests buried inside raw engineering spreadsheets. Summary percentages hide incomplete verification.
- **Why 3 — Why do ambiguous status words create hidden financial exposure?** Engineering logs routinely contain entries written as `pending`, `skipped`, `failed`, or blank cells. Naive spreadsheet counters that only search for the exact word `fail` accidentally count blank or misspelled rows as passes, inflating the apparent readiness of an unverified implant.
- **Why 4 — Why does a single unverified bench test matter so much for permanent neural hardware?** Unlike external software that can be patched overnight, a sealed cranial implant cannot be opened after surgery. One missed failure in helium leak testing, thermal soak, or charge-balance endurance can cause moisture ingress, electrode corrosion, or tissue injury across an entire trial cohort.
- **Why 5 — Why must an underwriting pre-screen enforce exact row conservation and zero unclear rows?** Requiring every row in the log to resolve cleanly into a counted pass or explicit failure—and blocking a pass whenever any row is unclear—forces device makers to clean up ambiguous test records before an actuary or biomedical engineer spends billable hours reviewing the underlying lab protocols.

## 2. Exact limits and pass/hold rules verified by NeuroInsure Risk Desk

`POST /api/neuroinsure-risk/verify` accepts four non-negative integer counts (`total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows`) and evaluates a hard-stop gate:

- **Strict row conservation:** `passed_rows + blocked_rows + unclear_rows` must exactly equal `total_rows`, with `0 <= count <= 1,000,000` (the browser CSV parser caps pasted logs at `5,000` data rows). Any mismatch, boolean, or non-integer value returns HTTP `400` (`row_counts_mismatch_total`).
- **Minimum row requirement:** `total_rows` must be `> 0`; empty logs never pass.
- **Fixed 90.0% pass threshold:** Evaluated using exact cross-multiplication (`passed_rows * 100.0 >= total_rows * 90.0`) so rounding cannot push a log over the line.
- **Zero-unclear-rows rule:** `unclear_rows` must equal `0` for `passed` to be `true`. Even if explicit passes alone exceed 90.0%, any blank, `pending`, or unrecognized status word holds the run on the server and marks it hatched in the browser stress ruler.
- **Audit persistence:** Every valid check is recorded under a thread-locked SQLite transaction and returns a `project_id` and `receipt_sha256` digest.

## 3. Where current practice fails and what evidence reviewers require

Specialty medical-malpractice and clinical-trial insurers still review pre-clinical test spreadsheets manually by email, where inconsistent status labels and unweighted row counts obscure whether critical safety tests actually passed. This tool is a prototype row counter, not an actuarial pricing engine: it does not weigh a catastrophic hermetic-seal failure more heavily than a minor cosmetic check, it does not verify that the uploaded CSV is authentic, and its 90% threshold is a fixed internal assumption rather than an industry underwriting standard. Binding trial insurance still requires licensed actuarial review, accredited ISO 17025 laboratory test reports, full failure-mode analysis, and 21 CFR Part 11 compliant electronic record controls.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR Part 11:** The United States Food and Drug Administration regulation defining rules for trustworthy, tamper-evident electronic records and electronic signatures.
- **Actuary:** A licensed financial specialist who calculates risk probabilities and insurance premiums using statistical and historical loss data.
- **Bench test:** Laboratory testing performed on physical hardware components before the device is implanted in animals or humans.
- **CSV (Comma-Separated Values):** A plain-text table format where each line is one data row and columns are separated by commas.
- **Explant:** A surgical procedure to remove an implanted medical device from a patient's body.
- **Hard-stop:** A verification rule that defaults to holding or rejecting a submission whenever data is missing, malformed, or ambiguous.
- **Hermetic seal:** An airtight enclosure that prevents body fluids from leaking into implant electronics and stops internal materials from leaking out.
- **HTTP 400:** A web server status code indicating that the client sent an invalid or malformed request.
- **ISO 17025:** The international standard certifying that a testing laboratory is technically competent and produces valid calibration and test data.
- **SHA-256:** A tamper-proof hash function that generates a 64-character fingerprint of a data record to detect later tampering.
- **SQLite:** A local relational database engine stored in a single file, used here to store verification runs and receipts.
- **Underwriting:** The process by which an insurer evaluates technical and clinical risk to decide whether to cover a trial and at what price.
