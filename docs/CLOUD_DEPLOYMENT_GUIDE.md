# Cloud Deployment and One-Command Install Guide

> **Summary:** NeuroForge runs on standard Python 3.12 with zero external database servers to maintain. You can install the Python SDK, CLI, and 22-tool MCP server locally in one command, or deploy the full web gateway, all 85 live startups, and all 31 commercial portals to Google Cloud Run, Render, Fly.io, or your own HTTPS server in under five minutes.

## 1. Install locally in one command (macOS, Linux, or Windows)

Choose either direct `pip` install from GitHub or the included one-command installer script (which creates a clean virtual environment, installs the package, and runs a 24-verifier self-test):

- **Direct `pip` install (any OS with Python 3.10+):**
  ```bash
  pip install git+https://github.com/mehtama1234/bci-startup-factory.git
  neuroforge verify --list
  ```
- **Windows PowerShell (one-command local install + self-test):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\install.ps1
  ```
- **macOS / Linux (one-command local install + self-test):**
  ```bash
  bash install.sh
  ```

After installation finishes, you can run:
- `neuroforge verify --list` to inspect all 24 deterministic safety verifiers
- `neuroforge-mcp` to start the 22-tool JSON-RPC 2.0 MCP server over `stdio`
- `python apps/bci_platform_gateway.py` to launch the local web gateway on `http://127.0.0.1:8200`

## 2. One-click cloud deploy (Google Cloud Run or Render)

- **One-Click Deploy to Google Cloud Run:**
  [Deploy to Google Cloud Run](https://deploy.cloud.run/?git_repo=https://github.com/mehtama1234/bci-startup-factory)
- **One-Click Deploy to Render (uses `render.yaml`):**
  [Deploy to Render](https://render.com/deploy?repo=https://github.com/mehtama1234/bci-startup-factory)

On Render, the included `render.yaml` builds `Dockerfile.gateway`, attaches a persistent 5 GB `/data` disk for SQLite (`SENSE_SILICON_DB_PATH=/data/sense_silicon_prod.db`), and monitors `/api/v1/health`. Add optional environment variables when ready for live billing and email invites:
- `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` (turns on live Stripe Checkout and HMAC-SHA256 webhook verification)
- `RESEND_API_KEY` (turns on real teammate invite emails on `/api/v1/org/invite`)
- `NEUROFORGE_SIGNING_SECRET` (sets the 21 CFR Part 11 keyed HMAC-SHA256 signing key)

## 3. Deploy to Google Cloud Run, Fly.io, or Docker HTTPS from the command line

- **Google Cloud Run (uses included `cloudbuild.yaml` + `Dockerfile.gateway`):**
  ```bash
  gcloud builds submit --config cloudbuild.yaml .
  gcloud run deploy neuroforge-gateway \
    --image gcr.io/YOUR_PROJECT/neuroforge-gateway:latest \
    --region us-central1 \
    --port 8200 \
    --allow-unauthenticated
  ```
- **Fly.io (with persistent volume):**
  ```bash
  fly volumes create neuroforge_data --region sjc --size 5
  fly secrets set JWT_SECRET="$(openssl rand -hex 32)"
  fly deploy
  ```
- **Self-hosted HTTPS with Docker Compose and Caddy (`docker-compose.prod.yml`):**
  ```bash
  cp .env.production.example .env.production
  # Set DOMAIN, JWT_SECRET, and NEUROFORGE_SIGNING_SECRET in .env.production
  docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
  ```

## 4. Verify your live public deployment in thirty seconds

After deploy finishes, open these four URLs on your public domain:

1. `/api/v1/health` — confirms `{"ok": true, "db_ready": true}` and shows whether Stripe and email keys are connected.
2. `/api/v1/metrics` — returns live Prometheus counters for requests, verification runs, and latency.
3. `/docs/BCI_ENTERPRISE_LAUNCHPAD.html` — unified directory linking all 31 commercial portals and the 170-company diligence workspace.
4. `/docs/BCI_FLEET_LAUNCHPAD.html` — browse and preview all 85 live startups (`15` hardware studio workbenches + `70` software products).

## Plain Definitions for Every Term Used in This Guide

- **Blueprint file (`render.yaml`):** A plain text configuration file that tells Render how to build the app, attach storage, and check health automatically.
- **Cloud Build file (`cloudbuild.yaml`):** A plain text build file that tells Google Cloud Build to package `Dockerfile.gateway` into a container image for Google Cloud Run.
- **Container (`Dockerfile.gateway`):** A self-contained package holding Python and all NeuroForge code so the server runs the exact same way on any cloud host.
- **Health check (`/api/v1/health`):** A lightweight web address the cloud host checks every 30 seconds to confirm the server is running and ready for visitors.
- **Persistent disk (`/data`):** Cloud storage that keeps user accounts, saved team runs, and API keys intact even when the server restarts or updates.
