# CortiVision Guard

Standalone HTTP verification service for cortical visual prosthesis stimulation frames. Runs on **port 8370** and checks four tissue, seizure, and frame-rate limits on `POST /api/cortivision_phosphene/verify`.

## Physical Limits Enforced

| Field | Limit | Unit | Meaning |
| --- | --- | --- | --- |
| `charge_density_uc_cm2` | `<= 30.0` | `uC/cm2` | Electrical charge density per pulse |
| `active_contacts_simultaneous` | `<= 16` | `ch` | Contacts firing in the same instant |
| `afterdischarge_risk_pct` | `<= 1.0` | `%` | Estimated seizure after-discharge risk |
| `phosphene_refresh_hz` | `>= 15.0` | `Hz` | Minimum visual frame refresh rate |

## Quickstart (Local Python)

```bash
python products/cortivision-phosphene/server.py
```

The server listens on `http://127.0.0.1:8370` (override with `PORT`).

## Run the Full Test Suite

```bash
python tests/products/test_cortivision-phosphene_full_suite.py
```

## Docker

```bash
docker build -t cortivision-phosphene products/cortivision-phosphene
docker run --rm -p 8370:8370 cortivision-phosphene
```

## Quick API Example (`curl`)

1. Register a user and grab a bearer JWT:

```bash
curl -s -X POST http://127.0.0.1:8370/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"trial@example.com","password":"StrongPassword123!"}'
```

2. Verify a passing phosphene frame plan:

```bash
curl -s -X POST http://127.0.0.1:8370/api/cortivision_phosphene/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{
    "device_name": "CortiVision Array-01",
    "charge_density_uc_cm2": 16.0,
    "active_contacts_simultaneous": 10,
    "afterdischarge_risk_pct": 0.3,
    "phosphene_refresh_hz": 24.0
  }'
```

## Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8370"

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
    "email": "vision-lead@example.com",
    "password": "StrongPassword123!",
})
token = auth.get("access_token") or auth.get("token")

result = post_json("/api/cortivision_phosphene/verify", {
    "device_name": "CortiVision Array-01",
    "charge_density_uc_cm2": 16.0,
    "active_contacts_simultaneous": 10,
    "afterdischarge_risk_pct": 0.3,
    "phosphene_refresh_hz": 24.0,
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

- [Startup Deep-Dive](../../content/startups/cortivision-phosphene.md)
- [Technical Paper](../../docs/papers/cortivision-phosphene.html)
- [Pitch Deck](../../docs/decks/cortivision-phosphene.html)
- [Lean Startup Guide](../../docs/lean/cortivision-phosphene.html)
- [Research Notes](../../docs/research/cortivision-phosphene.html)
