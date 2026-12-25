# NeuroForge OS — System Architecture and Engineering Design Guide

## Five Decoupled Layers Power All 61 Products From One Zero-Dependency Core

NeuroForge OS runs as an offline local workspace, a single-command developer server, or a containerized cloud service without requiring external third-party runtime packages. All **61 verified products** (**15 hardware studios** in `apps/` and **46 clinical and operations software tools** in `products/`) share one unified gateway, one modular domain-package layer, and one automated quality harness.

```text
+-----------------------------------------------------------------------------+
| 1. CANONICAL CONTENT & FRONTEND PRESENTATION LAYER                          |
|    - content/ : 93 hand-written first-principles Markdown files             |
|    - docs/    : Interactive hubs, 45 decks, 38 memos, 3 white papers        |
|    - docs/sd-kit/ : Shared CSS tokens, command palette, cloud run sync      |
+--------------------------------------+--------------------------------------+
                                       |  HTTP/HTTPS + JSON
+--------------------------------------v--------------------------------------+
| 2. UNIFIED GATEWAY & ENTERPRISE MIDDLEWARE                                  |
|    - gateway.py + run_neuroforge.py (default port 8200)                     |
|    - packages/kernel/enterprise_extras.py :                                 |
|      CSP, HSTS, X-Frame-Options, 429 rate limits, /metrics, /llms.txt,      |
|      /.well-known/agent.json, /openapi.json, /api/leads, /api/events        |
+--------------------------------------+--------------------------------------+
                                       |
+--------------------------------------v--------------------------------------+
| 3. MODULAR PRODUCT FLEET (61 STANDALONE APPS) & FACTORY CLI / MCP           |
|    - apps/     : 15 hardware & neurotechnology studios                      |
|    - products/ : 46 clinical, regulatory, payer & operations tools          |
|    - cli/bci_factory.py  : list, blocks, new-startup, sync-fleet, impacted  |
|    - cli/bci_mcp_stdio.py: JSON-RPC 2.0 stdio MCP server for AI agents      |
+--------------------------------------+--------------------------------------+
                                       |
+--------------------------------------v--------------------------------------+
| 4. SHARED KERNEL & 183 INDEXED DOMAIN PACKAGES                              |
|    - packages/registry.json (183 packages, 308 callable functions)          |
|    - packages/dependency_graph.json (file-to-product blast radius graph)    |
|    - packages/kernel/validation.py + packages/kernel/block_composer.py      |
|    - packages/bci_platform_store.py (SQLite WAL multi-tenant persistence)   |
+--------------------------------------+--------------------------------------+
                                       |
+--------------------------------------v--------------------------------------+
| 5. AUTOMATED VERIFICATION & CI SHARDING LAYER                               |
|    - packages/bci_qa/full_suite_harness.py (61/61 6-dimension QA suites)    |
|    - tests/test_enterprise_security_owasp.py (120/120 security checks)      |
|    - scripts/audit_all_writeups.py + scripts/audit_markdown_first_principles|
+-----------------------------------------------------------------------------+
```

## Five Engineering Decisions Keep the Fleet Auditable, Fast, and Isolated

### Decision 1: Pure Python 3.12 Standard Library and SQLite WAL Persistence
Every core server (`gateway.py`, `apps/*/server.py`, `products/*/server.py`) runs on the Python 3.12 standard library with SQLite in Write-Ahead Logging (`WAL`) mode (`packages/bci_platform_store.py`). In medical device software governed by IEC 62304 Class C and United States medical cybersecurity rules, every third-party runtime package introduces an external vulnerability surface and a Software of Unknown Provenance (`SOUP`) documentation burden. Zero runtime dependencies keep boot time under one second and keep the security audit perimeter explicit.

### Decision 2: Registry-Indexed Domain Packages and Composable Execution Blocks
All **183 domain packages** and **308 callable functions** are cataloged in `packages/registry.json` and wired through `packages/kernel/validation.py` and `packages/kernel/block_composer.py`. Products do not duplicate thermal rise, charge-balance, magnetic resonance safety, or Medicare reimbursement formulas. Instead, they invoke validated blocks and compose them into repeatable pipelines. When a core file changes, `packages/dependency_graph.json` and `python cli/bci_factory.py impacted --changed <file>` identify the exact subset of products and tests affected.

