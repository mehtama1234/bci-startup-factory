# NeuroRedTeam Security Desk: the attack wall (prototype, 8 fixed attacks on the NeuroForge OS safety checks)

Answer 3 yes/no questions, then press one button to run the 8 fixed attacks against the NeuroForge OS safety checks, not your device. You get the attack results and a checklist of gaps.

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python products/neuroredteam-sec/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/products/test_neuroredteam-sec_full_suite.py
```

## API Quickstart
- Health check: `GET /api/healthz`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/redteam/run`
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
- Slide deck: `docs/decks/neuroredteam-sec.html`
- White paper: `docs/papers/neuroredteam-sec.html`
- Lean Canvas & investor brief: `docs/lean/neuroredteam-sec.html`
