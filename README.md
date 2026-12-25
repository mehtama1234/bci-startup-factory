# NeuroForge OS — Modular Brain-Computer Interface Platform and Venture Factory

## NeuroForge OS Unifies 61 Verified Brain-Interface Products Under One Shared Safety Kernel

Starting a company that builds devices to read or stimulate the human brain typically takes 2 to 3 years and $15M to $30M before the team confirms whether its silicon chip stays below the 2.0 °C tissue warming limit, whether another company already owns patents covering the geometry, or whether hospitals will lose money on every procedure under fixed Medicare payment rules. **NeuroForge OS** solves this by putting **61 verified products**—**15 hardware studios** in `apps/` and **46 clinical and operations software tools** in `products/`—behind one unified gateway (`gateway.py`) and one shared safety, data, and compliance core.

Instead of rebuilding chip thermal limits, electrical charge-balance interlocks, wireless encryption, hospital billing calculators, and Food and Drug Administration (FDA) paperwork 61 separate times, every product draws from **183 indexed domain packages** (`packages/registry.json`, exposing **308 functions**) and a zero-dependency Python 3.12 standard-library runtime.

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
