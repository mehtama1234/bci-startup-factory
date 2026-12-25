# NeuroVision & Sensory Restoration Suite

NeuroVision & Sensory Restoration Suite checks 14 fail-closed stimulation safety, latency, thermal, and functional-benefit limits across V1 cortical vision, S1 tactile ICMS, and auditory-tinnitus brain implants in one HTTP call. Every verification run logs `project_id` and a SHA-256 receipt in SQLite.

## Verified pass and hold limits across V1, S1, and auditory implants

`POST /api/sensory/verify` rejects payloads over 1 MiB (HTTP 413), non-finite JSON constants, booleans passed as numbers, and control characters in `device_name` (max 120 chars), setting `sensory_safe: true` only when all three sensory gates pass:

- **V1 cortical vision (`verify_v1_cortical_vision`):** `discriminable_phosphenes >= 60` (`0–10,000`, default `96`), `simultaneous_stim_channels <= 16` (`1–1,024`, default `12`), `phosphene_refresh_hz >= 20.0 Hz` (default `25.0 Hz`), `cortical_delta_t_c <= 1.50 °C` (default `1.05 °C`), and `afterdischarge_seizure_interlock == True`, else `V1_VISION_SAFETY_HOLD`.
- **S1 tactile ICMS (`verify_s1_tactile_icms`):** `charge_per_phase_nc <= 40.0 nC` (`0–1,000`, default `16.0`), `multi_channel_charge_density_uc_cm2 <= 120.0 µC/cm²` (default `68.0`), `contact_to_s1_latency_ms <= 35.0 ms` (`0–5,000`, default `18.5`), `m1_artifact_blanking_ms <= 2.50 ms` (default `1.4`), and `biomimetic_transient_encoding == True`, else `S1_ICMS_SAFETY_HOLD`.
- **Auditory and tinnitus BCI (`verify_auditory_tinnitus_bci`):** `phase_lock_latency_ms <= 8.0 ms` (`0–1,000`, default `4.5`), `speech_in_noise_gain_db >= 4.0 dB` (`-100–100`, default `6.2`) or `thi_tinnitus_reduction_pts >= 15.0` (default `22.0`), `charge_density_uc_cm2 <= 30.0 µC/cm²` (default `18.5`), and `facial_nerve_coactivation_pct == 0.0%`, else `AUDITORY_SAFETY_EFFICACY_HOLD`.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurovision-sensory/server.py
# Default port: 8313 (override with PORT=8313)

docker build -f products/neurovision-sensory/Dockerfile -t neurovision-sensory .
docker run --rm -p 8313:8313 neurovision-sensory

python tests/products/test_neurovision-sensory_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8313/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"sensory_lab","actor":"eng@cortisight.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8313/api/sensory/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"CortiSight-V1-256","discriminable_phosphenes":96,"simultaneous_stim_channels":12,"charge_per_phase_nc":16.0,"contact_to_s1_latency_ms":18.5,"phase_lock_latency_ms":4.5,"speech_in_noise_gain_db":6.2}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8313/api/auth/token", {"tenant_id": "sensory_lab", "actor": "eng@cortisight.io"})["token"]
res = post_json(
    "http://127.0.0.1:8313/api/sensory/verify",
    {"device_name": "CortiSight-V1-256", "discriminable_phosphenes": 96, "simultaneous_stim_channels": 12, "charge_per_phase_nc": 16.0, "contact_to_s1_latency_ms": 18.5, "phase_lock_latency_ms": 4.5, "speech_in_noise_gain_db": 6.2},
    {"Authorization": f"Bearer {token}"},
)
print(res["sensory_safe"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurovision-sensory.md) · [Deck](../../docs/decks/neurovision-sensory.html) · [Whitepaper](../../docs/papers/neurovision-sensory.html) · [Lean canvas](../../docs/lean/neurovision-sensory.html) · [Research notes](../../docs/research/neurovision-sensory.html).
