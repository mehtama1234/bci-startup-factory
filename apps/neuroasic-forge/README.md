# NeuroASIC Forge

NeuroASIC Forge sizes ultra-low-power 1,024+ channel implantable neural analog front-end ASICs by coupling weak-inversion CMOS thermal noise equations directly to Pennes spherical bioheat limits. Every sizing request checks input-referred thermal noise, total chip plus 35% RF wireless power dissipation, cortical temperature rise, and housing heat flux before logging to a SHA-256 audit ledger.

## Exact pass and hold limits enforced by the CMOS AFE and bioheat gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| Input-referred thermal noise | `<= 5.0 uV_rms` (`T = 310.15 K`, `n = 1.3`, `U_t = 0.0267 V`) | `> 5.0 uV_rms` exceeds the neural action-potential noise floor |
| Steady-state cortical heating | `<= 2.0 °C` above `37.0 °C` (`ISO 14708-3`, includes `35%` RF loss) | `> 2.0 °C` (`k = 0.51 W/m/K`, perfusion `0.0085 1/s`) blocks the gate |
| Outer housing surface heat flux | `<= 40.0 mW/cm^2` | `> 40.0 mW/cm^2` fails local tissue thermal flux limits |
| `channels` & sizing inputs | `1` to `1,000,000` channels; finite positive floats | Booleans, `NaN`, `Infinity`, or non-positive values return HTTP `400` |

Any non-finite metric or limit breach forces `safe = False`, trips `bci-physics-fail-closed`, and queues a high-severity review item in `HitlQueue`. All outputs are computer-model drafts and not fabricated silicon measurements.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8207
python apps/neuroasic-forge/server.py

# Build and run in Docker from the repository root
docker build -f apps/neuroasic-forge/Dockerfile -t neuroasic-forge .
docker run --rm -p 8207:8207 -e PORT=8207 neuroasic-forge

# Run the 6-dimension QA test suite
python tests/startups/test_neuroasic-forge_full_suite.py
```

## Call the primary neural AFE sizing endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8207/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"channels":1024,"bandwidth_hz":7500.0,"supply_v":1.0,"bias_current_ua":1.8,"housing_surface_area_cm2":4.5}'
```

```python
import urllib.request, json

payload = json.dumps({
    "channels": 1024,
    "bandwidth_hz": 7500.0,
    "supply_v": 1.0,
    "bias_current_ua": 1.8,
    "housing_surface_area_cm2": 4.5,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8207/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["safe"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/neuroasic-forge.md`](../../content/startups/neuroasic-forge.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/neuroasic-forge.html) · [Paper](../../docs/papers/neuroasic-forge.html) · [Lean Canvas](../../docs/lean/neuroasic-forge.html) · [Research Brief](../../docs/research/neuroasic-forge.html)
