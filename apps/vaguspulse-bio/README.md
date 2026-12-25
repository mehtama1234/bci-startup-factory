# VagusPulse Bio

VagusPulse Bio is a fail-closed cervical vagus nerve stimulation safety verifier modeled for closed-loop bioelectronic anti-inflammatory dosing in drug-refractory rheumatoid arthritis. It checks epineural cuff sizing, electrical charge per phase, cardiac bradycardia floors, unmyelinated C-fiber spillover, and chronic nerve-fatigue duty cycle; no cuff, pulse generator, or sensing circuit has been built, and nothing is FDA-approved.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Block Code |
| --- | --- | --- | --- |
| Epineural perfusion cuff ratio | `3.1 / 2.4 mm` (`1.29x`) | `1.15x .. 1.60x` | `CUFF_SIZING_HAZARD` |
| Stimulation pulse current | `1.25 mA` | `0.0 < I <= 3.5 mA` | `STIM_CURRENT_LIMIT` |
| Stimulation pulse width | `250.0 us` | `0.0 < PW <= 1000.0 us` | `PULSE_WIDTH_LIMIT` |
| Charge per phase | `0.3125 uC` (`I * PW / 1000`) | `<= 2.5 uC` | `CHARGE_PER_PHASE_LIMIT` |
| Cardiac bradycardia floor | `56.0 bpm` | `>= 45.0 bpm` | `VAGAL_BRADYCARDIA_HALT` |
| Off-target C-fiber pain spillover | `6.5%` | `<= 15.0%` | `C_FIBER_PAIN_SPILLOVER` |
| Chronic nerve-fatigue duty cycle | `10.0%` | `<= 35.0%` | `NERVE_FATIGUE_DUTY` |

Passing protocols return `BIOELECTRONIC_VNS_SAFE_PASS`. Any limit breach or invalid input returns `BIOELECTRONIC_VNS_SAFETY_BLOCK`, trips `bci-physics-fail-closed`, writes a SHA-256 entry to `AuditLedger`, and enqueues a high-severity item in `HitlQueue`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8212
python apps/vaguspulse-bio/server.py

# Build and run in Docker from repository root
docker build -f apps/vaguspulse-bio/Dockerfile -t vaguspulse-bio .
docker run --rm -p 8212:8212 -e PORT=8212 vaguspulse-bio

# Run the 6-dimension QA suite
python tests/startups/test_vaguspulse-bio_full_suite.py
```

## Direct API examples calling the cervical vagus nerve safety gate

```bash
curl -sS -X POST http://127.0.0.1:8212/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"nerve_diameter_mm":2.4,"cuff_inner_diameter_mm":3.1,"stim_current_ma":1.25,"pulse_width_us":250.0,"min_heart_rate_bpm":56.0,"off_target_c_fiber_pct":6.5,"duty_cycle_pct":10.0}'
```

```python
import json, urllib.request

payload = {
    "nerve_diameter_mm": 2.4,
    "cuff_inner_diameter_mm": 3.1,
    "stim_current_ma": 1.25,
    "pulse_width_us": 250.0,
    "min_heart_rate_bpm": 56.0,
    "off_target_c_fiber_pct": 6.5,
    "duty_cycle_pct": 10.0,
}
req = urllib.request.Request(
    "http://127.0.0.1:8212/api/physics/evaluate",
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
- **Canonical writeup and artifacts:** [content/startups/vaguspulse-bio.md](../../content/startups/vaguspulse-bio.md) · [Deck](../../docs/decks/vaguspulse-bio.html) · [Paper](../../docs/papers/vaguspulse-bio.html) · [Lean Canvas](../../docs/lean/vaguspulse-bio.html) · [Research](../../docs/research/vaguspulse-bio.html)
