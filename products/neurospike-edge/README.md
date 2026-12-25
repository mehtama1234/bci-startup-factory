# NeuroSpike Edge

NeuroSpike Edge pairs a high-density probe spike-sorting quality check with an analytical silicon roofline compiler to verify whether a neural foundation model and channel count fit inside an implant chip, wearable processor, or bedside GPU. Calling `POST /api/edge/compile` validates all inputs fail-closed, sets `edge_ready` to `true` only when every telemetry, memory, power, thermal, and accuracy gate passes, and records a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Spike Sorting and Edge Silicon

- **Probe spike sorting (`verify_hd_probe_spike_sorting`):** Validates `channel_count` (`1` to `1,000,000`, default `1536`) and `sample_rate_hz` (`1,000` to `100,000`, default `30000`). Requires `isi_violation_pct <= 1.5%`, `unit_presence_ratio >= 0.85`, `residual_drift_um <= 15.0 µm`, and `dma_packet_drop_pct <= 0.01%`.
- **Silicon and quantization profiles (`compile_edge_nfm_budget`):** `target_silicon` in `IMPLANT_22NM_FDSOI` (`4.0 MB` SRAM, `12.0 mW`), `WEARABLE_NPU_5NM` (`64.0 MB`, `450.0 mW`), or `BEDSIDE_ICU_GPU` (`16,000.0 MB`, `45,000.0 mW`); `quantization` in `FP16`, `INT8`, `INT4`, or `INT2_TERNARY`.
- **Edge hardware pass rules:** Total weight plus activation SRAM `<=` chip SRAM limit, causal streaming latency `<= 20.0 ms`, inference power `<=` chip power cap, coupled tissue warming `<= 2.0 °C` (ISO 14708-3), and quantization accuracy drop `<= 3.0` percentage points (`INT2_TERNARY` at `4.8%` always holds).

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8337)
python products/neurospike-edge/server.py

# Build and run with Docker from repository root
docker build -f products/neurospike-edge/Dockerfile -t neurospike-edge .
docker run --rm -p 8337:8337 neurospike-edge

# Run the 6-dimension QA verification suite
python tests/products/test_neurospike-edge_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8337/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"silicon_lab","actor":"asic@edge.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8337/api/edge/compile \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"probe_name":"Example-probe-1536","channel_count":1536,"nfm_backbone":"NDT3","target_silicon":"IMPLANT_22NM_FDSOI","quantization":"INT4","distilled_params_millions":3.2,"frame_window_ms":20.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8337"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "silicon_lab", "actor": "asic@edge.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"probe_name": "Example-probe-1536", "channel_count": 1536, "nfm_backbone": "NDT3", "target_silicon": "IMPLANT_22NM_FDSOI", "quantization": "INT4", "distilled_params_millions": 3.2, "frame_window_ms": 20.0}
req = urllib.request.Request(f"{base}/api/edge/compile", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["edge_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurospike-edge.md](../../content/startups/neurospike-edge.md)
- **Collateral:** [Deck](../../docs/decks/neurospike-edge.html) | [Paper](../../docs/papers/neurospike-edge.html) | [Lean Canvas](../../docs/lean/neurospike-edge.html) | [Research Notes](../../docs/research/neurospike-edge.html)
