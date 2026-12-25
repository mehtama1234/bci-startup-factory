# NeuroCaregiver Ops — Weekly BCI Caregiver Task Verification Server

NeuroCaregiver Ops checks weekly home-use brain-computer interface caregiver CSV task counts against an 85% completion floor while holding any unknown status row for manual review. Every call to `POST /api/neurocaregiver-ops/verify` validates row conservation server-side, computes completion headroom, and stores a `SHA-256` receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroCaregiver Ops

- **Row count bounds:** `total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows` must be finite non-negative integers between `0` and `100,000` (`MAX_ROWS`). Booleans, nulls, decimals, and negative values return HTTP `400`.
- **Exact row conservation:** `passed_rows + blocked_rows + unclear_rows` must equal `total_rows`, or the request fails closed with `row_counts_must_sum_to_total`.
- **Completion threshold floor:** `pass_pct = round((passed_rows / total_rows) * 100.0, 1)` must be `>= 85.0%` (`PASS_THRESHOLD_PCT`); `required_rows = ceil(0.85 * total_rows)` and `headroom_rows = passed_rows - required_rows`.
- **Zero tolerance for unclear rows:** `passed` returns `true` only when `total_rows > 0`, `unclear_rows == 0`, and `pass_pct >= 85.0`. Even one unclear row holds the weekly check.
- **Browser status classification:** Done words (`done`, `pass`, `passed`, `ok`, `yes`, `complete`, `completed`) and not-done words (`fail`, `failed`, `error`, `rejected`, `denied`, `missed`, `skipped`, `no`, `not done`, blank) are separated from unknown strings (`unclear_rows`); task text stays in the browser.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8341; override with PORT)
python products/neurocaregiver-ops/server.py

# Build and run with Docker from the repository root
docker build -f products/neurocaregiver-ops/Dockerfile -t neurocaregiver-ops .
docker run --rm -p 8341:8341 neurocaregiver-ops

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurocaregiver-ops_full_suite.py
```

## Fetch a JWT token and call the primary weekly check endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8341/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"home_trial_01","actor":"coord@neurocare.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8341/api/neurocaregiver-ops/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"total_rows":20,"passed_rows":18,"blocked_rows":2,"unclear_rows":0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8341"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "home_trial_01", "actor": "coord@neurocare.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/neurocaregiver-ops/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"total_rows": 20, "passed_rows": 18, "blocked_rows": 2, "unclear_rows": 0}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurocaregiver-ops.md](../../content/startups/neurocaregiver-ops.md)
- **Published artifacts:** [Deck](../../docs/decks/neurocaregiver-ops.html) | [Paper](../../docs/papers/neurocaregiver-ops.html) | [Lean Canvas](../../docs/lean/neurocaregiver-ops.html) | [Research](../../docs/research/neurocaregiver-ops.html)
