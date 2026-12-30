# Modular Architecture Guide: How 6 Reusable Building Blocks Power 85 Startups for Both Humans and AI Agents

> **Summary:** Instead of copying login, billing, security, and compliance code into 85 separate startup folders, NeuroForge puts all shared work into 6 reusable building blocks and 2 shared server bases. Every improvement made once in those shared files upgrades all 70 software products and all 15 hardware studios at the same time — and every product works identically for humans in a browser and for AI agents calling structured tools.

## Why Modularity Matters for Medical and BCI Startups

Building a medical or brain-computer interface software product from scratch usually forces a small team to rebuild the same seven chores before writing a single line of clinical math:

1. User login, organization separation, and role checks (`admin`, `member`, `viewer`).
2. API keys that are hashed safely (`SHA-256`) and can be revoked immediately.
3. Tamper-evident signed receipts (`21 CFR Part 11` keyed `HMAC-SHA256`) so regulators can check whether a test result was altered later.
4. Billing checkout and signed webhook checks (`Stripe-Signature` with timestamp replay rejection).
5. Rate limits, request IDs (`X-Request-ID`), and live Prometheus metrics (`/metrics` and `/api/v1/metrics`).
6. Machine-readable discovery files (`llms.txt`, `/.well-known/agent.json`, `/openapi.json`, and JSON-RPC 2.0 MCP tools) so AI assistants can call real deterministic verifiers instead of guessing numbers.
7. Packaging for one-command local install and one-click cloud deployment.

If 85 startups each kept their own copy of that code, fixing one security rule would require editing 85 repositories. By placing all shared rules into 6 building blocks behind 2 shared server bases, one fix upgrades the entire fleet in seconds and is proven by automated tests.

## The 6 Reusable Enterprise Building Blocks

| # | Building Block | Source Files | What It Provides Once for Every Startup |
|---|---|---|---|
| 1 | **Security, Compliance & Billing Spine** | `gateway.py`, `packages/enterprise_hardening.py`, `packages/bci_platform_store.py`, `packages/bci_prod_guard/guard.py` | Multi-tenant org workspaces, `SHA-256` `nf_live_` API keys, role checks (`viewer` gets HTTP `403` on writes), `21 CFR Part 11` keyed `HMAC-SHA256` signing and tamper verification, replay-protected `Stripe-Signature` webhooks, SSRF-blocked outbound URLs, `X-Request-ID` tracing, Prometheus metrics, schema migrations, and hot online SQLite backup/restore. |
| 2 | **Deterministic Safety Verifiers & AI Tool Layer** | `neuroforge_sdk/client.py`, `neuroforge_sdk/cli.py`, `neuroforge_sdk/mcp_server.py` | 24 deterministic safety verifiers (thermal rise, charge density, MRI heating, ultrasound MI, seizure closed-loop, FDA 524B cyber, PCCP drift, and more), the `neuroforge` CLI, and 22 JSON-RPC 2.0 MCP tools (`neuroforge-mcp` and `POST /api/v1/mcp/rpc`). |
| 3 | **Shared Software Startup Server Base (70/70)** | `products/_shared_saas.py`, `products/_report_export.py` | One shared HTTP server, auth middleware, rate limiter, lead/event store, CSV/report exporter, `/api/compliance/sign-record`, `/api/compliance/verify-record`, `/api/billing/webhook`, `/metrics`, `/llms.txt`, `/.well-known/agent.json`, and `/openapi.json` inherited by all 70 software products. |
| 4 | **Shared Hardware Studio Server Base (15/15)** | `packages/kernel/server.py`, `packages/kernel/auth.py`, `packages/kernel/ledger.py`, `packages/kernel/billing.py` | `FactoryAppServer` inherited by all 15 hardware engineering studios: hash-chained audit ledger, metering, tenant onboarding, async job runner, `21 CFR Part 11` HMAC signing, `viewer` HTTP `403` role enforcement, replay-protected Stripe webhooks, and agent discovery endpoints. |
| 5 | **One-Command Install & One-Click Cloud Pack** | `install.ps1`, `install.sh`, `Dockerfile.gateway`, `docker-compose.prod.yml`, `deploy/Caddyfile`, `render.yaml`, `fly.toml`, `cloudbuild.yaml` | Local install with 24-verifier self-test on Windows, macOS, or Linux; one-click deploy to Google Cloud Run or Render; automatic HTTPS via Caddy on any Linux VM. |
| 6 | **Automated Verification & Security Gate** | `scripts/run_master_release_check.py`, `tests/test_all_85_enterprise_wiring.py`, `tests/test_gateway_load_and_security_gate.py`, `tests/test_redteam_property_hci_stress.py` | 11-check release certification covering 576 property-fuzzer cases, 12-mutant adversarial checks, SQLi/XSS/SSRF/IDOR security tests, 200-concurrent load testing, WCAG 2.1 AA Playwright browser checks, 85/85 enterprise wiring checks, and plain-language audits. |

## How Two Shared Bases Power All 85 Startups Without Copy-Pasting