### Decision 3: Uniform Enterprise HTTP Hardening Across the Unified Gateway
`packages/kernel/enterprise_extras.py` applies consistent HTTP controls across every exposed endpoint: `Content-Security-Policy` (`CSP`), `Strict-Transport-Security` (`HSTS`), `X-Frame-Options`, `X-Content-Type-Options: nosniff`, token-bucket `429` rate limiting, `/metrics`, `/llms.txt`, `/.well-known/agent.json`, `/openapi.json`, `/api/leads`, and `/api/events`. Centralizing middleware prevents individual product servers from drifting on security headers or observability routes.

### Decision 4: Multi-Tenant Private Organization Isolation and Append-Only Audit Logs
Saved runs in `packages/bci_platform_store.py` record `owner_email`, `org_name`, and `is_public`. Private runs (`is_public = 0`) return `403 Forbidden` to unauthenticated callers and to authenticated users from other organizations. Every state-changing request writes an immutable entry to `audit_logs`, exportable as CSV through `GET /api/v1/audit/export?format=csv`.

### Decision 5: Dual Human and Machine Interfaces Through CLI and MCP Stdio
The same factory operations work for both human engineers and automated agents. Engineers run `python cli/bci_factory.py` (`list`, `blocks --search <q>`, `new-startup`, `sync-fleet`, `impacted`), while external agents invoke `cli/bci_mcp_stdio.py` (`factory_list_building_blocks`, `factory_list_all_startups`, `factory_compose_and_run_blocks`, `factory_scaffold_startup`) over JSON-RPC 2.0 stdio.

## Six SQLite Tables Isolate Accounts, Runs, Leads, and Compliance History

| SQLite Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `users` | Registered team accounts | `id`, `email`, `password_hash` (PBKDF2-SHA256 + salt), `name`, `org_name`, `role`, `created_at` |
| `sessions` | Expiring session tokens (`X-Session-Token`) | `token`, `user_id`, `expires_at` |
| `saved_runs` | Shareable or private-org snapshots | `id`, `tool_id`, `title`, `owner_email`, `org_name`, `is_public`, `verdict`, `payload_json`, `created_at` |
| `community_submissions` | Public benchmark entries and votes | `id`, `kind`, `title`, `modality`, `summary`, `author_name`, `author_org`, `source_url`, `upvotes` |
| `pilot_leads` | Design-partner and buyer inquiries | `id`, `name`, `email`, `org_name`, `plan_tier`, `use_case`, `created_at` |
| `audit_logs` | Append-only compliance ledger | `id`, `actor_email`, `org_name`, `action`, `target_id`, `details_json`, `created_at` |

## Deployment Topology Supports Local Workstations and Containerized Cloud Hosts

- **Local Workstation:** `python run_neuroforge.py` binds `0.0.0.0:8200` (overridable via `PORT`), serving the unified gateway, all 61 product routes, and static `docs/` workbenches.
- **Containerized Production:** `Dockerfile` runs as non-root `appuser`, mounts persistent storage at `/data` (`NEUROFORGE_PLATFORM_DB=/data/bci_platform.db`), and exposes `/api/v1/health` and `/metrics` for container orchestration.
- **Cloud Blueprints:** `render.yaml`, `fly.toml`, and `docker-compose.yml` provide repeatable single-command deployments with TLS termination and persistent SQLite volume storage.

## Plain Definitions for Every Term Used in This Guide

- **Blast Radius:** The exact list of software products and tests that could be affected when one shared source file is modified.
- **Content-Security-Policy (CSP):** An HTTP response header specifying which scripts, styles, and network destinations a web browser is allowed to execute or contact.
- **HTTP Strict Transport Security (HSTS):** An HTTP header telling browsers to refuse unencrypted HTTP connections and use HTTPS exclusively.
- **IEC 62304 Class C:** The highest safety classification in the international medical device software lifecycle standard, covering software whose failure could cause death or serious injury.
- **JSON-RPC 2.0:** A lightweight remote procedure call protocol encoded in JSON, used here for stdio communication between AI agents and the MCP server.
- **PBKDF2-SHA256:** A cryptographic password-hashing function that repeatedly mixes a password with a random salt to slow down brute-force guessing attacks.
- **Software of Unknown Provenance (SOUP):** Third-party software component included in a medical device without full manufacturer development records, requiring extra risk analysis under IEC 62304.
- **Write-Ahead Logging (WAL):** A SQLite journaling method that appends changes to a log file before updating the main database file, allowing concurrent reads during writes.
