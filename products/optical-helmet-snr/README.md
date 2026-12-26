# OpticalHelmet SNR — Developer Quickstart

Standalone verification server for **OpticalHelmet SNR** (`optical-helmet-snr`), checking four optical safety and signal limits for wearable time-domain laser brain helmets on port **8373**.

## Physical and Safety Limits Checked (`POST /api/optical_helmet_snr/verify`)

| JSON Field | Meaning | Limit | Valid Input Range |
| :--- | :--- | :--- | :--- |
| `late_photon_snr_db` | Deep-brain late-photon SNR | `>= 12.0 dB` | `0.0` to `50.0` |
| `scalp_rejection_pct` | Shallow scalp-pulse rejection | `>= 85.0 %` | `0.0` to `100.0` |
| `laser_skin_mw_cm2` | ANSI laser skin power ceiling | `<= 200.0 mW/cm2` | `1.0` to `600.0` |
| `dark_hair_loss_db` | Thick dark-hair signal loss ceiling | `<= 6.0 dB` | `0.0` to `30.0` |

## Run Locally

```bash
python products/optical-helmet-snr/server.py
```

The server listens on `http://127.0.0.1:8373` (override with `PORT=8373`).

## Run with Docker

```bash
docker build -t optical-helmet-snr -f products/optical-helmet-snr/Dockerfile .
docker run --rm -p 8373:8373 optical-helmet-snr
```

## Run the Full Test Suite

```bash
python tests/products/test_optical-helmet-snr_full_suite.py
```

## Quick API Example (`curl`)

First request a short-lived JWT access token, then send a verification payload:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8373/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"optics_lab","actor":"physicist@optics_lab.org"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://127.0.0.1:8373/api/optical_helmet_snr/verify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "device_name": "OpticalHelmet SNR Unit-1",
    "late_photon_snr_db": 17.5,
    "scalp_rejection_pct": 92.0,
    "laser_skin_mw_cm2": 110.0,
    "dark_hair_loss_db": 3.4
  }'
```

## Quick API Example (Python JWT)

```python
import json
import urllib.request

BASE = "http://127.0.0.1:8373"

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

auth = post_json("/api/auth/token", {"tenant_id": "optics_lab", "actor": "physicist@optics_lab.org"})
result = post_json(
    "/api/optical_helmet_snr/verify",
    {
        "device_name": "OpticalHelmet SNR Unit-1",
        "late_photon_snr_db": 17.5,
        "scalp_rejection_pct": 92.0,
        "laser_skin_mw_cm2": 110.0,
        "dark_hair_loss_db": 3.4,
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

- [Startup Overview](../../content/startups/optical-helmet-snr.md)
- [Lean Startup Guide](../../content/lean/optical-helmet-snr.md)
- [Technical Paper](../../docs/papers/optical-helmet-snr.html)
- [Investor Deck](../../docs/decks/optical-helmet-snr.html)
- [Lean Brief HTML](../../docs/lean/optical-helmet-snr.html)
- [Research Notes](../../docs/research/optical-helmet-snr.html)
