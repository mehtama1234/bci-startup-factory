# NeuroECAP Spine — Closed-Loop SCS & Sacral S3 Timing Server

NeuroECAP Spine verifies closed-loop spinal cord stimulator amplifier blanking recovery, therapeutic evoked compound action potential (ECAP) window stability, and sacral S3 bladder inhibition latency. Every call to `POST /api/ecap/verify` validates all three timing parameters fail-closed and saves a `SHA-256` receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroECAP Spine

- **Input bounds:** `device_name` must be `1` to `80` non-empty characters (default `"Example-Stimulator-1"`). `blanking_recovery_us` (`0.0–2000.0 µs`, default `110.0`), `time_in_ecap_window_pct` (`0.0–100.0%`, default `94.2`), and `detrusor_inhibition_latency_ms` (`0.0–10000.0 ms`, default `180.0`) reject booleans, `NaN`, and `Infinity` with HTTP `400`.
- **Amplifier blanking recovery ceiling:** `blanking_recovery_us <= 150.0 µs` (`ARTIFACT_BLANKING_SLOW` on fail).
- **Therapeutic ECAP window stability floor:** `time_in_ecap_window_pct >= 90.0%` (`THERAPEUTIC_WINDOW_LOW` on fail).
- **Sacral S3 detrusor inhibition ceiling:** `detrusor_inhibition_latency_ms <= 500.0 ms` (`INHIBITION_TOO_SLOW` on fail).
- **Fixed reference rules evaluated alongside user inputs:** Postural overshoot `<= 12%`, DC charge imbalance `<= 1%`, lead impedance `250` to `3000 ohms`, IPG longevity `>= 10 years`, and symptom reduction `>= 50%`. `ecap_ready` is `true` only when both `ecap_scs["passed"]` and `sacral_bci["passed"]` pass.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8327; override with PORT)
python products/neuroecap-spine/server.py

# Build and run with Docker from the repository root
docker build -f products/neuroecap-spine/Dockerfile -t neuroecap-spine .
docker run --rm -p 8327:8327 neuroecap-spine

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neuroecap-spine_full_suite.py
```

## Fetch a JWT token and call the primary spinal/sacral endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8327/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"spine_fw","actor":"fw@neuroecap.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8327/api/ecap/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"SpineLoop-16","blanking_recovery_us":110.0,"time_in_ecap_window_pct":94.2,"detrusor_inhibition_latency_ms":180.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8327"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "spine_fw", "actor": "fw@neuroecap.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/ecap/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"device_name": "SpineLoop-16", "blanking_recovery_us": 110.0,
                     "time_in_ecap_window_pct": 94.2, "detrusor_inhibition_latency_ms": 180.0}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroecap-spine.md](../../content/startups/neuroecap-spine.md)
- **Published artifacts:** [Deck](../../docs/decks/neuroecap-spine.html) | [Paper](../../docs/papers/neuroecap-spine.html) | [Lean Canvas](../../docs/lean/neuroecap-spine.html) | [Research](../../docs/research/neuroecap-spine.html)
