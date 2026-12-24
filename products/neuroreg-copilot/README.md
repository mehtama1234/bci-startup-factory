# NeuroReg Copilot (prototype) · A first look at an implant's software parts list, one line at a time

For regulatory and quality staff at implant companies. The FDA (US Food and Drug Administration) asks device makers for a full software parts list and a plan for known flaws. Source not checked here. This prototype gives

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python products/neuroreg-copilot/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/products/test_neuroreg-copilot_full_suite.py
```

## API Quickstart
- Health check: `GET /api/healthz`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/audit/bundle`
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
- Slide deck: `docs/decks/neuroreg-copilot.html`
- White paper: `docs/papers/neuroreg-copilot.html`
- Lean Canvas & investor brief: `docs/lean/neuroreg-copilot.html`
