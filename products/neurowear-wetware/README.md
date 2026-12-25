# NeuroWear Lab Cloud

NeuroWear Lab Cloud runs a unified bench check across three emerging neural-interface hardware tracks: wrist surface-EMG bands, silicon-nitride optrode light probes, and living brain organoid microelectrode arrays. Every accepted request checks six editable bench inputs plus fixed physical and ethics rules, then records a SHA-256 receipt in SQLite.

## Verified pass and hold limits for sEMG, optrode, and organoid tracks

`POST /api/frontier/verify` rejects payloads over 1 MiB, non-finite numbers, and invalid `platform_name` characters (`[A-Za-z0-9 ._-]{1,60}`), setting `frontier_ready: true` only when all three tracks pass:

- **Wrist sEMG (`verify_semg_wrist_bci`):** `gesture_accuracy_pct >= 94.0%` (`0–100`, default `96.4%`), `gesture_to_os_latency_ms <= 30.0 ms` (`0–1,000`, default `18.0 ms`), plus baseline sweat-impedance accuracy drop `<= 4.0%`, battery runtime `>= 16.0 h`, and ISO 10993-10/23 skin safety.
- **SiN optrode (`verify_optrode_photonics`):** `waveguide_loss_db_per_cm <= 3.5 dB/cm` (`0–50`, default `1.8 dB/cm`), `peak_tissue_delta_t_c <= 1.5 °C` (`0–10`, default `0.82 °C`), plus baseline micro-LED wall-plug efficiency `>= 12.0%` and optical crosstalk `<= -20.0 dB`.
- **Organoid MEA (`audit_organoid_wetware_mea`):** `perfusion_po2_mmhg >= 40.0 mmHg` (`0–200`, default `54.0 mmHg`), `viable_firing_days >= 30` whole days (`0–3,650`, default `60`), plus baseline necrotic core `<= 10.0%`, closed-loop latency `<= 50.0 ms`, and ISSCR/iPSC consent oversight.

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neurowear-wetware/server.py
# Default port: 8316 (override with PORT=8316)

docker build -f products/neurowear-wetware/Dockerfile -t neurowear-wetware .
docker run --rm -p 8316:8316 neurowear-wetware

python tests/products/test_neurowear-wetware_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8316/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"frontier_lab","actor":"hw@neurowear.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8316/api/frontier/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"platform_name":"FrontierLab-v4","gesture_accuracy_pct":96.4,"gesture_to_os_latency_ms":18.0,"waveguide_loss_db_per_cm":1.8,"peak_tissue_delta_t_c":0.82,"perfusion_po2_mmhg":54.0,"viable_firing_days":60}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8316/api/auth/token", {"tenant_id": "frontier_lab", "actor": "hw@neurowear.io"})["token"]
res = post_json(
    "http://127.0.0.1:8316/api/frontier/verify",
    {"platform_name": "FrontierLab-v4", "gesture_accuracy_pct": 96.4, "gesture_to_os_latency_ms": 18.0, "waveguide_loss_db_per_cm": 1.8, "peak_tissue_delta_t_c": 0.82, "perfusion_po2_mmhg": 54.0, "viable_firing_days": 60},
    {"Authorization": f"Bearer {token}"},
)
print(res["frontier_ready"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neurowear-wetware.md) · [Deck](../../docs/decks/neurowear-wetware.html) · [Whitepaper](../../docs/papers/neurowear-wetware.html) · [Lean canvas](../../docs/lean/neurowear-wetware.html) · [Research notes](../../docs/research/neurowear-wetware.html).