```text
                       [ Browser Humans ]         [ AI Agents (MCP / HTTP) ]
                               |                              |
                               +--------------+---------------+
                                              v
                     [ Unified Gateway: gateway.py (Port 8200) ]
                     - 31 Commercial Portals   - 22 MCP Tools (/api/v1/mcp/rpc)
                     - Org Workspaces & Keys   - Prometheus (/api/v1/metrics)
                                              |
                 +----------------------------+----------------------------+
                 v                                                         v
 [ Shared Software Base: products/_shared_saas.py ]     [ Shared Hardware Base: FactoryAppServer ]
 - Inherits packages/enterprise_hardening.py            - Inherits packages/enterprise_hardening.py
 - Powers 70/70 Software Startups (products/*)          - Powers 15/15 Hardware Studios (apps/*)
 - Each startup only writes its own physics/spec file   - Each studio only writes its modality checks
```

### What a New Startup Actually Contains

Because the shared base handles login, API keys, roles, billing, signed receipts, metrics, and agent discovery, a new software startup in `products/<new-slug>/` only needs three small files:

1. `startup.json` — the product name, input parameters, pass/fail limits, and units.
2. `server.py` — a short file that calls `build_standalone_product_server(...)` from `products/_shared_saas.py` and evaluates the product-specific rules.
3. `index.html` — the browser interface for human operators.

It automatically gains `21 CFR Part 11` HMAC signing, `viewer` HTTP `403` enforcement, replay-protected Stripe webhooks, `/api/healthz`, `/metrics`, `/llms.txt`, `/.well-known/agent.json`, and `/openapi.json` on day one.

## How Humans Use the Platform

Humans can work with NeuroForge in four straightforward ways without needing a paid cloud account to start:

1. **Install locally in one command (free on your own computer):**
   - Windows PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1`
   - macOS or Linux: `bash install.sh`
   - Direct Python install: `pip install git+https://github.com/mehtama1234/bci-startup-factory.git`
2. **Run safety checks from the command line (`neuroforge` CLI):**
   - List all 24 verifiers: `neuroforge verify --list`
   - Run a safety check with JSON output: `neuroforge verify thermal --power-mw 12 --area-cm2 1.2`
   - Run a hot online SQLite backup: `neuroforge db-backup --out backup.sqlite3`
3. **Open the 31 commercial browser portals and 85 live startups:**
   - Start the local gateway: `python gateway.py` (opens at `http://127.0.0.1:8200`)
   - Open `/docs/BCI_ENTERPRISE_LAUNCHPAD.html` for all 31 commercial portals (CSV batch verifier, Pre-Sub dossier builder, 6-standard compliance matrix, 170-company scorecard, CFO/payer brief, IRB consent sheet, and master evidence export).
   - Open `/docs/BCI_FLEET_LAUNCHPAD.html` to launch and test any of the 85 live startups.
4. **Deploy to a public URL when ready for outside teams:**
   - Click **Deploy to Google Cloud Run** or **Deploy to Render** in `docs/CLOUD_DEPLOYMENT_GUIDE.md`, or run `docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build` on your own server.

## How AI Agents Use the Platform

AI coding agents and clinical research assistants should never invent safety limits from memory. NeuroForge gives AI agents four machine-readable interfaces so every number is computed deterministically and signed:

1. **22 Local MCP Tools over `stdio` (`neuroforge-mcp`):**
   - Point Claude Desktop, Cursor, Antigravity, or any MCP client at the `neuroforge-mcp` command installed by `install.ps1` / `install.sh`.
   - Agents can call `verify_implant_safety`, `verify_batch_csv`, `verify_receipt_bundle`, `compare_device_revisions`, `evaluate_release_gate`, `triage_adverse_event`, `score_company_diligence`, and 15 more tools directly.
2. **Remote HTTP JSON-RPC 2.0 MCP Endpoint (`POST /api/v1/mcp/rpc`):**
   - Hosted AI agents authenticate with an `X-API-Key: nf_live_...` header and call `tools/list` or `tools/call` over standard HTTPS.
3. **Zero-Guess Discovery on Every Single Startup (`85/85`):**
   - `GET /llms.txt` — plain-text summary of what the startup checks and which endpoints to call.
   - `GET /.well-known/agent.json` — structured agent card listing capabilities and authentication headers.
   - `GET /openapi.json` — machine-readable request and response schema.
4. **Signed, Tamper-Checkable Compliance Receipts:**
   - An AI agent can sign any verified output via `POST /api/compliance/sign-record` (with an authorized non-viewer key) and a human reviewer or downstream auditor can verify it via `POST /api/compliance/verify-record`. Any 1-character edit immediately returns `"tampered": true`.

## Plain Definitions for Every Term Used in This Guide

- **API key (`nf_live_`):** A secret text token that lets a script or AI agent call the server on behalf of an organization without typing a password.
- **Deterministic verifier:** A fixed mathematical check that always returns the exact same pass or fail answer for the same numbers, with zero randomness.
- **HMAC-SHA256 signature (`21 CFR Part 11`):** A cryptographic seal created with a secret key so anyone can prove a medical test record has not been edited after it was saved.
- **MCP (Model Context Protocol):** A standard JSON-RPC message format that lets AI assistants discover and run real software tools safely.
- **Prometheus metrics (`/metrics`):** A standard plain-text page of live counters (request totals, error counts, and response times) read by monitoring tools.
- **RBAC (Role-Based Access Control):** Permission rules that control what each role can do — for example, `viewer` accounts can read reports and verify receipts, but receive HTTP `403` if they try to sign records, create API keys, or delete data.
- **Shared server base (`_shared_saas.py` and `FactoryAppServer`):** Common Python code imported by every startup so security fixes and compliance endpoints only need to be written and tested once.
