# NeuroReimburse & Payer OS

NeuroReimburse & Payer OS audits uploaded insurance claims CSV batches for denial rate and net payment realization, then pairs those figures with a Medicare hospital margin and billing-code model. It exposes `POST /api/reimburse/upload-claims`, `POST /api/reimburse/model`, and binary report exports (`GET /api/reimburse/export.pdf`, `GET /api/reimburse/export.zip`), logging a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Claims Audits and Margin Math

- **Claims CSV batch audit (`POST /api/reimburse/upload-claims`):** Accepts a `claims_csv` string up to `5 MB` with `billed_usd`, `paid_usd`, `status`, plus optional `cpt_code` (default `61867`) and `payer` (default `Medicare_MAC`). Passes only when `denial_rate_pct <= 25.0%` and `total_paid_usd > 0.0` (rows with `den` or `reject` in `status` count as denied).
- **Hospital headroom floor (`UNDERWATER_DRG`):** Holds if `total_hospital_reimb_usd - device_asp_usd < $5,000` per case (defaults: `device_asp_usd = $34,000`, `ms_drg_base_payment_usd = $42,000`, combining MS-DRG base payment and CMS NTAP add-on).
- **Payer denial and coding flags (`POST /api/reimburse/model`):** Triggers `PRIOR_AUTH_BOTTLENECK` when `prior_auth_denial_rate_pct > 35.0%`, and triggers `REIMBURSEMENT_VALLEY_OF_DEATH` when both `existing_cpt_category_i` and `fda_breakthrough_designated` are `false`.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8309)
python products/neuroreimburse-pro/server.py

# Build and run with Docker from repository root
docker build -f products/neuroreimburse-pro/Dockerfile -t neuroreimburse-pro .
docker run --rm -p 8309:8309 neuroreimburse-pro

# Run the 6-dimension QA verification suite
python tests/products/test_neuroreimburse-pro_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8309/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"payer_ops","actor":"access@reimburse.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8309/api/reimburse/upload-claims \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"q1_claims.csv","device_name":"VenoLink Stent-16","device_asp_usd":34000,"ms_drg_base_payment_usd":42000,"claims_csv":"cpt_code,payer,billed_usd,paid_usd,status\n61867,Medicare_MAC,48000,41500,approved\n61867,Commercial_A,48000,0,denied\n61867,Medicare_MAC,48000,42000,approved\n61867,Commercial_B,48000,39000,approved\n61867,Medicare_MAC,48000,42000,approved"}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8309"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "payer_ops", "actor": "access@reimburse.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

csv_text = "cpt_code,payer,billed_usd,paid_usd,status\n61867,Medicare_MAC,48000,41500,approved\n61867,Commercial_A,48000,0,denied\n61867,Medicare_MAC,48000,42000,approved\n61867,Commercial_B,48000,39000,approved\n61867,Medicare_MAC,48000,42000,approved"
payload = {"filename": "q1_claims.csv", "device_name": "VenoLink Stent-16", "device_asp_usd": 34000.0, "ms_drg_base_payment_usd": 42000.0, "claims_csv": csv_text}
req = urllib.request.Request(f"{base}/api/reimburse/upload-claims", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["market_access_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroreimburse-pro.md](../../content/startups/neuroreimburse-pro.md)
- **Collateral:** [Deck](../../docs/decks/neuroreimburse-pro.html) | [Paper](../../docs/papers/neuroreimburse-pro.html) | [Lean Canvas](../../docs/lean/neuroreimburse-pro.html) | [Research Notes](../../docs/research/neuroreimburse-pro.html)
