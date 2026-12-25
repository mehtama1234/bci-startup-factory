# NeuroData Co-Op (`neurodata-coop`) — Studio Prototype

This folder holds the early studio prototype for NeuroData Co-Op, a planned data cooperative for brain recordings. It tests the first operational gate: pasting a CSV consent log with a `status` column to verify whether any row blocks sharing a recording cohort.

## What this consent-log prototype checks and what remains unbuilt

- **Consent-blocking check:** Flags any row with status `fail`, `error`, `rejected`, or `denied` as blocking release. Because unrecognized status words (such as `withdrawn`) are not in the short block list, the interface warns testers about unknown labels before running.
- **Mandatory schema check:** Refuses any CSV lacking a `status` column with `missing_status_column` rather than reporting the batch as clear.
- **Unbuilt features:** Reading raw EEG files, de-identifying subject names, checking consent scope and expiration dates, and live payment processing are not implemented. Shown prices are placeholder examples with zero live sales.

## Fail-closed status rules, SHA-256 hashes, and privacy limits

- **Hash versus signature:** Each check computes a `SHA-256` fingerprint and exports a PDF report or ZIP bundle. That fingerprint detects file tampering, but it is a hash rather than a cryptographic digital signature.
- **Tab-scoped isolation:** Each browser session gets its own demo workspace so one tester cannot download another tester's exported report.
- **Legal boundary:** This prototype is an untested concept. It does not replace a HIPAA review, Institutional Review Board (IRB) approval, or a signed Data Use Agreement. Do not paste real donor records.

## Run the prototype locally on port 8400 or a custom port

```bash
PYTHONPATH=../.. python app.py   # Default port 8400; override with PORT=9042
# App: http://127.0.0.1:8400/   Overview: /landing   Deck: /deck   Notes: /whitepaper   API: /docs
```

## Bridge to the promoted production server and startup writeup

The promoted production service moves this check to `POST /api/neurodata-coop/verify` on port `8342` with JWT auth, `0–10,000,000` integer row-conservation checks, a strict `100.0%` zero-defect release gate (routing `withdrawn`, `pending`, and blanks to `unclear_rows` so they always hold release), and SQLite `SHA-256` receipts.

- **Promoted production server:** [products/neurodata-coop/README.md](../../products/neurodata-coop/README.md)
- **Canonical startup writeup:** [content/startups/neurodata-coop.md](../../content/startups/neurodata-coop.md)

## Plain definitions for every technical term in this prototype

- **EEG (Electroencephalography):** Recording electrical brain activity from sensors placed on the scalp.
- **HIPAA:** The United States federal law governing the privacy and security of identifiable medical records.
- **IRB (Institutional Review Board):** An independent ethics committee that reviews and approves human-subject research protocols.
- **SHA-256 fingerprint:** A deterministic 64-character checksum that changes completely if a single character in the report is altered.
- **Zero-defect release gate:** A rule requiring `100.0%` of rows to be explicitly cleared before a dataset batch can leave the organization.
