# NeuroFederate Data

NeuroFederate Data simulates differential-privacy federated training across multiple hospitals with zero raw neural bytes exported, while checking clinical enrollment diversity and skin-tone sensor equity targets. Each run validates inputs fail-closed (rejecting payloads over `1` MiB and non-finite JSON numbers) and writes a SHA-256 audit receipt.

## Verified pass and hold limits enforced by NeuroFederate Data

- **Federated privacy bounds:** Supports `intracortical`, `ecog`, `eeg`, `td-fnirs`, and `tfus` across `num_sites` (`2`–`6`), `rounds` (`3`–`20`), `dp_epsilon` (`0.2`–`20.0`), and `clip_norm` (`0.1`–`10.0`), with Gaussian noise scale `dp_sigma = (4.844 × clip_norm) / dp_epsilon` at `delta = 1e-5`.
- **Zero-raw-data export rule:** Requires global `raw_neural_bytes_exported == 0`, every per-site SHA-256 receipt with `raw_neural_bytes_exported == 0`, and `hipaa_neurorights_preserved == true`.
- **Diversity Action Plan enrollment targets:** Requires `dap_filed_with_fda == true`, `female_enrollment_target_pct` inside `35.0%`–`65.0%`, `underrepresented_enrollment_target_pct >= 20.0%`, and `decentralized_home_visit_support == true`.
- **Optical and scalp skin-tone parity:** For `td-fnirs`, `tfus`, and `eeg`, requires `fitzpatrick_i_vi_snr_gap_db <= 3.0 dB` (input range `0.0`–`20.0`); `consortium_ready` passes only when both privacy and diversity gates hold.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8339, override with PORT)
python products/neurofederate-data/server.py

# Build and run with Docker
docker build -t neurofederate-data -f products/neurofederate-data/Dockerfile .
docker run -p 8339:8339 neurofederate-data

# Run the full 6-dimension QA suite
python tests/products/test_neurofederate-data_full_suite.py
```

## Fetch a JWT token and run a federated consortium check

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8339/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"pi@neurofederate.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8339/api/federate/run \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"OptiNeuro ICU","modality":"td-fnirs","num_sites":4,"rounds":8,"dp_epsilon":2.0,"clip_norm":1.0,"dap_filed_with_fda":true,"fitzpatrick_i_vi_snr_gap_db":1.8,"female_enrollment_target_pct":48.0,"underrepresented_enrollment_target_pct":32.0,"decentralized_home_visit_support":true}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8339"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "pi@neurofederate.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"device_name": "OptiNeuro ICU", "modality": "td-fnirs", "num_sites": 4, "rounds": 8, "dp_epsilon": 2.0, "clip_norm": 1.0, "dap_filed_with_fda": True, "fitzpatrick_i_vi_snr_gap_db": 1.8, "female_enrollment_target_pct": 48.0, "underrepresented_enrollment_target_pct": 32.0, "decentralized_home_visit_support": True}
res = urllib.request.Request(f"{base}/api/federate/run", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["consortium_ready"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neurofederate-data.md) | [Deck](../../docs/decks/neurofederate-data.html) | [Paper](../../docs/papers/neurofederate-data.html) | [Lean canvas](../../docs/lean/neurofederate-data.html) | [Research brief](../../docs/research/neurofederate-data.html).
