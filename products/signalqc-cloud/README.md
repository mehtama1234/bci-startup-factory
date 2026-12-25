# SignalQC Cloud

SignalQC Cloud inspects uploaded EEG CSV and binary EDF recordings channel by channel for flatlines, amplifier overload, and 50/60 Hz mains hum. Each accepted run records a SHA-256 receipt in SQLite and exports fingerprinted PDF and ZIP reports via `GET /api/qc/export.pdf` and `GET /api/qc/export.zip`.

## Verified pass and hold limits for channel quality and drift models

`POST /api/qc/upload-recording` (real file check) and `POST /api/qc/analyze` (drift and biomarker models) enforce hard pass/hold bounds:

- **Recording channel QC (`/api/qc/upload-recording`):** accepts `csv_text` (multi-channel microvolt tables, skipping a leading time column) or `edf_base64` (binary EDF version `0`, decoding up to 4 data records of 16-bit ADC samples). Flags a channel as flat if `rms_uv < 0.05 µV`, overloaded if peak `|v| > 5000.0 µV`, or mains-hummed (EDF only) if Goertzel 50/60 Hz power divided by variance exceeds `0.45`. Passes when usable channels `>= 85.0%` (and `edf_version == "0"` for EDF).
- **BIDS/NWB drift and pharma biomarker models (`/api/qc/analyze`):** drift pass requires recalibrated accuracy `>= 85.0%`, recalibration time `<= 3.0 min`, channel dropout `<= 20.0%`, and impedance creep `<= 100.0%`; biomarker pass requires test-retest ICC `>= 0.80`, cross-site CV `<= 8.0%`, usable epoch yield `>= 95.0%`, enrichment lift `>= 1.5x`, and 21 CFR Part 11 trail active.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/signalqc-cloud/server.py
# Default port: 8302 (override with PORT=8302)

docker build -f products/signalqc-cloud/Dockerfile -t signalqc-cloud .
docker run --rm -p 8302:8302 signalqc-cloud

python tests/products/test_signalqc-cloud_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8302/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"eeg_corelab","actor":"tech@signalqc.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8302/api/qc/upload-recording \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"visit01_eeg.csv","csv_text":"time_s,Fp1,Fp2,C3,C4\n0.00,12.4,-8.1,15.2,-11.0\n0.01,-9.5,14.3,-10.8,9.6\n0.02,11.0,-12.2,13.4,-14.1\n0.03,-13.2,10.9,-9.7,12.8"}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8302/api/auth/token", {"tenant_id": "eeg_corelab", "actor": "tech@signalqc.io"})["token"]
csv_sample = "time_s,Fp1,Fp2,C3,C4\n0.00,12.4,-8.1,15.2,-11.0\n0.01,-9.5,14.3,-10.8,9.6\n0.02,11.0,-12.2,13.4,-14.1\n0.03,-13.2,10.9,-9.7,12.8"
res = post_json(
    "http://127.0.0.1:8302/api/qc/upload-recording",
    {"filename": "visit01_eeg.csv", "csv_text": csv_sample},
    {"Authorization": f"Bearer {token}"},
)
print(res["all_passed"], res["recording_qc"]["usable_channels_pct"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/signalqc-cloud.md) · [Deck](../../docs/decks/signalqc-cloud.html) · [Whitepaper](../../docs/papers/signalqc-cloud.html) · [Lean canvas](../../docs/lean/signalqc-cloud.html) · [Research notes](../../docs/research/signalqc-cloud.html).
