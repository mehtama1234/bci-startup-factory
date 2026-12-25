# NeuroBaro Cardio — Baroreflex & Vagus Hemodynamic Safety Server

NeuroBaro Cardio screens pre-clinical carotid baroreflex and vagus nerve stimulator settings against systolic blood pressure drop and minimum heart rate safety limits. Each call to `POST /api/baro/verify` evaluates both autonomic modules fail-closed and stores a `SHA-256` verification receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroBaro Cardio

- **Input bounds:** `device_name` must be `1` to `120` non-empty characters (default `"BaroSync-CPG"`). `systolic_bp_drop_mmhg` (`0.0` to `300.0 mmHg`, default `18.0`) and `min_heart_rate_bpm` (`0.0` to `300.0 bpm`, default `56.0`) must be finite numbers; payloads over `2,000,000 bytes`, booleans, and non-finite JSON constants return HTTP `400`.
- **Systolic blood pressure drop ceiling:** `systolic_bp_drop_mmhg <= 35.0 mmHg`; higher values fail with `ORTHOSTATIC_SYNCOPE_RISK`.
- **Minimum heart rate floor:** `min_heart_rate_bpm >= 45.0 bpm`; lower values fail with `VAGAL_BRADYCARDIA_HALT`.
- **Six fixed reference checks evaluated alongside user inputs:** Systolic floor `>= 90 mmHg` (`104 mmHg` baseline), RSA timing error `<= 80 ms` (`28 ms`), arrhythmia pause interlock enabled, cuff-to-nerve diameter ratio `1.15` to `1.60` (`1.29x`), C-fiber pain spillover `<= 15%` (`6.5%`), and duty cycle `<= 35%` (`10%`).
- **Combined gate (`cardio_safe`):** Returns `true` only when both `baroreflex["passed"]` and `vagus["passed"]` are true and both primary numeric limits hold.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8331; override with PORT)
python products/neurobaro-cardio/server.py

# Build and run with Docker from the repository root
docker build -f products/neurobaro-cardio/Dockerfile -t neurobaro-cardio .
docker run --rm -p 8331:8331 neurobaro-cardio

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurobaro-cardio_full_suite.py
```

## Fetch a JWT token and call the primary verification endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8331/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"cardio_lab","actor":"eng@neurobaro.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8331/api/baro/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"BaroSync-CPG","systolic_bp_drop_mmhg":18.0,"min_heart_rate_bpm":56.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8331"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "cardio_lab", "actor": "eng@neurobaro.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/baro/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"device_name": "BaroSync-CPG", "systolic_bp_drop_mmhg": 18.0,
                     "min_heart_rate_bpm": 56.0}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurobaro-cardio.md](../../content/startups/neurobaro-cardio.md)
- **Published artifacts:** [Deck](../../docs/decks/neurobaro-cardio.html) | [Paper](../../docs/papers/neurobaro-cardio.html) | [Lean Canvas](../../docs/lean/neurobaro-cardio.html) | [Research](../../docs/research/neurobaro-cardio.html)
