# IDE-Pilot QMS · studio overview: each safety requirement, threaded to its test and sign-off

IDE-Pilot QMS is our untested idea, with a working name we made up. It is for the head of quality and regulatory work at a young brain-device company, getting ready for a first test in people.

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python apps/ide-pilot-qms/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/startups/test_ide-pilot-qms_full_suite.py
```

## API Quickstart
- Health check: `GET /health`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/physics/evaluate`
- Pilot request intake: `POST /api/leads`

```python
import json, urllib.request
req = urllib.request.Request("http://127.0.0.1:8000/health")
print(json.loads(urllib.request.urlopen(req).read().decode("utf-8")))
```

## Environment Variables
- `PORT` — HTTP port to listen on (optional; each service also has a default port).
- `SF_DATA_DIR` — Directory for SQLite databases and audit logs.
- `SF_RATE_LIMIT_PER_MIN` — Per-client rate limit per minute (default `600`).
- `JWT_SECRET` / `STRIPE_WEBHOOK_SECRET` — Production signing secrets.

## Related Material
- Slide deck: `docs/decks/ide-pilot-qms.html`
- White paper: `docs/papers/ide-pilot-qms.html`
- Lean Canvas & investor brief: `docs/lean/ide-pilot-qms.html`
