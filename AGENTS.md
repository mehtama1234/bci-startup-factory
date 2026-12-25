# AGENTS.md — NeuroForge OS Engineering and Verification Handbook

## Repository Map Connects 61 Verified Products, 183 Packages, and 93 Canonical Docs

Read this handbook before editing code, schemas, tests, or documentation in `bci-startup-factory`. NeuroForge OS combines **61 verified products** (**15 hardware studios** in `apps/` and **46 clinical and operations software tools** in `products/`), **183 indexed domain packages** (`packages/registry.json`, **308 functions**), one unified gateway (`gateway.py`), and **93 hand-written canonical Markdown files** (`content/`).

| Path | Role | Editing Guidance |
| :--- | :--- | :--- |
| `gateway.py` | Unified HTTP server, API routes, static serving, and enterprise middleware wiring | Edit directly; run OWASP and full-stack tests |
| `run_neuroforge.py` | Single-command launcher (`0.0.0.0`, reads `PORT`, default `8200`) | Edit directly |
| `apps/` | 15 hardware and neurotechnology studio servers and UIs | Edit directly; verify with 6-dimension QA harness |
| `products/` | 46 clinical, regulatory, payer, and operations software tools | Edit directly; verify with 6-dimension QA harness |
| `packages/registry.json` | Canonical index of 183 domain packages and 308 callable functions | Sync via `cli/bci_factory.py` when adding blocks |
| `packages/dependency_graph.json` | File-to-product dependency map used for impact analysis | Regenerate or update when wiring new imports |
| `packages/kernel/validation.py` | Shared input validation and physical/clinical boundary checks | High blast radius; run `impacted` check first |
| `packages/kernel/block_composer.py` | Multi-step domain block composition engine | High blast radius; run composition tests |
| `packages/kernel/enterprise_extras.py` | CSP, HSTS, X-Frame-Options, `429` rate limits, `/metrics`, `/llms.txt`, `/.well-known/agent.json`, `/openapi.json`, `/api/leads`, `/api/events` | High blast radius; run OWASP 120/120 suite |
| `packages/bci_qa/full_suite_harness.py` | Standalone 6-dimension QA runner for all 61 products | Keep backward-compatible with CI sharding |
| `packages/bci_platform_store.py` | SQLite WAL store (`users`, `sessions`, `saved_runs`, `community_submissions`, `pilot_leads`, `audit_logs`) | Preserve private-org `403` isolation and audit logs |
| `cli/bci_factory.py` | Factory CLI (`list`, `blocks`, `new-startup`, `sync-fleet`, `impacted`) | Keep flags stable for CI and developer workflows |
| `cli/bci_mcp_stdio.py` | Live JSON-RPC 2.0 MCP stdio server (`factory_list_building_blocks`, `factory_list_all_startups`, `factory_compose_and_run_blocks`, `factory_scaffold_startup`) | Verify with MCP integration tests |
| `content/` | 93 hand-written canonical Markdown files (`README.md`, 1 field report, 1 keynote deck, 6 lectures, 61 startups, 23 peers) | Author by hand only; audit with `audit_markdown_first_principles.py` |
| `docs/` | Interactive HTML workbenches, 45 decks, 38 memos, 3 white papers, `sd-kit/`, `atlas_data/` | Preserve required DOM hooks and Espresso/Cream palette |

## Factory CLI and MCP Server Standardize Scaffolding, Syncing, and Impact Analysis

Use these exact commands on Windows PowerShell or Linux/macOS shells to inspect the fleet, scaffold new products, and determine blast radius before running targeted tests:

```powershell
# Start the unified local server (default http://127.0.0.1:8200)
python run_neuroforge.py

# List all 61 registered products
python cli/bci_factory.py list

# Search the 183 indexed domain packages and 308 functions
python cli/bci_factory.py blocks --search impedance

# Scaffold, register, and verify a new startup product
python cli/bci_factory.py new-startup --slug <slug> --name "<Display Name>" --register --verify

# Synchronize fleet registries and shared configuration
python cli/bci_factory.py sync-fleet

# List products and suites affected by a modified file
python cli/bci_factory.py impacted --changed packages/kernel/enterprise_extras.py

# Inspect MCP stdio configuration for external agent clients
python cli/bci_mcp_stdio.py --print-config
```

## Automated Security, Factory, QA, and Prose Gates Must Pass Before Merging

Every pull request or direct commit must pass these verification commands with exit code `0`:

```powershell
# 1. OWASP enterprise security and HTTP hardening suite (120/120 assertions)
python -m pytest tests/test_enterprise_security_owasp.py

# 2. Modular factory, block composition, MCP, and keynote/SOTA survey suites
python -m pytest tests/test_modular_platform_factory.py tests/test_platform_composition_and_mcp.py tests/test_keynote_whitepaper_and_sota_surveys.py

# 3. Standalone 6-dimension QA harness across all 61 products (sharded in CI)
python packages/bci_qa/full_suite_harness.py

# 4. Writeup structure and standalone heading audit (446/446 writeups, 2,190 <h2> headers)
python scripts/audit_all_writeups.py

# 5. Canonical first-principles Markdown audit (93/93 files under content/)
python scripts/audit_markdown_first_principles.py

# 6. Browser and full-stack release checks (zero console errors, 0px overflow at 390px)
python scripts/audit_platform_release.py
python tests/verify_bci_atlas.py
python tests/verify_fullstack_production.py
```

## Non-Negotiable Engineering, Content, and Design Rules Apply to Every Change

1. **Zero External Runtime Dependencies:** Keep core servers (`gateway.py`, `apps/*/server.py`, `products/*/server.py`, `packages/`) on the Python 3.12 standard library. Never introduce third-party runtime packages into the core safety kernel.
2. **Direct, Concrete Technical Writing:** Write documentation and UI copy in simple everyday words. Do not use marketing clichés, analogies, raw ASCII hyphen-greater-than arrows (use `→` instead), or unexplained acronyms. Every `## ` heading in `content/` must be a standalone executive claim of at least 35 characters.
3. **Strict Evidence Separation:** Keep verified public clinical trials, patents, literature, and Medicare billing codes strictly separated from computer-based engineering simulations and illustrative hospital financial models.
4. **Espresso and Cream Visual System:** Preserve the NeuroForge visual tokens (`#241c17`, `#3a2e26`, `#f3ede2`, `#fbf7f0`, `#ece4d5`, `#9a4a22`, `#e3b98f`) and never remove required DOM hooks (`#nsThemeBtn`, `#ns-role-panel`, `.ns-role-btn`, `#wb-layers`, `#wb-power`, `#ns-search`, `#ns-search-results`, `#sr-count`, `.hub-card`, `#sense-account-pill`, `#sense-save-modal`, `#sense-shared-run-banner`, `sense-cmdk.js`).
5. **Windows Git Push Configuration:** When pushing from Windows, run `git -c http.sslBackend=openssl push origin main`.

## Plain Definitions for Every Term Used in This Handbook

- **Blast Radius:** The set of downstream products and test suites impacted when a shared source file changes.
- **CI Sharding:** Splitting a large test suite into parallel worker groups in continuous integration so all 61 product suites finish quickly.
- **DOM Hook:** A specific HTML element ID or CSS class name that automated browser tests and frontend scripts rely on to attach behavior.
- **Model Context Protocol (MCP):** A JSON-RPC 2.0 protocol enabling external AI tools to list and execute repository functions over stdio.
- **OWASP:** The Open Web Application Security Project, which maintains standard web application security testing criteria.
- **Stdio:** Standard input and standard output streams used by local processes to exchange structured messages without opening a network port.
