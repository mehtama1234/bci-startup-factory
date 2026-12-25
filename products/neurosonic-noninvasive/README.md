# NeuroSonic Non-Invasive Frontier Suite

NeuroSonic Non-Invasive Frontier Suite runs a pre-clinical design gate across transcranial focused ultrasound, wearable optically pumped magnetometers, and closed-loop slow-wave sleep sound cues. Each request to `POST /api/noninvasive/verify` validates `system_name` and six numeric inputs fail-closed, sets `noninvasive_ready` to `true` only when all three subsystems pass, and stores a `receipt_sha256` digest in SQLite.

## Verified Pass and Hold Thresholds Across Three Non-Invasive Modalities

- **Transcranial focused ultrasound (`verify_phased_tfus_aberration`):** `mechanical_index <= 1.9` (`0.0` to `5.0`, default `0.95`) and derated `ispta_mw_cm2 <= 720.0 mW/cm²` (`0.0` to `5000.0`, default `420.0`). Fixed prototype bounds: skull phase error `<= 0.15` wavelengths, focal error `<= 1.5 mm`, standing-wave ratio `<= 0.35`, inner-skull warming `<= 2.0 °C`.
- **Wearable OPM-MEG helmet (`verify_opm_spintronic_meg`):** `sensor_noise_ft_rthz <= 15.0 fT/√Hz` (`0.0` to `200.0`, default `9.5`) and `head_motion_tolerance_deg >= 30.0°` (`0.0` to `180.0`, default `42.0`). Fixed bounds: residual field `<= 2.0 nT`, cortical SNR `>= 12.0 dB`, helmet mass `<= 1.20 kg`.
- **Slow-wave sleep sound cues (`verify_sws_memory_bci`):** `upstate_phase_lock_pct >= 80.0%` (`0.0` to `100.0`, default `86.5`) and `rem_preservation_pct >= 92.0%` (`0.0` to `100.0`, default `96.0`). Fixed bounds: spindle power boost `>= 12.0%`, micro-arousals `<= 3.0/hr`.

## Local Startup, Docker Container, and 6-Dimension QA Execution

```bash
# Run locally (default port 8315)
python products/neurosonic-noninvasive/server.py

# Build and run with Docker from repository root
docker build -f products/neurosonic-noninvasive/Dockerfile -t neurosonic-noninvasive .
docker run --rm -p 8315:8315 neurosonic-noninvasive

# Run the 6-dimension QA verification suite
python tests/products/test_neurosonic-noninvasive_full_suite.py
```

## Authenticated API Calls Using curl and Python Standard Library

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8315/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"sonic_lab","actor":"phys@sonic.local","role":"founder"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8315/api/noninvasive/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"system_name":"SonoQuant-Frontier-v3","mechanical_index":0.95,"ispta_mw_cm2":420.0,"sensor_noise_ft_rthz":9.5,"head_motion_tolerance_deg":42.0,"upstate_phase_lock_pct":86.5,"rem_preservation_pct":96.0}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8315"
tok_req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "sonic_lab", "actor": "phys@sonic.local"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(tok_req).read())["token"]

payload = {"system_name": "SonoQuant-Frontier-v3", "mechanical_index": 0.95, "ispta_mw_cm2": 420.0, "sensor_noise_ft_rthz": 9.5, "head_motion_tolerance_deg": 42.0, "upstate_phase_lock_pct": 86.5, "rem_preservation_pct": 96.0}
req = urllib.request.Request(f"{base}/api/noninvasive/verify", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read())["noninvasive_ready"])
```

## Machine-Readable Discovery Routes and Technical Reference Links

- **Service routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neurosonic-noninvasive.md](../../content/startups/neurosonic-noninvasive.md)
- **Collateral:** [Deck](../../docs/decks/neurosonic-noninvasive.html) | [Paper](../../docs/papers/neurosonic-noninvasive.html) | [Lean Canvas](../../docs/lean/neurosonic-noninvasive.html) | [Research Notes](../../docs/research/neurosonic-noninvasive.html)
