# NeuroData Co-Op — Fail-Closed Neural Consent Log Gate Server

NeuroData Co-Op verifies donor consent counts before a neural recording cohort is released, holding the entire batch whenever even one row is blocked, withdrawn, blank, or ambiguous. Every call to `POST /api/neurodata-coop/verify` enforces strict integer conservation under a thread lock and records a `SHA-256` receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroData Co-Op

- **Batch count bounds:** `total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows` must be native non-negative integers between `0` and `10,000,000` (`MAX_ROWS`). Booleans, floats, and out-of-range values return HTTP `400`.
- **Row-count conservation:** `passed_rows + blocked_rows + unclear_rows` must equal `total_rows`; any mismatch fails closed with `row_counts_mismatch`.
- **Zero-defect 100% release gate (`passed`):** Returns `true` only when `total_rows > 0`, `blocked_rows == 0`, `unclear_rows == 0`, `passed_rows == total_rows`, and `pass_pct == 100.0`.
- **Status-word classification in the browser parser:** Clear words are `pass`, `passed`, `ok`, and `done`; blocked words are `fail`, `error`, `rejected`, and `denied`; every other string (including `withdrawn`, `pending`, or blanks) is routed to `unclear_rows` and holds release.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8342; override with PORT)
python products/neurodata-coop/server.py

# Build and run with Docker from the repository root
docker build -f products/neurodata-coop/Dockerfile -t neurodata-coop .
docker run --rm -p 8342:8342 neurodata-coop

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurodata-coop_full_suite.py
```

## Fetch a JWT token and call the primary consent-gate endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8342/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"biobank_east","actor":"dpo@neurodata.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8342/api/neurodata-coop/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"total_rows":120,"passed_rows":120,"blocked_rows":0,"unclear_rows":0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8342"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "biobank_east", "actor": "dpo@neurodata.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/neurodata-coop/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"total_rows": 120, "passed_rows": 120, "blocked_rows": 0, "unclear_rows": 0}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurodata-coop.md](../../content/startups/neurodata-coop.md)
- **Published artifacts:** [Deck](../../docs/decks/neurodata-coop.html) | [Paper](../../docs/papers/neurodata-coop.html) | [Lean Canvas](../../docs/lean/neurodata-coop.html) | [Research](../../docs/research/neurodata-coop.html)
