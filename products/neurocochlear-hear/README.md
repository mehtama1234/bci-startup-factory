# NeuroCochlear Hear — Cochlear Force & Cranial REN Density Server

NeuroCochlear Hear verifies cochlear implant insertion push force and cranial skin-pad stimulator pulsed current density against fixed mechanical and dermal safety ceilings. Every call to `POST /api/cochlear/verify` evaluates both auditory and cranial REN gates fail-closed and writes a `SHA-256` receipt to SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroCochlear Hear

- **Input bounds:** Payloads over `1,048,576 bytes`, non-object JSON, and non-finite JSON constants return HTTP `400`. `device_name` must be `1` to `80` non-empty characters (default `"AuriLink-CI24"`). `insertion_peak_force_mn` (default `18.5 mN`) and `peak_current_ma` (default `4.2 mA`) must be positive finite numbers.
- **Cochlear insertion force ceiling:** `insertion_peak_force_mn <= 30.0 mN` (`MAX_FORCE_MN`); exceeding `30.0 mN` triggers `SCALAR_TRANSLOCATION_RISK`.
- **Cranial REN current density ceiling:** `pulsed_current_density_ma_cm2 = peak_current_ma / 16.0 cm²` must be `<= 0.50 mA/cm²` (`MAX_DENSITY_MA_CM2`, equivalent to `<= 8.0 mA` on a `16 cm²` pad); higher values trigger `DERMAL_IRRITATION_RISK`.
- **Fixed prototype baseline checks:** CIS processing latency `<= 10.0 ms` (`6.2 ms`), channel crosstalk `<= 25%` (`14%`), subcutaneous mic SNR `>= 15 dB` (`22 dB`), nightly REN adherence `>= 70%` (`86%`), and responder rate `>= 45%` (`64%`).
- **Combined verdict (`auditory_safe`):** Returns `true` only when `cochlear["passed"]`, `cranial_ren["passed"]`, `insertion_peak_force_mn <= 30.0`, and `pulsed_current_density_ma_cm2 <= 0.50` all hold.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8332; override with PORT)
python products/neurocochlear-hear/server.py

# Build and run with Docker from the repository root
docker build -f products/neurocochlear-hear/Dockerfile -t neurocochlear-hear .
docker run --rm -p 8332:8332 neurocochlear-hear

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurocochlear-hear_full_suite.py
```

## Fetch a JWT token and call the primary verification endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8332/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"ent_clinic","actor":"eng@neurocochlear.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8332/api/cochlear/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"AuriLink-CI24","insertion_peak_force_mn":18.5,"peak_current_ma":4.2}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8332"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "ent_clinic", "actor": "eng@neurocochlear.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/cochlear/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"device_name": "AuriLink-CI24", "insertion_peak_force_mn": 18.5,
                     "peak_current_ma": 4.2}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurocochlear-hear.md](../../content/startups/neurocochlear-hear.md)
- **Published artifacts:** [Deck](../../docs/decks/neurocochlear-hear.html) | [Paper](../../docs/papers/neurocochlear-hear.html) | [Lean Canvas](../../docs/lean/neurocochlear-hear.html) | [Research](../../docs/research/neurocochlear-hear.html)
