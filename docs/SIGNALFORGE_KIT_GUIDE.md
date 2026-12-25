# SignalForge Kit — Zero-Dependency Regulated SaaS Framework Guide

**SignalForge Kit** (`signalforge/`) extracts the multi-tenant SaaS kernel, Signal Desk UI system, pure-Python PDF 1.4 and SHA-256 ZIP evidence packager, Python and JavaScript/TypeScript SDKs, and developer CLI used across the **61-startup, 183-package NeuroForge OS** platform into a standalone library with **zero third-party PyPI dependencies** and **zero BCI domain coupling**.

## Scaffold, Verify, and Launch a Regulated SaaS App in Four Commands

Create a working multi-tenant application, validate its security and evidence exports, generate typed client SDKs, and boot the local server in under 10 seconds:

```bash
# 1. Scaffold a new Signal Desk SaaS application
python -m signalforge init finaudit-desk --name "FinAudit Desk" --template finance --out ./apps_custom

# 2. Run automated security, upload, PDF 1.4, ZIP manifest, and webhook checks
python -m signalforge verify ./apps_custom/finaudit-desk/app.py

# 3. Export OpenAPI 3.1 schema plus Python and ESM JS/TS client SDKs
python -m signalforge export-sdk ./apps_custom/finaudit-desk/app.py --out ./apps_custom/finaudit-desk/sdk_out

# 4. Run locally with Signal Desk UI (/), Developer Console (/portal), OpenAPI (/docs), and /metrics
python -m signalforge dev ./apps_custom/finaudit-desk/app.py --port 8400
```

## Assemble Production Capabilities from Six Zero-Dependency Modules

| Module | Included Production Capabilities |
|---|---|
| `signalforge.core` | Salted PBKDF2-HMAC-SHA256 sign-up and sign-in, HS256 JWT sessions, role-based access control (RBAC), scoped SHA-256 `X-API-Key` issuance and revocation, tenant-isolated SQLite WAL and PostgreSQL RLS SQL, 21 CFR Part 11 SHA-256 audit ledger with integrity checks, Stripe Checkout with HMAC webhook verification, and signed outbound webhooks |
| `signalforge.evidence` | Pure-Python PDF 1.4 branded report generator, tamper-evident SHA-256 ZIP dossier builder (`report.pdf`, `audit_result.json`, `EXECUTIVE_SUMMARY.md`, `MANIFEST_SHA256.json`), and CSV row parser |
| `signalforge.runtime` | Declarative `SaaSApp` router (`@app.route(...)`) with automatic `/healthz`, `/metrics`, `/openapi.json`, `/docs`, `/portal`, `/ui/signal-desk.css`, `/ui/signal-desk.js`, `/api/export.pdf`, and `/api/export.zip` |
| `signalforge.ui` | Zero-build Signal Desk stylesheet (`signal-desk.css`), browser helper library (`signal-desk.js`), and the Enterprise Developer Console (`portal.html`) |
| `signalforge.sdk` | Universal Python (`sdk.py`) and ESM JavaScript/TypeScript (`sdk.mjs`, `sdk.d.ts`) `SignalForgeClient` |
| `signalforge.cli` | Developer workflow commands: `init`, `dev`, `verify`, and `export-sdk` |

## Verify Built-In Security, Evidence Packaging, and Developer Endpoints

Every scaffolded application exposes consistent operational endpoints without extra configuration:

- `GET /healthz` → liveness probe for Render, Fly.io, Docker, and Kubernetes.
- `GET /metrics` → Prometheus-compatible request and error counters.
- `GET /openapi.json` and `GET /docs` → machine-readable OpenAPI 3.1 contract and interactive API explorer.
- `GET /portal` → tenant API key management and webhook inspection console.
- `POST /api/export.pdf` and `POST /api/export.zip` → deterministic PDF 1.4 and SHA-256 manifest dossier exports.

## Use SignalForge Kit Across Regulated Industries Without BCI Coupling

Because `signalforge/` imports only the Python 3.11+ standard library, teams in financial auditing, clinical data operations, aerospace quality assurance, or energy compliance can vendor the directory directly or publish the sibling `signalforge-kit` repository independently of NeuroForge OS.
