# IDE-Pilot QMS

IDE-Pilot QMS audits FDA 21 CFR 812/820 Design History File completeness across four medical device standards and links every hardware check and human sign-off into a SHA-256 hash-chained SQLite WAL audit ledger. Alongside deterministic DHF scoring on `GET /api/regulatory/dhf`, it runs a fail-closed reference CMOS analog front-end noise and bioheat gate on `POST /api/physics/evaluate`.

## Exact pass and hold limits enforced by the DHF matrix and reference AFE gate

| Check or Standard | Pass Requirement | Hold or Block Condition |
| --- | --- | --- |
| Four-standard DHF matrix | `18 / 18` artifacts (`100.0%` readiness) across `FDA_21CFR812_IDE` (5), `ISO_14708_3` (4), `ISO_10993_1` (4), `IEC_62304_CLASS_C` (5) | `ide_submission_ready` stays `False` below `100.0%` (default ships at `12 / 18` = `66.7%`) |
| Reference AFE thermal noise | Input-referred noise `<= 5.0 uV_rms` | `> 5.0 uV_rms` fails the neural spike floor check |
| Reference cortical bioheat | Steady-state temperature rise `<= 2.0 °C` above `37.0 °C` | `> 2.0 °C` violates `ISO 14708-3` thermal safety |
| Reference surface heat flux | `<= 40.0 mW/cm^2` | `> 40.0 mW/cm^2` or any non-finite output forces `safe = False` |

Failed physics checks and held decoder updates enqueue a `HitlQueue` sign-off item (`approved`, `rejected`, `pending`, or `escalated`). All outputs are computer-model drafts and have not undergone FDA review or 21 CFR Part 11 validation.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8208
python apps/ide-pilot-qms/server.py

# Build and run in Docker from the repository root
docker build -f apps/ide-pilot-qms/Dockerfile -t ide-pilot-qms .
docker run --rm -p 8208:8208 -e PORT=8208 ide-pilot-qms

# Run the 6-dimension QA test suite
python tests/startups/test_ide-pilot-qms_full_suite.py
```

## Call the primary DHF readiness and reference physics endpoints with curl and Python

```bash
curl -s http://127.0.0.1:8208/api/regulatory/dhf

curl -s -X POST http://127.0.0.1:8208/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"channels":512,"bandwidth_hz":5000.0,"supply_v":1.0,"bias_current_ua":1.6,"housing_surface_area_cm2":5.0}'
```

```python
import urllib.request, json

with urllib.request.urlopen("http://127.0.0.1:8208/api/regulatory/dhf") as resp:
    dhf = json.loads(resp.read().decode("utf-8"))
    print(dhf["overall_readiness_pct"], dhf["ide_submission_ready"])

payload = json.dumps({
    "channels": 512, "bandwidth_hz": 5000.0, "supply_v": 1.0,
    "bias_current_ua": 1.6, "housing_surface_area_cm2": 5.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8208/api/physics/evaluate",
    data=payload, headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["safe"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/ide-pilot-qms.md`](../../content/startups/ide-pilot-qms.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/ide-pilot-qms.html) · [Paper](../../docs/papers/ide-pilot-qms.html) · [Lean Canvas](../../docs/lean/ide-pilot-qms.html) · [Research Brief](../../docs/research/ide-pilot-qms.html)
