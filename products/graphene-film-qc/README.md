# GrapheneFilm QC

Standalone HTTP verification service for thin-film graphene brain-surface electrode lots. Runs on **port 8368** and checks four benchtop acceptance limits on `POST /api/graphene_film_qc/verify`.

## Physical Limits Enforced

| Field | Limit | Unit | Meaning |
| --- | --- | --- | --- |
| `charge_injection_mc_cm2` | `<= 1.5` | `mC/cm2` | Safe charge injection per pulse |
| `soak_impedance_drift_pct` | `<= 15.0` | `%` | 90-day warm saline resistance drift |
| `min_bend_radius_mm` | `<= 1.0` | `mm` | Tightest bend radius without cracking |
| `pinhole_leak_na` | `<= 5.0` | `nA` | Insulation pinhole leakage current |

## Quickstart (Local Python)

```bash
python products/graphene-film-qc/server.py
```

The server listens on `http://127.0.0.1:8368` (override with `PORT`).

## Run the Full Test Suite

```bash
python tests/products/test_graphene-film-qc_full_suite.py
```

## Docker

```bash
docker build -t graphene-film-qc products/graphene-film-qc
docker run --rm -p 8368:8368 graphene-film-qc
```

## Quick API Example (`curl`)

1. Register a user and grab a bearer JWT:

```bash
curl -s -X POST http://127.0.0.1:8368/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"lab@example.com","password":"StrongPassword123!"}'
```

2. Verify a passing graphene lot:

```bash
curl -s -X POST http://127.0.0.1:8368/api/graphene_film_qc/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{
    "device_name": "GrapheneFilm Lot-04",
    "charge_injection_mc_cm2": 0.85,
    "soak_impedance_drift_pct": 6.2,
    "min_bend_radius_mm": 0.45,
    "pinhole_leak_na": 1.2
  }'
```

## Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8368"

def post_json(path, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

auth = post_json("/api/auth/register", {
    "email": "qc-lead@example.com",
    "password": "StrongPassword123!",
})
token = auth.get("access_token") or auth.get("token")

result = post_json("/api/graphene_film_qc/verify", {
    "device_name": "GrapheneFilm Lot-04",
    "charge_injection_mc_cm2": 0.85,
    "soak_impedance_drift_pct": 6.2,
    "min_bend_radius_mm": 0.45,
    "pinhole_leak_na": 1.2,
}, token=token)
print(result)
```

## Discovery and Health Routes

- `GET /api/healthz` — Service liveness and timestamp
- `GET /openapi.json` — OpenAPI schema
- `GET /llms.txt` — Machine-readable product summary
- `GET /.well-known/agent.json` — Agent discovery card
- `GET /metrics` — Prometheus-format runtime metrics
- `GET /api/pricing` — Pilot and site license tiers

## Related Documentation

- [Startup Deep-Dive](../../content/startups/graphene-film-qc.md)
- [Technical Paper](../../docs/papers/graphene-film-qc.html)
- [Pitch Deck](../../docs/decks/graphene-film-qc.html)
- [Lean Startup Guide](../../docs/lean/graphene-film-qc.html)
- [Research Notes](../../docs/research/graphene-film-qc.html)
