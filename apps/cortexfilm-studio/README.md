# CortexFilm Studio

CortexFilm Studio runs a fail-closed mechanical and electrical check for thin-film polyimide subdural micro-ECoG surface arrays used in intraoperative speech and motor mapping. Every evaluation verifies film thickness for non-compressive cortical conformability, 1 kHz electrode site impedance, and high-gamma spatial Nyquist contact pitch before logging the outcome in a SHA-256 audit ledger.

## Exact pass and hold limits enforced by the thin-film ECoG gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `film_thickness_um` | `> 0.0` to `25.0 um` | `> 25.0 um` fails the non-compressive Kirchhoff bending stiffness gate (`E = 2.8 GPa`, `nu = 0.34`) |
| 1 kHz electrode impedance | `<= 150.0 kOhm` (`22.92 kOhm` at `50.0 um` diameter) | `> 150.0 kOhm` (`Z = 45000 / (pi * (d / 2)^2)`) exceeds the micro-ECoG noise floor |
| `site_pitch_um` | `> 0.0` to `1000.0 um` (`1.0 mm`) | `> 1000.0 um` fails `high_gamma_nyquist_ok` for `70–150 Hz` cortical mapping |
| Geometry validation | Finite strictly positive numbers | Zero, negative, boolean, `NaN`, or `Infinity` inputs return HTTP `400` |

Any failed evaluation trips `bci-physics-fail-closed` and enqueues a high-severity item in `HitlQueue`. All outputs are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8205
python apps/cortexfilm-studio/server.py

# Build and run in Docker from the repository root
docker build -f apps/cortexfilm-studio/Dockerfile -t cortexfilm-studio .
docker run --rm -p 8205:8205 -e PORT=8205 cortexfilm-studio

# Run the 6-dimension QA test suite
python tests/startups/test_cortexfilm-studio_full_suite.py
```

## Call the primary subdural ECoG geometry endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8205/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"film_thickness_um":12.0,"electrode_diameter_um":50.0,"site_pitch_um":400.0}'
```

```python
import urllib.request, json

payload = json.dumps({
    "film_thickness_um": 12.0,
    "electrode_diameter_um": 50.0,
    "site_pitch_um": 400.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8205/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["safe"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/cortexfilm-studio.md`](../../content/startups/cortexfilm-studio.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/cortexfilm-studio.html) · [Paper](../../docs/papers/cortexfilm-studio.html) · [Lean Canvas](../../docs/lean/cortexfilm-studio.html) · [Research Brief](../../docs/research/cortexfilm-studio.html)
