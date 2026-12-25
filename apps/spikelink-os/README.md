# SpikeLink OS

SpikeLink OS is a coupled electrochemical and Pennes bioheat safety verifier for an intracortical motor-cursor and speech implant targeting severe paralysis and ALS. Every request checks biphasic charge balance, Shannon tissue damage, electrode coating charge injection capacity, water-window voltage, and ISO 14708-3 cortical heating; no electrode array or hermetic implant has been built, and nothing is FDA-approved.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Physical Basis |
| --- | --- | --- | --- |
| Biphasic charge balance | `true` | Must be `true` | Blocks net DC electrolysis |
| Shannon tissue damage index | `30.0 uA`, `200.0 us`, `1200.0 um^2` | `k <= 1.85` | `log10(D) + log10(Q)` |
| Coating charge injection capacity | `SIROF` | `PtIr<=150`, `TiN<=900`, `SIROF<=2000`, `PEDOT:PSS<=2500` uC/cm^2 | Material CIC cap |
| Water-window polarization voltage | `SIROF` | `<= 0.6 V` (`0.9 V` for `TiN`) | Prevents water splitting |
| Cortical heating (`ISO 14708-3`) | `22.0 mW` ASIC + `8.0 mW` RF | `delta_T <= 2.0 °C` above `37.0 °C` | Spherical Pennes bioheat |
| Outer housing heat flux | `4.5 cm^2` housing | `<= 40.0 mW/cm^2` | Total power / surface area |

Any violation trips `bci-physics-fail-closed`, appends a SHA-256 entry to `AuditLedger`, and enqueues a high-severity item in `HitlQueue`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8201
python apps/spikelink-os/server.py

# Build and run in Docker from repository root
docker build -f apps/spikelink-os/Dockerfile -t spikelink-os .
docker run --rm -p 8201:8201 -e PORT=8201 spikelink-os

# Run the 6-dimension QA suite
python tests/startups/test_spikelink-os_full_suite.py
```

## Direct API examples calling the coupled stimulation and bioheat gate

```bash
curl -sS -X POST http://127.0.0.1:8201/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"current_ua":30.0,"pulse_width_us":200.0,"electrode_area_um2":1200.0,"material":"SIROF","biphasic_balanced":true,"asic_power_mw":22.0,"rf_wireless_loss_mw":8.0,"housing_surface_area_cm2":4.5}'
```

```python
import json, urllib.request

payload = {
    "current_ua": 30.0,
    "pulse_width_us": 200.0,
    "electrode_area_um2": 1200.0,
    "material": "SIROF",
    "biphasic_balanced": True,
    "asic_power_mw": 22.0,
    "rf_wireless_loss_mw": 8.0,
    "housing_surface_area_cm2": 4.5,
}
req = urllib.request.Request(
    "http://127.0.0.1:8201/api/physics/evaluate",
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
- **Canonical writeup and artifacts:** [content/startups/spikelink-os.md](../../content/startups/spikelink-os.md) · [Deck](../../docs/decks/spikelink-os.html) · [Paper](../../docs/papers/spikelink-os.html) · [Lean Canvas](../../docs/lean/spikelink-os.html) · [Research](../../docs/research/spikelink-os.html)
