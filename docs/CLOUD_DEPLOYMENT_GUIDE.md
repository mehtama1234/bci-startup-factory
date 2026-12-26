# Cloud Deployment Guide — Launch All 85 Startups and the 170-Company Portal on a Live URL

> **Summary:** NeuroForge runs on standard Python 3.12 with zero external database servers to maintain. You can deploy the entire unified platform—all 85 live startups, the 170-company comparator, team workspaces, SHA-256 API keys, and Stripe checkout—onto Render, Fly.io, or Google Cloud Run in under five minutes.

## 1. Deploy to Render in one click using the included blueprint file

1. Connect your GitHub repository (`bci-startup-factory`) inside the Render dashboard and click **New Blueprint Instance**.
2. Render automatically reads `render.yaml`, builds `Dockerfile.gateway`, attaches a persistent 5 GB `/data` disk for SQLite (`SENSE_SILICON_DB_PATH=/data/sense_silicon_prod.db`), and monitors `/api/v1/health`.
3. Add your optional environment variables in Render Settings when ready for live billing and email invites:
   - `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` (turns on live Stripe Checkout on `/api/v1/billing/checkout`)
   - `RESEND_API_KEY` (turns on real teammate invite emails on `/api/v1/org/invite`)

## 2. Deploy to Fly.io or Google Cloud Run from the command line

- **Fly.io (with persistent volume):**
  ```bash
  fly volumes create neuroforge_data --region sjc --size 5
  fly secrets set JWT_SECRET="$(openssl rand -hex 32)"
  fly deploy
  ```
- **Google Cloud Run (container build + deploy):**
  ```bash
  gcloud builds submit --tag gcr.io/YOUR_PROJECT/neuroforge-gateway -f Dockerfile.gateway .
  gcloud run deploy neuroforge-gateway --image gcr.io/YOUR_PROJECT/neuroforge-gateway --port 8200 --allow-unauthenticated
  ```

## 3. Verify your live public deployment in thirty seconds

After deploy finishes, open these four URLs on your public domain:

1. `/api/v1/health` — confirms `{"ok": true, "db_ready": true}` and shows whether Stripe and email keys are connected.
2. `/docs/BCI_NORTH_STAR_COMMAND_CENTER.html` — executive hub linking all 9 white-space products, Fortune-500 benchmarks, and decks.
3. `/docs/BCI_WORKSPACE_PORTAL.html` — test **One-Click Demo Workspace**, issue an `nf_live_` API key, and download a diligence CSV.
4. `/docs/BCI_FLEET_LAUNCHPAD.html` — browse and preview all 85 live startups (`15` hardware studio workbenches + `64` software products + `6` Wave 5 peripheral-nerve apps).

## Plain Definitions for Every Term Used in This Guide

- **Blueprint file (`render.yaml`):** A plain text recipe that tells a cloud host how to build your app, attach storage, and check health automatically.
- **Container (`Dockerfile.gateway`):** A self-contained package holding Python and all NeuroForge code so the server runs the exact same way on any cloud host.
- **Health check (`/api/v1/health`):** A lightweight web address the cloud host pings every 30 seconds to confirm the server is alive and ready for visitors.
- **Persistent disk (`/data`):** Cloud storage that keeps user accounts, saved team runs, and API keys intact even when the server restarts or updates.
