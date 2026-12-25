# BarrierSonix BBB

BarrierSonix BBB runs a fail-closed acoustic safety gate for focused ultrasound blood-brain barrier opening with intravenous microbubbles. Before any sonication protocol is cleared, the server checks ultrasound pressure, passive cavitation broadband noise, microbubble dose, pulse duration, and expected barrier re-closure time, then logs every decision in a SHA-256 audit ledger.

## Exact pass and hold limits enforced by the focused ultrasound gate

| Parameter | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `mechanical_index_mi` | `0.30` to `0.80` | `< 0.30` (`INSUFFICIENT_CAVITATION`), `> 0.80` (`INERTIAL_CAVITATION_HEMORRHAGE`), `< 0` returns HTTP `400` (`INVALID_MI`) |
| `pcd_broadband_emission_db` | `0.0` to `3.5 dB` | `> 3.5 dB` (`PCD_BROADBAND_TRIP` immediate sonication abort) |
| `microbubble_dose_ul_kg` | `> 0.0` to `20.0 uL/kg` | `> 20.0 uL/kg` (`MICROBUBBLE_OVERDOSE`, Definity/SonoVue ceiling) |
| `sonication_duration_s` | `> 0.0` to `600.0 s` | Out-of-domain values return HTTP `400` (`INVALID_SONICATION_DURATION`) |
| `expected_reclosure_hours` | `> 0.0` to `24.0 hours` | `> 24.0 hours` (`PROLONGED_BBB_OPENING` neuro-inflammation risk) |

Any blocked protocol trips the `bci-physics-fail-closed` policy gate and queues a high-severity item in `HitlQueue`. All outputs are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8213
python apps/barriersonix-bbb/server.py

# Build and run in Docker from the repository root
docker build -f apps/barriersonix-bbb/Dockerfile -t barriersonix-bbb .
docker run --rm -p 8213:8213 -e PORT=8213 barriersonix-bbb

# Run the 6-dimension QA test suite
python tests/startups/test_barriersonix-bbb_full_suite.py
```

## Call the primary focused ultrasound safety endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8213/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"mechanical_index_mi":0.55,"microbubble_dose_ul_kg":10.0,"pcd_broadband_emission_db":1.8,"sonication_duration_s":120.0,"expected_reclosure_hours":12.0}'
```

```python
import urllib.request, json

payload = json.dumps({
    "mechanical_index_mi": 0.55,
    "microbubble_dose_ul_kg": 10.0,
    "pcd_broadband_emission_db": 1.8,
    "sonication_duration_s": 120.0,
    "expected_reclosure_hours": 12.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8213/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["verdict"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/barriersonix-bbb.md`](../../content/startups/barriersonix-bbb.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/barriersonix-bbb.html) · [Paper](../../docs/papers/barriersonix-bbb.html) · [Lean Canvas](../../docs/lean/barriersonix-bbb.html) · [Research Brief](../../docs/research/barriersonix-bbb.html)
