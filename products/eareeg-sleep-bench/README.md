# EarEEG Sleep Bench (`eareeg-sleep-bench`)

Standalone verification service for in-ear EEG sleep earbuds and phase-locked slow-wave audio stimulation. Checks four physical limits on every run (`contact_impedance_kohm <= 50.0 kOhm`, `jaw_artifact_rejection_pct >= 90.0%`, `phase_lock_error_deg <= 25.0 deg`, `earbud_temp_rise_c <= 1.5 C`), stores tenant-isolated SQLite audit records, and returns a signed SHA-256 receipt.

- **Default Port:** `8364`
- **Primary Endpoint:** `POST /api/eareeg_sleep_bench/verify`
- **Pricing Tiers (`GET /api/pricing`):** `pilot` (60-Day Pilot, $1,500/mo, 500 checks/mo) and `site` (Site License, $4,500/mo, 5,000 checks/mo)

## Quickstart (Local Python)

```bash
python products/eareeg-sleep-bench/server.py
```

The server listens on `http://127.0.0.1:8364` (override with `PORT=<port>` and `SF_DATA_DIR=<dir>`).

## Quickstart (Docker)

```bash
docker build -f products/eareeg-sleep-bench/Dockerfile -t eareeg-sleep-bench .
docker run --rm -p 8364:8364 -e PORT=8364 eareeg-sleep-bench
```

## Run the Full Test Suite

```bash
python tests/products/test_eareeg-sleep-bench_full_suite.py
```

## Authentication & API Examples

### 1. Issue a Bearer JWT and Verify with `curl`

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8364/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"sleep_lab_1","actor":"engineer@sleeplab.org","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8364/api/eareeg_sleep_bench/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "EarEEG Sleep Bench Unit-1",
    "contact_impedance_kohm": 22.0,
    "jaw_artifact_rejection_pct": 95.5,
    "phase_lock_error_deg": 11.0,
    "earbud_temp_rise_c": 0.7
  }'
```

### 2. Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8364"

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

auth = post_json("/api/auth/token", {"tenant_id": "sleep_lab_1", "actor": "engineer@sleeplab.org"})
result = post_json(
    "/api/eareeg_sleep_bench/verify",
    {
        "device_name": "EarEEG Sleep Bench Unit-1",
        "contact_impedance_kohm": 22.0,
        "jaw_artifact_rejection_pct": 95.5,
        "phase_lock_error_deg": 11.0,
        "earbud_temp_rise_c": 0.7,
    },
    token=auth["access_token"],
)
print(json.dumps(result, indent=2))
```

## Physical Limits Checked (`POST /api/eareeg_sleep_bench/verify`)

| Field | Rule | Valid Range | Default Pass |
| --- | --- | --- | --- |
| `contact_impedance_kohm` | `<= 50.0 kOhm` | `1.0` to `500.0` | `22.0` |
| `jaw_artifact_rejection_pct` | `>= 90.0 %` | `0.0` to `100.0` | `95.5` |
| `phase_lock_error_deg` | `<= 25.0 deg` | `0.0` to `180.0` | `11.0` |
| `earbud_temp_rise_c` | `<= 1.5 C` | `0.0` to `8.0` | `0.7` |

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

- [Plain-Language Science Writeup](../../content/startups/eareeg-sleep-bench.md)
- [Lean Startup Guide](../../content/lean/eareeg-sleep-bench.md)
- [Technical Paper](../../docs/papers/eareeg-sleep-bench.html)
- [Pitch Deck](../../docs/decks/eareeg-sleep-bench.html)
- [Lean Guide (HTML)](../../docs/lean/eareeg-sleep-bench.html)
- [Research Notes](../../docs/research/eareeg-sleep-bench.html)
