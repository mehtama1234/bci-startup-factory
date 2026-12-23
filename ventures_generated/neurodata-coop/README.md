# NeuroData Co-Op (`neurodata-coop`) — prototype

A planned data co-op for brain recordings. The first piece is a consent log check: paste a CSV list of recordings with a `status` column, and the tool says if any row blocks sharing. This is an untested studio idea. It has no customers, sales or revenue.

## Run locally
```bash
PYTHONPATH=../.. python app.py          # port 8400; set PORT=9042 to change it
# Open http://127.0.0.1:8400/ (the check), /landing, /deck, /whitepaper, /docs (API format)
```

## What the check does
- Rows with status `fail`, `error`, `rejected` or `denied` block sharing. Anything else counts as clear, so the page warns about status words it does not know (such as `withdrawn`) before the run.
- A list with no `status` column is refused (`missing_status_column`), never reported as clear.
- Each run gets a fingerprint (SHA-256 hash) and can be downloaded as a PDF report or ZIP bundle. The fingerprint is a hash, not a digital signature.
- Each browser gets its own demo workspace, so one tester cannot download another tester's report.

## Not built yet
Reading EEG files, removing names, consent scope and expiry checks, payments (prices shown are example prices, not live). It does not replace a HIPAA review, IRB approval or a data use agreement.
