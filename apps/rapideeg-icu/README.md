# RapidEEG ICU

RapidEEG ICU is a fail-closed bedside electroencephalography (EEG) triage verification server for non-convulsive status epilepticus (NCSE) screening in emergency departments and intensive care units. It checks nurse setup speed, seizure capture sensitivity, false-alarm rate, bedside donning usability, and avoided transfer economics before routing flagged windows to a remote neurologist; this is an untested software studio with no manufactured headband and no FDA 510(k) clearance.

## Verified pass and hold limits enforced by `POST /api/physics/evaluate`

| Check | Studio Default | Pass Bound | Block Code |
| --- | --- | --- | --- |
| Bedside setup-to-signal time | `4.2 min` | `<= 6.0 min` | `SETUP_TOO_SLOW` |
| Non-convulsive seizure sensitivity | `94.0%` | `>= 90.0%` | `NCSE_SENSITIVITY_LOW` |
| ICU nurse alarm-fatigue rate | `0.25 /hr` | `<= 0.5 /hr` | `ALARM_FATIGUE` |
| Bedside nurse donning usability | `96.0%` | `>= 90.0%` | `USABILITY_LOW` |
| Avoided ICU transfers model | `42 /yr` (`$609,000/yr`) | `0 .. 100000` (`$14,500` each) | HTTP `400` out of range |

Any threshold violation returns `RAPID_ICU_EEG_BLOCK`, trips `bci-physics-fail-closed`, enqueues a high-severity item in `HitlQueue`, and writes a SHA-256 record to `AuditLedger`. Invalid or non-finite inputs fail closed with HTTP `400`.

## Local execution, Docker container build, and 6-dimension QA verification

```bash
# Run locally on default port 8215
python apps/rapideeg-icu/server.py

# Build and run in Docker from repository root
docker build -f apps/rapideeg-icu/Dockerfile -t rapideeg-icu .
docker run --rm -p 8215:8215 -e PORT=8215 rapideeg-icu

# Run the 6-dimension QA suite
python tests/startups/test_rapideeg-icu_full_suite.py
```

## Direct API examples calling the bedside EEG triage safety gate

```bash
curl -sS -X POST http://127.0.0.1:8215/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"setup_to_signal_minutes":4.2,"ncse_sensitivity_pct":94.0,"false_alarms_per_hour":0.25,"nurse_usability_pass_pct":96.0,"avoided_icu_transfers_per_yr":42}'
```

```python
import json, urllib.request

payload = {
    "setup_to_signal_minutes": 4.2,
    "ncse_sensitivity_pct": 94.0,
    "false_alarms_per_hour": 0.25,
    "nurse_usability_pass_pct": 96.0,
    "avoided_icu_transfers_per_yr": 42,
}
req = urllib.request.Request(
    "http://127.0.0.1:8215/api/physics/evaluate",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=10) as resp:
    print(json.loads(resp.read().decode("utf-8")))
```

## Machine-readable discovery routes and studio documentation links

- **Runtime discovery:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Additional studio endpoints:** `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, `GET /api/dataroom.zip`
- **Canonical writeup and artifacts:** [content/startups/rapideeg-icu.md](../../content/startups/rapideeg-icu.md) · [Deck](../../docs/decks/rapideeg-icu.html) · [Paper](../../docs/papers/rapideeg-icu.html) · [Lean Canvas](../../docs/lean/rapideeg-icu.html) · [Research](../../docs/research/rapideeg-icu.html)
