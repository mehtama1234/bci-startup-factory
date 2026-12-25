# NeuroForge Holdings Flagships and Enterprise Control Plane Deploy Bundle

This bundle packages all **46 live flagship services** (part of the 61-startup, 183-package NeuroForge OS platform), **14 Signal Desk enterprise consoles**, and the policy-governed fleet `POST /mcp` runtime into one zero-PyPI-dependency container running as non-root UID `10001` on port `8380`.

Included Signal Desk enterprise consoles:

- Governance and readiness: `/control-plane`, `/trust`, `/compliance`, `/approvals`
- Operations and reliability: `/incidents`, `/flags`, `/status`, `/orchestrator`
- Tenant and security administration: `/onboard`, `/billing`, `/agent-guard`, `/residency`
- Developer and builder tools: `/portal`, `/studio`

## Deploy All 46 Flagship Services to Render with the Flagships Blueprint

1. Push the repository to GitHub and open **Render Dashboard → New → Blueprint**.
2. Select `deploy/cloud-flagships/render.yaml`, which builds `deploy/cloud-flagships/Dockerfile.flagships` from the repository root context.
3. Render provisions a 10 GB persistent disk mounted at `/var/data` (`SF_DATA_DIR=/var/data/unified-fleet`), binds `PORT=8380`, auto-generates `JWT_SECRET`, and monitors `/healthz`.
4. Add `STRIPE_SECRET_KEY` for live billing and `DATABASE_URL` if using managed PostgreSQL with Row-Level Security (RLS).

## Launch the Non-Root Flagships Container on Fly.io with Persistent Disk

The `deploy/cloud-flagships/fly.toml` configuration targets region `iad`, exposes internal port `8380` with forced HTTPS, keeps at least 1 machine running, mounts `neuroforge_wal_data` at `/data`, and checks `/healthz` every 30 seconds.

```bash
fly launch --config deploy/cloud-flagships/fly.toml --no-deploy
fly volumes create neuroforge_wal_data --size 10 --region iad
fly secrets set JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
fly deploy --config deploy/cloud-flagships/fly.toml
```

## Configure Required Secrets, Database URLs, and Storage Paths

| Variable | Requirement | Purpose |
|---|---|---|
| `PORT` | Required (`8380`) | Internal HTTP listener port for the unified flagship server |
| `SF_DATA_DIR` | Required | Persistent path for SQLite WAL stores (`/var/data/unified-fleet` on Render, `/data/unified-fleet` on Fly.io) |
| `JWT_SECRET` | Required | HS256 signing secret for tenant sessions (32+ random characters) |
| `STRIPE_SECRET_KEY` | Optional | Enables live Stripe checkout and subscription webhook processing |
| `DATABASE_URL` | Optional | Connects managed PostgreSQL with RLS instead of single-node SQLite WAL |

## Run Post-Deployment Health, Readiness, and Trust Verification Checks

Confirm that the container serves all flagship services and passes control-plane and trust audits:

```bash
curl -s https://<your-domain>/healthz
curl -s https://<your-domain>/api/control-plane/readiness.json
curl -s https://<your-domain>/api/trust/report.json
```
