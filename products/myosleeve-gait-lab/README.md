# MyoSleeve Gait Lab (`myosleeve-gait-lab`)

Standalone verification server for wearable muscle-reading walking sleeves that assist foot drop. Runs on **port `8367`** and checks four physical and comfort limits through `POST /api/myosleeve_gait_lab/verify`:

- `trigger_latency_ms <= 35.0` (ms)
- `muscle_duty_cycle_pct <= 40.0` (%)
- `toe_clearance_gain_mm >= 15.0` (mm)
- `skin_irritation_pct <= 2.0` (%)

## Related Guides & Docs

- Plain-language overview: [content/startups/myosleeve-gait-lab.md](../../content/startups/myosleeve-gait-lab.md)
- Lean startup Q&A: [content/lean/myosleeve-gait-lab.md](../../content/lean/myosleeve-gait-lab.md)
- HTML pages: [Paper](../../docs/papers/myosleeve-gait-lab.html) | [Deck](../../docs/decks/myosleeve-gait-lab.html) | [Lean](../../docs/lean/myosleeve-gait-lab.html) | [Research](../../docs/research/myosleeve-gait-lab.html)

## Quickstart (Local Python)

```bash
python products/myosleeve-gait-lab/server.py
```

The server listens on `http://127.0.0.1:8367`.

## Quickstart (Docker)

```bash
docker build -t myosleeve-gait-lab products/myosleeve-gait-lab
docker run --rm -p 8367:8367 myosleeve-gait-lab
```

## Run the Automated Test Suite

```bash
python tests/products/test_myosleeve-gait-lab_full_suite.py
```

## Discovery & Health Routes

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/healthz` | Server health check |
| `GET` | `/api/pricing` | Pilot and site license tiers |
| `GET` | `/openapi.json` | OpenAPI schema |
| `GET` | `/llms.txt` | Plain-text agent summary |
| `GET` | `/.well-known/agent.json` | Agent capability card |
| `GET` | `/metrics` | Runtime metrics |

## Example: Register for a JWT and Verify a Sleeve (`curl`)

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8367/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"rehab@example.com","password":"ChangeMe123!"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8367/api/myosleeve_gait_lab/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "MyoSleeve Gait Lab Unit-1",
    "trigger_latency_ms": 18.0,
    "muscle_duty_cycle_pct": 28.0,
    "toe_clearance_gain_mm": 24.0,
    "skin_irritation_pct": 0.8
  }'
```

## Example: Python JWT Client

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8367"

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

auth = post_json("/api/auth/register", {"email": "gait@example.com", "password": "ChangeMe123!"})
result = post_json(
    "/api/myosleeve_gait_lab/verify",
    {
        "device_name": "MyoSleeve Gait Lab Unit-1",
        "trigger_latency_ms": 18.0,
        "muscle_duty_cycle_pct": 28.0,
        "toe_clearance_gain_mm": 24.0,
        "skin_irritation_pct": 0.8,
    },
    token=auth["token"],
)
print(result)
```
