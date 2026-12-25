# NeuroForge OS — Production Cloud Deployment Guide

NeuroForge OS packages all **61 BCI startups** (15 gateway reference startups and 46 standalone flagship services), **183 `bci_*` domain packages**, multi-tenant PBKDF2 authentication with scoped API keys, an asynchronous neural compute worker, and Prometheus `/metrics` inside a single zero-PyPI-dependency Python 3.11+ container.

## Run NeuroForge OS Locally with Docker Compose and Persistent Storage

Docker Compose builds the root image, binds port `8200` on the host, and attaches a named `neuroforge_data` volume at `/data/neuroforge` so tenant databases and job histories survive container restarts.

```bash
docker compose up --build -d
```

Verify the local gateway after startup:

- Control Tower: `http://localhost:8200/`
- Workspace authentication and compute jobs: `http://localhost:8200/bci-ops/workspace`
- Prometheus telemetry: `http://localhost:8200/metrics`
- Health probe: `http://localhost:8200/health`

## Deploy the Single Container to Google Cloud Run in One Command

Google Cloud Run builds directly from the repository `Dockerfile`, serves traffic on port `8080` by default (or port `8200` when overriding the entrypoint to `gateway.py`), and scales down when idle.

```bash
gcloud run deploy neuroforge-os \
  --source . \
  --region us-west1 \
  --allow-unauthenticated \
  --port 8080 \
  --set-env-vars "NEUROFORGE_AUTH_SECRET=$(openssl rand -hex 32),NEUROFORGE_RATE_LIMIT_RPM=600"
```

## Deploy to Fly.io with Automatic HTTPS and a Mounted Data Volume

The root `fly.toml` runs `sense-silicon-bci-os` in region `sjc` on internal port `8080`, forces HTTPS, polls `/api/v1/health` every 30 seconds, and mounts volume `sense_silicon_data` at `/data`.

```bash
fly volumes create sense_silicon_data --size 5 --region sjc
fly secrets set NEUROFORGE_AUTH_SECRET="$(openssl rand -hex 32)"
fly deploy
```

## Provision Production Hosting on Render Using the Repository Blueprint

Connect `https://github.com/mehtama1234/bci-startup-factory` in the Render Dashboard and select **New Blueprint Instance** using the root `render.yaml`. Render builds the root `Dockerfile`, mounts a 1 GB persistent disk at `/data`, sets `NEUROFORGE_PLATFORM_DB=/data/bci_platform.db`, enforces `NEUROFORGE_RATE_LIMIT_RPM=600`, and monitors `/api/v1/health`.

## Configure Required and Optional Production Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `PORT` | HTTP bind port (`0.0.0.0:$PORT`) | `8080` (`Dockerfile`) / `8200` (`docker-compose.yml`) |
| `NEUROFORGE_PLATFORM_DB` | SQLite database path for the primary platform container | `/data/bci_platform.db` |
| `SF_DATA_DIR` | Persistent directory for gateway auth SQLite, job queues, and tenant uploads | `/data/neuroforge` |
| `NEUROFORGE_AUTH_SECRET` | HMAC signing secret for user sessions and `nf_live_...` API keys | Set 32-byte random hex in production |
| `NEUROFORGE_RATE_LIMIT_RPM` | Per-IP and per-API-key token-bucket rate limit (requests per minute) | `600` |
| `NEUROFORGE_CORS_ORIGINS` | Allowed browser origins for cross-origin API calls | `*` |
| `STRIPE_SECRET_KEY` | Optional live or test Stripe secret key for team and enterprise billing | Unset |
| `RESEND_API_KEY` | Optional Resend API key for transactional password reset and pilot emails | Unset |
