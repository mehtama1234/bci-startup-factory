# NeuroShield RNS

NeuroShield RNS runs a fail-closed safety gate for a closed-loop cranial responsive neurostimulation implant targeting drug-resistant focal epilepsy. Every evaluation checks ictal detection latency, seizure capture sensitivity, daily false-stimulation rate, and primary-cell battery longevity while tracking 3-tesla MRI lead-tip heating (`ASTM F2182`) and magnetic deflection (`ASTM F2052`) standards.

## Exact pass and hold limits enforced by the closed-loop seizure RNS gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `detection_latency_ms` | `> 0.0` to `100.0 ms` | `> 100.0 ms` (`DETECTION_TOO_SLOW`); `<= 0.0` fails domain check |
| `seizure_sensitivity_pct` | `92.0%` to `100.0%` | `< 92.0%` (`SENSITIVITY_LOW`); outside `[0, 100]%` fails domain check |
| `false_stim_per_day` | `0.0` to `2.0` pulses/day | `> 2.0` pulses/day (`FALSE_STIM_EXCESSIVE`); `< 0.0` fails domain check |
| Projected battery lifespan | `>= 8.0 years` (`9.99 years` at `1200 mAh`, `13.7 uA` total) | `< 8.0 years` (`BATTERY_LIFE_SHORT`); `battery_capacity_mah <= 0` or `quiescent_current_ua <= 0` fails |
| 3T MRI standards tracked | `ASTM F2182 <= 2.0 °C`, `ASTM F2052 <= 45 deg` | Any violation sets `RESPONSIVE_RNS_SAFETY_BLOCK` and queues `HitlQueue` |

Non-numeric or non-finite inputs fail closed with HTTP `400`, and every gate decision appends a SHA-256 entry to `AuditLedger`. All outputs are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8211
python apps/neuroshield-rns/server.py

# Build and run in Docker from the repository root
docker build -f apps/neuroshield-rns/Dockerfile -t neuroshield-rns .
docker run --rm -p 8211:8211 -e PORT=8211 neuroshield-rns

# Run the 6-dimension QA test suite
python tests/startups/test_neuroshield-rns_full_suite.py
```

## Call the primary closed-loop seizure RNS endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8211/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"detection_latency_ms":62.0,"seizure_sensitivity_pct":95.4,"false_stim_per_day":0.8,"battery_capacity_mah":1200.0,"quiescent_current_ua":9.5,"stim_avg_current_ua":4.2}'
```

```python
import urllib.request, json

payload = json.dumps({
    "detection_latency_ms": 62.0,
    "seizure_sensitivity_pct": 95.4,
    "false_stim_per_day": 0.8,
    "battery_capacity_mah": 1200.0,
    "quiescent_current_ua": 9.5,
    "stim_avg_current_ua": 4.2,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8211/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["verdict"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/neuroshield-rns.md`](../../content/startups/neuroshield-rns.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/neuroshield-rns.html) · [Paper](../../docs/papers/neuroshield-rns.html) · [Lean Canvas](../../docs/lean/neuroshield-rns.html) · [Research Brief](../../docs/research/neuroshield-rns.html)
