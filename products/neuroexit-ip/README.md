# NeuroExit IP

NeuroExit IP checks whether a brain-computer interface startup still falls within the US patent grace period, has core European medical-device controls active, and enforces US health-data workstation safeguards before a patent filing or acquisition review. Every valid run stores the inputs and pass/hold result in SQLite and returns a SHA-256 audit receipt.

## Verified pass and hold limits enforced by NeuroExit IP

- **US patent grace period (`35 U.S.C. 102`):** `public_disclosure_days_ago <= 365` (range `0` to `36,500`); values above `365` trigger `USC_35_102_BAR_EXPIRED`, and any value `> 0` sets `foreign_absolute_novelty_risk = true`.
- **EU MDR 2017/745 Annex I GSPR gates:** Requires `eudamed_udi_di_assigned = true`, `cer_clinical_evaluation_ready = true`, and `iso_13485_qms_active = true` across `Class I`, `Class IIa`, `Class IIb`, or `Class III`.
- **HIPAA 45 CFR 164.312 technical safeguards:** Requires `hipaa_encryption_at_rest_transit = true`, `hipaa_unique_user_id_and_audit = true`, and `hipaa_auto_logoff_minutes <= 30` (range `1` to `1,440`).
- **Combined exit gate:** `exit_ready` returns `true` only when `filing_eligible` and all EU MDR and HIPAA checks pass with zero violations for allowed modalities (`intracortical`, `ecog`, `endovascular`, `eeg`, `ultrasound`, `optogenetic`).

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8330, override with PORT)
python products/neuroexit-ip/server.py

# Build and run with Docker
docker build -t neuroexit-ip -f products/neuroexit-ip/Dockerfile .
docker run -p 8330:8330 neuroexit-ip

# Run the full 6-dimension QA suite
python tests/products/test_neuroexit-ip_full_suite.py
```

## Fetch a JWT token and call the primary audit endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8330/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"founder@neuroexit.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8330/api/exit/audit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"startup_name":"SpikeLink OS","modality":"intracortical","eu_mdr_class":"Class III","public_disclosure_days_ago":90,"eudamed_udi_di_assigned":true,"cer_clinical_evaluation_ready":true,"iso_13485_qms_active":true,"hipaa_encryption_at_rest_transit":true,"hipaa_unique_user_id_and_audit":true,"hipaa_auto_logoff_minutes":15}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8330"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "founder@neuroexit.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"startup_name": "SpikeLink OS", "modality": "intracortical", "eu_mdr_class": "Class III", "public_disclosure_days_ago": 90, "eudamed_udi_di_assigned": True, "cer_clinical_evaluation_ready": True, "iso_13485_qms_active": True, "hipaa_encryption_at_rest_transit": True, "hipaa_unique_user_id_and_audit": True, "hipaa_auto_logoff_minutes": 15}
audit = urllib.request.Request(f"{base}/api/exit/audit", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(audit).read())["exit_ready"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroexit-ip.md) | [Deck](../../docs/decks/neuroexit-ip.html) | [Paper](../../docs/papers/neuroexit-ip.html) | [Lean canvas](../../docs/lean/neuroexit-ip.html) | [Research brief](../../docs/research/neuroexit-ip.html).
