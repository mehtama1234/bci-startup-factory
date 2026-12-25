# NeuroICU & Home Care Desk

NeuroICU & Home Care Desk evaluates rapid bedside EEG kits across three operational gates: intensive-care setup speed and silent-seizure detection, shift-long nurse cognitive workload, and home caregiver headset fitting. It validates all fields fail-closed (rejecting payloads over `1` MiB and non-finite JSON numbers) and writes a SHA-256 receipt in SQLite.

## Verified pass and hold limits enforced by NeuroICU & Home Care Desk

- **Bedside setup time:** `setup_to_signal_minutes <= 6.0` minutes (accepted input range `0.5` to `60.0` minutes).
- **Silent seizure sensitivity:** `ncse_sensitivity_pct >= 90.0%` detection of nonconvulsive status epilepticus (accepted input range `0.0` to `100.0`).
- **Staff cognitive workload:** `nasa_tlx_score_0_100 <= 65.0` on the 0–100 NASA Task Load Index scale (accepted input range `0.0` to `100.0`).
- **Home caregiver fitting time:** `caregiver_donning_minutes <= 5.0` minutes (accepted input range `0.5` to `60.0` minutes); `care_ready` returns `true` only when all three care environments and background defaults (false alarms `<= 0.5/hr`, nurse fit `>= 90%`, caregiver fit `>= 95%`, 30-day uptime `>= 97%`) pass together.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8318, override with PORT)
python products/neuroicu-critical/server.py

# Build and run with Docker
docker build -t neuroicu-critical -f products/neuroicu-critical/Dockerfile .
docker run -p 8318:8318 neuroicu-critical

# Run the full 6-dimension QA suite
python tests/products/test_neuroicu-critical_full_suite.py
```

## Fetch a JWT token and run a care-environment audit

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8318/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"icu@neuroicu.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8318/api/care/audit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"RapidEEG-ICU10","setup_to_signal_minutes":4.2,"ncse_sensitivity_pct":94.0,"nasa_tlx_score_0_100":42.0,"caregiver_donning_minutes":2.8}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8318"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "icu@neuroicu.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"device_name": "RapidEEG-ICU10", "setup_to_signal_minutes": 4.2, "ncse_sensitivity_pct": 94.0, "nasa_tlx_score_0_100": 42.0, "caregiver_donning_minutes": 2.8}
res = urllib.request.Request(f"{base}/api/care/audit", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["care_ready"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroicu-critical.md) | [Deck](../../docs/decks/neuroicu-critical.html) | [Paper](../../docs/papers/neuroicu-critical.html) | [Lean canvas](../../docs/lean/neuroicu-critical.html) | [Research brief](../../docs/research/neuroicu-critical.html).
