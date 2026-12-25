# PulseDot Neuro

PulseDot Neuro runs a fail-closed wireless power and thermal safety check for a battery-free pea-sized epidural brain implant powered through the skull by a wearable cap for treatment-resistant depression. Every request verifies link power margin, head Specific Absorption Rate (`FCC 47 CFR 2.1093`), tissue temperature rise (`ISO 14708-3`), and multi-node TDMA timing jitter before sealing the decision in a SHA-256 audit ledger.

## Exact pass and hold limits enforced by the wireless power link gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `link_modality` | `magnetoelectric`, `inductive`, or `ultrasonic` | Unsupported modality returns `BATTERY_FREE_POWER_LINK_BLOCK` |
| `power_margin_ratio` | `>= 1.25x` (`rx_power_mw / max(implant_load_mw, 0.1)`, `2.13x` at defaults) | `< 1.25x` triggers `INSUFFICIENT_LINK_POWER` |
| Head SAR (`FCC 47 CFR 2.1093`) | `<= 1.6 W/kg` (`(tx_power_mw / 1000) * 6.5`, `0.78 W/kg` at defaults) | `> 1.6 W/kg` triggers `SAR_LIMIT_EXCEEDED` |
| Tissue heating (`ISO 14708-3`) | `<= 2.0 °C` (`tx_power_mw * 0.005 + implant_load_mw * 0.04`, `0.78 °C` at defaults) | `> 2.0 °C` triggers `ISO14708_THERMAL_EXCEEDED` |
| `tdma_sync_jitter_us` | `0.0` to `200.0 us` (`1` to `1024` distributed nodes) | `> 200.0 us` triggers `MULTI_NODE_SYNC_DRIFT` |

Any violation or out-of-domain input trips `bci-physics-fail-closed`, enqueues a high-severity review item in `HitlQueue`, and logs to `AuditLedger`. All outputs are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8210
python apps/pulsedot-neuro/server.py

# Build and run in Docker from the repository root
docker build -f apps/pulsedot-neuro/Dockerfile -t pulsedot-neuro .
docker run --rm -p 8210:8210 -e PORT=8210 pulsedot-neuro

# Run the 6-dimension QA test suite
python tests/startups/test_pulsedot-neuro_full_suite.py
```

## Call the primary wireless magnetoelectric link endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8210/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"link_modality":"magnetoelectric","tx_power_mw":120.0,"implant_depth_mm":12.0,"lateral_misalignment_mm":3.0,"implant_load_mw":4.5,"distributed_nodes":4,"tdma_sync_jitter_us":45.0}'
```

```python
import urllib.request, json

payload = json.dumps({
    "link_modality": "magnetoelectric",
    "tx_power_mw": 120.0,
    "implant_depth_mm": 12.0,
    "lateral_misalignment_mm": 3.0,
    "implant_load_mw": 4.5,
    "distributed_nodes": 4,
    "tdma_sync_jitter_us": 45.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8210/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["verdict"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/pulsedot-neuro.md`](../../content/startups/pulsedot-neuro.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/pulsedot-neuro.html) · [Paper](../../docs/papers/pulsedot-neuro.html) · [Lean Canvas](../../docs/lean/pulsedot-neuro.html) · [Research Brief](../../docs/research/pulsedot-neuro.html)
