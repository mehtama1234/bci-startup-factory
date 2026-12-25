# NeuroBio Autonomic — Nerve Dosing & IEC 60601-1-2 EMC Gate Server

NeuroBio Autonomic checks bioelectronic peripheral-nerve implant parameters for biological duty cycle and cuff pressure alongside electrostatic discharge (ESD) and radiated radio-frequency (RF) immunity limits in one atomic request. Every call to `POST /api/autonomic/verify` enforces a dual-gate invariant and persists a `SHA-256` run receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroBio Autonomic

- **Input bounds:** `system_name` must be `1` to `120` non-empty characters (default `"VagoLoop-Bioelectronic"`). `stim_duty_cycle_pct` accepts `0.0` to `100.0%` (default `12.0`). `nerve_cuff_pressure_mmhg` (default `8.5`), `air_esd_kv` (default `15.0`), and `rf_immunity_v_per_m` (default `10.0`) accept finite non-negative numbers up to `1,000,000`.
- **Nerve stimulation duty cycle ceiling:** `stim_duty_cycle_pct <= 25.0%`.
- **Nerve cuff mechanical pressure ceiling:** `nerve_cuff_pressure_mmhg <= 15.0 mmHg` to stay below epineurial ischemia thresholds.
- **Air ESD immunity floor:** `air_esd_kv >= 15.0 kV` (`IEC 60601-1-2` home healthcare air-discharge level).
- **Radiated RF immunity floor:** `rf_immunity_v_per_m >= 10.0 V/m` (`IEC 60601-1-2` home healthcare field level).
- **Combined gate (`bioelec_safe`):** Returns `true` only when `autonomic_bci["passed"]` is true, `emc_iec60601["passed"]` is true, and all four numeric thresholds pass simultaneously.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8317; override with PORT)
python products/neurobio-autonomic/server.py

# Build and run with Docker from the repository root
docker build -f products/neurobio-autonomic/Dockerfile -t neurobio-autonomic .
docker run --rm -p 8317:8317 neurobio-autonomic

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurobio-autonomic_full_suite.py
```

## Fetch a JWT token and call the primary verification endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8317/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"vns_team","actor":"lead@neurobio.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8317/api/autonomic/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"system_name":"VagoLoop-Bioelectronic","stim_duty_cycle_pct":12.0,"nerve_cuff_pressure_mmhg":8.5,"air_esd_kv":15.0,"rf_immunity_v_per_m":10.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8317"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "vns_team", "actor": "lead@neurobio.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

verify_req = urllib.request.Request(f"{base}/api/autonomic/verify", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"system_name": "VagoLoop-Bioelectronic", "stim_duty_cycle_pct": 12.0,
                     "nerve_cuff_pressure_mmhg": 8.5, "air_esd_kv": 15.0,
                     "rf_immunity_v_per_m": 10.0}).encode())
print(json.loads(urllib.request.urlopen(verify_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurobio-autonomic.md](../../content/startups/neurobio-autonomic.md)
- **Published artifacts:** [Deck](../../docs/decks/neurobio-autonomic.html) | [Paper](../../docs/papers/neurobio-autonomic.html) | [Lean Canvas](../../docs/lean/neurobio-autonomic.html) | [Research](../../docs/research/neurobio-autonomic.html)
