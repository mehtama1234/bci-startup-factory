# NeuroSurgical Sim

NeuroSurgical Sim evaluates pre-IDE robotic micro-thread navigation accuracy and multi-surgeon human cadaver rehearsal metrics in one pass/hold gate. Calling `POST /api/surgical/rehearse` validates robot and device identifiers plus six numeric inputs fail-closed, sets `surgical_ready` to `true` only when both robotic and cadaver suites clear every limit, and logs a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds for Robotic Navigation and Cadaver Labs

- **Robotic neurosurgery navigation (`verify_robotic_neurosurgery`):** Optical-to-MRI `registration_rmse_mm <= 0.50 mm` (`0.0` to `100.0`, default `0.28`), `pial_vessel_clearance_mm >= 0.25 mm` (`0.0` to `100.0`, default `0.42`), and `threads_planned` (`1` to `1024`, default `64`, context). Fixed prototype limits: pulsatility tracking `<= 12.0 ms`, pial dimpling `<= 0.40 mm`, emergency needle retraction `<= 50.0 ms`.
- **Human cadaver rehearsal (`verify_cadaver_rehearsal`):** `independent_surgeons_n >= 3` (`0` to `1000`, default `4`), `mean_implant_minutes <= 90.0 min` (`> 0.0` to `1440.0`, default `64.0`), and cranial housing `skull_protrusion_mm <= 1.5 mm` (`0.0` to `100.0`, default `0.85`). Fixed limits: `0` dural or vascular tears, explant time `<= 45.0 min`, `0` lead fragmentations.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8311)
python products/neurosurgical-sim/server.py

# Build and run with Docker from repository root
docker build -f products/neurosurgical-sim/Dockerfile -t neurosurgical-sim .
docker run --rm -p 8311:8311 neurosurgical-sim

# Run the 6-dimension QA verification suite
python tests/products/test_neurosurgical-sim_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8311/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"surg_lab","actor":"or@surgical.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8311/api/surgical/rehearse \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"robot_name":"NeuroForge-MicroThread-R3","device_name":"SpikeLink-1024","threads_planned":64,"registration_rmse_mm":0.28,"pial_vessel_clearance_mm":0.42,"independent_surgeons_n":4,"mean_implant_minutes":64.0,"skull_protrusion_mm":0.85}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8311"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "surg_lab", "actor": "or@surgical.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"robot_name": "NeuroForge-MicroThread-R3", "device_name": "SpikeLink-1024", "threads_planned": 64, "registration_rmse_mm": 0.28, "pial_vessel_clearance_mm": 0.42, "independent_surgeons_n": 4, "mean_implant_minutes": 64.0, "skull_protrusion_mm": 0.85}
req = urllib.request.Request(f"{base}/api/surgical/rehearse", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["surgical_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurosurgical-sim.md](../../content/startups/neurosurgical-sim.md)
- **Collateral:** [Deck](../../docs/decks/neurosurgical-sim.html) | [Paper](../../docs/papers/neurosurgical-sim.html) | [Lean Canvas](../../docs/lean/neurosurgical-sim.html) | [Research Notes](../../docs/research/neurosurgical-sim.html)
