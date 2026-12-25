# NeuroRehab & Mobility OS

NeuroRehab & Mobility OS evaluates closed-loop timing, clinical movement gain, and automatic braking thresholds across stroke arm therapy, epidural spinal walking assistance, and brain-steered wheelchairs in one pass/hold check. Each run to `POST /api/rehab/evaluate` validates six numeric inputs plus `system_name`, sets `rehab_ready` to `true` only when all three sub-models pass, and records a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds Across All Three Pathways

- **Stroke arm therapy (`model_stroke_neuroplasticity`):** `intent_to_actuation_ms <= 200` ms (default `125.0`, fail `HEBBIAN_WINDOW_MISSED`) and projected Fugl-Meyer arm gain `>= 5.25` points over a 12-week plan driven by `sessions_per_week` (`1` to `21`, default `5`, fail `FMA_UE_BELOW_MCID`). Fixed server-side example bounds: sensitivity `>= 80%`, false pulses `<= 10%`, attendance `>= 80%`.
- **Epidural spinal walking (`verify_ees_gait_bridge`):** `decode_to_ees_latency_ms <= 80` ms (default `48.0`, fail `GAIT_LATENCY_HIGH`) and `walk_10m_speed_gain_m_s >= 0.15` m/s (default `0.24`, fail `WALK_GAIN_BELOW_MCID`). Fixed example bounds: step asymmetry `<= 5%`, blood-pressure rise `<= 20` mmHg, active harness cut-off.
- **Brain-steered wheelchair (`verify_bci_wheelchair_safety`):** `emergency_stop_latency_ms <= 250` ms (default `140.0`, fail `ESTOP_LATENCY_SLOW`) and `min_obstacle_clearance_m >= 0.35` m (default `0.45`, fail `COLLISION_MARGIN_LOW`). Fixed example bounds: speed `<= 1.2` m/s, unintended motion `<= 0.05/hr`, stair-drop sensor active.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8314)
python products/neurorehab-mobility/server.py

# Build and run with Docker from repository root
docker build -f products/neurorehab-mobility/Dockerfile -t neurorehab-mobility .
docker run --rm -p 8314:8314 neurorehab-mobility

# Run the 6-dimension QA verification suite
python tests/products/test_neurorehab-mobility_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8314/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"rehab_lab","actor":"eng@rehab.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8314/api/rehab/evaluate \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"system_name":"NeuroRehab-Suite-v2","intent_to_actuation_ms":125.0,"sessions_per_week":5,"decode_to_ees_latency_ms":48.0,"walk_10m_speed_gain_m_s":0.24,"emergency_stop_latency_ms":140.0,"min_obstacle_clearance_m":0.45}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8314"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "rehab_lab", "actor": "eng@rehab.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"system_name": "NeuroRehab-Suite-v2", "intent_to_actuation_ms": 125.0, "sessions_per_week": 5, "decode_to_ees_latency_ms": 48.0, "walk_10m_speed_gain_m_s": 0.24, "emergency_stop_latency_ms": 140.0, "min_obstacle_clearance_m": 0.45}
req = urllib.request.Request(f"{base}/api/rehab/evaluate", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["rehab_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurorehab-mobility.md](../../content/startups/neurorehab-mobility.md)
- **Collateral:** [Deck](../../docs/decks/neurorehab-mobility.html) | [Paper](../../docs/papers/neurorehab-mobility.html) | [Lean Canvas](../../docs/lean/neurorehab-mobility.html) | [Research Notes](../../docs/research/neurorehab-mobility.html)
