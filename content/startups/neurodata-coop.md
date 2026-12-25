# NeuroData Co-Op

> **Category:** Clinical & Operations Software
> **Summary:** Hard-stop consent-log verification gate that holds an entire neural recording dataset release whenever even one donor row is denied, withdrawn, blank, or ambiguous.
> **Primary API Endpoint:** `POST /api/neurodata-coop/verify`
> **Live Path:** `/p/neurodata-coop/`

## 1. Step-by-step questions behind whole-batch holds for neural recording consent logs

- **Why 1 — Why does a single bad consent row force a research biobank to halt the entire brain-recording release?**
  Brain recordings such as electroencephalography (EEG) and implanted neural live readings are shared in bundled datasets across hospitals and machine-learning labs. If even one donor withdrew consent or refused secondary sharing and their file slips into a published release, that person's neural data has been disclosed without legal or ethical authorization.
- **Why 2 — Why do unauthorized rows slip through routine dataset exports?**
  Standard export scripts typically filter only for explicit rejection words such as `fail` or `denied`. When a clinical coordinator types `withdrawn`, `pending`, `expired`, or leaves a cell blank, or when a comma inside a quoted text field shifts columns during comma-separated value (CSV) parsing, naive filters treat the row as non-blocking and let it pass into the outgoing archive.
- **Why 3 — Why is an unauthorized neural recording harder to remediate than a standard database error?**
  Once a neural dataset is downloaded by external researchers or used to train a foundation model, the originating hospital cannot recall downstream copies or erase weights already trained on that donor's recordings. Under the Health Insurance Portability and Accountability Act (HIPAA) and institutional review board (IRB) protocols, a single unconsented release triggers breach reporting, audit holds, and suspension of multi-site data-sharing agreements.
- **Why 4 — Why do biobanks also need group-size checks alongside consent status?**
  Even when direct names are stripped, rare combinations of age band, diagnosis, and clinical site can isolate a single donor. If the smallest equivalence group (`k`) drops below a safe floor, an outsider can re-identify a participant from metadata alone.
- **Why 5 — Why does NeuroData Co-Op enforce a strict 100% clear-row gate with count reconciliation?**
  The server requires every row in the submitted batch to be accounted for (`passed_rows + blocked_rows + unclear_rows == total_rows`) and releases a `passed = true` verdict only when `total_rows > 0`, `blocked_rows == 0`, `unclear_rows == 0`, and `pass_pct >= 100.0`. Any mismatch or non-clear row forces a whole-batch hold until the coordinator removes or corrects those rows against signed consent forms.

## 2. Exact limits and pass/hold rules verified by NeuroData Co-Op

The browser screen parses the `status` column of a CSV consent log and classifies every row before posting counts to `POST /api/neurodata-coop/verify`. The server enforces strict integer and invariant checks:

- **Maximum batch size (`MAX_ROWS`):** Each count (`total_rows`, `passed_rows`, `blocked_rows`, `unclear_rows`) must be a non-negative integer between `0` and `10,000,000`. Booleans, floats, and out-of-range values return HTTP 400.
- **Exact row-count conservation:** `passed_rows + blocked_rows + unclear_rows` must equal `total_rows`, or the server rejects the request with `row_counts_mismatch`.
- **Recognized status words (case-insensitive):** Only `pass`, `passed`, `ok`, and `done` count as clear. The words `fail`, `error`, `rejected`, and `denied` count as blocked. Every other value—including `withdrawn`, `pending`, blank cells, or rows with commas inside quotes—is classified as `unclear_rows` and never treated as clear.
- **Release gate condition:** `passed` is `true` only when `total_rows > 0`, `blocked_rows == 0`, `unclear_rows == 0`, `passed_rows == total_rows`, and `pass_pct == 100.0%`.
- **Client-side k-anonymity planning sketch:** Displays an example minimum donor group size floor of `k >= 10` and `0` revoked records; this sketch is not yet enforced server-side.
- **Audit persistence:** Every valid check acquires a thread lock, stores the run in SQLite, and returns a `receipt_sha256` fingerprint.

## 3. Where current practice fails and what evidence reviewers require

Hospital data managers often rely on manual spreadsheet filtering before uploading neural cohorts to external repositories, which fails silently when status labels vary across sites or when a donor revokes consent between export runs. Because this prototype inspects only status-word counts and does not open raw EEG files, verify wet signatures, or read consent expiration dates, it is not a standalone legal clearance. Hospital privacy officers, HIPAA compliance teams, and IRBs still require signed informed consent forms, executed Data Use Agreements (DUAs), automated de-identification verification on the underlying signal headers, and formal re-identification risk assessments before external release.

## Plain Definitions for Every Term Used in This Writeup

- **CSV (Comma-Separated Values):** A plain-text table format in which each line is a record and commas separate the columns.
- **DUA (Data Use Agreement):** A legally binding contract between a data-holding institution and a recipient specifying how a shared dataset may be used and protected.
- **EEG (Electroencephalography):** Recording of electrical brain activity measured using sensors placed on the scalp.
- **Hard-stop gate:** A verification rule that blocks release by default whenever data is missing, malformed, or ambiguous, rather than letting unverified items through.
- **HIPAA (Health Insurance Portability and Accountability Act):** The United States federal law that sets privacy and security rules for protected health information.
- **IRB (Institutional Review Board):** An ethics committee that oversees human-subjects research and approves how participant data may be collected and shared.
- **k-Anonymity:** A privacy measure stating that every individual in a dataset shares the same identifying attributes with at least `k - 1` other people in the same group.
- **Re-identification:** Matching an anonymized record back to a specific person using remaining demographic or clinical clues.
- **SHA-256 receipt:** A 64-character tamper-proof hash generated from the verified counts and verdict to detect later tampering with the stored record.
- **SQLite:** A lightweight file-based relational database used by the server to store project runs and usage records.
