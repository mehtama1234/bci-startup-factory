# NeuroSterile Explant Check

NeuroSterile Explant Check verifies chain-of-custody handling logs and optional cold-chain transit bounds for surgically removed brain implants moving from the operating room to a failure-analysis laboratory. Any missing, failed, or unclear handling row or out-of-range transit measurement places the returned device on hold and records a SHA-256 run receipt.

## Verified pass and hold limits enforced by NeuroSterile Explant Check

- **Row-count integrity (`MAX_ROW_COUNT = 10,000,000`):** Rejects booleans, negative counts, non-integers, or payloads where `passed_rows + blocked_rows + unclear_rows > total_rows`.
- **Unaccounted-row fail-closed rule:** Computes `unaccounted = total_rows - (passed_rows + blocked_rows + unclear_rows)` and folds it into `unclear_rows` so omitted rows cannot pass.
- **Strict 100% clear-row pass gate:** Requires `total_rows > 0`, `blocked_rows == 0`, `unclear_rows == 0`, `passed_rows == total_rows`, and `cold_chain_ok == true`.
- **Cold-chain transit and temperature caps:** Optional `transit_hours` (`0.0` to `10,000.0`) must satisfy `<= 48.0` hours, and optional `peak_temp_c` (`-100.0` to `200.0`) must satisfy `<= 15.0 °C`.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8343, override with PORT)
python products/neuroexplant-chain/server.py

# Build and run with Docker
docker build -t neuroexplant-chain -f products/neuroexplant-chain/Dockerfile .
docker run -p 8343:8343 neuroexplant-chain

# Run the full 6-dimension QA suite
python tests/products/test_neuroexplant-chain_full_suite.py
```

## Fetch a JWT token and verify an explant custody log

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8343/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"qa@neuroexplant.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8343/api/neuroexplant-chain/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"total_rows":12,"passed_rows":12,"blocked_rows":0,"unclear_rows":0,"transit_hours":24.5,"peak_temp_c":8.2}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8343"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "qa@neuroexplant.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"total_rows": 12, "passed_rows": 12, "blocked_rows": 0, "unclear_rows": 0, "transit_hours": 24.5, "peak_temp_c": 8.2}
res = urllib.request.Request(f"{base}/api/neuroexplant-chain/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["passed"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroexplant-chain.md) | [Deck](../../docs/decks/neuroexplant-chain.html) | [Paper](../../docs/papers/neuroexplant-chain.html) | [Lean canvas](../../docs/lean/neuroexplant-chain.html) | [Research brief](../../docs/research/neuroexplant-chain.html).
