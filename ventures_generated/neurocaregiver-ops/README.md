# NeuroCaregiver Ops (`neurocaregiver-ops`) — Studio Prototype

This folder holds the early SignalForge App Studio (`telemetry` template) prototype for NeuroCaregiver Ops. It lets home brain-computer interface (BCI) study coordinators paste a weekly caregiver CSV task list and check whether at least `85%` of tasks finished cleanly.

## What this caregiver task prototype tests and where it stops

- **Weekly completion math:** Reads a pasted task list containing a `status` column and marks rows with `fail`, `failed`, `missed`, `skipped`, `no`, `not done`, `error`, `rejected`, `denied`, or a blank cell as not done.
- **Starting threshold:** Flags the week as on track when `85%` or more of rows succeed. The `85%` mark is an initial studio estimate, not a validated clinical standard.
- **Unbuilt features:** Caregiver burnout scoring, live billing checkout, and clinical alert escalations are not built here. Displayed prices (Pro `$599/month`, Enterprise `$2,299/month`) are placeholder examples only.

## Safety boundaries, proxy isolation, and non-clinical limits

- **Not a medical device:** This prototype is an untested studio experiment with no clinical clearance and no active customers. Do not upload real patient names or protected health information.
- **Per-tab sandbox:** Each browser tab receives a random tenant ID with a `viewer` role so one tester cannot view another tester's workspace.
- **Proxy rule for pilots:** Shared runtime developer routes (`/portal`, `/docs`, `POST /mcp`) must stay blocked behind a reverse proxy. Only expose `/`, `/landing`, `/deck`, `/whitepaper`, `/ui/*`, and `/api/*` to pilot users.

## Run the prototype locally on port 8400 or a custom port

```bash
python app.py            # Default port 8400; override with PORT=9041 python app.py
# App: http://127.0.0.1:8400/   Overview: /landing   Deck: /deck   Notes: /whitepaper
```

## Bridge to the promoted production server and startup writeup

The hardened production service promotes this check to `POST /api/neurocaregiver-ops/verify` on port `8341` with JWT authentication, strict `0–100,000` row-count conservation (`passed_rows + blocked_rows + unclear_rows == total_rows`), zero tolerance for unclear rows, and thread-locked SQLite `SHA-256` receipts.

- **Promoted production server:** [products/neurocaregiver-ops/README.md](../../products/neurocaregiver-ops/README.md)
- **Canonical startup writeup:** [content/startups/neurocaregiver-ops.md](../../content/startups/neurocaregiver-ops.md)

## Plain definitions for every technical term in this prototype

- **BCI (Brain-Computer Interface):** Hardware and software that reads brain signals to control a computer or assistive tool.
- **CSV (Comma-Separated Values):** A plain-text table format where each line is one task row and columns are separated by commas.
- **JWT (JSON Web Token):** A signed short-lived access credential checked by the production server before running a verification request.
- **SHA-256 receipt:** A 64-character cryptographic digest of the verified counts that detects any later tampering with the stored record.
- **Reverse proxy:** A web gateway placed in front of the app that forwards approved user paths and blocks internal developer routes.
