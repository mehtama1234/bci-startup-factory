# SteerDBS Neuro

SteerDBS Neuro is a fail-closed directional current-steering verifier for segmented deep brain stimulation leads targeting the subthalamic nucleus (STN) or globus pallidus internus (GPi) in Parkinson's disease and tremor. It enforces Volume of Tissue Activated (VTA) coverage, internal capsule spillover, therapeutic window, and multiple independent current control (MICC) balance bounds; no lead, chest pulse generator, or clinical programmer has been built, and nothing is FDA-approved.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Block Code |
| --- | --- | --- | --- |
| Segmented radial contact count | `8` | Integer `3 .. 64` | `DIRECTIONAL_DBS_INVALID_INPUT_BLOCK` |
| Target nucleus VTA overlap | `82.0%` | `>= 70.0%` | `LOW_TARGET_VTA` |
| Internal capsule fiber spillover | `4.5%` | `<= 10.0%` | `CAPSULAR_SIDE_EFFECT_RISK` |
| Clinical therapeutic window | `2.4 mA` | `>= 1.5 mA` (`<= 20.0 mA`) | `NARROW_THERAPEUTIC_WINDOW` |
| Independent current-source imbalance | `0.3%` | `<= 1.0%` | `MICC_IMBALANCE` |

Configurations passing all checks return `DIRECTIONAL_DBS_VTA_PASS`. Any failure returns `DIRECTIONAL_DBS_SPILLOVER_BLOCK` (or `DIRECTIONAL_DBS_INVALID_INPUT_BLOCK`), trips `bci-physics-fail-closed`, appends a SHA-256 entry to `AuditLedger`, and enqueues a high-severity review item in `HitlQueue`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8214
python apps/steerdbs-neuro/server.py

# Build and run in Docker from repository root
docker build -f apps/steerdbs-neuro/Dockerfile -t steerdbs-neuro .
docker run --rm -p 8214:8214 -e PORT=8214 steerdbs-neuro

# Run the 6-dimension QA suite
python tests/startups/test_steerdbs-neuro_full_suite.py
```

## Direct API examples calling the directional DBS current-steering gate

```bash
curl -sS -X POST http://127.0.0.1:8214/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"segmented_contacts":8,"target_vta_overlap_pct":82.0,"internal_capsule_spillover_pct":4.5,"therapeutic_window_ma":2.4,"micc_imbalance_pct":0.3}'
```

```python
import json, urllib.request

payload = {
    "segmented_contacts": 8,
    "target_vta_overlap_pct": 82.0,
    "internal_capsule_spillover_pct": 4.5,
    "therapeutic_window_ma": 2.4,
    "micc_imbalance_pct": 0.3,
}
req = urllib.request.Request(
    "http://127.0.0.1:8214/api/physics/evaluate",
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
- **Canonical writeup and artifacts:** [content/startups/steerdbs-neuro.md](../../content/startups/steerdbs-neuro.md) · [Deck](../../docs/decks/steerdbs-neuro.html) · [Paper](../../docs/papers/steerdbs-neuro.html) · [Lean Canvas](../../docs/lean/steerdbs-neuro.html) · [Research](../../docs/research/steerdbs-neuro.html)
