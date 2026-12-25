# NeuroTrial Ops

NeuroTrial Ops audits multi-center brain-implant screening lists, simulates staggered hospital enrollment toward Last-Patient-In, and checks ClinicalTrials.gov PRS and FDA Section 522 post-approval registry compliance. Each accepted run records a SHA-256 receipt in SQLite and enables downloadable PDF and ZIP reports via `GET /api/trial/export.pdf` and `GET /api/trial/export.zip`.

## Verified pass and hold limits for enrollment and registry compliance

`POST /api/trial/orchestrate` and `POST /api/trial/upload-cohort` set `trial_ready: true` only when every active gate passes:

- **Screening CSV intake (`/api/trial/upload-cohort`):** UTF-8 CSV up to 2 MB and 25,000 rows (`site_id`/`site`, `arm`/`implant_arm`, `eligible`/`included`); rejects NUL bytes or empty files; passes when `eligible > 0` and screen-failure rate `<= 45.0%`.
- **Multi-center enrollment ramp:** `target_enrollment` (`5–500`, default `40`), `clinical_sites` (`1–60`, default `8`), `target_lpi_months` (`1–48`, default `18`); models staggered site activation around `4.0` months at `0.72` enrolled/active site/month; passes when `projected_lpi_month <= target_lpi_months`, else `ENROLLMENT_SLIP_ADD_SITES`.
- **ClinicalTrials.gov PRS (FDAAA 801):** registration `<= 21` days from First-Patient-In (`0–365`), primary safety and efficacy endpoints defined, independent DSMB majority, results reporting `<= 12` months from Primary Completion Date, lay summary Flesch-Kincaid grade `<= 9.0` (`1.0–20.0`), else `CTGOV_COMPLIANCE_HOLD`.
- **FDA Section 522 post-approval registry:** 5-year follow-up retention `>= 85.0%`, 5-year explant-free survival `>= 90.0%`, real-world to pivotal SAE ratio `<= 1.25×`, UDI/GUDID linkage `>= 99.0%`, PAS report delay `<= 30` days, else `FDA_522_SURVEILLANCE_HOLD`.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurotrial-ops/server.py
# Default port: 8305 (override with PORT=8305)

docker build -f products/neurotrial-ops/Dockerfile -t neurotrial-ops .
docker run --rm -p 8305:8305 neurotrial-ops

python tests/products/test_neurotrial-ops_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8305/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"trial_alpha","actor":"ops@trial.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8305/api/trial/orchestrate \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"trial_name":"Pivotal-BCI-01","target_enrollment":40,"clinical_sites":8,"target_lpi_months":18,"days_from_fpi_to_registration":7,"lay_summary_fk_grade":7.8,"enrolled_commercial_patients":240,"followup_retention_5yr_pct":89.5,"explant_free_survival_5yr_pct":94.2}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8305/api/auth/token", {"tenant_id": "trial_alpha", "actor": "ops@trial.io"})["token"]
res = post_json(
    "http://127.0.0.1:8305/api/trial/orchestrate",
    {"trial_name": "Pivotal-BCI-01", "target_enrollment": 40, "clinical_sites": 8, "target_lpi_months": 18, "days_from_fpi_to_registration": 7, "lay_summary_fk_grade": 7.8, "followup_retention_5yr_pct": 89.5, "explant_free_survival_5yr_pct": 94.2},
    {"Authorization": f"Bearer {token}"},
)
print(res["trial_ready"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurotrial-ops.md) · [Deck](../../docs/decks/neurotrial-ops.html) · [Whitepaper](../../docs/papers/neurotrial-ops.html) · [Lean canvas](../../docs/lean/neurotrial-ops.html) · [Research notes](../../docs/research/neurotrial-ops.html).
