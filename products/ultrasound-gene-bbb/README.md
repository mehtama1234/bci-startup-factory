# SonoGene BBB (`ultrasound-gene-bbb`)

Standalone verification service for focused ultrasound blood-brain barrier opening in antibody and gene-therapy studies. Checks four physical safety limits on every run (`mechanical_index <= 0.80`, `skull_temp_rise_c <= 2.0 C`, `cavitation_noise_db <= 3.5 dB`, `barrier_reclosure_hours <= 24.0 h`), stores tenant-isolated SQLite audit records, and returns a signed SHA-256 receipt.

- **Default Port:** `8363`
- **Primary Endpoint:** `POST /api/ultrasound_gene_bbb/verify`
- **Pricing Tiers (`GET /api/pricing`):** `pilot` (60-Day Pilot, $1,500/mo, 500 checks/mo) and `site` (Site License, $4,500/mo, 5,000 checks/mo)

## Quickstart (Local Python)

```bash
python products/ultrasound-gene-bbb/server.py
```

The server listens on `http://127.0.0.1:8363` (override with `PORT=<port>` and `SF_DATA_DIR=<dir>`).

## Quickstart (Docker)

```bash
docker build -f products/ultrasound-gene-bbb/Dockerfile -t ultrasound-gene-bbb .
docker run --rm -p 8363:8363 -e PORT=8363 ultrasound-gene-bbb
```

## Run the Full Test Suite

```bash
python tests/products/test_ultrasound-gene-bbb_full_suite.py
```

## Authentication & API Examples

### 1. Issue a Bearer JWT and Verify with `curl`

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8363/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"trial_site_1","actor":"medphys@hospital.org","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8363/api/ultrasound_gene_bbb/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "SonoGene BBB Unit-1",
    "mechanical_index": 0.52,
    "skull_temp_rise_c": 1.1,
    "cavitation_noise_db": 1.8,
    "barrier_reclosure_hours": 12.0
  }'
```

### 2. Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8363"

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

auth = post_json("/api/auth/token", {"tenant_id": "trial_site_1", "actor": "medphys@hospital.org"})
result = post_json(
    "/api/ultrasound_gene_bbb/verify",
    {
        "device_name": "SonoGene BBB Unit-1",
        "mechanical_index": 0.52,
        "skull_temp_rise_c": 1.1,
        "cavitation_noise_db": 1.8,
        "barrier_reclosure_hours": 12.0,
    },
    token=auth["access_token"],
)
print(json.dumps(result, indent=2))
```

## Physical Limits Checked (`POST /api/ultrasound_gene_bbb/verify`)

| Field | Rule | Valid Range | Default Pass |
| --- | --- | --- | --- |
| `mechanical_index` | `<= 0.80 MI` | `0.1` to `2.0` | `0.52` |
| `skull_temp_rise_c` | `<= 2.0 C` | `0.0` to `10.0` | `1.1` |
| `cavitation_noise_db` | `<= 3.5 dB` | `0.0` to `20.0` | `1.8` |
| `barrier_reclosure_hours` | `<= 24.0 h` | `1.0` to `96.0` | `12.0` |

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

- [Plain-Language Science Writeup](../../content/startups/ultrasound-gene-bbb.md)
- [Lean Startup Guide](../../content/lean/ultrasound-gene-bbb.md)
- [Technical Paper](../../docs/papers/ultrasound-gene-bbb.html)
- [Pitch Deck](../../docs/decks/ultrasound-gene-bbb.html)
- [Lean Guide (HTML)](../../docs/lean/ultrasound-gene-bbb.html)
- [Research Notes](../../docs/research/ultrasound-gene-bbb.html)
