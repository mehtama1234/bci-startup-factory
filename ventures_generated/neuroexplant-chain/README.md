# NeuroSterile Explant Check (`neuroexplant-chain`) — Studio Prototype

This folder holds the early studio prototype for NeuroSterile Explant Check. It tests a simple chain-of-custody gate for quality teams at brain-implant manufacturers receiving surgically removed (explanted) hardware back from operating rooms for failure analysis.

## What this implant-return prototype checks and where it stops

- **Zero-defect handling gate:** Scans a pasted handling log and puts the returned implant on hold whenever any single step fails.
- **Omitted checks:** Timestamp ordering, transit duration limits, and cold-chain temperature bounds are not verified in this early prototype.
- **Commercial status:** This is an untested studio prototype with zero customers and no live billing integration.

## Regulatory boundaries, missing date checks, and data limits

- **Not FDA cleared or approved:** The prototype provides no regulatory clearance and must not be used to make live medical or quality-release decisions.
- **Not 21 CFR Part 11 compliant:** Output logs do not satisfy FDA electronic signature and audit-trail rules under 21 CFR Part 11.
- **Synthetic data only:** Do not enter real patient identifiers, serial numbers from active clinical trials, or protected hospital records. Developer routes (`/portal`, `/docs`, `POST /mcp`) are for local engineering use only.

## Run the prototype locally on port 8400 or a custom port

```bash
PORT=8400 python app.py
# App: http://127.0.0.1:8400/   Overview: /landing   Deck: /deck   Notes: /whitepaper
# Developer routes: /portal (console), /docs (OpenAPI 3.1), POST /mcp
```

## Bridge to the promoted production server and startup writeup

The promoted production service upgrades this prototype to `POST /api/neuroexplant-chain/verify` on port `8343` with JWT authentication, `0–10,000,000` row-count accounting (folding unaccounted rows into `unclear_rows`), strict `100%` clear-row release, optional cold-chain caps (`transit_hours <= 48.0` and `peak_temp_c <= 15.0 °C`), and SQLite `SHA-256` receipts.

- **Promoted production server:** [products/neuroexplant-chain/README.md](../../products/neuroexplant-chain/README.md)
- **Canonical startup writeup:** [content/startups/neuroexplant-chain.md](../../content/startups/neuroexplant-chain.md)

## Plain definitions for every technical term in this prototype

- **Explant:** An implanted medical device that has been surgically removed from a patient's body.
- **Chain of custody:** A chronological handling record proving who sealed, shipped, and received a returned device at every transfer step.
- **Cold-chain cap:** Upper limits on transit duration (`<= 48.0` hours) and shipping temperature (`<= 15.0 °C`) to preserve tissue and polymer integrity for laboratory inspection.
- **21 CFR Part 11:** The FDA regulation defining when electronic records and electronic signatures count as legally equivalent to paper signatures.
- **OpenAPI 3.1 / MCP:** Machine-readable specifications describing HTTP endpoints and agent tool interfaces for local developer testing.
