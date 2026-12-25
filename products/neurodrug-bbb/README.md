# NeuroDrug BBB — Focused-Ultrasound BBB & EEG CDx Gate Server

NeuroDrug BBB verifies focused-ultrasound blood-brain barrier (BBB) opening parameters and optional companion electroencephalography (EEG) biomarker reliability before central nervous system drug delivery. Every call to `POST /api/bbb/verify` validates acoustic, microbubble, reclosure, and intraclass correlation bounds fail-closed and writes a `SHA-256` receipt to SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroDrug BBB

- **Request hardening:** Caps POST bodies at `1,048,576 bytes` (`1 MiB`) and rejects non-object JSON or non-finite constants (`NaN`, `Infinity`) with HTTP `400`. `device_name` must be `1` to `120` non-empty characters (default `"BarrierSonix-9"`).
- **Mechanical index window (`mechanical_index_mi`):** Must sit within `0.30 <= MI <= 0.80` (default `0.55`); below `0.30` triggers `INSUFFICIENT_CAVITATION`, above `0.80` triggers `INERTIAL_CAVITATION_HEMORRHAGE`.
- **Broadband bubble noise ceiling (`pcd_broadband_emission_db`):** Must be `0.0 <= PCD <= 3.5 dB` (default `1.8 dB`; `PCD_BROADBAND_TRIP` on fail).
- **Microbubble dose & barrier reclosure ceilings:** `microbubble_dose_ul_kg <= 20.0 µL/kg` (default `10.0`; `MICROBUBBLE_OVERDOSE`), `expected_reclosure_hours <= 24.0 hours` (default `12.0`; `PROLONGED_BBB_OPENING`), and `sonication_duration_s` accepted from `0.0` to `3600.0 s` (default `120.0`).
- **Companion EEG reliability floor (`test_retest_icc`):** Must be `0.80 <= ICC <= 1.0` (default `0.88`; `BIOMARKER_ICC_LOW`), unless `skip_eeg` is explicitly `true`. `bbb_ready` requires all active gates to pass.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8321; override with PORT)
python products/neurodrug-bbb/server.py

# Build and run with Docker from the repository root
docker build -f products/neurodrug-bbb/Dockerfile -t neurodrug-bbb .
docker run --rm -p 8321:8321 neurodrug-bbb

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurodrug-bbb_full_suite.py
```

## Fetch a JWT token and call the primary BBB session gate endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8321/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"fus_trial","actor":"physicist@neurodrug.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8321/api/bbb/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"BarrierSonix-9","mechanical_index_mi":0.55,"pcd_broadband_emission_db":1.8,"microbubble_dose_ul_kg":10.0,"expected_reclosure_hours":12.0,"sonication_duration_s":120.0,"test_retest_icc":0.88,"skip_eeg":false}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8321"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "fus_trial", "actor": "physicist@neurodrug.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/bbb/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"device_name": "BarrierSonix-9", "mechanical_index_mi": 0.55,
                     "pcd_broadband_emission_db": 1.8, "microbubble_dose_ul_kg": 10.0,
                     "expected_reclosure_hours": 12.0, "sonication_duration_s": 120.0,
                     "test_retest_icc": 0.88, "skip_eeg": False}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurodrug-bbb.md](../../content/startups/neurodrug-bbb.md)
- **Published artifacts:** [Deck](../../docs/decks/neurodrug-bbb.html) | [Paper](../../docs/papers/neurodrug-bbb.html) | [Lean Canvas](../../docs/lean/neurodrug-bbb.html) | [Research](../../docs/research/neurodrug-bbb.html)
