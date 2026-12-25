# Fleet Hub — Multi-Service Portfolio ARR & Readiness Server

Fleet Hub tracks production readiness, portfolio annual recurring revenue (ARR), gross profit, and implied valuation across a 45-service neurotechnology software fleet. Every call to `POST /api/fleet/simulate-arr` validates customer counts, gross margin, and valuation multiples fail-closed, stores the run in SQLite, and returns a `SHA-256` receipt.

## Exact pass/hold limits and input bounds enforced by Fleet Hub

- **Request body ceiling:** Rejects payloads over `1,048,576 bytes` (`1 MB`) with HTTP `413` (`payload_too_large`), and rejects non-object JSON or non-finite tokens (`NaN`, `Infinity`) with HTTP `400`.
- **Paying accounts per product:** `pro_customers_per_product` (default `8`) and `ent_customers_per_product` (default `2`) must be finite non-negative integers from `0` to `100,000`.
- **Gross margin and valuation multiple:** `gross_margin_pct` (default `84.0`) must be within `0.0` to `100.0`; `arr_multiple` (default `10.0`) must be within `0.1` to `100.0`.
- **Portfolio readiness gate (`fleet_ready`):** Returns `true` only when active catalog size `len(items) >= 40`, `arr_total_usd > 0.0`, and `gross_profit_arr_usd > 0.0`.
- **Companion fleet routes:** `GET /api/fleet/catalog` lists all active services and pricing; `GET /api/fleet/ops-audit` returns live deployment readiness across the fleet.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8300; override with PORT)
python products/fleet-hub/server.py

# Build and run with Docker from the repository root
docker build -f products/fleet-hub/Dockerfile -t fleet-hub .
docker run --rm -p 8300:8300 fleet-hub

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_fleet-hub_full_suite.py
```

## Fetch a JWT token and call the primary simulation endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8300/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"holdings_ops","actor":"cfo@neuroforge.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8300/api/fleet/simulate-arr \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"pro_customers_per_product":8,"ent_customers_per_product":2,"gross_margin_pct":84.0,"arr_multiple":10.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8300"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "holdings_ops", "actor": "cfo@neuroforge.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

sim_req = urllib.request.Request(f"{base}/api/fleet/simulate-arr", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"pro_customers_per_product": 8, "ent_customers_per_product": 2,
                     "gross_margin_pct": 84.0, "arr_multiple": 10.0}).encode())
print(json.loads(urllib.request.urlopen(sim_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/fleet-hub.md](../../content/startups/fleet-hub.md)
- **Published artifacts:** [Deck](../../docs/decks/fleet-hub.html) | [Paper](../../docs/papers/fleet-hub.html) | [Lean Canvas](../../docs/lean/fleet-hub.html) | [Research](../../docs/research/fleet-hub.html)
