# NeuroForge OS — 1-Click Cloud Production Deployment Guide

NeuroForge OS runs all **9 flagship BCI startups**, **32 interactive HTML workbenches**, **82 MCP tools**, **Multi-Tenant PBKDF2 Auth + API Keys**, **Async Neural Compute Worker**, and **Prometheus `/metrics`** inside a single zero-PyPI-dependency Python 3.12 container.

## 1. Local Docker Compose (With Persistent Volume)
```bash
docker compose up --build -d
# Live at http://localhost:8200/  |  Auth & Jobs: http://localhost:8200/bci-ops/workspace  |  Metrics: http://localhost:8200/metrics
```

## 2. Google Cloud Run (1 Command)
```bash
gcloud run deploy neuroforge-os \
  --source . \
  --region us-west1 \
  --allow-unauthenticated \
  --port 8200 \
  --set-env-vars "NEUROFORGE_AUTH_SECRET=$(openssl rand -hex 32),NEUROFORGE_RATE_LIMIT_RPM=600"
```

## 3. Fly.io (With Persistent Volume + Automatic HTTPS)
```bash
fly volumes create neuroforge_data --size 5 --region sjc
fly secrets set NEUROFORGE_AUTH_SECRET="$(openssl rand -hex 32)"
fly deploy
```

## 4. Render (1-Click Blueprint)
Connect `https://github.com/mehtama1234/bci-startup-factory` in the Render Dashboard — `render.yaml` automatically provisions the Docker web service, persistent 5 GB `/data/neuroforge` disk, `/health` probe, and generated `NEUROFORGE_AUTH_SECRET`.

## Required Production Environment Variables
| Variable | Purpose | Default |
|---|---|---|
| `PORT` | HTTP bind port (`0.0.0.0:$PORT`) | `8200` |
| `SF_DATA_DIR` | Persistent directory for auth SQLite, jobs SQLite, & tenant uploads | `./.data` |
| `NEUROFORGE_AUTH_SECRET` | HMAC signing secret for sessions & `nf_live_...` API keys | **Set in prod!** |
| `NEUROFORGE_RATE_LIMIT_RPM` | Per-IP / per-API-key token-bucket rate limit | `600` |
| `NEUROFORGE_CORS_ORIGINS` | Allowed CORS origin(s) for browser frontends | `*` |
