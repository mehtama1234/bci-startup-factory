# VenoLink Stent-16

VenoLink Stent-16 is a fail-closed hemodynamic and interventional safety verifier for an endovascular stent-electrode deployed in the superior sagittal sinus via a neck vein to enable digital control in severe paralysis without craniotomy. It checks cortical vein diameter, lumen strut obstruction, dual antiplatelet therapy duration, venous wall radial-force margin, and fluoroscopy skin dose; no stent mesh or catheter delivery system has been built, and nothing is FDA-approved.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Block Code |
| --- | --- | --- | --- |
| Minimum cortical vein diameter | `4.2 mm` | `>= 2.2 mm` | `VESSEL_DIAMETER_TOO_SMALL` |
| Venous lumen strut obstruction | `11.5%` | `0.0% .. 25.0%` | `VENOUS_STENOSIS_RISK` |
| Dual antiplatelet therapy (DAPT) | `180 days` | `>= 90 days` | `DAPT_THROMBOSIS_WINDOW_SHORT` |
| Venous wall radial-force margin | `2.8x` | `>= 2.0x` | `VENOUS_WALL_PERFORATION_RISK` |
| Cath-lab fluoroscopy skin dose | `0.85 Gy` | `0.0 .. 2.0 Gy` | `FLUOROSCOPY_DOSE_EXCEEDED` |

Protocols passing all five checks return `PASS_ENDOVASCULAR_SAFE` with a deterministic `endovascular_sha256` digest. Non-finite inputs return HTTP `400`; any safety violation returns `BLOCKED_VASCULAR_HAZARD`, trips `bci-physics-fail-closed`, logs a SHA-256 entry in `AuditLedger`, and enqueues a high-severity item in `HitlQueue`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8209
python apps/venolink-stent/server.py

# Build and run in Docker from repository root
docker build -f apps/venolink-stent/Dockerfile -t venolink-stent .
docker run --rm -p 8209:8209 -e PORT=8209 venolink-stent

# Run the 6-dimension QA suite
python tests/startups/test_venolink-stent_full_suite.py
```

## Direct API examples calling the endovascular stent safety gate

```bash
curl -sS -X POST http://127.0.0.1:8209/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"vessel_diameter_mm":4.2,"stent_strut_obstruction_pct":11.5,"dapt_protocol_days":180,"radial_force_safety_factor":2.8,"fluoroscopy_skin_dose_gy":0.85}'
```

```python
import json, urllib.request

payload = {
    "vessel_diameter_mm": 4.2,
    "stent_strut_obstruction_pct": 11.5,
    "dapt_protocol_days": 180,
    "radial_force_safety_factor": 2.8,
    "fluoroscopy_skin_dose_gy": 0.85,
}
req = urllib.request.Request(
    "http://127.0.0.1:8209/api/physics/evaluate",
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
- **Canonical writeup and artifacts:** [content/startups/venolink-stent.md](../../content/startups/venolink-stent.md) · [Deck](../../docs/decks/venolink-stent.html) · [Paper](../../docs/papers/venolink-stent.html) · [Lean Canvas](../../docs/lean/venolink-stent.html) · [Research](../../docs/research/venolink-stent.html)
