# NeuroSterile Verification Bench

NeuroSterile Verification Bench runs a pre-clinical desk check pairing sterilization and sterile-barrier packaging shelf life with a 1-to-15-year rechargeable implant battery aging, charging heat, and canister swelling model. Calling `POST /api/sterile/verify` validates all six inputs fail-closed, sets `preclin_ready` to `true` only when both sterilization and battery gates pass, and logs a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Sterilization and Battery Aging

- **Sterilization and packaging (`verify_sterilization_and_packaging`):** `method` in `EtO_ISO11135` or `Gamma_ISO11137`; `astm_f1980_shelf_life_months` (`1.0` to `120.0`, default `24.0`) must be `>= 12.0` months. Fixed prototype checks: Sterility Assurance Level `<= 10^-6`, EtO residual `<= 4.0 mg`, ECH residual `<= 9.0 mg`, gamma dose `<= 15.0 kGy`, and ASTM F2096 bubble-leak pass.
- **Rechargeable battery aging (`model_implant_battery_aging`):** `cell_chemistry` in `medical_li_ion_lco` or `solid_state`; `target_years` (`1` to `15`, default `10`); `recharges_per_week` (`0.5` to `14.0`, default `5.0`).
- **In-body battery limits:** End-of-life State of Health `end_soh_pct >= 78.0%`, inductive charge warming `charge_delta_t_c <= 2.0 °C` (ISO 14708-3), and cell expansion `estimated_swelling_pct <= 8.0%`.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8323)
python products/neurosterile-hil/server.py

# Build and run with Docker from repository root
docker build -f products/neurosterile-hil/Dockerfile -t neurosterile-hil .
docker run --rm -p 8323:8323 neurosterile-hil

# Run the 6-dimension QA verification suite
python tests/products/test_neurosterile-hil_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8323/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"qa_sterile","actor":"pkg@sterile.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8323/api/sterile/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"VenoLink Stent-16","method":"EtO_ISO11135","astm_f1980_shelf_life_months":24.0,"cell_chemistry":"medical_li_ion_lco","target_years":10,"recharges_per_week":5.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8323"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "qa_sterile", "actor": "pkg@sterile.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"device_name": "VenoLink Stent-16", "method": "EtO_ISO11135", "astm_f1980_shelf_life_months": 24.0, "cell_chemistry": "medical_li_ion_lco", "target_years": 10, "recharges_per_week": 5.0}
req = urllib.request.Request(f"{base}/api/sterile/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["preclin_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurosterile-hil.md](../../content/startups/neurosterile-hil.md)
- **Collateral:** [Deck](../../docs/decks/neurosterile-hil.html) | [Paper](../../docs/papers/neurosterile-hil.html) | [Lean Canvas](../../docs/lean/neurosterile-hil.html) | [Research Notes](../../docs/research/neurosterile-hil.html)
