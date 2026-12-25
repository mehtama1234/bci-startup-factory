# NeuroOS Universal Interop Hub

NeuroOS Universal Interop Hub checks brain-computer interface OS bridges against strict timing ceilings for Lab Streaming Layer clock jitter and Human Interface Device input latency, alongside IEEE P2731 metadata, zero-trust raw-stream sandboxing, and offline local-inference fallback controls. Every valid run persists the result in SQLite with a SHA-256 receipt.

## Verified pass and hold limits enforced by NeuroOS Universal Interop Hub

- **Lab Streaming Layer clock jitter:** `lsl_clock_jitter_ms <= 1.0` ms across synchronized streams (accepted input range `0.0` to `10,000.0` ms).
- **HID input latency:** `hid_bridge_latency_ms <= 15.0` ms from decoded neural intent to OS cursor or switch action (accepted input range `0.0` to `100,000.0` ms).
- **Mandatory protocol and privacy controls:** Requires `ieee_p2731_compliant = true`, `raw_stream_sandbox_blocked = true` (third-party apps receive only intent tokens), and `offline_fallback_verified = true`.
- **Target OS coverage and fail-closed parsing:** Validates `supported_os_targets` (`1`–`20`, default `4`), rejects payloads over `1` MiB, non-finite JSON numbers, and control characters in `os_bridge_name`, and sets `interop_certified = true` only with zero violations.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8320, override with PORT)
python products/neuroos-interop/server.py

# Build and run with Docker
docker build -t neuroos-interop -f products/neuroos-interop/Dockerfile .
docker run -p 8320:8320 neuroos-interop

# Run the full 6-dimension QA suite
python tests/products/test_neuroos-interop_full_suite.py
```

## Fetch a JWT token and certify an OS interop bridge

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8320/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"sdk@neuroos.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8320/api/interop/certify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"os_bridge_name":"NeuroForge-HID-P2731-Bridge","lsl_clock_jitter_ms":0.35,"hid_bridge_latency_ms":8.2,"supported_os_targets":4,"ieee_p2731_compliant":true,"raw_stream_sandbox_blocked":true,"offline_fallback_verified":true}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8320"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "sdk@neuroos.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"os_bridge_name": "NeuroForge-HID-P2731-Bridge", "lsl_clock_jitter_ms": 0.35, "hid_bridge_latency_ms": 8.2, "supported_os_targets": 4, "ieee_p2731_compliant": True, "raw_stream_sandbox_blocked": True, "offline_fallback_verified": True}
res = urllib.request.Request(f"{base}/api/interop/certify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["interop_certified"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroos-interop.md) | [Deck](../../docs/decks/neuroos-interop.html) | [Paper](../../docs/papers/neuroos-interop.html) | [Lean canvas](../../docs/lean/neuroos-interop.html) | [Research brief](../../docs/research/neuroos-interop.html).
