# Home tDCS Guard (`home-tdcs-safety`)

Standalone safety verification server for at-home forehead electrical stimulation headsets. Runs on **port `8366`** and checks four electrical and adherence limits through `POST /api/home_tdcs_safety/verify`:

- `sponge_impedance_kohm <= 15.0` (kOhm)
- `peak_current_ma <= 2.0` (mA)
- `session_duration_min <= 30.0` (min)
- `weekly_adherence_pct >= 80.0` (%)

## Related Guides & Docs

- Plain-language overview: [content/startups/home-tdcs-safety.md](../../content/startups/home-tdcs-safety.md)
- Lean startup Q&A: [content/lean/home-tdcs-safety.md](../../content/lean/home-tdcs-safety.md)
- HTML pages: [Paper](../../docs/papers/home-tdcs-safety.html) | [Deck](../../docs/decks/home-tdcs-safety.html) | [Lean](../../docs/lean/home-tdcs-safety.html) | [Research](../../docs/research/home-tdcs-safety.html)

## Quickstart (Local Python)

```bash
python products/home-tdcs-safety/server.py
```

The server listens on `http://127.0.0.1:8366`.

## Quickstart (Docker)

```bash
docker build -t home-tdcs-safety products/home-tdcs-safety
docker run --rm -p 8366:8366 home-tdcs-safety
```

## Run the Automated Test Suite

```bash
python tests/products/test_home-tdcs-safety_full_suite.py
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

## Example: Register for a JWT and Verify a Headset (`curl`)

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8366/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"psych@example.com","password":"ChangeMe123!"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8366/api/home_tdcs_safety/verify \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "Home tDCS Guard Unit-1",
    "sponge_impedance_kohm": 7.5,
    "peak_current_ma": 1.8,
    "session_duration_min": 25.0,
    "weekly_adherence_pct": 88.0
  }'
```

## Example: Python JWT Client

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8366"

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

auth = post_json("/api/auth/register", {"email": "clinic@example.com", "password": "ChangeMe123!"})
result = post_json(
    "/api/home_tdcs_safety/verify",
    {
        "device_name": "Home tDCS Guard Unit-1",
        "sponge_impedance_kohm": 7.5,
        "peak_current_ma": 1.8,
        "session_duration_min": 25.0,
        "weekly_adherence_pct": 88.0,
    },
    token=auth["token"],
)
print(result)
```
