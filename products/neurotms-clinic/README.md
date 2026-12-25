# NeuroTMS Clinic

NeuroTMS Clinic checks combined in-clinic accelerated transcranial magnetic stimulation (TMS) plans and take-home transcranial direct current stimulation (tDCS) plans inside one fail-closed HTTP service. Every verification run computes pulse counts, scalp current density, thermal bounds, and targeting error, then stores a SHA-256 receipt in SQLite.

## Verified pass and hold limits for clinic TMS and home tDCS plans

`POST /api/tms/verify` (and `POST /api/tms/export` for a sanitized JSON download) rejects non-finite numbers, payloads over 1 MiB, and out-of-range inputs, setting `clinic_ready: true` only when both room gates pass:

- **Clinic accelerated TMS (`verify_saint_tms_protocol`):** intensity `<= 120.0%` of resting motor threshold (range `1.0–300.0%`, default `90.0%`); inter-session break `>= 40.0 min` whenever `sessions_per_day >= 5` (default `1,800` pulses × `10` sessions = `18,000` pulses/day, `50.0 min` gap); fMRI neuronavigation error `<= 2.0 mm` (default `1.2 mm`); coil surface temperature `<= 41.0 °C` per IEC 60601-1 (default `38.5 °C`).
- **Home tDCS and overnight acoustic (`verify_home_tdcs_and_acoustic`):** scalp current density `current_ma / max(sponge_area_cm2, 1.0) <= 0.08 mA/cm²` (default `2.0 mA / 35.0 cm² = 0.0571 mA/cm²`); total current `<= 2.5 mA`; contact impedance `<= 20.0 kΩ` (default `8.5 kΩ`); `auto_ramp_down_enabled` must be `true`; overnight acoustic loudness `<= 65.0 dB(A)` (default `52.0 dB(A)`).

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurotms-clinic/server.py
# Default port: 8325 (override with PORT=8325)

docker build -f products/neurotms-clinic/Dockerfile -t neurotms-clinic .
docker run --rm -p 8325:8325 neurotms-clinic

python tests/products/test_neurotms-clinic_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8325/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"clinic_alpha","actor":"clinician@clinic.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8325/api/tms/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"system_name":"RapidNav-iTBS","intensity_pct_rmt":90.0,"pulses_per_session":1800,"sessions_per_day":10,"inter_session_minutes":50.0,"fmri_nav_error_mm":1.2,"coil_surface_temp_c":38.5,"current_ma":2.0,"sponge_area_cm2":35.0,"contact_impedance_kohm":8.5,"auto_ramp_down_enabled":true,"acoustic_spl_dba":52.0}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8325/api/auth/token", {"tenant_id": "clinic_alpha", "actor": "clinician@clinic.io"})["token"]
res = post_json(
    "http://127.0.0.1:8325/api/tms/verify",
    {"system_name": "RapidNav-iTBS", "intensity_pct_rmt": 90.0, "fmri_nav_error_mm": 1.2, "current_ma": 2.0, "coil_surface_temp_c": 38.5, "contact_impedance_kohm": 8.5, "auto_ramp_down_enabled": True, "acoustic_spl_dba": 52.0},
    {"Authorization": f"Bearer {token}"},
)
print(res["clinic_ready"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurotms-clinic.md) · [Deck](../../docs/decks/neurotms-clinic.html) · [Whitepaper](../../docs/papers/neurotms-clinic.html) · [Lean canvas](../../docs/lean/neurotms-clinic.html) · [Research notes](../../docs/research/neurotms-clinic.html).
