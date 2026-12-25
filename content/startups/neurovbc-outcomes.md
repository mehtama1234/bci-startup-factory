# NeuroVBC Outcomes

> **Category:** Clinical & Operations Software
> **Summary:** Audits batches of neuro-rehabilitation milestone records hard-stop against an 85.0% value-based care attainment line, blocking verdicts whenever rows are unclear, blank, or unaccounted for.
> **Primary API Endpoint:** `POST /api/neurovbc-outcomes/verify`
> **Live Path:** `/p/neurovbc-outcomes/`

## 1. Step-by-step questions analysis of why value-based care contracts for brain implants break down during outcomes audits

- **Why 1 — Why do health insurers demand outcomes-based contracts for high-cost brain implants?** Implantable neurotechnology carries upfront hardware and surgical costs often exceeding $60,000 to $120,000 per patient, so payers increasingly tie full reimbursement or clawback rebates to documented functional recovery milestones at 60, 90, and 365 days.
- **Why 2 — Why do manual clinic milestone tallies trigger payer disputes and delayed payments?** Clinics frequently export rehabilitation logs containing ambiguous status entries such as `pending`, blank cells, or missing rows; when spreadsheets silently ignore blanks or treat pending entries as passed, the reported attainment percentage is inflated and fails payer audit.
- **Why 3 — Why does floating-point rounding near a contract threshold create financial disputes?** Under an 85.0% value-based care line, a batch where 16 of 19 rows pass equals 84.21%, whereas rounding shortcuts or inconsistent denominator rules can shift a cohort across the clawback boundary and trigger tens of thousands of dollars in contested rebates.
- **Why 4 — Why must every row be accounted for before issuing a pass verdict?** If a batch reports 20 total milestone checks but only accounts for 17 passed and 2 failed, the missing row could conceal a dropped patient or device non-use event; accepting an incomplete denominator invalidates the entire cohort audit.
- **Why 5 — How does NeuroVBC Outcomes enforce unambiguous contract math?** It requires exact integer accounting (`passed_rows + blocked_rows + unclear_rows == total_rows`), blocks passing whenever any row is unclear (`unclear_rows > 0`), evaluates exact cross-multiplied threshold math (`passed_rows × 100.0 >= 85.0 × total_rows`), and saves every check with a SHA-256 receipt.

## 2. Exact limits and pass/hold rules verified by NeuroVBC Outcomes

- **Strict integer and range validation (`POST /api/neurovbc-outcomes/verify`):** Accepts a JSON object with four non-negative integers: `total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows`, each bounded between `0` and `1,000,000` (`MAX_ROWS_LIMIT`). Booleans, nulls, strings, fractional floats, or non-finite values fail closed with HTTP 400.
- **Zero-leakage row accounting:** The server computes `accounted = passed_rows + blocked_rows + unclear_rows`. If `accounted > total_rows`, it returns HTTP 400 (`row_counts_exceed_total`). If `total_rows − accounted > 0`, it returns HTTP 400 (`unaccounted_rows`). An empty batch (`total_rows == 0`) always returns `passed = false` and `pass_pct = 0.0`.
- **Exact 85.0% attainment gate (`PASS_THRESHOLD_PCT = 85.0`):** Displays `pass_pct = round((passed_rows / total_rows) × 100.0, 1)`, but evaluates the pass condition using exact cross-multiplication: `(passed_rows × 100.0) >= (85.0 × total_rows)`. A batch passes only when `total_rows > 0`, `unclear_rows == 0`, `unaccounted == 0`, and the exact 85.0% threshold is met.
- **CSV status-word taxonomy in the browser check screen:** Requires a `status` header column and uniform column counts on every row. Only `pass`, `passed`, `done`, and `ok` count as passed; only `fail`, `error`, `rejected`, and `denied` count as blocked; every other label or blank cell is classified as unclear and halts a passing verdict until resolved.
- **Thread-safe receipt logging:** Every verified request writes under a re-entrant lock (`_STORE_LOCK`) to SQLite and returns `project_id`, `run_id`, and a 64-character `receipt_sha256` alongside all row counts and `threshold_pct`.

## 3. Where current practice fails and what evidence reviewers require

- **Unresolved ambiguity between counting rows and adjudicating patient outcomes:** In real neuro-rehabilitation programs, a single patient often generates multiple milestone rows (typing speed, home setup time, daily use hours, 90-day retention). Counting raw rows without clinician-verified patient-level deduplication can over-weight patients who complete easy early milestones while missing long-term non-responders.
- **Required real-world evidence beyond this prototype:** NeuroVBC Outcomes is an operational tally checker using a fixed 85.0% example line and an unlinked $120,000 example clawback calculator; it does not verify clinical improvement or settle real claims. Payers and health systems still require signed clinician outcome attestations, Electronic Health Record (EHR) source verification, HIPAA-compliant audit logging, and executed value-based purchasing contracts defining exact rebate triggers.

## Plain Definitions for Every Term Used in This Writeup

- **Clawback:** A contract provision requiring a device manufacturer or provider to refund part of a payment to an insurer when patient outcomes fall below an agreed target.
- **CSV:** Comma-Separated Values — a plain-text table format with one record per line and columns separated by commas.
- **EHR:** Electronic Health Record — the official digital medical chart maintained by a hospital or clinic for each patient.
- **Hard-Stop:** A software safety rule where any missing, invalid, or ambiguous input automatically produces a hold or error rather than silently passing.
- **HIPAA:** Health Insurance Portability and Accountability Act — the U.S. federal law governing privacy and security of patient medical records.
- **Neuro-Rehabilitation:** Structured clinical therapy helping patients recover movement, speech, or daily independence after a brain or nerve injury.
- **SHA-256:** A 64-character mathematical fingerprint computed from a verification result so any later edit to the numbers is immediately detectable.
- **VBC:** Value-Based Care — a healthcare payment model in which part or all of reimbursement depends on patients reaching measurable clinical goals rather than volume of procedures.
