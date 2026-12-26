# TonalSpeech BCI — Developer Quickstart

Standalone verification server for **TonalSpeech BCI** (`tonal-speech-bci`), checking four clinical performance limits for tonal brain-to-speech decoders on port **8372**.

## Physical and Clinical Limits Checked (`POST /api/tonal_speech_bci/verify`)

| JSON Field | Meaning | Limit | Valid Input Range |
| :--- | :--- | :--- | :--- |
| `tone_accuracy_pct` | Four-tone classification accuracy | `>= 88.0 %` | `0.0` to `100.0` |
| `syllable_error_rate_pct` | Raw syllable error rate | `<= 15.0 %` | `0.0` to `100.0` |
| `audio_stream_lag_ms` | Streaming speech playback delay | `<= 120.0 ms` | `5.0` to `600.0` |
| `cross_day_retention_pct` | Day-7 tone accuracy retention | `>= 85.0 %` | `0.0` to `100.0` |

## Run Locally

```bash
python products/tonal-speech-bci/server.py
```

The server listens on `http://127.0.0.1:8372` (override with `PORT=8372`).

## Run with Docker

```bash
docker build -t tonal-speech-bci -f products/tonal-speech-bci/Dockerfile .
docker run --rm -p 8372:8372 tonal-speech-bci
```

## Run the Full Test Suite

```bash
python tests/products/test_tonal-speech-bci_full_suite.py
```

## Quick API Example (`curl`)

First request a short-lived JWT access token, then send a verification payload:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8372/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"speech_lab","actor":"researcher@speech_lab.org"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8372/api/tonal_speech_bci/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "device_name": "TonalSpeech BCI Unit-1",
    "tone_accuracy_pct": 93.4,
    "syllable_error_rate_pct": 9.2,
    "audio_stream_lag_ms": 72.0,
    "cross_day_retention_pct": 91.0
  }'
```

## Quick API Example (Python JWT)

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8372"

def post_json(path, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

auth = post_json("/api/auth/token", {"tenant_id": "speech_lab", "actor": "researcher@speech_lab.org"})
result = post_json(
    "/api/tonal_speech_bci/verify",
    {
        "device_name": "TonalSpeech BCI Unit-1",
        "tone_accuracy_pct": 93.4,
        "syllable_error_rate_pct": 9.2,
        "audio_stream_lag_ms": 72.0,
        "cross_day_retention_pct": 91.0,
    },
    token=auth["access_token"],
)
print(json.dumps(result, indent=2))
```

## Discovery and Runtime Routes

- `GET /` and `GET /app` — interactive web checker
- `GET /landing` — product overview page
- `GET /api/healthz` — service health check
- `GET /api/pricing` — pilot and site license tiers
- `GET /openapi.json` — OpenAPI 3 specification
- `GET /.well-known/agent.json` — agent discovery card
- `GET /llms.txt` — plain-text service summary
- `GET /metrics` — Prometheus runtime counters
- `POST /api/auth/token`, `POST /api/auth/register`, `POST /api/auth/login` — JWT authentication
- `GET /api/runs/history` and `GET /api/runs/<run_id>/verify` — saved run history and receipt verification

## Related Reading

- [Startup Overview](../../content/startups/tonal-speech-bci.md)
- [Lean Startup Guide](../../content/lean/tonal-speech-bci.md)
- [Technical Paper](../../docs/papers/tonal-speech-bci.html)
- [Investor Deck](../../docs/decks/tonal-speech-bci.html)
- [Lean Brief HTML](../../docs/lean/tonal-speech-bci.html)
- [Research Notes](../../docs/research/tonal-speech-bci.html)
