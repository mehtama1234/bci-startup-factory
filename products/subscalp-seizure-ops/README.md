# SubScalp Seizure Ops (`subscalp-seizure-ops`)

Standalone verification server for under-the-skin long-term seizure monitoring units. Runs on **port `8365`** and checks four clinical limits through `POST /api/subscalp_seizure_ops/verify`:

- `seizure_sensitivity_pct >= 85.0` (%)
- `false_alarms_per_day <= 1.0` (/day)
- `battery_life_months >= 18.0` (mo)
- `neurologist_review_min_mo <= 15.0` (min)

## Related Guides & Docs

- Plain-language overview: [content/startups/subscalp-seizure-ops.md](../../content/startups/subscalp-seizure-ops.md)
- Lean startup Q&A: [content/lean/subscalp-seizure-ops.md](../../content/lean/subscalp-seizure-ops.md)
- HTML pages: [Paper](../../docs/papers/subscalp-seizure-ops.html) | [Deck](../../docs/decks/subscalp-seizure-ops.html) | [Lean](../../docs/lean/subscalp-seizure-ops.html) | [Research](../../docs/research/subscalp-seizure-ops.html)

## Quickstart (Local Python)

```bash
python products/subscalp-seizure-ops/server.py
```

The server listens on `http://127.0.0.1:8365`.

## Quickstart (Docker)

```bash
docker build -t subscalp-seizure-ops products/subscalp-seizure-ops
docker run --rm -p 8365:8365 subscalp-seizure-ops
```

## Run the Automated Test Suite

```bash
python tests/products/test_subscalp-seizure-ops_full_suite.py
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

## Example: Register for a JWT and Verify a Device (`curl`)

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8365/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"clinic@example.com","password":"ChangeMe123!"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8365/api/subscalp_seizure_ops/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "SubScalp Unit-1",
    "seizure_sensitivity_pct": 92.0,
    "false_alarms_per_day": 0.3,
    "battery_life_months": 28.0,
    "neurologist_review_min_mo": 8.5
  }'
```

## Example: Python JWT Client

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8365"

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

auth = post_json("/api/auth/register", {"email": "ops@example.com", "password": "ChangeMe123!"})
result = post_json(
    "/api/subscalp_seizure_ops/verify",
    {
        "device_name": "SubScalp Unit-1",
        "seizure_sensitivity_pct": 92.0,
        "false_alarms_per_day": 0.3,
        "battery_life_months": 28.0,
        "neurologist_review_min_mo": 8.5,
    },
    token=auth["token"],
)
print(result)
```
