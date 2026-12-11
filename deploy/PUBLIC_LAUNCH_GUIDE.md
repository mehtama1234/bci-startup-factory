# NeuroForge OS — Public Launch Guide (GitHub Pages + Render Live Gateway)

NeuroForge OS is pre-verified (`python deploy/deploy_check.py` -> `deploy_ready: true`) for both **zero-backend GitHub Pages** and **live cloud Python deployment on Render or Docker**.

## 1. Publish to GitHub & Activate GitHub Pages (1 Command)
```powershell
.\scripts\publish_to_github.ps1 -RepoUrl "https://github.com/<your-username>/bci-startup-factory.git"
```
Once pushed to `main`:
1. `.github/workflows/bci-factory-ci.yml` automatically runs all **9 verification suites** (all 78 MCP tools + 8 startups).
2. `.github/workflows/deploy-pages.yml` automatically publishes `site/` (`index.html`, `whitepaper.html`, `deck.html`, `one-pager.html`, and all 3 2.5D architectural plates) to GitHub Pages (enable **Settings → Pages → Source: GitHub Actions** once).

## 2. Launch the Live Interactive Gateway on Render
1. Connect the GitHub repo in Render and select **Blueprint (`render.yaml`)**.
2. Render builds and boots `python gateway.py` (0 PyPI runtime dependencies, instant cold start), exposing `/`, `/bci-ops/interactive-lab`, `/signal-desk`, `/whitepaper`, `/deck`, `/docs`, `/api/openapi.json`, and all 8 reference BCI startups.
