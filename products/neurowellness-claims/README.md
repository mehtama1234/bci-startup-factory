# NeuroWellness Claims

NeuroWellness Claims screens consumer EEG and wrist-EMG marketing copy for regulated medical-claim words that trigger FDA device enforcement, paired with consumer hardware-plus-subscription unit-economics checks. Every run evaluates both gates fail-closed and writes a SHA-256 receipt to SQLite.

## Verified pass and hold limits for wellness copy and consumer scale

`POST /api/wellness/audit` rejects payloads over 1 MiB (HTTP 413), non-finite JSON constants, empty strings, `product_name > 200` chars, `marketing_copy > 20,000` chars, or `retail_price_usd` outside `$0.01–$100,000.00`, setting `launch_clear: true` only when both checks pass:

- **FDA General Wellness claim boundary (`audit_wellness_vs_device_claims`):** scans lowercase copy against 19 trigger terms (`cure`, `cures`, `treat`, `treats`, `treatment`, `diagnose`, `diagnoses`, `prevent`, `alzheimer`, `epilepsy`, `seizure`, `adhd`, `depression`, `parkinson`, `stroke`, `ptsd`, `autism`, `fda approved`, `clinically proven to cure`). Passes only with `0` flagged terms; any hit triggers `UNAPPROVED_MEDICAL_CLAIM` (`FDA_WARNING_LETTER_RISK_BLOCK`).
- **Consumer neuromotor scale (`verify_consumer_neuromotor_scale`):** computes `hardware_gross_margin_usd = retail_price_usd - 82.0`, `sub_ltv = 14.99 * 22.0 * 0.82`, and `ltv_to_cac_ratio = (hardware_gross_margin_usd + sub_ltv) / 95.0`. Requires `ltv_to_cac_ratio >= 3.0x`, `bom_cogs_100k_usd <= $150.00`, dry-electrode impedance `<= 500.0 kOhm` (default `180.0`), and BLE 5.4 gesture latency `<= 15.0 ms` (default `11.5 ms`).

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurowellness-claims/server.py
# Default port: 8334 (override with PORT=8334)

docker build -f products/neurowellness-claims/Dockerfile -t neurowellness-claims .
docker run --rm -p 8334:8334 neurowellness-claims

python tests/products/test_neurowellness-claims_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8334/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"wellness_brand","actor":"growth@focushalo.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8334/api/wellness/audit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"product_name":"FocusHalo Consumer EEG","marketing_copy":"Supports calm focus, mindfulness practice, and everyday relaxation habits.","retail_price_usd":299.0}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8334/api/auth/token", {"tenant_id": "wellness_brand", "actor": "growth@focushalo.io"})["token"]
res = post_json(
    "http://127.0.0.1:8334/api/wellness/audit",
    {"product_name": "FocusHalo Consumer EEG", "marketing_copy": "Supports calm focus, mindfulness practice, and everyday relaxation habits.", "retail_price_usd": 299.0},
    {"Authorization": f"Bearer {token}"},
)
print(res["launch_clear"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurowellness-claims.md) · [Deck](../../docs/decks/neurowellness-claims.html) · [Whitepaper](../../docs/papers/neurowellness-claims.html) · [Lean canvas](../../docs/lean/neurowellness-claims.html) · [Research notes](../../docs/research/neurowellness-claims.html).
