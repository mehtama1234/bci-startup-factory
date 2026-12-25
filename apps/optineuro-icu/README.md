# OptiNeuro ICU

OptiNeuro ICU runs a fail-closed optical diffusion and laser safety check for a bedside time-domain functional near-infrared spectroscopy (TD-fNIRS) neuro-ICU brain-oxygen monitor. Every request solves the semi-infinite photon time-of-flight reflectance curve, verifies cortical depth sensitivity and `ANSI Z136.1` skin irradiance limits, and inverts `690 nm` and `850 nm` optical density changes into hemoglobin saturation trends.

## Exact pass and hold limits enforced by the TD-fNIRS optical gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `m1_mean_tof_ns` (cortical depth) | `>= 0.3 ns` (DTOF sampled `0.05` to `4.0 ns`, `n = 1.4`) | `< 0.3 ns` indicates paths too shallow to sample cortex and fails closed |
| `laser_power_mw_cm2` | `0.0` to `200.0 mW/cm^2` (`ANSI Z136.1` skin MPE) | `> 200.0 mW/cm^2` blocks protocol; `> 10000.0` or `< 0.0` returns HTTP `400` |
| Optical geometry & tissue bounds | `0 < rho_mm <= 200.0`, `0 < mu_a_mm_inv <= 10.0`, `0 < mu_sp_mm_inv <= 50.0` | Out-of-range, boolean, `NaN`, or `Infinity` values return HTTP `400` |
| Dual-wavelength `delta_od` inversion | `-10.0 <= delta_od_690, delta_od_850 <= 10.0`; finite `delta_hbo_um`, `delta_hbr_um`, `StO2%` | Any non-finite hemoglobin or saturation output trips the fail-closed block |

Any blocked evaluation trips `bci-physics-fail-closed`, enqueues a high-severity item in `HitlQueue`, and logs a SHA-256 entry to `AuditLedger`. All outputs are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8204
python apps/optineuro-icu/server.py

# Build and run in Docker from the repository root
docker build -f apps/optineuro-icu/Dockerfile -t optineuro-icu .
docker run --rm -p 8204:8204 -e PORT=8204 optineuro-icu

# Run the 6-dimension QA test suite
python tests/startups/test_optineuro-icu_full_suite.py
```

## Call the primary TD-fNIRS optical diffusion endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8204/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"rho_mm":30.0,"mu_a_mm_inv":0.015,"mu_sp_mm_inv":1.0,"delta_od_690":0.04,"delta_od_850":0.06,"laser_power_mw_cm2":120.0}'
```

```python
import urllib.request, json

payload = json.dumps({
    "rho_mm": 30.0,
    "mu_a_mm_inv": 0.015,
    "mu_sp_mm_inv": 1.0,
    "delta_od_690": 0.04,
    "delta_od_850": 0.06,
    "laser_power_mw_cm2": 120.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8204/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["safe"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/optineuro-icu.md`](../../content/startups/optineuro-icu.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/optineuro-icu.html) · [Paper](../../docs/papers/optineuro-icu.html) · [Lean Canvas](../../docs/lean/optineuro-icu.html) · [Research Brief](../../docs/research/optineuro-icu.html)
