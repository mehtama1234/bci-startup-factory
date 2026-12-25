# NeuroData Co-Op

> **Summary:** A strict release gate for brain-recording datasets that stops an entire batch from leaving the hospital if even one donor's consent is denied, withdrawn, blank, or unclear.

## 1. Once a single unconsented brain recording leaves a hospital and trains an outside AI model, no one can ever recall or erase it

- **Why 1 — Why does one bad consent row force a medical biobank to halt an entire brain-recording release?** Hospitals share bundled scalp EEG and implanted brain recordings with outside research labs. If even one donor withdrew permission or refused outside sharing and their file slips into the outgoing bundle, that person's brain data has been exposed without legal or ethical consent.
- **Why 2 — Why do unconsented donor rows slip through ordinary data export scripts?** Routine export scripts usually look only for obvious refusal words like "fail" or "denied." When a nurse types "withdrawn", "pending", or "expired", leaves a cell blank, or puts a comma inside a note that shifts spreadsheet columns, simple filters fail to block the row and let it pass.
- **Why 3 — Why is leaking a brain recording much harder to undo than an ordinary database mistake?** Once outside researchers download a neural dataset or use it to train an AI model, the hospital cannot pull back every copy or erase the patterns absorbed into the model's weights. Under federal HIPAA privacy rules and hospital IRB agreements, a single unconsented release triggers formal breach reports, audits, and freezes on multi-hospital research.
- **Why 4 — Why do biobanks also check group size even after removing patient names?** Stripping names does not guarantee anonymity if a rare mix of age range, diagnosis, and hospital site points to only one person. Keeping every donor inside a group of at least 10 matching people makes it much harder for an outsider to single out an individual.
- **Why 5 — Why does NeuroData Co-Op require 100% clearly approved rows before releasing any batch?** Requiring every row to be accounted for—and halting the entire batch whenever even one row is blocked or unclear—forces coordinators to check signed consent forms before any file leaves the hospital.

## 2. Four strict consent-counting rules hold an entire brain-data release until 100% of donor rows are verified clear

- **100% clear-row release rule:** A dataset batch passes only when total rows are greater than zero, blocked rows equal zero, unclear rows equal zero, and 100% of rows are explicitly marked clear.
- **Exact row-count balance:** Clear, blocked, and unclear row counts must be whole numbers up to 10,000,000 that add up exactly to the total number of rows in the batch. Any mismatch or broken number halts the check.
- **Strict status-word rules:** Only explicit approval words (pass, passed, ok, or done) count as clear. Explicit refusal words (fail, error, rejected, or denied) count as blocked. Every other value—including withdrawn, pending, blank cells, or misaligned columns—counts as unclear and holds the whole batch.
- **Group-size privacy planning guide:** A companion planning check shows an example minimum privacy floor of at least 10 matching donors per group (k-anonymity of 10 or higher) and 0 revoked records, though this group-size check is not yet enforced automatically on raw files.

## 3. Hospital teams still filter brain-data exports by hand today, yet privacy officers require signed forms and file-header scrubbing

Many hospital data managers still filter brain-recording spreadsheets manually before uploading cohorts to outside partners, which breaks silently when status labels vary across sites or when a donor withdraws consent between exports. Because NeuroData Co-Op only inspects status-word counts in a CSV table and does not open raw EEG files, check written signatures, or read consent expiration dates, it is a pre-export check rather than legal clearance. Before sharing brain recordings outside a hospital, privacy officers, HIPAA compliance teams, and IRBs still require signed consent forms, executed Data Use Agreements, automated scrubbing of patient details hidden inside recording file headers, and formal re-identification risk reviews.

## Plain Definitions for Every Term Used in This Writeup

- **AI (Artificial Intelligence):** Software models that learn patterns from large collections of data, such as brain recordings.
- **CSV (Comma-Separated Values):** A plain-text table format where each line is one row and commas separate columns.
- **DUA (Data Use Agreement):** A legally binding contract between a hospital and an outside research group spelling out how shared patient data may be used and protected.
- **EEG (Electroencephalography):** Recording electrical brain activity through sensors placed on the scalp.
- **HIPAA (Health Insurance Portability and Accountability Act):** The United States federal law setting privacy and security protections for medical records.
- **IRB (Institutional Review Board):** An independent ethics committee that oversees human medical research and approves how participant data may be shared.
- **k-Anonymity:** A privacy rule ensuring every person in a dataset shares the same age, site, and diagnosis traits with at least k minus 1 other people so no single donor stands out.
