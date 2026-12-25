# NeuroInsure Risk Desk

NeuroInsure Risk Desk verifies pre-clinical bench-test log counts for implantable brain devices against a fixed 90.0% pass line and blocks underwriting sign-off whenever any row is blank or unclear. Every valid check executes inside a thread-locked SQLite transaction and returns a SHA-256 audit receipt.

## Verified pass and hold limits enforced by NeuroInsure Risk Desk

- **Exact row conservation (`0` to `1,000,000`):** Requires `passed_rows + blocked_rows + unclear_rows == total_rows`; any mismatch, boolean, or non-integer returns HTTP `400` (`row_counts_mismatch_total`).
- **Non-empty log rule:** Requires `total_rows > 0`; empty logs never pass.
- **Exact 90.0% pass threshold:** Evaluated by cross-multiplication (`passed_rows * 100.0 >= total_rows * 90.0`) so floating-point rounding cannot push a log above `90.0%`.
- **Zero-unclear-rows rule:** Requires `unclear_rows == 0` for `passed` to be `true`; even a single blank or ambiguous row holds the run regardless of pass percentage.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8344, override with PORT)
python products/neuroinsure-risk/server.py

# Build and run with Docker
docker build -t neuroinsure-risk -f products/neuroinsure-risk/Dockerfile .
docker run -p 8344:8344 neuroinsure-risk

# Run the full 6-dimension QA suite
python tests/products/test_neuroinsure-risk_full_suite.py
```

## Fetch a JWT token and verify bench-test row counts

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8344/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"uw@neuroinsure.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8344/api/neuroinsure-risk/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"total_rows":20,"passed_rows":19,"blocked_rows":1,"unclear_rows":0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8344"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "uw@neuroinsure.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"total_rows": 20, "passed_rows": 19, "blocked_rows": 1, "unclear_rows": 0}
res = urllib.request.Request(f"{base}/api/neuroinsure-risk/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["passed"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroinsure-risk.md) | [Deck](../../docs/decks/neuroinsure-risk.html) | [Paper](../../docs/papers/neuroinsure-risk.html) | [Lean canvas](../../docs/lean/neuroinsure-risk.html) | [Research brief](../../docs/research/neuroinsure-risk.html).
