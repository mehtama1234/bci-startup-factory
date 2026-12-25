# NeuroEthics Shield — Neurorights, Kill-Switch & Explant Escrow Server

NeuroEthics Shield checks a brain-implant company's neural-data non-sale promise, explicit opt-in biometric consent, human kill-switch stop time, data deletion deadline, and surgical explant escrow reserve. Calls to `POST /api/ethics/upload-policy` or `POST /api/ethics/audit` enforce all five gates fail-closed, store a `SHA-256` receipt in SQLite, and export PDF and ZIP dossiers.

## Exact pass/hold limits and input bounds enforced by NeuroEthics Shield

- **Policy payload limits:** `policy_json` payloads over `200,000 bytes`, missing numeric fields, non-boolean flags, or non-finite values return HTTP `400`.
- **Non-sale and explicit consent flags:** Both `neural_data_sale_prohibited` and `explicit_biometric_consent` must be native JSON `true`.
- **Human-override kill-switch ceiling:** `human_override_kill_switch_ms` (allowed `0.0–60,000.0 ms`, default `45.0`) must be `<= 100.0 ms`.
- **Patient data deletion SLA ceiling:** `patient_data_deletion_sla_hours` (whole integer `0–8,760 hours`, default `24`) must be `<= 72 hours`.
- **Surgical explant escrow floor:** `escrow_reserve_usd` must be `>= implanted_patients * $48,000` (`implanted_patients` whole integer `0–1,000,000`; `$0` required when `implanted_patients == 0`).
- **Dossier exports:** `GET /api/ethics/export.pdf` and `GET /api/ethics/export.zip` return a Data Protection Officer (DPO) report and `SHA-256` fingerprinted bundle flagging unchecked governance topics.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8310; override with PORT)
python products/neuroethics-shield/server.py

# Build and run with Docker from the repository root
docker build -f products/neuroethics-shield/Dockerfile -t neuroethics-shield .
docker run --rm -p 8310:8310 neuroethics-shield

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neuroethics-shield_full_suite.py
```

## Fetch a JWT token and call the primary policy upload endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8310/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"ethics_dpo","actor":"dpo@neuroethics.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8310/api/ethics/upload-policy \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"filename":"policy.json","policy_json":{"product_name":"VoxStream Speech BCI","neural_data_sale_prohibited":true,"explicit_biometric_consent":true,"human_override_kill_switch_ms":45.0,"patient_data_deletion_sla_hours":24,"implanted_patients":40,"escrow_reserve_usd":2400000}}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8310"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "ethics_dpo", "actor": "dpo@neuroethics.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

policy = {"product_name": "VoxStream Speech BCI", "neural_data_sale_prohibited": True,
          "explicit_biometric_consent": True, "human_override_kill_switch_ms": 45.0,
          "patient_data_deletion_sla_hours": 24, "implanted_patients": 40, "escrow_reserve_usd": 2400000}
audit_req = urllib.request.Request(f"{base}/api/ethics/upload-policy", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"filename": "policy.json", "policy_json": policy}).encode())
print(json.loads(urllib.request.urlopen(audit_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroethics-shield.md](../../content/startups/neuroethics-shield.md)
- **Published artifacts:** [Deck](../../docs/decks/neuroethics-shield.html) | [Paper](../../docs/papers/neuroethics-shield.html) | [Lean Canvas](../../docs/lean/neuroethics-shield.html) | [Research](../../docs/research/neuroethics-shield.html)
