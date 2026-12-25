# NeuroBoardroom VC — BCI Venture Runway & Dilution Gate Server

NeuroBoardroom VC tests whether a brain-computer interface startup's cash, non-dilutive grant share, and founder ownership can clear its next FDA milestone with an adequate post-milestone buffer. Every call to `POST /api/boardroom/memo` enforces five simultaneous capital gates fail-closed and saves a `SHA-256` receipt in SQLite.

## Exact pass/hold limits and input bounds enforced by NeuroBoardroom VC

- **Input bounds:** Payloads over `1,048,576 bytes` or with non-finite JSON constants return HTTP `400`. `startup_name` must be `1` to `200` characters (default `"VenoLink Stent-16"`). Numeric bounds: `equity_raised_usd_m` (`0.0–1000.0`), `non_dilutive_grants_usd_m` (`0.0–1000.0`), `monthly_net_burn_usd_m` (`0.05–100.0`), `months_to_next_fda_milestone` (integer `1–60`), `founder_ownership_post_series_a_pct` (`0.0–100.0`), `burn_multiple` (`0.0–10.0`).
- **Non-dilutive grant share floor:** `non_dilutive_share_pct >= 20.0%` (`GRANT_LEVERAGE_LOW` on fail).
- **Minimum cash runway floor:** `runway_months >= 18.0 months` (`RUNWAY_UNDER_18` on fail).
- **Post-FDA milestone buffer floor:** `milestone_buffer_months >= 3.0 months` (`BUFFER_UNDER_3` on fail).
- **Founder ownership & burn multiple gates:** `founder_ownership_post_series_a_pct >= 40.0%` (`FOUNDER_DILUTION_SEVERE`) and `burn_multiple <= 1.6x` (`BURN_MULTIPLE_HIGH`).
- **Combined verdict (`ic_ready`):** Any single failed gate sets `verdict = "VENTURE_RUNWAY_DILUTION_HOLD"`; `ic_ready = true` requires all five gates to pass and a 64-character `ic_memo_sha256`.

## Local server startup, Docker build, and 6-dimension QA test suite

```bash
# Run locally (default port 8340; override with PORT)
python products/neuroboardroom-vc/server.py

# Build and run with Docker from the repository root
docker build -f products/neuroboardroom-vc/Dockerfile -t neuroboardroom-vc .
docker run --rm -p 8340:8340 neuroboardroom-vc

# Run the 6-dimension QA, security, load, and HCI test suite
python tests/products/test_neuroboardroom-vc_full_suite.py
```

## Fetch a JWT token and call the primary memo gate endpoint

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8340/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"tenant_id":"fund_alpha","actor":"partner@neurovc.io","role":"founder","tier":"pro"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['token'])")

curl -s -X POST http://127.0.0.1:8340/api/boardroom/memo \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"startup_name":"VenoLink Stent-16","equity_raised_usd_m":18.0,"non_dilutive_grants_usd_m":6.0,"monthly_net_burn_usd_m":0.9,"months_to_next_fda_milestone":18,"founder_ownership_post_series_a_pct":46.0,"burn_multiple":1.2}'
```

```python
import json, urllib.request

base = "http://127.0.0.1:8340"
req = urllib.request.Request(f"{base}/api/auth/token", method="POST",
    headers={"Content-Type": "application/json"},
    data=json.dumps({"tenant_id": "fund_alpha", "actor": "partner@neurovc.io"}).encode())
token = json.loads(urllib.request.urlopen(req).read())["token"]

memo_req = urllib.request.Request(f"{base}/api/boardroom/memo", method="POST",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    data=json.dumps({"startup_name": "VenoLink Stent-16", "equity_raised_usd_m": 18.0,
                     "non_dilutive_grants_usd_m": 6.0, "monthly_net_burn_usd_m": 0.9,
                     "months_to_next_fda_milestone": 18, "founder_ownership_post_series_a_pct": 46.0,
                     "burn_multiple": 1.2}).encode())
print(json.loads(urllib.request.urlopen(memo_req).read()))
```

## Machine-readable discovery routes and reference documentation

- **Discovery & ops routes:** `GET /api/healthz`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`.
- **Canonical writeup:** [content/startups/neuroboardroom-vc.md](../../content/startups/neuroboardroom-vc.md)
- **Published artifacts:** [Deck](../../docs/decks/neuroboardroom-vc.html) | [Paper](../../docs/papers/neuroboardroom-vc.html) | [Lean Canvas](../../docs/lean/neuroboardroom-vc.html) | [Research](../../docs/research/neuroboardroom-vc.html)
