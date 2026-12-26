# PelvicNerve Loop — Developer Quickstart

Standalone verification server for **PelvicNerve Loop** (`pelvic-nerve-loop`), checking four physical safety limits for battery-free closed-loop bladder nerve implants on port **8371**.

## Physical Limits Checked (`POST /api/pelvic_nerve_loop/verify`)

| JSON Field | Meaning | Limit | Valid Input Range |
| :--- | :--- | :--- | :--- |
| `wireless_power_eff_pct` | Mid-field wireless power efficiency | `>= 20.0 %` | `1.0` to `95.0` |
| `pelvic_temp_rise_c` | Local deep pelvic tissue warming | `<= 1.5 C` | `0.0` to `8.0` |
| `stim_duty_cycle_pct` | Closed-loop active stimulation duty cycle | `<= 25.0 %` | `0.0` to `100.0` |
| `lead_migration_mm` | 12-month lead position shift | `<= 2.0 mm` | `0.0` to `20.0` |

## Run Locally

```bash
python products/pelvic-nerve-loop/server.py
```

The server listens on `http://127.0.0.1:8371` (override with `PORT=8371`).

## Run with Docker

```bash
docker build -t pelvic-nerve-loop -f products/pelvic-nerve-loop/Dockerfile .
docker run --rm -p 8371:8371 pelvic-nerve-loop
```

## Run the Full Test Suite

```bash
python tests/products/test_pelvic-nerve-loop_full_suite.py
```

## Quick API Example (`curl`)

First request a short-lived JWT access token, then send a verification payload:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8371/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"uro_lab","actor":"engineer@uro_lab.org"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8371/api/pelvic_nerve_loop/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "device_name": "PelvicNerve Loop Unit-1",
    "wireless_power_eff_pct": 32.0,
    "pelvic_temp_rise_c": 0.6,
    "stim_duty_cycle_pct": 14.0,
    "lead_migration_mm": 0.8
  }'
```

## Quick API Example (Python JWT)

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8371"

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

auth = post_json("/api/auth/token", {"tenant_id": "uro_lab", "actor": "engineer@uro_lab.org"})
result = post_json(
    "/api/pelvic_nerve_loop/verify",
    {
        "device_name": "PelvicNerve Loop Unit-1",
        "wireless_power_eff_pct": 32.0,
        "pelvic_temp_rise_c": 0.6,
        "stim_duty_cycle_pct": 14.0,
        "lead_migration_mm": 0.8,
    },
    token=auth["access_token"],
)
print(json.dumps(result, indent=2))
```

## Discovery and Runtime Routes

- `GET /` and `GET /app` — interactive web checker
- `GET /landing` — product overview page
- `GET /api/healthz` — service health check
- `GET /api/pricing` — pilot and site license tiers
- `GET /openapi.json` — OpenAPI 3 specification
- `GET /.well-known/agent.json` — agent discovery card
- `GET /llms.txt` — plain-text service summary
- `GET /metrics` — Prometheus runtime counters
- `POST /api/auth/token`, `POST /api/auth/register`, `POST /api/auth/login` — JWT authentication
- `GET /api/runs/history` and `GET /api/runs/<run_id>/verify` — saved run history and receipt verification

## Related Reading

- [Startup Overview](../../content/startups/pelvic-nerve-loop.md)
- [Lean Startup Guide](../../content/lean/pelvic-nerve-loop.md)
- [Technical Paper](../../docs/papers/pelvic-nerve-loop.html)
- [Investor Deck](../../docs/decks/pelvic-nerve-loop.html)
- [Lean Brief HTML](../../docs/lean/pelvic-nerve-loop.html)
- [Research Notes](../../docs/research/pelvic-nerve-loop.html)
