# NeuroSleep

NeuroSleep evaluates hypoglossal nerve sleep-apnea stimulation results against clinical Sher AHI reduction criteria and checks REM-sleep staging accuracy alongside sleep-architecture and thermal guardrails. Each call to `POST /api/sleep/verify` validates `device_name` and three numeric inputs fail-closed, sets `sleep_ready` to `true` only when both gates pass, and logs a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Apnea Efficacy and REM Staging

- **Hypoglossal nerve apnea check (`verify_hypoglossal_apnea_stim`):** Validates `baseline_ahi` (`1.0` to `150.0` events/hr, default `34.0`) and `treated_ahi` (`0.0` to `150.0`, default `9.5`), computing `ahi_reduction_pct = 100 * (baseline_ahi - treated_ahi) / baseline_ahi`. Passes only when `ahi_reduction_pct >= 50.0%` AND `treated_ahi < 20.0` events/hr (strict inequality).
- **REM sleep staging check (`verify_rem_sleep_bci_protocol`):** Validates `rem_classifier_f1` (`0.0` to `1.0`, default `0.88`) and requires `rem_classifier_f1 >= 0.80`.
- **Fixed-sample safety rows returned per run:** Inspiratory breath-trigger latency `<= 120` ms, tongue-nerve duty cycle `<= 55%` (sample `38%`), submental tissue warming `<= 2.0 °C`, REM architecture preserved `>= 85%`, and active tachycardia and parasomnia abort interlocks.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8322)
python products/neurosleep-dream/server.py

# Build and run with Docker from repository root
docker build -f products/neurosleep-dream/Dockerfile -t neurosleep-dream .
docker run --rm -p 8322:8322 neurosleep-dream

# Run the 6-dimension QA verification suite
python tests/products/test_neurosleep-dream_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8322/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"sleep_lab","actor":"qa@sleep.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8322/api/sleep/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"BreatheSync-XII","baseline_ahi":34.0,"treated_ahi":9.5,"rem_classifier_f1":0.88}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8322"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "sleep_lab", "actor": "qa@sleep.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"device_name": "BreatheSync-XII", "baseline_ahi": 34.0, "treated_ahi": 9.5, "rem_classifier_f1": 0.88}
req = urllib.request.Request(f"{base}/api/sleep/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["sleep_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurosleep-dream.md](../../content/startups/neurosleep-dream.md)
- **Collateral:** [Deck](../../docs/decks/neurosleep-dream.html) | [Paper](../../docs/papers/neurosleep-dream.html) | [Lean Canvas](../../docs/lean/neurosleep-dream.html) | [Research Notes](../../docs/research/neurosleep-dream.html)
