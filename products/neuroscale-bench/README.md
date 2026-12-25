# NeuroScale Bench

NeuroScale Bench evaluates large-animal preclinical study duration alongside five coupled implant engineering and economic gates: brain bioheat, wafer yield, wireless telemetry rate, 12-month clinical safety, and unit gross margin. Each call to `POST /api/scale/codesign` validates seven inputs fail-closed, sets `scale_ready` to `true` only when all six gates pass, and stores a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds Across Six Coupled Domains

- **Allowed enums and ranges:** `species` in `ovine_sheep`, `porcine_pig`, `nhp_macaque`; `modality` in `intracortical`, `ecog`; `glp_duration_days` (`1` to `10,000`); `channel_count` (`1` to `1,000,000`); `asic_power_mw` (`> 0` to `10,000`); `compression_ratio` (`> 0` to `100,000`); `asp_usd` (`> 0` to `100,000,000`).
- **Preclinical and thermal limits:** `glp_duration_days >= 90` days (`GLP_MIN_DAYS`, default `180`) and steady-state cortical tissue warming `delta_t_c <= 2.0 °C` (`MAX_DELTA_T_C`, default `12.0 mW` ASIC power).
- **Silicon, wireless, clinical, and P&L limits:** MEMS fabrication `yield_pct >= 55.0%` (`MIN_MEMS_YIELD_PCT`, fixed `48 mm²` die), wireless throughput `compressed_mbps <= 4.0 Mbps` (`MAX_WIRELESS_MBPS`), 12-month serious adverse event free rate `sae_free_12m_pct >= 85.0%` (`MIN_SAE_FREE_PCT`), and `gross_margin_pct >= 65.0%` (`MIN_GROSS_MARGIN_PCT`, default `$32,000` ASP).

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8329)
python products/neuroscale-bench/server.py

# Build and run with Docker from repository root
docker build -f products/neuroscale-bench/Dockerfile -t neuroscale-bench .
docker run --rm -p 8329:8329 neuroscale-bench

# Run the 6-dimension QA verification suite
python tests/products/test_neuroscale-bench_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8329/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"scale_eng","actor":"arch@scale.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8329/api/scale/codesign \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"species":"ovine_sheep","modality":"intracortical","glp_duration_days":180,"channel_count":1024,"asic_power_mw":12.0,"compression_ratio":120.0,"asp_usd":32000.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8329"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "scale_eng", "actor": "arch@scale.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"species": "ovine_sheep", "modality": "intracortical", "glp_duration_days": 180, "channel_count": 1024, "asic_power_mw": 12.0, "compression_ratio": 120.0, "asp_usd": 32000.0}
req = urllib.request.Request(f"{base}/api/scale/codesign", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["scale_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroscale-bench.md](../../content/startups/neuroscale-bench.md)
- **Collateral:** [Deck](../../docs/decks/neuroscale-bench.html) | [Paper](../../docs/papers/neuroscale-bench.html) | [Lean Canvas](../../docs/lean/neuroscale-bench.html) | [Research Notes](../../docs/research/neuroscale-bench.html)
