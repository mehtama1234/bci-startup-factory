# NeuroHD-tDCS FEM

NeuroHD-tDCS FEM checks high-definition transcranial electrical stimulation field strength, focality ratio, and scalp current caps alongside operating-room time and workflow cost limits. Each request validates inputs fail-closed (rejecting payloads over `1` MiB and non-finite JSON constants) and persists a SHA-256 receipt in SQLite.

## Verified pass and hold limits enforced by NeuroHD-tDCS FEM

- **Cortical electric-field window:** Enforces `0.25 V/m <= target_efield_v_m <= 2.0 V/m` (accepted range `0.0` to `100.0`); values below `0.25 V/m` trigger `SUBTHRESHOLD_EFIELD` and values above `2.0 V/m` trigger `EXCESSIVE_EFIELD`.
- **Focality ratio:** Computes `focality_ratio = target_efield_v_m / max(off_target_efield_v_m, 0.01)` (default off-target `0.14 V/m`) and requires `>= 2.0x` (`target_efield_v_m >= 0.28 V/m` at default off-target).
- **Scalp current caps:** Enforces single-electrode current `<= 2.0 mA` (default `1.6 mA`) and total injected current `<= 4.0 mA` (default `3.4 mA`).
- **Operating-room workflow gate:** Computes added OR cost at `$125.0/min` and requires `added_or_minutes <= 45.0` minutes (or `<= 90.0` for open approaches; range `0.0` to `10,000.0`), intraoperative impedance check `<= 5.0` minutes, `0` sterile-field crossings, and `<= 6` surgeon cases to proficiency.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8335, override with PORT)
python products/neurohdtcs-fem/server.py

# Build and run with Docker
docker build -t neurohdtcs-fem -f products/neurohdtcs-fem/Dockerfile .
docker run -p 8335:8335 neurohdtcs-fem

# Run the full 6-dimension QA suite
python tests/products/test_neurohdtcs-fem_full_suite.py
```

## Fetch a JWT token and verify an HD-tDCS montage plan

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8335/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"neuro@neurohdtcs.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8335/api/hdtcs/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"system_name":"Example-Montage-32","target_efield_v_m":0.48,"added_or_minutes":34.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8335"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "neuro@neurohdtcs.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"system_name": "Example-Montage-32", "target_efield_v_m": 0.48, "added_or_minutes": 34.0}
res = urllib.request.Request(f"{base}/api/hdtcs/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["modeling_ready"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neurohdtcs-fem.md) | [Deck](../../docs/decks/neurohdtcs-fem.html) | [Paper](../../docs/papers/neurohdtcs-fem.html) | [Lean canvas](../../docs/lean/neurohdtcs-fem.html) | [Research brief](../../docs/research/neurohdtcs-fem.html).
