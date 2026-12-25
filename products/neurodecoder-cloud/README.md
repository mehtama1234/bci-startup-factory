# NeuroDecoder Cloud — Tail-Latency & 4-Engine BCI Decoder Server

NeuroDecoder Cloud evaluates brain-computer interface trial logs at the 95th-percentile latency tail alongside closed-loop cursor, continual-learning, speech-phoneme, and neural foundation model (NFM) transfer checks. Calls to `POST /api/decoder/upload-eval` or `POST /api/decoder/benchmark` enforce fail-closed bounds, save a `SHA-256` receipt in SQLite, and support PDF and ZIP bundle exports.

## Exact pass/hold limits and input bounds enforced by NeuroDecoder Cloud

- **Trial-log CSV limits (`POST /api/decoder/upload-eval`):** `p95_latency_ms <= 40.0 ms` (sorted index `int(0.95 * (n - 1))`), `target_hit_rate_pct >= 85.0%` (missing `target_hit` fails closed to `0.0%`), and `mean_wer_pct <= 20.0%`; negative or non-finite cells return HTTP `400`.
- **Speech-phoneme & 4-engine release gate (`decoder_ready`):** `speech` enforces a stricter `word_error_rate_pct <= 15.0%` alongside `cursor`, `continual`, and `nfm` checks. `decoder_ready` is `true` only when every active check passes.
- **Direct benchmark parameters (`POST /api/decoder/benchmark`):** Accepts `model_name`, `neural_snr_db` (`-30` to `100`, default `14.5`), `cross_day_drift_pct` (`0–100`, default `12.0`), `edge_latency_ms` (`0–10000`, default `18.0`), `pccp_abstention_enabled` (`true`), `baseline_accuracy_pct` (`91.5`), `adapted_accuracy_pct` (`93.2`), `prior_task_retention_pct` (`90.4`), `weight_kl_divergence` (`0.08`), `word_error_rate_pct` (`11.4`), `phoneme_error_rate_pct` (`14.2`), `speaking_rate_wpm` (`72.0`), `streaming_audio_latency_ms` (`110.0`), `zero_shot_day0_acc_pct` (`78.4`), and `few_shot_5min_acc_pct` (`91.6`).
- **History & dossier exports:** `GET /api/decoder/history`, `GET /api/decoder/export-card`, `GET /api/decoder/export.pdf`, and `GET /api/decoder/export.zip`.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8307; override with PORT)
python products/neurodecoder-cloud/server.py

# Build and run with Docker from the repository root
docker build -f products/neurodecoder-cloud/Dockerfile -t neurodecoder-cloud .
docker run --rm -p 8307:8307 neurodecoder-cloud

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neurodecoder-cloud_full_suite.py
```

## Fetch a JWT token and call the primary trial-log evaluation endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8307/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"decoder_ml","actor":"ml@neurodecoder.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8307/api/decoder/upload-eval \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"model_name":"NeuroForge-NFM-v3","filename":"trials.csv","eval_csv":"latency_ms,bitrate_bps,wer_pct,target_hit\n18.2,4.8,10.5,1\n22.4,4.6,11.2,1\n"}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8307"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "decoder_ml", "actor": "ml@neurodecoder.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

csv_data = "latency_ms,bitrate_bps,wer_pct,target_hit\n18.2,4.8,10.5,1\n22.4,4.6,11.2,1\n"
eval_req = urllib.request.Request(f"{base}/api/decoder/upload-eval", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"model_name": "NeuroForge-NFM-v3", "filename": "trials.csv", "eval_csv": csv_data}).encode())
print(json.loads(urllib.request.urlopen(eval_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurodecoder-cloud.md](../../content/startups/neurodecoder-cloud.md)
- **Published artifacts:** [Deck](../../docs/decks/neurodecoder-cloud.html) | [Paper](../../docs/papers/neurodecoder-cloud.html) | [Lean Canvas](../../docs/lean/neurodecoder-cloud.html) | [Research](../../docs/research/neurodecoder-cloud.html)
