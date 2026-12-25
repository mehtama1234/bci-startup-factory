# NeuroSeizure Guard

NeuroSeizure Guard checks closed-loop responsive neurostimulation latency, sensitivity, and battery longevity for epilepsy alongside paired vagus nerve stimulation timing and hand-brace force caps for stroke rehabilitation. Each call to `POST /api/seizure/verify` validates `device_name` and eleven numeric fields fail-closed, sets `seizure_ready` to `true` only with zero violations across both suites, and logs a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for RNS and Paired-VNS Rehab

- **Closed-loop epilepsy RNS (`verify_closed_loop_seizure_rns`):** `detection_latency_ms <= 100.0` ms (`DETECTION_LIMIT_MS`, default `62.0`, fail `DETECTION_TOO_SLOW`), `seizure_sensitivity_pct >= 92.0%` (default `95.4%`), `false_stim_per_day <= 2.0` (default `0.8`), and primary battery life `>= 8.0` years calculated from `battery_capacity_mah` (`1,200.0`), `quiescent_current_ua` (`9.5`), and `stim_avg_current_ua` (`4.2`).
- **Paired-VNS stroke plasticity (`verify_paired_stroke_plasticity`):** `vns_movement_pairing_ms <= 500.0` ms (`PAIRING_LIMIT_MS`, default `240.0`, fail `PLASTICITY_WINDOW_MISS`), `exoskeleton_max_force_n <= 25.0` N (default `16.0`), `rehab_repetitions_per_session >= 150` (default `320`), `projected_fma_ue_gain_pts >= 5.0` (default `6.4`), and `emergency_release_ms <= 300.0` ms (default `150.0`).

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8333)
python products/neuroseizure-guard/server.py

# Build and run with Docker from repository root
docker build -f products/neuroseizure-guard/Dockerfile -t neuroseizure-guard .
docker run --rm -p 8333:8333 neuroseizure-guard

# Run the 6-dimension QA verification suite
python tests/products/test_neuroseizure-guard_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8333/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"rns_lab","actor":"fw@seizure.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8333/api/seizure/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"NeuroShield RNS-4","detection_latency_ms":62.0,"vns_movement_pairing_ms":240.0,"seizure_sensitivity_pct":95.4,"false_stim_per_day":0.8,"battery_capacity_mah":1200.0,"quiescent_current_ua":9.5,"stim_avg_current_ua":4.2,"exoskeleton_max_force_n":16.0,"rehab_repetitions_per_session":320,"projected_fma_ue_gain_pts":6.4,"emergency_release_ms":150.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8333"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "rns_lab", "actor": "fw@seizure.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"device_name": "NeuroShield RNS-4", "detection_latency_ms": 62.0, "vns_movement_pairing_ms": 240.0, "seizure_sensitivity_pct": 95.4, "false_stim_per_day": 0.8, "battery_capacity_mah": 1200.0, "quiescent_current_ua": 9.5, "stim_avg_current_ua": 4.2, "exoskeleton_max_force_n": 16.0, "rehab_repetitions_per_session": 320, "projected_fma_ue_gain_pts": 6.4, "emergency_release_ms": 150.0}
req = urllib.request.Request(f"{base}/api/seizure/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["seizure_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroseizure-guard.md](../../content/startups/neuroseizure-guard.md)
- **Collateral:** [Deck](../../docs/decks/neuroseizure-guard.html) | [Paper](../../docs/papers/neuroseizure-guard.html) | [Lean Canvas](../../docs/lean/neuroseizure-guard.html) | [Research Notes](../../docs/research/neuroseizure-guard.html)
