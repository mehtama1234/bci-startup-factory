# System Architecture & Engineering Design Guide (Plain-English Edition)

> **Companion Visual Deck:** Open [docs/decks/system-architecture-design-deck.html](docs/decks/system-architecture-design-deck.html) for the 12-slide presentation with custom handcrafted diagrams, charts, and 2.5D architectural illustrations.

---

## 1. End-to-End Architecture at a Glance

Sense.Silicon / NeuroForge BCI is organized into **five clean layers** so the exact same platform works as an offline `.zip` deal room, a local developer workspace, or a live cloud-hosted multi-tenant SaaS application:

```text
+-------------------------------------------------------------------------+
| 1. BROWSER & PRESENTATION LAYER (docs/ — 112 Audited HTML Pages)        |
|    27 Interactive Hubs · 45 Keynote Decks · 38 Memos · 3 White Papers   |
+-----------------------------------+-------------------------------------+
                                    |
+-----------------------------------v-------------------------------------+
| 2. SHARED FRONTEND SDK (docs/sd-kit/)                                   |
|    - sense-cmdk.js : Universal "New Here? 6 Plain Facts" + Cmd+K Jump   |
|    - sense-cloud.js: Account Pill, Save & Share Modal, ?run= Hydration, |
|                      Shared Run Banner + Fork, Cross-Tab Theme Sync     |
|    - bci-sense-board.css + tokens.css: Espresso/Cream + 390px Guard     |
+-----------------------------------+-------------------------------------+
                                    |  JSON over HTTP/HTTPS (/api/v1/*)
+-----------------------------------v-------------------------------------+
| 3. SECURITY & API GATEWAY (gateway.py + run_neuroforge.py)              |
|    - Token-Bucket Rate Limiter (600 RPM default)                        |
|    - Security Headers (nosniff, SAMEORIGIN, Referrer/Permissions)       |
|    - Auth, Runs, Community, Pilots, Audit CSV, Billing, Demo, Org APIs  |
|    - 41 JSON-RPC 2.0 MCP Tools for AI Agents & Programmatic Audits      |
+-----------------------------------+-------------------------------------+
                                    |
+-----------------------------------v-------------------------------------+
| 4. PERSISTENCE & ISOLATION STORE (packages/bci_platform_store.py)       |
|    - SQLite WAL Database (/data/bci_platform.db in cloud)               |
|    - Tables: users, sessions, saved_runs, community_submissions,        |
|              pilot_leads, audit_logs (append-only)                      |
|    - Canonical Read-Only Knowledge: docs/atlas_data/*.json (38 peers)   |
+-----------------------------------+-------------------------------------+
                                    |
+-----------------------------------v-------------------------------------+
| 5. AUTOMATED VERIFICATION & DEPLOYMENT                                  |
|    - scripts/audit_platform_release.py (112 pages, 0 links/clichés)     |
|    - tests/verify_bci_atlas.py + tests/verify_fullstack_production.py   |
|    - Non-root Dockerfile + render.yaml + fly.toml (/data volume)        |
+-------------------------------------------------------------------------+
```

---

## 2. Key System Design Decisions (Plain-English "Why")

### Decision 1: Zero-Dependency Python + SQLite WAL + Static-First HTML
- **What we chose:** Standard-library Python HTTP server (`gateway.py`), SQLite in Write-Ahead Logging (`WAL`) mode (`packages/bci_platform_store.py`), and self-contained HTML/CSS/JS pages with inline SVG charts and local icons/illustrations.
- **Why:** External JavaScript build chains and cloud-only databases break offline reviews, slow down hospital IT security reviews, and add fragile dependencies. Our architecture starts in under 1 second, works 100% offline as a downloaded `.zip`, and scales smoothly to cloud Docker containers (`render.yaml`, `fly.toml`) with zero build step.

### Decision 2: One 80% Shared Core Across 15 Startups
- **What we chose:** One shared hardware-physics engine, cybersecurity model, FDA safety-gate checker, and Medicare hospital-payment engine reused across all 15 NeuroForge studio concepts.
- **Why:** Rebuilding low-power chip math, heat safety checks (≤ 2.0 °C), and hospital payment models 15 separate times wastes ~$10M+ and 2 years per company. Sharing the common 80% core cuts estimated studio build cost by roughly 30%.

