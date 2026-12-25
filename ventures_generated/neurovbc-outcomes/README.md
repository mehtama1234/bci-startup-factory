# NeuroVBC Outcomes (`neurovbc-outcomes`) — Studio Prototype

This folder holds the early SignalForge App Studio (`finance` template) prototype for NeuroVBC Outcomes. It checks whether a pasted batch of neuro-rehabilitation milestone records meets an `85%` pass rate for a value-based care payer contract.

## What this milestone-accounting prototype checks and excludes

- **Batch attainment check:** Reads a CSV whose first line includes a `status` column and verifies whether at least `85%` of rows pass.
- **Status parsing in the prototype:** Counts `fail`, `error`, `rejected`, and `denied` as failed; any other string, including a blank cell, counts as passed in this prototype, so the UI warns testers about blank statuses before running.
- **Unbuilt features:** Clinical outcome adjudication, payer claim settlement, EHR integration, and live checkout are not built. Displayed pricing is an example placeholder only.

## CSV status rules, data privacy limits, and non-billing scope

- **Not a clinical or billing engine:** This prototype only counts CSV rows. It does not judge patient recovery or authorize healthcare reimbursement.
- **No real patient data:** Do not upload real patient records or protected health information. Use synthetic milestone CSVs for local testing.
- **Developer routes:** Local engineering endpoints (`/portal`, `/docs`, `POST /mcp`) are served by the shared runtime and should not be exposed to external users.

## Run the prototype locally on port 8400 or a custom port

```bash
python app.py            # Default port 8400; override with PORT=9045 python app.py
# App: http://127.0.0.1:8400/   Dev console: /portal   API docs: /docs   MCP: POST /mcp
```

## Bridge to the promoted production server and startup writeup

The promoted production service upgrades this prototype to `POST /api/neurovbc-outcomes/verify` on port `8345` with JWT auth, strict `0–1,000,000` integer row accounting (`row_counts_exceed_total` and `unaccounted_rows` fail closed), exact cross-multiplied `85.0%` attainment math (`passed_rows * 100.0 >= 85.0 * total_rows`), zero tolerance for blank or unclear rows (`unclear_rows == 0`), and SQLite `SHA-256` receipts.

- **Promoted production server:** [products/neurovbc-outcomes/README.md](../../products/neurovbc-outcomes/README.md)
- **Canonical startup writeup:** [content/startups/neurovbc-outcomes.md](../../content/startups/neurovbc-outcomes.md)

## Plain definitions for every technical term in this prototype

- **Value-based care (VBC):** A healthcare payment contract where insurers tie reimbursement to verified patient recovery milestones rather than individual procedures.
- **Attainment threshold (`85.0%`):** The minimum share of milestone rows that must pass for a rehabilitation batch to qualify under the contract rule.
- **EHR (Electronic Health Record):** The digital medical chart system used by hospitals and clinics to store patient histories.
- **Fail-closed accounting:** Rejecting any batch with missing, negative, blank, or unaccounted rows instead of silently counting them as passed.
- **JWT (JSON Web Token):** A signed authorization header required by the promoted production API before recording a verification receipt.
