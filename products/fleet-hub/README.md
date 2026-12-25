# NeuroForge Holdings · 20-Startup Production Neurotech SaaS Command Center

Zero-PyPI-dependency, multi-tenant, Stripe-ready neurotech SaaS fleet (40 core startups + 5 new 2026 SignalForge-generated pain-point ventures) with PBKDF2/JWT/X-API-Key auth, 21 CFR Part 11 SHA-256 receipts, PDF 1.4 &amp; ZIP dossiers.

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python products/fleet-hub/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/products/test_fleet-hub_full_suite.py
```

## API Quickstart
- Health check: `GET /api/healthz`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/fleet/simulate-arr`
- Pilot request intake: `POST /api/leads`

```python
import json, urllib.request
req = urllib.request.Request("http://127.0.0.1:8000/api/healthz")
print(json.loads(urllib.request.urlopen(req).read().decode("utf-8")))
```

## Environment Variables
- `PORT` — HTTP port to listen on (optional; each service also has a default port).
- `SF_DATA_DIR` — Directory for SQLite databases and audit logs.
- `SF_RATE_LIMIT_PER_MIN` — Per-client rate limit per minute (default `600`).
- `JWT_SECRET` / `STRIPE_WEBHOOK_SECRET` — Production signing secrets.

## Related Material
- Slide deck: `docs/decks/fleet-hub.html`
- White paper: `docs/papers/fleet-hub.html`
- Lean Canvas & investor brief: `docs/lean/fleet-hub.html`