### Decision 3: Strict Multi-Tenant Private-Org Isolation + Append-Only Audit Log
- **What we chose:** Every saved run carries `owner_email`, `org_name`, and `is_public`. When `is_public = 0`, `GET /api/v1/runs/<id>` returns `403 Forbidden` to guests and to signed-in users from any other organization. Every write (`user.register`, `run.save`, `org.invite`, `pilot.create`) writes an immutable row to `audit_logs`, exportable as CSV via `GET /api/v1/audit/export?format=csv`.
- **Why:** Hospital buyers, venture investors, and hardware teams will not put confidential chip specs or deal models into a tool unless private runs are enforced at the server boundary and every action is auditable.

### Decision 4: Generator-Driven 38-Company Parity
- **What we chose:** All 38 companies live in one canonical dataset (`docs/atlas_data/startups.json`). Scripts (`scripts/generate_peer_decks_and_wire_cloud.py`) generate and wire pages systematically rather than relying on manual edits across 80+ files.
- **Why:** Manual edits drift out of sync. A single canonical data file plus deterministic generators guarantees that all 38 companies stay aligned across memos, decks, search, Head-to-Head comparison, and the 4-Column Knowledge Graph.

### Decision 5: Automated Release Gates as Code
- **What we chose:** Three executable verification gates (`audit_platform_release.py`, `verify_bci_atlas.py`, `verify_fullstack_production.py`) check every link, every cliché ban, CSS parity, WCAG contrast, security headers, live backend persistence, and `390px` mobile overflow.
- **Why:** Visual polish and factual honesty decay without automated checks. Running the 3 gates catches regressions in under 2 minutes before anything reaches `main`.

---

## 3. Core Design Patterns Used

1. **Hybrid Online/Offline Persistence Pattern (`docs/sd-kit/sense-cloud.js`):** Every workbench tries `POST /api/v1/runs` first for permanent shareable URLs (`?run=<id>`), and automatically falls back to browser `localStorage` if opened as a static file without a server.
2. **URL Snapshot Hydration & Forking Pattern:** Opening any workbench with `?run=<id>` fetches the saved JSON payload, hydrates all sliders/selects, triggers recalculation, and mounts a read-context **Shared Run Banner** with a 1-click **Fork to My Workspace** action.
3. **Defense-in-Depth Safety Interlock Pattern:** Hardware calculators evaluate four independent hard limits simultaneously (≤ 2.0 °C warming, 0.00 µC net pulse charge, ≤ 3.2 W/kg 3T MRI SAR, ≤ 150 ms response time) and surface explicit `HOLDING` vs. `TRIPPED` states.
4. **Truth-in-Evidence Provenance Pattern:** Every dataset record and KPI card separates `verified_primary_public` evidence from `in_silico_engineering_model` and `illustrative_commercial_model` estimates.
5. **Env-Gated External Adapter Pattern (`packages/bci_platform_store.py`):** Stripe Checkout (`/api/v1/billing/checkout`) and Resend transactional email activate automatically when `STRIPE_SECRET_KEY` / `RESEND_API_KEY` are set in the cloud environment, and fall back gracefully to the in-app Pilot Request form when unset.

---

## 4. Core Data Structures (`packages/bci_platform_store.py`)

| SQLite Table | Purpose | Key Columns |
|---|---|---|
| `users` | Registered team members | `id`, `email` (unique), `password_hash` (PBKDF2-SHA256 + salt), `name`, `org_name`, `role`, `created_at` |
| `sessions` | Expiring auth tokens (`X-Session-Token`) | `token`, `user_id`, `expires_at` |
| `saved_runs` | Shareable or Private-Org workbench snapshots | `id`, `tool_id`, `title`, `owner_email`, `org_name`, `is_public`, `verdict`, `payload_json`, `created_at` |
| `community_submissions` | Community benchmark board & upvotes | `id`, `kind`, `title`, `modality`, `summary`, `author_name`, `author_org`, `source_url`, `upvotes` |
| `pilot_leads` | Design-partner & Seed Deck investor leads | `id`, `name`, `email`, `org_name`, `plan_tier`, `use_case`, `created_at` |
| `audit_logs` | Immutable organization compliance ledger | `id`, `actor_email`, `org_name`, `action`, `target_id`, `details_json`, `created_at` |

---

## 5. Deployment Topology

- **Local Development:** `python run_neuroforge.py` → `http://127.0.0.1:8200`
- **Containerized Production:** `Dockerfile` runs as non-root `appuser`, mounts persistent volume at `/data` (`NEUROFORGE_PLATFORM_DB=/data/bci_platform.db`), and exposes `/api/v1/health` for automated container healthchecks.
- **One-Click Cloud Hosts:** Pre-configured via `render.yaml` (Render Blueprints) and `fly.toml` (Fly.io with HTTPS redirect and persistent volume).
