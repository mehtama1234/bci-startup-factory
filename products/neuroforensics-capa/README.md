# NeuroForensics CAPA

NeuroForensics CAPA evaluates post-explant electrical and microscopy failure-analysis limits alongside FDA 21 CFR Part 7 recall classification, 21 CFR 806 10-day reporting triggers, and CAPA closure deadlines. Every valid audit logs the sanitized case parameters and dual verdict in SQLite with a SHA-256 receipt.

## Verified pass and hold limits enforced by NeuroForensics CAPA

- **Post-explant lab forensics limits:** Holds (`EXPLANT_FORENSICS_CAPA_HOLD`) if biohazard chain-of-custody or micro-CT is missing, `eis_impedance_drift_ratio > 2.50x` (valid range `0.0 < x <= 1000.0`), SEM dielectric delamination `> 1.00%` of sites, or `capa_root_cause_days > 30` days.
- **FDA 21 CFR Part 7 Class I recall trigger:** `severity_level = "life_threatening"` with `probability_of_harm` in `low` or `reasonable` sets `FDA_CLASS_I_RECALL_IMMEDIATE`, `fda_21cfr806_10day_report_required = true`, `capa_sla_days = 10`, and blocks `vigilance_clear`.
- **Class II and Class III rules:** `moderate` severity (or `life_threatening` + `remote`) sets `FDA_CLASS_II_FIELD_CORRECTION` (`capa_sla_days = 30`, 10-day report required if no OTA fix or `affected_implanted_units >= 50`); `minor` sets `FDA_CLASS_III_OR_ROUTINE_CAPA` (`capa_sla_days = 60`).
- **Overdue CAPA SLA escalation:** If `root_cause_verified = false` and `capa_age_days > capa_sla_days`, raises `OVERDUE_CAPA_SLA` and sets `vigilance_clear = false`.

## Local startup, Docker build, and 6-dimension QA verification

```bash
# Run locally (default port 8319, override with PORT)
python products/neuroforensics-capa/server.py

# Build and run with Docker
docker build -t neuroforensics-capa -f products/neuroforensics-capa/Dockerfile .
docker run -p 8319:8319 neuroforensics-capa

# Run the full 6-dimension QA suite
python tests/products/test_neuroforensics-capa_full_suite.py
```

## Fetch a JWT token and audit an explant and CAPA case

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8319/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"demo","actor":"qa@neuroforensics.io"}' | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8319/api/forensics/audit \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"case_id":"EXPLANT-2026-009","event_title":"BLE Telemetry Packet Drop Anomaly","eis_impedance_drift_ratio":1.45,"capa_root_cause_days":18,"affected_implanted_units":120,"severity_level":"moderate","probability_of_harm":"low","capa_age_days":22}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8319"
req = urllib.request.Request(f"{base}/api/auth/token", data=json.dumps({"tenant_id": "demo", "actor": "qa@neuroforensics.io"}).encode(), headers={"Content-Type": "application/json"})
token = json.loads(urllib.request.urlopen(req).read())["token"]

payload = {"case_id": "EXPLANT-2026-009", "event_title": "BLE Telemetry Packet Drop Anomaly", "eis_impedance_drift_ratio": 1.45, "capa_root_cause_days": 18, "affected_implanted_units": 120, "severity_level": "moderate", "probability_of_harm": "low", "capa_age_days": 22}
res = urllib.request.Request(f"{base}/api/forensics/audit", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(res).read())["vigilance_clear"])
```

## Machine-readable discovery routes and reference documents

- **Discovery & telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Reference docs:** [Startup writeup](../../content/startups/neuroforensics-capa.md) | [Deck](../../docs/decks/neuroforensics-capa.html) | [Paper](../../docs/papers/neuroforensics-capa.html) | [Lean canvas](../../docs/lean/neuroforensics-capa.html) | [Research brief](../../docs/research/neuroforensics-capa.html).
