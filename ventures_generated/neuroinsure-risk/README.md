# NeuroInsure Risk Desk (`neuroinsure-risk`) — Studio Prototype

This folder holds the early SignalForge App Studio (`finance` template) prototype for NeuroInsure Risk Desk. It checks a pasted pre-clinical brain-implant bench-test CSV log and reports whether at least `90%` of recorded bench tests passed.

## What this bench-test underwriting prototype checks and excludes

- **Pass-rate check:** Counts passing versus failing rows in a pasted CSV bench-test log against a fixed `90%` pass threshold.
- **Scope boundary:** The prototype only counts rows. It does not inspect raw waveforms, evaluate fatigue life physics, compute actuarial loss ratios, or issue coverage terms.
- **Commercial status:** Untested studio idea with no live underwriters, no active customers, and no checkout flow.

## Studio threshold limits and non-insurance compliance boundaries

- **Example pass line:** The `90%` threshold is a studio placeholder, not an FDA safety standard or an approved insurance underwriting guideline.
- **No insurance advice:** Output from this tool does not constitute an insurance quote, policy binder, actuarial opinion, or legal advice.
- **Data hygiene:** Use synthetic bench-test CSVs only. Keep developer routes (`/portal`, `/docs`, `POST /mcp`) restricted to local testing rather than external pilot links.

## Run the prototype locally on port 8400 or a custom port

```bash
python app.py            # Default port 8400; override with PORT=9044 python app.py
# Tool: http://127.0.0.1:8400/   Overview: /landing   Slides: /deck   Paper: /whitepaper
# Developer routes: /portal (console), /docs (OpenAPI 3.1), POST /mcp
```

## Bridge to the promoted production server and startup writeup

The promoted production service moves this check to `POST /api/neuroinsure-risk/verify` on port `8344` with JWT auth, strict `0–1,000,000` row-count conservation (`passed_rows + blocked_rows + unclear_rows == total_rows`), exact cross-multiplied `90.0%` math (`passed_rows * 100.0 >= total_rows * 90.0`) to eliminate floating-point rounding drift, zero tolerance for unclear rows, and SQLite `SHA-256` receipts.

- **Promoted production server:** [products/neuroinsure-risk/README.md](../../products/neuroinsure-risk/README.md)
- **Canonical startup writeup:** [content/startups/neuroinsure-risk.md](../../content/startups/neuroinsure-risk.md)

## Plain definitions for every technical term in this prototype

- **Pre-clinical bench test:** Laboratory testing of implant hardware in saline tanks or electrical test rigs before any human trial begins.
- **Underwriting:** The insurance process of evaluating technical failure risk before deciding whether to offer coverage and at what price.
- **Row-count conservation:** Checking that passed, blocked, and unclear counts sum exactly to `total_rows` so omitted rows cannot hide failures.
- **Cross-multiplied threshold math:** Comparing `passed_rows * 100` against `total_rows * 90` directly so binary decimal rounding never promotes `89.99%` to `90.0%`.
- **SQLite `SHA-256` receipt:** A locally stored database entry pairing each verified count payload with its tamper-evident 64-character hash.
