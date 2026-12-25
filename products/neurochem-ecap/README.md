# NeuroChem ECAP — FSCV Dopamine & Opto-Gene Safety Gate Server

NeuroChem ECAP screens closed-loop neurochemical and optogenetic brain probe parameters across 90-day dopamine sensor drift, detection limits, viral off-target biodistribution, and optical tissue irradiance. Each call to `POST /api/neurochem/verify` runs both chemical and gene-safety verifiers fail-closed and stores a `SHA-256` receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroChem ECAP

- **Input bounds:** `program_name` must be `1` to `60` non-empty characters (default `"DopaOpto-v2"`). `sensitivity_retention_90d_pct` (`0.0–100.0%`, default `78.5`), `limit_of_detection_nm` (`0.1–1000.0 nM`, default `12.0`), `off_target_biodistribution_pct` (`0.0–100.0%`, default `0.35`), and `optical_irradiance_mw_mm2` (`0.0–100.0 mW/mm²`, default `4.2`) reject booleans and non-finite values with HTTP `400`.
- **90-day FSCV sensitivity retention floor:** `sensitivity_retention_90d_pct >= 65.0%` (`BIOFOULING_DRIFT_HIGH` on fail).
- **Dopamine limit of detection ceiling:** `limit_of_detection_nm <= 25.0 nM` (`LOD_INSUFFICIENT` on fail).
- **AAV off-target biodistribution ceiling:** `off_target_biodistribution_pct <= 1.0%` (`OFF_TARGET_BIODIST_HIGH` on fail).
- **Optical irradiance ceiling:** `optical_irradiance_mw_mm2 <= 10.0 mW/mm²`; paired with six fixed reference checks (selectivity `>= 10x`, anodic potential `<= 1.30 V`, AAV dose `<= 10 trillion vg`, NAb titer `1:5` or stricter, light heating `<= 1.5 °C`, immunosuppression taper).
- **Combined verdict (`translational_safe`):** Returns `true` only when both `fscv_sensor["passed"]` and `opto_gene_safety["passed"]` are true.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8324; override with PORT)
python products/neurochem-ecap/server.py

# Build and run with Docker from the repository root
docker build -f products/neurochem-ecap/Dockerfile -t neurochem-ecap .
docker run --rm -p 8324:8324 neurochem-ecap

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurochem-ecap_full_suite.py
```

## Fetch a JWT token and call the primary verification endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8324/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"optogene_lab","actor":"pi@neurochem.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8324/api/neurochem/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"program_name":"DopaOpto-v2","sensitivity_retention_90d_pct":78.5,"limit_of_detection_nm":12.0,"off_target_biodistribution_pct":0.35,"optical_irradiance_mw_mm2":4.2}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8324"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "optogene_lab", "actor": "pi@neurochem.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/neurochem/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"program_name": "DopaOpto-v2", "sensitivity_retention_90d_pct": 78.5,
                     "limit_of_detection_nm": 12.0, "off_target_biodistribution_pct": 0.35,
                     "optical_irradiance_mw_mm2": 4.2}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurochem-ecap.md](../../content/startups/neurochem-ecap.md)
- **Published artifacts:** [Deck](../../docs/decks/neurochem-ecap.html) | [Paper](../../docs/papers/neurochem-ecap.html) | [Lean Canvas](../../docs/lean/neurochem-ecap.html) | [Research](../../docs/research/neurochem-ecap.html)
