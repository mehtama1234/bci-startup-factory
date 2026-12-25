# SonoFocus OS

SonoFocus OS is a fail-closed acoustic safety planner for non-invasive transcranial focused ultrasound aimed at deep brain circuits without skull surgery. It models cortical bone attenuation (`13.0 * (skull_thickness_mm / 10.0) * (frequency_mhz ^ 1.1)` dB) and verifies cavitation, temporal-average intensity, and skull heating limits; no transducer headset has been built and no human testing has occurred.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default Inputs | Pass Bound | Physical Equation |
| --- | --- | --- | --- |
| Cavitation Mechanical Index (`MI`) | `0.5 MHz`, `0.85 MPa`, `6.5 mm` skull | `<= 1.9` | `derated_pnp_mpa / sqrt(frequency_mhz)` |
| Temporal-average intensity (`I_SPTA`) | `duty_cycle_pct = 5.0%` | `<= 720.0 mW/cm^2` | `I_SPPA * duty_cycle` (`1.54 MRayl` brain) |
| Estimated skull heating (`delta_T`) | `pulse_duration_s = 0.5 s` | `<= 2.0 °C` | Absorbed bone energy (`0.42` thermal mass) |
| 3D acoustic simulation grid pitch | `0.5 mm` at `0.5 MHz` | Reported output | `wavelength_mm / 6.0` |

Inputs outside bounded finite ranges (`frequency_mhz` in `(0, 50]`, `free_field_pnp_mpa` in `(0, 1000]`, `duty_cycle_pct` in `(0, 100]`, `skull_thickness_mm` in `[0, 50]`, `pulse_duration_s` in `(0, 3600]`) return HTTP `400`. Any safety breach triggers `bci-physics-fail-closed`, appends a SHA-256 ledger entry, and queues a high-severity item in `HitlQueue`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8202
python apps/sonofocus-os/server.py

# Build and run in Docker from repository root
docker build -f apps/sonofocus-os/Dockerfile -t sonofocus-os .
docker run --rm -p 8202:8202 -e PORT=8202 sonofocus-os

# Run the 6-dimension QA suite
python tests/startups/test_sonofocus-os_full_suite.py
```

## Direct API examples calling the transcranial ultrasound safety gate

```bash
curl -sS -X POST http://127.0.0.1:8202/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"frequency_mhz":0.5,"free_field_pnp_mpa":0.85,"duty_cycle_pct":5.0,"skull_thickness_mm":6.5,"pulse_duration_s":0.5}'
```

```python
import json, urllib.request

payload = {
    "frequency_mhz": 0.5,
    "free_field_pnp_mpa": 0.85,
    "duty_cycle_pct": 5.0,
    "skull_thickness_mm": 6.5,
    "pulse_duration_s": 0.5,
}
req = urllib.request.Request(
    "http://127.0.0.1:8202/api/physics/evaluate",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=10) as resp:
    print(json.loads(resp.read().decode("utf-8")))
```

## Machine-readable discovery routes and studio documentation links

- **Runtime discovery:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Additional studio endpoints:** `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, `GET /api/dataroom.zip`
- **Canonical writeup and artifacts:** [content/startups/sonofocus-os.md](../../content/startups/sonofocus-os.md) · [Deck](../../docs/decks/sonofocus-os.html) · [Paper](../../docs/papers/sonofocus-os.html) · [Lean Canvas](../../docs/lean/sonofocus-os.html) · [Research](../../docs/research/sonofocus-os.html)
