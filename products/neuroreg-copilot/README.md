# NeuroReg Copilot

NeuroReg Copilot parses CycloneDX and SPDX firmware Software Bills of Materials, checks FDA Section 524B cybersecurity and ISO 10993 biocompatibility thresholds, and exports a SHA-256-fingerprinted PDF summary (`GET /api/audit/export.pdf`) and ZIP dossier (`GET /api/audit/export.zip`). Every audit run is stored in SQLite with a tamper-evident receipt.

## Verified pass and hold limits enforced by NeuroReg Copilot

- **SBOM parsing and advisory floor (`POST /api/audit/upload-sbom`):** Requires valid CycloneDX (`bomFormat`) or SPDX (`spdxVersion`) JSON with `component_count > 0`; holds on any unresolved `critical`/`high` vulnerability or versions below `mbedtls 3.0.0`, `openssl 3.0.0`, `freertos 10.4.3`, `zephyr 3.4.0`, `lwip 2.2.0`, or `wolfssl 5.6.0`.
- **FDA Section 524B cybersecurity gates (`POST /api/audit/bundle`):** Requires `critical_unpatched_cves == 0`, an approved authenticated cipher (`AES-256-GCM`, `CHACHA20-POLY1305`, or `AES-128-GCM`), anti-replay nonces, secure boot with signed OTA, hardware lockout, critical patch turnaround `<= 30` days, and STRIDE coverage `>= 90.0%`.
- **ISO 10993 biocompatibility gates (`POST /api/audit/bundle`):** Requires L929 cell viability `>= 70.0%`, CSF endotoxin `<= 0.06 EU/mL` and `<= 2.15 EU/device`, chronic GFAP scar rim `<= 100.0 µm`, NeuN neuronal survival `>= 80.0%`, and extractables Margin of Safety `>= 1.0`.
- **Combined pass verdict:** `all_passed` returns `true` only when SBOM component completeness, Section 524B cybersecurity, and ISO 10993 checks all pass with zero violations.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8301, override with PORT)
python products/neuroreg-copilot/server.py

# Build and run with Docker
docker build -t neuroreg-copilot -f products/neuroreg-copilot/Dockerfile .
docker run -p 8301:8301 neuroreg-copilot

# Run the full 6-dimension QA suite
python tests/products/test_neuroreg-copilot_full_suite.py
```

## Fetch a JWT token and upload a firmware SBOM

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8301/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"reg@neuroreg.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8301/api/audit/upload-sbom \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"spikelink.cdx.json","device_name":"SpikeLink-1024","telemetry_cipher":"AES-256-GCM","sbom_json":{"bomFormat":"CycloneDX","specVersion":"1.5","components":[{"name":"mbedtls","version":"3.6.0"},{"name":"freertos","version":"10.6.0"}],"vulnerabilities":[]}}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8301"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "reg@neuroreg.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

sbom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [{"name": "mbedtls", "version": "3.6.0"}, {"name": "freertos", "version": "10.6.0"}], "vulnerabilities": []}
payload = {"filename": "spikelink.cdx.json", "device_name": "SpikeLink-1024", "telemetry_cipher": "AES-256-GCM", "sbom_json": sbom}
res = urllib.request.Request(f"{base}/api/audit/upload-sbom", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["all_passed"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroreg-copilot.md) | [Deck](../../docs/decks/neuroreg-copilot.html) | [Paper](../../docs/papers/neuroreg-copilot.html) | [Lean canvas](../../docs/lean/neuroreg-copilot.html) | [Research brief](../../docs/research/neuroreg-copilot.html).
