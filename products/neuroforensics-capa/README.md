# NeuroForensics CAPA (prototype) · the lab file and the field file of a returned brain implant, read as one case

For quality and regulatory staff at brain-computer interface (BCI) implant makers. Enter the lab file's test numbers for a removed implant and the field file's problem seen in patients. You get a plain answer with next s

## What This Tool Does
- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.
- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.
- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.

## Run Locally
```bash
python products/neuroforensics-capa/server.py
```

## Run Full 6-Part Verification Suite
```bash
python tests/products/test_neuroforensics-capa_full_suite.py
```

## API Quickstart
- Health check: `GET /api/healthz`
- OpenAPI 3.1 schema: `GET /openapi.json`
- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`
- Runtime metrics: `GET /metrics`
- Primary calculation endpoint: `POST /api/forensics/audit`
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
- Slide deck: `docs/decks/neuroforensics-capa.html`
- White paper: `docs/papers/neuroforensics-capa.html`
- Lean Canvas & investor brief: `docs/lean/neuroforensics-capa.html`
