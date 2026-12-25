# NeuroForge OS — Public Launch Guide (GitHub Pages and Render)

NeuroForge OS supports two public distribution paths from the same repository: a static documentation and showcase site hosted on GitHub Pages, and a live zero-dependency Python 3.11+ server deployed on Render or Docker covering all **61 startups** and **183 `bci_*` packages**.

## Verify Release Readiness Locally Before Publishing Any Artifact

Run the pre-deploy gate before pushing to `main` to confirm that all required deployment files, release certifications, and portal route checks pass.

```bash
python deploy/deploy_check.py
```

Confirm that the JSON output reports `"deploy_ready": true` and an empty `"missing_files": []` array before starting the public push.

## Publish Static Site Assets to GitHub Pages with One PowerShell Command

Use the repository publishing script on Windows to push the current branch to GitHub and trigger the automated continuous integration and Pages pipelines.

```powershell
.\scripts\publish_to_github.ps1 -RepoUrl "https://github.com/<your-username>/bci-startup-factory.git"
```

Once the commit lands on `main`, two GitHub Actions workflows run automatically:

1. `.github/workflows/bci-factory-ci.yml` executes the automated verification suites across the platform packages, MCP tools, and reference startups.
2. `.github/workflows/deploy-pages.yml` builds and publishes `site/` (`index.html`, `whitepaper.html`, `deck.html`, `one-pager.html`, and architectural plates) to GitHub Pages. Enable **Settings → Pages → Source: GitHub Actions** once in the GitHub repository settings.

## Launch the Live Python Gateway on Render Using the Root Blueprint

1. Open the Render Dashboard, choose **New → Blueprint**, and connect your GitHub fork or `https://github.com/mehtama1234/bci-startup-factory`.
2. Select the root `render.yaml` manifest, which builds the root `Dockerfile` on Python 3.11 with zero third-party PyPI runtime dependencies and mounts a 1 GB persistent disk at `/data`.
3. Add optional billing and email secrets (`STRIPE_SECRET_KEY`, `STRIPE_PRICE_PRO_TEAM`, `STRIPE_PRICE_ENTERPRISE`, `RESEND_API_KEY`, `PILOT_NOTIFY_EMAIL`) in the Render environment panel if you want live checkout and pilot notifications.
4. For the standalone `gateway.py` Control Tower on port `8200`, override the start command to `python gateway.py` and set `NEUROFORGE_AUTH_SECRET` to a 32-byte random hex string.

## Confirm Live Health, OpenAPI, and Fleet Routes After Deployment

After Render reports a healthy deploy, verify the public endpoints with `curl`:

```bash
curl -s https://<your-domain>/api/v1/health
curl -s https://<your-domain>/health
curl -s https://<your-domain>/api/openapi.json
```

When running `gateway.py`, confirm that the browser loads `/`, `/bci-ops/interactive-lab`, `/signal-desk`, `/whitepaper`, `/deck`, `/docs`, and each startup route under `/<slug>/`.
