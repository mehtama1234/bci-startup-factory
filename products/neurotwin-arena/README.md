# NeuroTwin Arena

NeuroTwin Arena simulates deterministic virtual cohorts of 5 to 200 subjects across seven brain-computer interface modalities over 6 to 36 months to model glial scar impedance, signal-to-noise decay, and Kaplan-Meier safety survival. Each run evaluates fail-closed clinical stability gates, ranks modalities on an arena benchmark, and logs a SHA-256 receipt in SQLite.

## Verified pass and hold limits for virtual cohort durability

`POST /api/twin/simulate` rejects payloads above 1 MiB (HTTP 413), non-finite JSON constants, booleans passed as numbers, and unsupported modalities:

- **Input bounds:** `modality` in `{ecog, intracortical, endovascular, tfus, fnirs, optogenetics, retinal}` (default `ecog`); `cohort_size` `5–200` (default `40`); `follow_up_months` `6–36` (default `12`); `glial_rate_multiplier` `0.3–3.0` (default `1.0`); `pccp_auto_recalibration` boolean (default `true`); `inject_sae_burst` boolean (default `false`, multiplies monthly SAE hazard by `2.6×`); integer `seed` `0–2,147,483,647` (default `2026`).
- **Dual pass/hold gates:** all percentages must be finite in `[0, 100]` with a populated leaderboard. `twin_ready` requires 12-month Kaplan-Meier SAE-free survival `>= 80.0%`. `safety_gate_passed` requires 12-month SAE-free survival `>= 85.0%`, end-of-study SNR retention `>= 68.0%`, and verdict `COHORT_TWIN_STABLE` (otherwise `COHORT_TWIN_SAFETY_CONFLICT` or `COHORT_TWIN_DRIFT_WARNING`).

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurotwin-arena/server.py
# Default port: 8336 (override with PORT=8336)

docker build -f products/neurotwin-arena/Dockerfile -t neurotwin-arena .
docker run --rm -p 8336:8336 neurotwin-arena

python tests/products/test_neurotwin-arena_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8336/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"twin_lab","actor":"sim@neurotwin.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8336/api/twin/simulate \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"modality":"ecog","cohort_size":40,"follow_up_months":12,"glial_rate_multiplier":1.0,"pccp_auto_recalibration":true,"inject_sae_burst":false,"seed":2026}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8336/api/auth/token", {"tenant_id": "twin_lab", "actor": "sim@neurotwin.io"})["token"]
res = post_json(
    "http://127.0.0.1:8336/api/twin/simulate",
    {"modality": "ecog", "cohort_size": 40, "follow_up_months": 12, "glial_rate_multiplier": 1.0, "pccp_auto_recalibration": True, "inject_sae_burst": False, "seed": 2026},
    {"Authorization": f"Bearer {token}"},
)
print(res["twin_ready"], res["safety_gate_passed"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurotwin-arena.md) · [Deck](../../docs/decks/neurotwin-arena.html) · [Whitepaper](../../docs/papers/neurotwin-arena.html) · [Lean canvas](../../docs/lean/neurotwin-arena.html) · [Research notes](../../docs/research/neurotwin-arena.html).
