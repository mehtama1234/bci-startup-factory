# NeuroMicro

NeuroMicro runs a dual-lane safety limit check for magnetic brain micro-robot navigation and directional deep brain stimulation lead steering, holding any plan that exceeds speed, imaging tracking, target coverage, or nerve-spillover bounds. Every request is validated fail-closed (rejecting payloads over `1` MiB and non-finite numbers) and saved in SQLite with a SHA-256 receipt.

## Verified pass and hold limits enforced by NeuroMicro

- **Micro-robot travel speed:** `propulsion_speed_mm_s <= 2.0` mm/s through brain tissue (accepted input range `0.0` to `10.0` mm/s).
- **Scanner tracking error:** `tracking_error_mm <= 0.5` mm between physical position and imaging localization (accepted input range `0.0` to `10.0` mm).
- **Directional DBS target coverage:** `target_vta_overlap_pct >= 70.0%` volume-of-tissue-activated overlap with the anatomical target (accepted input range `0.0` to `100.0%`).
- **Internal capsule spillover:** `internal_capsule_spillover_pct <= 10.0%` electric-field leakage into the adjacent internal capsule (accepted input range `0.0` to `100.0%`); `precision_safe` returns `true` only when both lanes pass all bounds alongside background checks (shear stress `<= 400 Pa`, current adjustment range `>= 1.5 mA`).

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8328, override with PORT)
python products/neuromicro-robot/server.py

# Build and run with Docker
docker build -t neuromicro-robot -f products/neuromicro-robot/Dockerfile .
docker run -p 8328:8328 neuromicro-robot

# Run the full 6-dimension QA suite
python tests/products/test_neuromicro-robot_full_suite.py
```

## Fetch a JWT token and verify a micro-robot and DBS plan

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8328/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"nav@neuromicro.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8328/api/micro/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"robot_name":"Demo-Robot-1","propulsion_speed_mm_s":1.2,"tracking_error_mm":0.32,"target_vta_overlap_pct":82.0,"internal_capsule_spillover_pct":4.5}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8328"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "nav@neuromicro.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"robot_name": "Demo-Robot-1", "propulsion_speed_mm_s": 1.2, "tracking_error_mm": 0.32, "target_vta_overlap_pct": 82.0, "internal_capsule_spillover_pct": 4.5}
res = urllib.request.Request(f"{base}/api/micro/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["precision_safe"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuromicro-robot.md) | [Deck](../../docs/decks/neuromicro-robot.html) | [Paper](../../docs/papers/neuromicro-robot.html) | [Lean canvas](../../docs/lean/neuromicro-robot.html) | [Research brief](../../docs/research/neuromicro-robot.html).
