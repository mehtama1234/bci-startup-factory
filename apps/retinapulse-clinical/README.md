# RetinaPulse Clinical

RetinaPulse Clinical is a fail-closed optical and electrochemical safety verifier for a wire-free subretinal silicon photovoltaic microchip powered by pulsed 880 nm near-infrared light from camera glasses. It evaluates average ocular retinal irradiance and pixel-level Shannon stimulation charge density for geographic atrophy and Stargardt retinal degeneration; no silicon chip or projection glasses have been fabricated, and nothing is FDA-approved.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Model Basis |
| --- | --- | --- | --- |
| Average retinal irradiance | `0.525 mW/mm^2` (`3.5` at `15.0%` duty) | `<= 2.0 mW/mm^2` | `ANSI Z136.1` ocular MPE |
| Photodiode current per pixel | `7.35 uA` (`100.0 um` pitch) | Finite positive output | `0.35 A/W` responsivity, `60%` fill |
| Charge density (`20%` electrode) | `1470.0 uC/cm^2` (`0.0294 uC/pulse`) | Bounded by Shannon `k` | `pulse_width_ms = 4.0` |
| Shannon electrochemical index | `k = 1.636` | `<= 1.85` | `log10(D) + log10(Q)` |

Strictly positive finite values are required (`0 < duty_cycle_pct <= 100.0`), returning HTTP `400` otherwise. Any thermal or Shannon breach trips `bci-physics-fail-closed`, queues a high-severity review item in `HitlQueue`, and logs a SHA-256 entry in `AuditLedger`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8206
python apps/retinapulse-clinical/server.py

# Build and run in Docker from repository root
docker build -f apps/retinapulse-clinical/Dockerfile -t retinapulse-clinical .
docker run --rm -p 8206:8206 -e PORT=8206 retinapulse-clinical

# Run the 6-dimension QA suite
python tests/startups/test_retinapulse-clinical_full_suite.py
```

## Direct API examples calling the retinal photovoltaic safety gate

```bash
curl -sS -X POST http://127.0.0.1:8206/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"nir_irradiance_mw_mm2":3.5,"duty_cycle_pct":15.0,"pulse_width_ms":4.0,"pixel_pitch_um":100.0}'
```

```python
import json, urllib.request

payload = {
    "nir_irradiance_mw_mm2": 3.5,
    "duty_cycle_pct": 15.0,
    "pulse_width_ms": 4.0,
    "pixel_pitch_um": 100.0,
}
req = urllib.request.Request(
    "http://127.0.0.1:8206/api/physics/evaluate",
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
- **Canonical writeup and artifacts:** [content/startups/retinapulse-clinical.md](../../content/startups/retinapulse-clinical.md) · [Deck](../../docs/decks/retinapulse-clinical.html) · [Paper](../../docs/papers/retinapulse-clinical.html) · [Lean Canvas](../../docs/lean/retinapulse-clinical.html) · [Research](../../docs/research/retinapulse-clinical.html)
