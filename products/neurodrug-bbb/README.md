# NeuroDrug BBB (prototype) · Check a planned ultrasound brain drug-delivery session

The first user is not chosen yet. This screen is written for one candidate: a trial coordinator or research nurse checking a focused-ultrasound plan before the session. You use the reading from a short low-power trial ru

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python products/neurodrug-bbb/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/products/test_neurodrug-bbb_full_suite.py
```

## API Quickstart
- Health check: `GET /api/healthz`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/bbb/verify`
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
- Slide deck: `docs/decks/neurodrug-bbb.html`
- White paper: `docs/papers/neurodrug-bbb.html`
- Lean Canvas & investor brief: `docs/lean/neurodrug-bbb.html`
