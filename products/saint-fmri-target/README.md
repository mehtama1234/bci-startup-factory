# SAINT fMRI Target

Standalone HTTP verification service for five-day accelerated fMRI-guided TMS depression sessions. Runs on **port 8369** and checks four clinical safety limits on `POST /api/saint_fmri_target/verify`.

## Physical Limits Enforced

| Field | Limit | Unit | Meaning |
| --- | --- | --- | --- |
| `target_error_mm` | `<= 4.0` | `mm` | MRI coil-to-target placement error |
| `inter_session_break_min` | `>= 50.0` | `min` | Rest break between consecutive daily sessions |
| `motor_threshold_pct` | `<= 90.0` | `%MT` | Pulse strength as percent of motor threshold |
| `daily_pulses_count` | `<= 18000` | `pulses` | Cumulative daily magnetic pulse cap |

## Quickstart (Local Python)

```bash
python products/saint-fmri-target/server.py
```

The server listens on `http://127.0.0.1:8369` (override with `PORT`).

## Run the Full Test Suite

```bash
python tests/products/test_saint-fmri-target_full_suite.py
```

## Docker

```bash
docker build -t saint-fmri-target products/saint-fmri-target
docker run --rm -p 8369:8369 saint-fmri-target
```

## Quick API Example (`curl`)

1. Register a user and grab a bearer JWT:

```bash
curl -s -X POST http://127.0.0.1:8369/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"clinic@example.com","password":"StrongPassword123!"}'
```

2. Verify a passing five-day session plan:

```bash
curl -s -X POST http://127.0.0.1:8369/api/saint_fmri_target/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{
    "device_name": "TMS Chair-02",
    "target_error_mm": 1.8,
    "inter_session_break_min": 50.0,
    "motor_threshold_pct": 90.0,
    "daily_pulses_count": 18000
  }'
```

## Python JWT Example

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8369"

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
    "email": "psych-ops@example.com",
    "password": "StrongPassword123!",
})
token = auth.get("access_token") or auth.get("token")

result = post_json("/api/saint_fmri_target/verify", {
    "device_name": "TMS Chair-02",
    "target_error_mm": 1.8,
    "inter_session_break_min": 50.0,
    "motor_threshold_pct": 90.0,
    "daily_pulses_count": 18000,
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

- [Startup Deep-Dive](../../content/startups/saint-fmri-target.md)
- [Technical Paper](../../docs/papers/saint-fmri-target.html)
- [Pitch Deck](../../docs/decks/saint-fmri-target.html)
- [Lean Startup Guide](../../docs/lean/saint-fmri-target.html)
- [Research Notes](../../docs/research/saint-fmri-target.html)
