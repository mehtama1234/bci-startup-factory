# SignalForge Kit — Modular, Zero-Dependency Regulated SaaS Framework

**SignalForge Kit** (`signalforge/`) extracts the proven multi-tenant SaaS kernel, Signal Desk UI design system, pure-Python PDF 1.4 / SHA-256 ZIP evidence engine, Python + ESM JS/TS SDKs, and developer CLI into a standalone, domain-agnostic building-block library with **zero PyPI dependencies** and **zero BCI coupling**.

## Quickstart (3 Commands, < 10 Seconds)

```bash
# 1. Scaffold a new production-ready Signal Desk SaaS app
python -m signalforge init finaudit-desk --name "FinAudit Desk" --template finance --out ./apps_custom

# 2. Run automated security, upload, PDF 1.4, ZIP manifest & webhook verification
python -m signalforge verify ./apps_custom/finaudit-desk/app.py

# 3. Export OpenAPI 3.1 + Python & ESM JS/TS SDKs
python -m signalforge export-sdk ./apps_custom/finaudit-desk/app.py --out ./apps_custom/finaudit-desk/sdk_out

# 4. Run locally with live Signal Desk UI (/), Developer Console (/portal), OpenAPI (/docs) & /metrics
python -m signalforge dev ./apps_custom/finaudit-desk/app.py --port 8400
```

## Plug-and-Play Building Blocks

| Module | What It Gives You Out-of-the-Box |
|---|---|
| `signalforge.core` | Salted PBKDF2-HMAC-SHA256 Sign-Up/Sign-In, HS256 JWT, RBAC, Scoped SHA-256 `X-API-Key` + Revocation, Tenant-Isolated SQLite WAL + PostgreSQL RLS SQL, US medical safety rules Part 11 SHA-256 Audit Ledger + Integrity Verify, Stripe Checkout + HMAC Webhooks, Outbound Signed Webhooks |
| `signalforge.evidence` | Pure-Python PDF 1.4 branded report generator, tamper-evident SHA-256 ZIP dossier packager (`report.pdf`, `audit_result.json`, `EXECUTIVE_SUMMARY.md`, `MANIFEST_SHA256.json`), CSV row parser |
| `signalforge.runtime` | Declarative `SaaSApp` builder (`@app.route(...)`), automatic `/healthz`, `/metrics`, `/openapi.json`, `/docs`, `/portal`, `/ui/signal-desk.{css,js}`, `/api/export.pdf`, `/api/export.zip` |
| `signalforge.ui` | Zero-build Signal Desk CSS (`signal-desk.css`), JS component helpers (`signal-desk.js`), and the Enterprise Developer Console (`portal.html`) |
| `signalforge.sdk` | Universal Python (`sdk.py`) and ESM JS/TS (`sdk.mjs` + `sdk.d.ts`) `SignalForgeClient` |
| `signalforge.cli` | `signalforge init`, `dev`, `verify`, and `export-sdk` |
