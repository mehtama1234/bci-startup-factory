# 1-Click Cloud Deploy Bundle — NeuroForge Holdings Flagships & Enterprise Control Plane

Deploys all **46 live services**, **14 Signal Desk enterprise consoles** (`/control-plane`, `/trust`, `/compliance`, `/approvals`, `/incidents`, `/flags`, `/onboard`, `/billing`, `/agent-guard`, `/residency`, `/orchestrator`, `/status`, `/portal`, `/studio`), and the **policy-governed Fleet `POST /mcp`** runtime in a single zero-dependency container (non-root UID `10001`).

## Deploy to Render (1-Click Blueprint)
1. Push repository to GitHub and open Render Dashboard -> **New Blueprint Instance**.
2. Point Render to `deploy/cloud-flagships/render.yaml`.
3. Set `STRIPE_SECRET_KEY` (optional) and `DATABASE_URL` (for PostgreSQL RLS).

## Deploy to Fly.io
```bash
fly launch --config deploy/cloud-flagships/fly.toml --no-deploy
fly secrets set JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
fly deploy --config deploy/cloud-flagships/fly.toml
```

## Post-Deploy Verification
```bash
curl -s https://<your-domain>/healthz
curl -s https://<your-domain>/api/control-plane/readiness.json
curl -s https://<your-domain>/api/trust/report.json
```
