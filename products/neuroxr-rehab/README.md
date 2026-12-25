# NeuroXR Rehab

NeuroXR Rehab checks augmented-reality brain-controlled speech boards for photosensitive flicker safety, spelling throughput, and Medicare DMEPOS margin alongside virtual-reality clinic latency, FES artifact rejection, and therapist staffing ratios. Every run evaluates both gates fail-closed and writes a SHA-256 receipt to SQLite.

## Verified pass and hold limits for AR speech boards and VR rehab fleets

`POST /api/xr/verify` rejects payloads over 1 MiB, non-finite JSON constants, control characters in `device_name` (max 120 chars), and out-of-range numbers, setting `xr_ready: true` only when both subsystems pass:

- **AR spatial speech board (`verify_xr_aac_bci_system`):** fails with `IEEE_1789_PHOTOSENSITIVE_RISK` if `14.0 Hz <= ssvep_flicker_hz <= 26.0 Hz` AND `flicker_modulation_pct > 30.0%` (defaults `34.0 Hz`, `22.0%`); requires `gaze_eeg_fusion_latency_ms <= 120.0 ms` (default `85.0 ms`), `typing_speed_wpm >= 12.0 WPM` (default `24.0 WPM`), and Medicare HCPCS E2510 gross margin `((medicare_e2510_reimbursement_usd - unit_cogs_usd) / medicare_e2510_reimbursement_usd) * 100 >= 60.0%` (defaults `$8,400.00` and `$1,950.00`, `76.8%`).
- **VR and FES clinic fleet (`verify_vr_fes_clinic_fleet`):** requires `vr_motion_to_photon_ms <= 20.0 ms` (default `14.5 ms`), `fes_artifact_rejection_db >= 18.0 dB` (default `26.0 dB`), and `patients_per_therapist >= 2` whole patients (`1–20`, default `4`), while reporting clinic session margin (`61.1%` at `$185.00` reimbursement and `$72.00` cost).

## Local startup, Docker build, and six-dimension QA suite

```bash
python products/neuroxr-rehab/server.py
# Default port: 8326 (override with PORT=8326)

docker build -f products/neuroxr-rehab/Dockerfile -t neuroxr-rehab .
docker run --rm -p 8326:8326 neuroxr-rehab

python tests/products/test_neuroxr-rehab_full_suite.py
```

## Authenticated API calls using curl and Python

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8326/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"rehab_clinic","actor":"xr@clinic.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8326/api/xr/verify \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"device_name":"SpatialVox AR-BCI","ssvep_flicker_hz":34.0,"flicker_modulation_pct":22.0,"gaze_eeg_fusion_latency_ms":85.0,"typing_speed_wpm":24.0,"medicare_e2510_reimbursement_usd":8400.0,"unit_cogs_usd":1950.0,"vr_motion_to_photon_ms":14.5,"fes_artifact_rejection_db":26.0,"patients_per_therapist":4}'
```

```python
import json, urllib.request

def post_json(url, payload, headers=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())

token = post_json("http://127.0.0.1:8326/api/auth/token", {"tenant_id": "rehab_clinic", "actor": "xr@clinic.io"})["token"]
res = post_json(
    "http://127.0.0.1:8326/api/xr/verify",
    {"device_name": "SpatialVox AR-BCI", "ssvep_flicker_hz": 34.0, "flicker_modulation_pct": 22.0, "gaze_eeg_fusion_latency_ms": 85.0, "typing_speed_wpm": 24.0, "vr_motion_to_photon_ms": 14.5, "fes_artifact_rejection_db": 26.0, "patients_per_therapist": 4},
    {"Authorization": f"Bearer {token}"},
)
print(res["xr_ready"], res["receipt_sha256"])
```

## Machine-readable endpoints and linked product documents

- **Discovery and telemetry:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Product documentation:** [Canonical startup writeup](../../content/startups/neuroxr-rehab.md) · [Deck](../../docs/decks/neuroxr-rehab.html) · [Whitepaper](../../docs/papers/neuroxr-rehab.html) · [Lean canvas](../../docs/lean/neuroxr-rehab.html) · [Research notes](../../docs/research/neuroxr-rehab.html).
