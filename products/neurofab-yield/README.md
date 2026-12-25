# NeuroFab Yield

NeuroFab Yield screens uploaded thin-film neural wafer-map CSV files for per-die impedance and leakage current, then pairs those results with ISO Class 5 cleanroom particle limits, neuromorphic ASIC thermal budgets, and dual-source supply-chain checks. It also exports PDF summaries (`GET /api/fab/export.pdf`) and SHA-256-fingerprinted ZIP packs (`GET /api/fab/export.zip`).

## Verified pass and hold limits enforced by NeuroFab Yield

- **Wafer-map CSV screening (`<= 2` MB):** Requires `impedance_kohm`, `leakage_na`, and `pass_fail` (or `status`) columns; each passing die must have `impedance_kohm <= 150.0 kΩ`, `leakage_na <= 5.0 nA`, and a clear status, with overall `wafer_die_yield_pct >= 70.0%`.
- **Cleanroom and soak life gates:** Enforces electrode site yield `>= 95.0%`, wafer die yield `>= 70.0%`, ISO Class 5 airborne particles `<= 3,520 particles/m³` (`>= 0.5 µm`), and accelerated ROS soak life `>= 5.0` equivalent years.
- **Neuromorphic ASIC power and heat limits:** Requires compression `>= 100.0x` when `channel_count >= 1024`, per-channel power `<= 12.0 µW/ch`, total power `<= 25.0 mW`, estimated cortical rise `<= 2.0 °C` (`total_power_mw × 0.065`), spike `F1 >= 92.0%`, and FIFO drop rate `<= 0.1%`.
- **Supply-chain resilience gates:** Enforces dual-sourced ASIC foundries and hermetic feedthroughs, battery safety stock `>= 6.0` months, `>= 90.0%` ISO 13485 critical suppliers, and single-region BOM concentration `<= 70.0%`.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8308, override with PORT)
python products/neurofab-yield/server.py

# Build and run with Docker
docker build -t neurofab-yield -f products/neurofab-yield/Dockerfile .
docker run -p 8308:8308 neurofab-yield

# Run the full 6-dimension QA suite
python tests/products/test_neurofab-yield_full_suite.py
```

## Fetch a JWT token and upload a wafer-map CSV

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8308/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"fab@neurofab.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8308/api/fab/upload-wafermap \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"lot042.csv","lot_id":"WAFER-PI-2026-042","device_name":"SpikeLink-2048","wafermap_csv":"die_id,impedance_kohm,leakage_na,pass_fail\nD1,42.5,0.7,pass\nD2,55.1,1.1,pass\nD3,48.0,0.9,pass"}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8308"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "fab@neurofab.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

csv_data = "die_id,impedance_kohm,leakage_na,pass_fail\nD1,42.5,0.7,pass\nD2,55.1,1.1,pass\nD3,48.0,0.9,pass\n"
payload = {"filename": "lot042.csv", "lot_id": "WAFER-PI-2026-042", "device_name": "SpikeLink-2048", "wafermap_csv": csv_data}
res = urllib.request.Request(f"{base}/api/fab/upload-wafermap", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["lot_release_ready"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neurofab-yield.md) | [Deck](../../docs/decks/neurofab-yield.html) | [Paper](../../docs/papers/neurofab-yield.html) | [Lean canvas](../../docs/lean/neurofab-yield.html) | [Research brief](../../docs/research/neurofab-yield.html).
