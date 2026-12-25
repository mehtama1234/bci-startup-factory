# NeuroVBC Outcomes

NeuroVBC Outcomes checks batches of neuro-rehabilitation milestone counts fail-closed against an 85.0% value-based care attainment threshold. It enforces exact integer row accounting, blocks passing whenever any row is unclear or unaccounted for, and writes a thread-safe SHA-256 receipt to SQLite.

## Verified pass and hold limits for milestone batch accounting

`POST /api/neurovbc-outcomes/verify` validates four non-negative integers (`total_rows`, `passed_rows`, `blocked_rows`, `unclear_rows`), each bounded to `0–1,000,000`:

- **Fail-closed input and accounting rules:** rejects booleans, nulls, strings, fractional floats, or non-finite values with HTTP 400. Computes `accounted = passed_rows + blocked_rows + unclear_rows`; returns HTTP 400 (`row_counts_exceed_total`) if `accounted > total_rows` or (`unaccounted_rows`) if `total_rows - accounted > 0`. An empty batch (`total_rows == 0`) returns `passed: false` and `pass_pct: 0.0`.
- **Exact 85.0% attainment gate:** displays `pass_pct = round((passed_rows / total_rows) * 100.0, 1)` and evaluates exact cross-multiplied threshold math `(passed_rows * 100.0) >= (85.0 * total_rows)`. Sets `passed: true` only when `total_rows > 0`, `unclear_rows == 0`, `unaccounted == 0`, and the exact 85.0% line is met.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurovbc-outcomes/server.py
# Default port: 8345 (override with PORT=8345)

docker build -f products/neurovbc-outcomes/Dockerfile -t neurovbc-outcomes .
docker run --rm -p 8345:8345 neurovbc-outcomes

python tests/products/test_neurovbc-outcomes_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8345/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"rehab_payer","actor":"auditor@vbc.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8345/api/neurovbc-outcomes/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"total_rows":20,"passed_rows":17,"blocked_rows":3,"unclear_rows":0}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8345/api/auth/token", {"tenant_id": "rehab_payer", "actor": "auditor@vbc.io"})["token"]
res = post_json(
    "http://127.0.0.1:8345/api/neurovbc-outcomes/verify",
    {"total_rows": 20, "passed_rows": 17, "blocked_rows": 3, "unclear_rows": 0},
    {"Authorization": f"Bearer {token}"},
)
print(res["passed"], res["pass_pct"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurovbc-outcomes.md) · [Deck](../../docs/decks/neurovbc-outcomes.html) · [Whitepaper](../../docs/papers/neurovbc-outcomes.html) · [Lean canvas](../../docs/lean/neurovbc-outcomes.html) · [Research notes](../../docs/research/neurovbc-outcomes.html).
