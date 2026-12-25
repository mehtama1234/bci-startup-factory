# NeuroSafety Bench

NeuroSafety Bench screens implant hardware bench logs and typed peak readings against MRI radio-frequency tip heating, wireless charger thermal limits, and cyclic lead-fatigue margins before accredited laboratory testing. It exposes `POST /api/safety/upload-benchlog`, `POST /api/safety/verify`, and printable exports (`GET /api/safety/export.pdf`, `GET /api/safety/export.zip`), storing a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Thermal and Fatigue Checks

- **Bench log CSV screening (`POST /api/safety/upload-benchlog`):** Accepts `bench_csv` up to `2 MB` and `50,000` rows with `rf_tip_delta_t_c`, `skin_temp_c`, `coil_delta_t_c`, and `strain_pct`. Extracts peak values assuming `3.0 T` MRI, `MP35N_COIL` wire, and `10` service years, holding if `rf_tip_delta_t_c > 2.0 °C`, `skin_temp_c > 41.0 °C`, `coil_delta_t_c > 2.0 °C`, or `strain_pct > 0.35%`.
- **Typed peak suite (`POST /api/safety/verify`):** Validates `field_strength_tesla` (`> 0` to `14.0 T`, default `3.0`), `conductor_material` (`MP35N_COIL`, `PT_IR_WIRE`, `POLYIMIDE_THIN_FILM`, `LCP_FLEX`), and `target_service_years` (`1` to `100`, default `10`).
- **Violation codes:** Triggers `ASTM_F2182_RF_HEATING_FAIL` above `2.0 °C` tip rise, `IEC60601_SKIN_BURN_RISK` above `41.0 °C` skin temperature, `ISO14708_COIL_HEATING` above `2.0 °C` coil warming, and `FATIGUE_SF_LOW` below a `2.0x` fatigue safety factor (`0.325%` strain cap for `MP35N_COIL` over `10` years).

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8306)
python products/neurosafety-bench/server.py

# Build and run with Docker from repository root
docker build -f products/neurosafety-bench/Dockerfile -t neurosafety-bench .
docker run --rm -p 8306:8306 neurosafety-bench

# Run the 6-dimension QA verification suite
python tests/products/test_neurosafety-bench_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8306/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"hw_qa","actor":"bench@safety.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8306/api/safety/upload-benchlog \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"lead_run1.csv","device_name":"SpikeLink-1024","bench_csv":"rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n1.15,38.6,1.25,0.22\n1.40,39.1,1.35,0.24"}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8306"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "hw_qa", "actor": "bench@safety.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

bench_csv = "rf_tip_delta_t_c,skin_temp_c,coil_delta_t_c,strain_pct\n1.15,38.6,1.25,0.22\n1.40,39.1,1.35,0.24"
payload = {"filename": "lead_run1.csv", "device_name": "SpikeLink-1024", "bench_csv": bench_csv}
req = urllib.request.Request(f"{base}/api/safety/upload-benchlog", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["hardware_safe"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurosafety-bench.md](../../content/startups/neurosafety-bench.md)
- **Collateral:** [Deck](../../docs/decks/neurosafety-bench.html) | [Paper](../../docs/papers/neurosafety-bench.html) | [Lean Canvas](../../docs/lean/neurosafety-bench.html) | [Research Notes](../../docs/research/neurosafety-bench.html)
