# NeuroForge OS — Modular Brain-Computer Interface Platform and Venture Factory

## NeuroForge OS Unifies 85 Verified Brain-Interface Products and 85 External Company Profiles (170 Companies Total)

Starting a company that builds devices to read or stimulate the human brain typically takes 7 to 10 years and $50M to $150M before the first commercial dollar arrives. **NeuroForge OS** puts **85 verified products**—**15 hardware studio workbenches** in `apps/` and **70 clinical, safety, billing, and bioelectronic software tools** in `products/` (covering **9 out of 9** neglected white-space problems from our 158-company Affinity & Fortune-500 10-K analysis)—behind one unified multi-tenant gateway (`gateway.py`), one installable Python SDK (`neuroforge-sdk`), and one plain-word research library covering **170 companies** (`85` built + `85` external).

Instead of rebuilding chip thermal limits, aged-lead MRI heating checks, automated FDA Predetermined Change Control Plan (PCCP) AI verifiers, hospital CPT billing simulators, and orphan-implant continuity vaults separately, every product draws from **183 indexed domain packages** (`packages/registry.json`, exposing **308 functions**) and a zero-dependency Python 3.12 standard-library runtime.

## One-Command Local Install & One-Click Cloud Deploy

- **Install CLI & 22-Tool MCP Server in one command:** `pip install git+https://github.com/mehtama1234/bci-startup-factory.git` (or from a local clone: `.\install.ps1` on Windows / `bash install.sh` on macOS & Linux).
- **Deploy live in one click:** [Deploy to Google Cloud Run](https://deploy.cloud.run/?git_repo=https://github.com/mehtama1234/bci-startup-factory) · [Deploy to Render](https://render.com/deploy?repo=https://github.com/mehtama1234/bci-startup-factory) · or self-host with automatic HTTPS via `docker-compose.prod.yml` + `deploy/Caddyfile` (see [docs/CLOUD_DEPLOYMENT_GUIDE.md](docs/CLOUD_DEPLOYMENT_GUIDE.md)).

## Commercial Portals, Keynotes, SDK, 22-Tool MCP Server & Cloud Deployment

- **Enterprise 31-Portal Launchpad & Production/Pilot Hub:** `docs/BCI_ENTERPRISE_LAUNCHPAD.html` (all **31 flagship portals**) and `docs/BCI_PRODUCTION_AND_PILOT_OPS.html` (live Docker/TLS/DB/SSO readiness, real lab CSV validator, and 14-day pilot SOW & outreach generator).
- **Safety, Audit & Post-Market Portals:** `docs/BCI_PRESUB_AUDIT_RUNNER.html` (24-verifier runner), `docs/BCI_BATCH_VERIFIER.html` (500-row CSV batch), `docs/BCI_RECEIPT_VERIFIER.html` (SHA-256 tamper check), `docs/BCI_SAFETY_MARGIN_EXPLORER.html` (pass-to-hold cliff sweep), `docs/BCI_REVISION_DIFF_LAB.html` (Rev A vs. Rev B change control), `docs/BCI_COMPLIANCE_MATRIX.html` (6 FDA/ISO/IEC/CMS standards), `docs/BCI_PLATFORM_BENCHMARK.html` (IQ/OQ/PQ repeatability), `docs/BCI_RELEASE_GATE_POLICY.html` (GO/NO-GO release policy gate), `docs/BCI_ADVERSE_EVENT_TRIAGE.html` (5-day/30-day FDA MDR triage), and `docs/BCI_PRESUB_DOSSIER_BUILDER.html` (sealed PDF/JSON binder).
- **Executive Board, CFO, IRB & 170-Company Strategy Portals:** `docs/BCI_BOARD_MEMO_BUILDER.html`, `docs/BCI_REIMBURSEMENT_BRIEF.html`, `docs/BCI_IRB_CONSENT_SHEET.html`, `docs/BCI_PROCUREMENT_PACKET.html`, `docs/BCI_NORTH_STAR_COMMAND_CENTER.html`, `docs/BCI_EXECUTIVE_GUIDE.html`, `docs/BCI_DILIGENCE_SCORECARD.html`, `docs/BCI_HEAD_TO_HEAD_V2.html`, `docs/BCI_TRIAL_READINESS_PLANNER.html`, `docs/BCI_CLINICAL_TRIALS_AND_PATENTS.html`, `docs/BCI_UNIVERSAL_SEARCH.html`, and `docs/BCI_EXPORT_CENTER.html`.
- **Enterprise IT, API & AI Agent Portals:** `docs/BCI_WORKSPACE_PORTAL.html`, `docs/BCI_ROI_AND_PILOT_CALCULATOR.html`, `docs/BCI_SECURITY_AND_TRUST_CENTER.html`, `docs/BCI_API_DOCS.html` (`/api/v1/openapi.json` & `/api/v1/agent-card.json`), `docs/BCI_AGENT_WORKBENCH.html` (20-tool JSON-RPC 2.0 MCP tester), and `docs/BCI_SYSTEM_STATUS.html`.
- **2026 Visionary Master Keynote (Sense-to-Silicon Editorial Style):** `docs/NEUROFORGE_VISIONARY_KEYNOTE_2026.html` (14 visual slides with 2.5D cutaways, `Plain words ↔ Codes` toggle, Warm Dark Mode, and honest specialist boundaries).
- **24 Deep Brain-Interface Trends, Keynote Decks & Platform Coverage Matrix:** [content/trends/README.md](content/trends/README.md) (24 hand-crafted plain-language research reports across 8 major trends), [content/trends/TREND_TO_PLATFORM_MATRIX.md](content/trends/TREND_TO_PLATFORM_MATRIX.md) (`docs/trends/platform-matrix.html`, mapping all 24 sub-trends to our 85 live startups, 24 verifiers, and 22 MCP tools), and `docs/trends/index.html` (24 interactive 10-slide keynote decks with 48 custom inline diagrams).
- **Modular Architecture & Dual Human + AI Docs:** [docs/MODULAR_ARCHITECTURE_HUMAN_AND_AI.md](docs/MODULAR_ARCHITECTURE_HUMAN_AND_AI.md) (plain-language guide), `docs/MODULAR_ARCHITECTURE_WHITEPAPER.html` (interactive whitepaper with 2.5D architecture diagram), and `docs/MODULAR_ARCHITECTURE_DECK.html` (10-slide keynote deck).
- **Executive Keynotes:** 16-slide Affinity & Fortune-500 Keynote (`docs/decks/affinity-diagram-and-fortune500-earnings-2026.html`) and 10-slide Cluster-8 Commercial Deck (`docs/decks/cluster8-commercial-opportunity-2026.html`).
- **Zero-Dependency CLI & 22-Tool MCP Server (`neuroforge-sdk`):** Run `pip install -e .` then `neuroforge suite --group all`, `neuroforge validate-data`, `neuroforge pilot-kit`, `neuroforge prod-check`, `neuroforge batch`, `neuroforge verify-receipt`, `neuroforge dossier`, `neuroforge sweep`, `neuroforge diff`, `neuroforge matrix`, `neuroforge diligence`, `neuroforge trial-plan`, `neuroforge benchmark`, `neuroforge manifest`, `neuroforge policy`, `neuroforge triage`, `neuroforge reimburse`, `neuroforge procure`, `neuroforge irb-sheet`, `neuroforge board-memo`, `neuroforge bundle`, `neuroforge verify-bundle`, or `neuroforge-mcp` (stdio MCP) and `POST /api/v1/mcp/rpc` (HTTP MCP).
- **11-Gate Master Release Certification & Cloud Deploy:** Run `python scripts/run_master_release_check.py` (11 automated verification gates including 576-case property fuzzing, adversarial red-team, WCAG 2.1 AA HCI audit, 12/12 mutation testing, and 200-req stress test) or deploy via `docker-compose.prod.yml` + `deploy/Caddyfile` (automatic HTTPS), `Dockerfile.gateway`, `render.yaml`, `fly.toml`, `docs/CLOUD_DEPLOYMENT_GUIDE.md`, and `.github/workflows/neuroforge-safety-gate.yml`.

## Start With the Canonical Library of 93 First-Principles Markdown Files

Every product, global peer, lecture, and field report in this repository has a dedicated canonical document under `content/`:

- **Library Index:** [content/README.md](content/README.md) — Complete map of all 93 hand-written Markdown files.
- **2026 Field Report:** [content/field/state-of-bci-2026.md](content/field/state-of-bci-2026.md) — Quantitative review of human brain-interface hardware, clinical trials, and reimbursement.
- **Executive Keynote Deck:** [content/decks/state-of-bci-2026-keynote.md](content/decks/state-of-bci-2026-keynote.md) — Slide-by-slide briefing covering physics limits, hospital economics, and market structure.
- **6 Core Course Lectures:** `content/course/` — Step-by-step physical, biological, software, security, regulatory, and commercial foundations.
- **61 Startup Writeups:** `content/startups/` — Exact API routes, physical or clinical thresholds, 5-Whys causal chains, and term definitions for all 15 hardware studios and 46 clinical/operations tools.
- **23 Global Peer Profiles:** `content/peers/` — Grounded public-record analyses of external brain-interface companies worldwide.

Interactive HTML workbenches, slide decks, diligence memos, and white papers also live in `docs/` and are served directly through `gateway.py` and `run_neuroforge.py`.

## Shared Kernel, Domain Packages, and Enterprise HTTP Controls Power Every Product

The platform separates reusable domain math from individual product servers so a single safety fix propagates cleanly across the entire fleet:

- **Domain Package Registry:** `packages/registry.json` indexes **183 packages** and **308 callable functions**, mapped through `packages/dependency_graph.json` for deterministic change-impact tracking.
- **Validation and Composition Kernel:** `packages/kernel/validation.py` enforces strict input bounds and physical/clinical schemas, while `packages/kernel/block_composer.py` chains domain blocks into executable multi-step pipelines.
- **Enterprise HTTP Middleware:** `packages/kernel/enterprise_extras.py` adds Content-Security-Policy (`CSP`), HTTP Strict Transport Security (`HSTS`), `X-Frame-Options`, token-bucket `429` rate limiting, Prometheus-style `/metrics`, agent discovery at `/llms.txt` and `/.well-known/agent.json`, machine-readable `/openapi.json`, and persistence endpoints at `/api/leads` and `/api/events`.
- **Six-Dimension QA Harness:** `packages/bci_qa/full_suite_harness.py` executes standalone functional, security, schema, latency, boundary, and contract checks across all 61 products.

## Command-Line Factory and Live MCP Server Accelerate New Product Creation

Run the unified server, search reusable building blocks, scaffold and register a new verified startup, or inspect blast radius from a single terminal:

```bash
# Launch the unified local gateway (default http://127.0.0.1:8200)
python run_neuroforge.py

# List all 61 registered products (15 hardware studios + 46 clinical/ops tools)
python cli/bci_factory.py list

# Search the 183 indexed domain packages and 308 functions
python cli/bci_factory.py blocks --search thermal

# Scaffold, register, and verify a new startup product end to end
python cli/bci_factory.py new-startup --slug neuro-example --name "Neuro Example" --register --verify

# Synchronize shared fleet metadata and configuration across all 61 products
python cli/bci_factory.py sync-fleet

# Compute which products and tests are affected by a modified file
python cli/bci_factory.py impacted --changed packages/kernel/validation.py
```

AI coding and research agents connect directly over JSON-RPC 2.0 stdio using `cli/bci_mcp_stdio.py`, which exposes live factory tools including `factory_list_building_blocks`, `factory_list_all_startups`, `factory_compose_and_run_blocks`, and `factory_scaffold_startup`.

## Automated Verification Suites Gate Every Release Across Code, Security, and Prose

Every change is verified against automated test suites and content audits before release:

```bash
# Run OWASP security and enterprise header checks (120/120 assertions)
python -m pytest tests/test_enterprise_security_owasp.py

# Run modular factory, block composition, MCP, and keynote/survey verification suites
python -m pytest tests/test_modular_platform_factory.py tests/test_platform_composition_and_mcp.py tests/test_keynote_whitepaper_and_sota_surveys.py

# Audit all 446 HTML/product writeups (2,190 standalone <h2> headers)
python scripts/audit_all_writeups.py

# Audit all 93 canonical first-principles Markdown files under content/
python scripts/audit_markdown_first_principles.py
```

All **61 standalone 6-dimension QA suites** run in sharded continuous integration (CI) jobs alongside the repository audit scripts. See [docs/PRODUCTION_AUDIT_REPORT.md](docs/PRODUCTION_AUDIT_REPORT.md) and [docs/FLEET_AUDIT_REPORT.md](docs/FLEET_AUDIT_REPORT.md) for current verification summaries.

*Evidence Notice: Public clinical trial records, patent families, peer-reviewed papers, Medicare billing codes, and external company profiles come from public primary records. All 15 hardware studio blueprints, 46 clinical/operations software models, and financial calculators are deterministic computer-based engineering simulations rather than physical bench tests, human clinical proof, or FDA clearance.*

## Plain Definitions for Every Term Used in This Writeup

- **Brain-Computer Interface (BCI):** A hardware and software system that records electrical, optical, or acoustic signals from the brain, or delivers controlled stimulation back to neural tissue.
- **Content-Security-Policy (CSP):** An HTTP response header that restricts which scripts, styles, and network origins a browser may load on a page.
- **Continuous Integration (CI):** An automated server workflow that runs tests and audits on every code change before it is merged.
- **Food and Drug Administration (FDA):** The United States government agency that reviews medical device safety and effectiveness before commercial sale.
- **HTTP Strict Transport Security (HSTS):** An HTTP response header instructing browsers to communicate with a server only over encrypted HTTPS connections.
- **Model Context Protocol (MCP):** A JSON-RPC 2.0 messaging standard allowing external AI tools to discover and invoke local software functions over standard input/output or HTTP.
- **Open Web Application Security Project (OWASP):** A nonprofit security foundation that publishes standard web application vulnerability checklists and defense rules.
- **Rate Limiting (HTTP 429):** A server control that rejects excessive requests from one client with status code `429 Too Many Requests` to prevent overload or abuse.
- **Write-Ahead Logging (WAL):** A SQLite database mode that writes changes to a separate log file first so readers and writers can operate simultaneously without corrupting data.
