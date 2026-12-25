# NeuroStim Closed-Loop

NeuroStim Closed-Loop runs a pre-clinical design gate checking biomarker accuracy, daily electrical charge limits, pain-reduction floors, and pediatric skull-thickness margins across psychiatric adaptive DBS, chronic neuropathic pain, and child epilepsy RNS. Calling `POST /api/stim/audit` validates `program_name` and six numeric inputs fail-closed, sets `therapy_safe` to `true` only when all three modules pass, and stores a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds Across Three Adaptive Therapies

- **Psychiatric adaptive DBS (`verify_psych_biomarker_dbs`):** `biomarker_auc >= 0.80` (`0.0` to `1.0`, default `0.87`) and `daily_charge_budget_mc <= 15.0 mC/day` (`0.0` to `100.0`, default `8.4`). Fixed prototype guardrails: false-positive stimulation `<= 1.0/hr`, circadian sleep lockout active, hypomania alert watchdog active.
- **Chronic neuropathic pain (`verify_pain_biomarker_bci`):** `pain_biomarker_auc >= 0.82` (`0.0` to `1.0`, default `0.88`) and `nrs_pain_reduction_pct >= 30.0%` (`0.0` to `100.0`, default `46.0`). Fixed guardrails: missed breakthrough pain `<= 10.0%`, MME opioid reduction `>= 25.0%`, paresthesia-free mode verified.
- **Pediatric epilepsy RNS (`verify_pediatric_rns_growth`):** `patient_age_years` (`1` to `17`, default `9`, context only) and `skull_thickness_mm >= 4.0 mm` (`0.5` to `15.0`, default `5.2`). Fixed guardrails: lead growth slack `>= 15.0 mm`, seizure latency `<= 1.5 s`, seizure reduction `>= 50.0%`, FDA 21 CFR 50 Subpart D assent and pediatric DSMB active.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8312)
python products/neurostim-closedloop/server.py

# Build and run with Docker from repository root
docker build -f products/neurostim-closedloop/Dockerfile -t neurostim-closedloop .
docker run --rm -p 8312:8312 neurostim-closedloop

# Run the 6-dimension QA verification suite
python tests/products/test_neurostim-closedloop_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8312/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"stim_eng","actor":"dbs@stim.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8312/api/stim/audit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"program_name":"NeuroStim-Adaptive-v4","biomarker_auc":0.87,"daily_charge_budget_mc":8.4,"pain_biomarker_auc":0.88,"nrs_pain_reduction_pct":46.0,"patient_age_years":9,"skull_thickness_mm":5.2}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8312"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "stim_eng", "actor": "dbs@stim.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"program_name": "NeuroStim-Adaptive-v4", "biomarker_auc": 0.87, "daily_charge_budget_mc": 8.4, "pain_biomarker_auc": 0.88, "nrs_pain_reduction_pct": 46.0, "patient_age_years": 9, "skull_thickness_mm": 5.2}
req = urllib.request.Request(f"{base}/api/stim/audit", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["therapy_safe"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurostim-closedloop.md](../../content/startups/neurostim-closedloop.md)
- **Collateral:** [Deck](../../docs/decks/neurostim-closedloop.html) | [Paper](../../docs/papers/neurostim-closedloop.html) | [Lean Canvas](../../docs/lean/neurostim-closedloop.html) | [Research Notes](../../docs/research/neurostim-closedloop.html)
