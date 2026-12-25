# VenoLink Clinical Suite

VenoLink Clinical Suite screens brain-vein venogram CSV tables segment by segment against planned endovascular stent limits alongside 10-year MP35N wire fatigue and 3-tesla MRI heating threshold checks. Every accepted run saves a SHA-256 receipt in SQLite and enables downloadable PDF and ZIP reports via `GET /api/venolink/export.pdf` and `GET /api/venolink/export.zip`.

## Verified pass and hold limits for vein sizing, fatigue, and MRI screen

`POST /api/venolink/upload-vessels` (venogram CSV + default wear/MRI models) and `POST /api/venolink/verify` (standalone wear/MRI check) set `clinical_ready: true` only when every active gate passes:

- **Venogram vessel sizing (`/api/venolink/upload-vessels`):** accepts CSV up to 1 MB and 5,000 rows with `lumen_diameter_mm` (`(0, 100]`), `stenosis_pct` (`[0, 100]`), and `tortuosity_deg` (`[0, 180]`), rejecting blank or non-numeric cells. Passes when `min_lumen_diameter_mm >= 2.4 mm`, `max_lumen_diameter_mm <= 6.0 mm`, `max_stenosis_pct <= 35.0%`, and `max_tortuosity_deg <= 65.0°`.
- **10-year lead fatigue (`verify_lead_mech_fatigue`):** models `350,000,000` cycles on `MP35N_COIL` wire (`0.65%` endurance strain); requires `fatigue_safety_factor >= 2.0x` (fails above `0.325%` strain with `FATIGUE_SF_LOW`), helium leak `<= 1.0e-8 atm*cm³/s`, bend radius ratio `>= 1.5x`, and anchor pull retention `>= 2.0 N`.
- **3-tesla MRI RF screen (`verify_mri_rf_conditional`):** requires supplied `rf_tip_delta_t_c <= 2.0 °C` (default `1.15 °C`, else `ASTM_F2182_RF_HEATING_FAIL`), plus fixed force ratio `< 1.0`, torque ratio `< 1.0`, induced voltage `< 0.25 V`, and MRI-Safe switch verified.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/venolink-clinical-suite/server.py
# Default port: 8304 (override with PORT=8304)

docker build -f products/venolink-clinical-suite/Dockerfile -t venolink-clinical-suite .
docker run --rm -p 8304:8304 venolink-clinical-suite

python tests/products/test_venolink-clinical-suite_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8304/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"neurovasc_coe","actor":"md@venolink.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8304/api/venolink/upload-vessels \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"sss_case01.csv","patient_case":"CASE-01","vessels_csv":"segment,lumen_diameter_mm,stenosis_pct,tortuosity_deg\nS1,3.8,12.0,24.0\nS2,4.2,18.5,31.0\nS3,3.5,20.0,42.0"}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8304/api/auth/token", {"tenant_id": "neurovasc_coe", "actor": "md@venolink.io"})["token"]
csv_vessels = "segment,lumen_diameter_mm,stenosis_pct,tortuosity_deg\nS1,3.8,12.0,24.0\nS2,4.2,18.5,31.0\nS3,3.5,20.0,42.0"
res = post_json(
    "http://127.0.0.1:8304/api/venolink/upload-vessels",
    {"filename": "sss_case01.csv", "patient_case": "CASE-01", "vessels_csv": csv_vessels},
    {"Authorization": f"Bearer {token}"},
)
print(res["clinical_ready"], res["vessel_sizing"]["passed"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/venolink-clinical-suite.md) · [Deck](../../docs/decks/venolink-clinical-suite.html) · [Whitepaper](../../docs/papers/venolink-clinical-suite.html) · [Lean canvas](../../docs/lean/venolink-clinical-suite.html) · [Research notes](../../docs/research/venolink-clinical-suite.html).
