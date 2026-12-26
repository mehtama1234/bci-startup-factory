# OPM-MEG Shield (`opmmeg-shield`)

Standalone verification service for wearable room-temperature OPM-MEG brain scanners. Checks four physical limits on every run (`residual_field_nt <= 1.0 nT`, `vapor_cell_temp_c <= 41.0 C`, `head_motion_mm <= 2.0 mm`, `seizure_source_error_mm <= 5.0 mm`), stores tenant-isolated SQLite audit records, and returns a signed SHA-256 receipt.

- **Default Port:** `8362`
- **Primary Endpoint:** `POST /api/opmmeg_shield/verify`
- **Pricing Tiers (`GET /api/pricing`):** `pilot` (60-Day Pilot, $1,500/mo, 500 checks/mo) and `site` (Site License, $4,500/mo, 5,000 checks/mo)

## Quickstart (Local Python)

```bash
python products/opmmeg-shield/server.py
```

The server listens on `http://127.0.0.1:8362` (override with `PORT=<port>` and `SF_DATA_DIR=<dir>`).

## Quickstart (Docker)

```bash
docker build -f products/opmmeg-shield/Dockerfile -t opmmeg-shield .
docker run --rm -p 8362:8362 -e PORT=8362 opmmeg-shield
```

## Run the Full Test Suite

```bash
python tests/products/test_opmmeg-shield_full_suite.py
```

## Authentication & API Examples

### 1. Issue a Bearer JWT and Verify with `curl`

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8362/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"clinic_a","actor":"physicist@clinic.org","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8362/api/opmmeg_shield/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "OPM-MEG Shield Unit-1",
    "residual_field_nt": 0.4,
    "vapor_cell_temp_c": 38.2,
    "head_motion_mm": 0.9,
    "seizure_source_error_mm": 2.6
  }'
```

### 2. Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8362"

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

auth = post_json("/api/auth/token", {"tenant_id": "clinic_a", "actor": "physicist@clinic.org"})
result = post_json(
    "/api/opmmeg_shield/verify",
    {
        "device_name": "OPM-MEG Shield Unit-1",
        "residual_field_nt": 0.4,
        "vapor_cell_temp_c": 38.2,
        "head_motion_mm": 0.9,
        "seizure_source_error_mm": 2.6,
    },
    token=auth["access_token"],
)
print(json.dumps(result, indent=2))
```

## Physical Limits Checked (`POST /api/opmmeg_shield/verify`)

| Field | Rule | Valid Range | Default Pass |
| --- | --- | --- | --- |
| `residual_field_nt` | `<= 1.0 nT` | `0.0` to `50.0` | `0.4` |
| `vapor_cell_temp_c` | `<= 41.0 C` | `20.0` to `60.0` | `38.2` |
| `head_motion_mm` | `<= 2.0 mm` | `0.0` to `25.0` | `0.9` |
| `seizure_source_error_mm` | `<= 5.0 mm` | `0.0` to `30.0` | `2.6` |

## Discovery & Shared Service Routes

- `GET /` and `GET /app` — Interactive web interface
- `GET /api/healthz` — Service liveness check
- `GET /openapi.json` — OpenAPI specification
- `GET /llms.txt` — Machine-readable product summary
- `GET /.well-known/agent.json` — Agent discovery card
- `GET /metrics` — Prometheus-format runtime counters
- `GET /api/pricing` — Pilot and site license tiers
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/token` — Account and JWT auth
- `GET /api/runs/history` and `GET /api/runs/<run_id>/verify` — Tenant audit history and receipt check

## Related Documentation

- [Plain-Language Science Writeup](../../content/startups/opmmeg-shield.md)
- [Lean Startup Guide](../../content/lean/opmmeg-shield.md)
- [Technical Paper](../../docs/papers/opmmeg-shield.html)
- [Pitch Deck](../../docs/decks/opmmeg-shield.html)
- [Lean Guide (HTML)](../../docs/lean/opmmeg-shield.html)
- [Research Notes](../../docs/research/opmmeg-shield.html)
