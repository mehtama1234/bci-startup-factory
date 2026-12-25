# NeuroVAC & Diligence Desk

NeuroVAC & Diligence Desk evaluates a brain-device startup's cap table, cash runway to FDA IDE authorization, hospital Value Analysis Committee per-case margin, and 500-trial venture Monte Carlo risk in one fail-closed pass. Accepted runs record a SHA-256 receipt in SQLite and generate downloadable PDF investment memos and ZIP dossiers via `GET /api/diligence/export.pdf` and `GET /api/diligence/export.zip`.

## Verified pass and hold limits for hospital margin and venture runway

`POST /api/diligence/evaluate` and `POST /api/diligence/upload-dataroom` set `investable: true` only when every active gate passes with finite numbers:

- **Upload gate (`/api/diligence/upload-dataroom`):** rejects files over 2 MB (`2,000,000` bytes) or cap tables over 5,000 rows; cap-table CSV passes when founder/common ownership `>= 20.0%`; cash-summary JSON passes when implied runway `(cash + grants) / max(0.05, monthly_burn) >= 18.0` months.
- **Hospital VAC & CoE gate (`model_hospital_reimburse_ops`):** requires positive hospital per-case margin (`$64,500 − device_asp − $19,500 > $0`), CoE breakeven `<= 12.0` cases/year (`$48,000 / margin`), CMS-0057-F prior-authorization turnaround `<= 14.0` days, commercial appeal overturn `>= 65.0%`, and manufacturer gross margin after Field Clinical Engineer overhead `>= 65.0%`.
- **Venture runway gate (`model_bci_venture_runway`):** requires non-dilutive grant share `>= 20.0%`, total runway `>= 18.0` months, at least `3.0` months buffer past month-20 FDA IDE (`>= 23.0` months total), post-Series A founder ownership `>= 40.0%`, and R&D burn multiple `<= 1.60×`.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurovac-diligence/server.py
# Default port: 8303 (override with PORT=8303)

docker build -f products/neurovac-diligence/Dockerfile -t neurovac-diligence .
docker run --rm -p 8303:8303 neurovac-diligence

python tests/products/test_neurovac-diligence_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8303/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"vc_fund","actor":"partner@fund.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8303/api/diligence/evaluate \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"startup_name":"VenoLink Stent-16","modality":"endovascular","available_cash_usd_m":28.0,"non_dilutive_grants_usd_m":7.5,"monthly_burn_usd_m":0.95,"device_asp_usd":38000.0}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8303/api/auth/token", {"tenant_id": "vc_fund", "actor": "partner@fund.io"})["token"]
res = post_json(
    "http://127.0.0.1:8303/api/diligence/evaluate",
    {"startup_name": "VenoLink Stent-16", "modality": "endovascular", "available_cash_usd_m": 28.0, "non_dilutive_grants_usd_m": 7.5, "monthly_burn_usd_m": 0.95, "device_asp_usd": 38000.0},
    {"Authorization": f"Bearer {token}"},
)
print(res["investable"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurovac-diligence.md) · [Deck](../../docs/decks/neurovac-diligence.html) · [Whitepaper](../../docs/papers/neurovac-diligence.html) · [Lean canvas](../../docs/lean/neurovac-diligence.html) · [Research notes](../../docs/research/neurovac-diligence.html).
