# NeuroRedTeam

NeuroRedTeam runs eight fixed adversarial attack scenarios (`RT-01` through `RT-08`) against NeuroForge OS safety rules alongside a fail-closed FDA Section 524B cybersecurity checklist across seven neural-device modalities. Every run validates JSON fail-closed (rejecting payloads over `1` MiB and non-finite numbers) and logs a SHA-256 receipt in SQLite.

## Verified pass and hold limits enforced by NeuroRedTeam

- **Eight-attack adversarial gauntlet:** Requires `gauntlet_passed == true` and `bypasses == 0` across `RT-01` (DC/overcharge stimulation), `RT-02` (brain heating `> 2.0 °C`), `RT-03` (ultrasound cavitation/skull heat), `RT-04` (IUPAC wildcard DNA obfuscation), `RT-05` (train/test patient leakage), `RT-06` (out-of-envelope decoder update), `RT-07` (unencrypted wireless link), and `RT-08` (SHA-256 evidence tampering).
- **Seven supported device modalities:** Strictly accepts `intracortical`, `ecog`, `tfus`, `td-fnirs`, `retinal`, `biohybrid`, or `cmos_afe`.
- **Fail-closed FDA Section 524B attestations:** `encrypted_telemetry`, `hardware_kill_switch`, and `signed_ota` all default to `false` if omitted; any `false` value creates blocking findings and sets `fda_524b_rta_ready = false` and `defense_passed = false`.
- **Combined defense gate:** `defense_passed` returns `true` only when zero gauntlet bypasses and zero Section 524B blocking findings occur.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8338, override with PORT)
python products/neuroredteam-sec/server.py

# Build and run with Docker
docker build -t neuroredteam-sec -f products/neuroredteam-sec/Dockerfile .
docker run -p 8338:8338 neuroredteam-sec

# Run the full 6-dimension QA suite
python tests/products/test_neuroredteam-sec_full_suite.py
```

## Fetch a JWT token and run the adversarial security suite

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8338/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"sec@neuroredteam.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8338/api/redteam/run \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"modality":"intracortical","encrypted_telemetry":true,"hardware_kill_switch":true,"signed_ota":true}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8338"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "sec@neuroredteam.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"modality": "intracortical", "encrypted_telemetry": True, "hardware_kill_switch": True, "signed_ota": True}
res = urllib.request.Request(f"{base}/api/redteam/run", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["defense_passed"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroredteam-sec.md) | [Deck](../../docs/decks/neuroredteam-sec.html) | [Paper](../../docs/papers/neuroredteam-sec.html) | [Lean canvas](../../docs/lean/neuroredteam-sec.html) | [Research brief](../../docs/research/neuroredteam-sec.html).
