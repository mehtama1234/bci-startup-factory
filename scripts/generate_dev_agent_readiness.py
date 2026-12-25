"""Generate Developer & Agent Readiness assets for all 61 startups (15 apps + 46 products).

Creates/updates:
  - apps/<slug>/{README.md, openapi.json, llms.txt, Dockerfile}
  - products/<slug>/{README.md, openapi.json, llms.txt}
  - Root llms.txt and docs/.well-known/agent.json
  - packages/bci_mcp/catalog_61.py (typed 61-startup MCP tool registry)

Zero external dependencies; safe to re-run idempotently.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "apps"
PRODUCTS_DIR = ROOT / "products"


def _clean_complete_sentence(raw: str, max_len: int = 220) -> str:
    clean = re.sub(r"\s+", " ", raw).strip()
    if len(clean) <= max_len:
        return clean if clean.endswith((".", "!", "?")) else (clean + ".")
    # Cut at the last complete sentence boundary within max_len
    snippet = clean[:max_len]
    m_sent = list(re.finditer(r"[.!?](?:\s|$)", snippet))
    if m_sent and m_sent[-1].end() >= 60:
        return snippet[: m_sent[-1].end()].strip()
    # Otherwise cut cleanly on a word boundary and terminate with a period
    cut = snippet.rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "."


def _extract_title_and_summary(html_path: Path, slug: str) -> Tuple[str, str]:
    title = slug.replace("-", " ").title()
    summary = f"Verifies safety, physics, and clinical readiness limits for {title} and outputs a signed SHA-256 receipt."
    if not html_path.is_file():
        return title, summary
    text = html_path.read_text(encoding="utf-8", errors="ignore")
    m_t = re.search(r"<title>(.*?)</title>", text, re.S | re.I)
    if m_t:
        raw_t = re.sub(r"\s+", " ", m_t.group(1)).strip()
        if raw_t:
            base_t = raw_t.split("—")[0].split("|")[0].split(":")[0].strip()
            base_t = re.sub(r"\s*\(prototype\)\s*", "", base_t, flags=re.I).strip()
            if base_t:
                title = base_t
    m_d = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', text, re.I)
    if m_d:
        raw_d = re.sub(r"\s+", " ", m_d.group(1)).strip()
        if raw_d:
            summary = _clean_complete_sentence(raw_d, 240)
    else:
        m_p = re.search(r"<h1[^>]*>.*?</h1>\s*<p[^>]*>(.*?)</p>", text, re.S | re.I)
        if m_p:
            clean = re.sub(r"<[^>]+>", "", m_p.group(1))
            clean = re.sub(r"\s+", " ", clean).strip()
            if clean:
                summary = _clean_complete_sentence(clean, 240)
    return title, summary


def _extract_routes(server_py: Path, kind: str) -> List[Tuple[str, str]]:
    routes: List[Tuple[str, str]] = []
    if not server_py.is_file():
        return routes
    src = server_py.read_text(encoding="utf-8", errors="ignore")
    # FactoryAppServer style: srv.route("POST", "/api/...")
    for m in re.finditer(r'\.route\(\s*["\'](GET|POST|PUT|DELETE)["\']\s*,\s*["\'](/[^"\']+)["\']', src):
        routes.append((m.group(1), m.group(2)))
    # Shared SaaS style: method == "POST" and path == "/api/..."
    for m in re.finditer(r'method\s*==\s*["\'](GET|POST|PUT|DELETE)["\']\s*and\s*path\s*==\s*["\'](/[^"\']+)["\']', src):
        routes.append((m.group(1), m.group(2)))
    # Deduplicate preserving order
    seen = set()
    uniq: List[Tuple[str, str]] = []
    for r in routes:
        if r not in seen:
            seen.add(r)
            uniq.append(r)
    return uniq


def _build_openapi(slug: str, title: str, summary: str, kind: str, routes: List[Tuple[str, str]]) -> Dict[str, Any]:
    paths: Dict[str, Any] = {}
    health_path = "/health" if kind == "hardware_studio" else "/api/healthz"
    base_routes: List[Tuple[str, str, str]] = [
        ("GET", health_path, "Service health check"),
        ("GET", "/metrics", "Prometheus runtime metrics"),
        ("GET", "/llms.txt", "Plain-text guide for automated agents"),
        ("GET", "/.well-known/agent.json", "Structured agent capability card"),
        ("GET", "/openapi.json", "OpenAPI 3.1 schema for this service"),
        ("POST", "/api/leads", "Submit a pilot or early-access request"),
        ("GET", "/api/leads/summary", "Aggregate pilot lead counts without personal data"),
        ("POST", "/api/events", "Record a privacy-safe product funnel event"),
    ]
    if kind == "product":
        base_routes.extend(
            [
                ("GET", "/api/pricing", "Public pricing tiers"),
                ("POST", "/api/auth/token", "Issue short-lived JWT for API calls"),
                ("POST", "/api/auth/register", "Register a workspace user"),
                ("POST", "/api/auth/login", "Sign in with email and password"),
                ("GET", "/api/runs/history", "List signed verification runs for the active tenant"),
            ]
        )
    for method, p, desc in base_routes:
        paths.setdefault(p, {})[method.lower()] = {
            "summary": desc,
            "responses": {"200": {"description": "OK"}, "400": {"description": "Invalid input"}, "429": {"description": "Rate limit exceeded"}},
        }
    for method, p in routes:
        op: Dict[str, Any] = {
            "summary": f"{title} domain operation ({method} {p})",
            "responses": {
                "200": {"description": "Verification result with signed receipt"},
                "400": {"description": "Fail-closed validation error (non-finite, negative, boolean, or out-of-range input)"},
                "401": {"description": "Missing or invalid bearer token / API key"},
                "429": {"description": "Rate limit exceeded"},
            },
        }
        if method in ("POST", "PUT"):
            op["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": {"type": "object", "additionalProperties": True}}},
            }
        paths.setdefault(p, {})[method.lower()] = op

    return {
        "openapi": "3.1.0",
        "info": {
            "title": title,
            "version": "4.0.0",
            "description": summary,
            "x-startup-slug": slug,
            "x-startup-kind": kind,
        },
        "components": {
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
                "ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"},
            }
        },
        "paths": paths,
    }


def _build_llms_txt(slug: str, title: str, summary: str, kind: str, routes: List[Tuple[str, str]]) -> str:
    gateway_path = f"/apps/{slug}" if kind == "hardware_studio" else f"/p/{slug}/"
    health_path = "/health" if kind == "hardware_studio" else "/api/healthz"
    lines = [
        f"# {title} ({slug})",
        "",
        f"> {summary}",
        "",
        "## Quick Access",
        f"- Gateway Path: {gateway_path}",
        f"- OpenAPI 3.1 Spec: /openapi.json",
        f"- Agent Card: /.well-known/agent.json",
        f"- Health Check: {health_path}",
        f"- Prometheus Metrics: /metrics",
        f"- Lean Canvas & Investor Brief: /docs/lean/{slug}.html",
        f"- Slide Deck: /docs/decks/{slug}.html",
        f"- White Paper: /docs/papers/{slug}.html",
        "",
        "## Domain Endpoints",
    ]
    if routes:
        for method, p in routes:
            lines.append(f"- {method} {p}")
    else:
        lines.append("- See /openapi.json for full endpoint schemas.")
    lines.extend(
        [
            "",
            "## Lean Startup Pilot & Funnel Endpoints",
            "- POST /api/leads (JSON: email, name, organization, role, use_case, consent=true)",
            "- GET /api/leads/summary (aggregate counts only, no personal data)",
            "- POST /api/events (JSON: event_type, step)",
            "",
            "## Strict Input Rules",
            "- Send a JSON object `{}` with `Content-Type: application/json`.",
            "- Never pass `NaN`, `Infinity`, booleans in numeric fields, or negative physical quantities; the server rejects them with HTTP 400.",
            "- Respect HTTP 429 `Retry-After` headers.",
            "",
        ]
    )
    return "\n".join(lines)


def _build_readme(slug: str, title: str, summary: str, kind: str, routes: List[Tuple[str, str]]) -> str:
    run_cmd = f"python apps/{slug}/server.py" if kind == "hardware_studio" else f"python products/{slug}/server.py"
    test_cmd = (
        f"python tests/startups/test_{slug}_full_suite.py"
        if kind == "hardware_studio"
        else f"python tests/products/test_{slug}_full_suite.py"
    )
    health_path = "/health" if kind == "hardware_studio" else "/api/healthz"
    primary_post = next((p for m, p in routes if m == "POST"), "/api/leads")
    lines = [
        f"# {title}",
        "",
        f"{summary}",
        "",
        "## What This Tool Does",
        "- Accepts real engineering, safety, or clinical numbers through the browser or JSON API.",
        "- Checks every value against strict pass/hold limits and blocks unsafe or malformed inputs with HTTP 400.",
        "- Returns a signed receipt so teams, doctors, and reviewers can verify the exact check later.",
        "",
        "## Run Locally",
        "```bash",
        run_cmd,
        "```",
        "",
        "## Run Full 6-Part Verification Suite",
        "```bash",
        test_cmd,
        "```",
        "",
        "## API Quickstart",
        f"- Health check: `GET {health_path}`",
        f"- OpenAPI 3.1 schema: `GET /openapi.json`",
        f"- Agent instructions: `GET /llms.txt` and `GET /.well-known/agent.json`",
        f"- Runtime metrics: `GET /metrics`",
        f"- Primary calculation endpoint: `POST {primary_post}`",
        f"- Pilot request intake: `POST /api/leads`",
        "",
        "```python",
        "import json, urllib.request",
        f'req = urllib.request.Request("http://127.0.0.1:8000{health_path}")',
        'print(json.loads(urllib.request.urlopen(req).read().decode("utf-8")))',
        "```",
        "",
        "## Environment Variables",
        "- `PORT` — HTTP port to listen on (optional; each service also has a default port).",
        "- `SF_DATA_DIR` — Directory for SQLite databases and audit logs.",
        "- `SF_RATE_LIMIT_PER_MIN` — Per-client rate limit per minute (default `600`).",
        "- `JWT_SECRET` / `STRIPE_WEBHOOK_SECRET` — Production signing secrets.",
        "",
        "## Related Material",
        f"- Slide deck: `docs/decks/{slug}.html`",
        f"- White paper: `docs/papers/{slug}.html`",
        f"- Lean Canvas & investor brief: `docs/lean/{slug}.html`",
        "",
    ]
    return "\n".join(lines)


def _build_app_dockerfile(slug: str) -> str:
    return (
        "FROM python:3.12-slim\n"
        "WORKDIR /app\n"
        "ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1\n"
        "COPY packages /app/packages\n"
        "COPY server /app/server\n"
        f"COPY apps/{slug} /app/apps/{slug}\n"
        "EXPOSE 8080\n"
        f'CMD ["python", "apps/{slug}/server.py"]\n'
    )


def main() -> None:
    entries: List[Dict[str, Any]] = []

    for app_dir in sorted(p for p in APPS_DIR.iterdir() if p.is_dir() and (p / "server.py").is_file()):
        slug = app_dir.name
        title, summary = _extract_title_and_summary(app_dir / "landing.html", slug)
        routes = _extract_routes(app_dir / "server.py", "hardware_studio")
        openapi = _build_openapi(slug, title, summary, "hardware_studio", routes)
        (app_dir / "openapi.json").write_text(json.dumps(openapi, indent=2) + "\n", encoding="utf-8")
        (app_dir / "llms.txt").write_text(_build_llms_txt(slug, title, summary, "hardware_studio", routes), encoding="utf-8")
        (app_dir / "README.md").write_text(_build_readme(slug, title, summary, "hardware_studio", routes), encoding="utf-8")
        (app_dir / "Dockerfile").write_text(_build_app_dockerfile(slug), encoding="utf-8")
        entries.append(
            {
                "slug": slug,
                "name": title,
                "kind": "hardware_studio",
                "summary": summary,
                "gateway_url": f"/apps/{slug}",
                "openapi_path": f"apps/{slug}/openapi.json",
                "primary_post": next((p for m, p in routes if m == "POST"), "/api/leads"),
                "routes": [f"{m} {p}" for m, p in routes],
            }
        )

    for prod_dir in sorted(p for p in PRODUCTS_DIR.iterdir() if p.is_dir() and (p / "server.py").is_file()):
        slug = prod_dir.name
        title, summary = _extract_title_and_summary(prod_dir / "index.html", slug)
        routes = _extract_routes(prod_dir / "server.py", "product")
        openapi = _build_openapi(slug, title, summary, "product", routes)
        (prod_dir / "openapi.json").write_text(json.dumps(openapi, indent=2) + "\n", encoding="utf-8")
        (prod_dir / "llms.txt").write_text(_build_llms_txt(slug, title, summary, "product", routes), encoding="utf-8")
        (prod_dir / "README.md").write_text(_build_readme(slug, title, summary, "product", routes), encoding="utf-8")
        entries.append(
            {
                "slug": slug,
                "name": title,
                "kind": "product",
                "summary": summary,
                "gateway_url": f"/p/{slug}/",
                "openapi_path": f"products/{slug}/openapi.json",
                "primary_post": next((p for m, p in routes if m == "POST"), "/api/leads"),
                "routes": [f"{m} {p}" for m, p in routes],
            }
        )

    # Root llms.txt
    root_llms = [
        "# NeuroForge BCI Startup Factory",
        "",
        "> 61 verified brain-computer interface hardware studios and clinical software tools.",
        "> Every service validates inputs fail-closed, signs receipts with SHA-256, and exposes /openapi.json, /llms.txt, /.well-known/agent.json, /metrics, and /api/leads.",
        "",
        "## Core Endpoints",
        "- Portal Home: /",
        "- Unified Agent Card: /.well-known/agent.json",
        "- Pilot Lead Intake: POST /api/leads",
        "- Aggregate Pilot Counts (No PII): GET /api/leads/summary",
        "- Lean Canvases & Investor Briefs: /docs/lean/index.html",
        "- Slide Decks (91): /docs/decks/",
        "- White Papers (61): /docs/papers/",
        "",
        f"## All {len(entries)} Startups",
    ]
    for e in entries:
        root_llms.append(f"- `{e['slug']}` ({e['kind']}): {e['name']} — {e['gateway_url']} | primary: `POST {e['primary_post']}`")
    root_llms.append("")
    (ROOT / "llms.txt").write_text("\n".join(root_llms), encoding="utf-8")

    # Root docs/.well-known/agent.json
    wk_dir = ROOT / "docs" / ".well-known"
    wk_dir.mkdir(parents=True, exist_ok=True)
    agent_manifest = {
        "schema_version": "1.0",
        "id": "neuroforge-bci-startup-factory",
        "name": "NeuroForge BCI Startup Factory",
        "version": "4.0.0",
        "startup_count": len(entries),
        "hardware_studios": sum(1 for e in entries if e["kind"] == "hardware_studio"),
        "software_products": sum(1 for e in entries if e["kind"] == "product"),
        "capabilities": {
            "llms_txt": "/llms.txt",
            "mcp_catalog": "packages/bci_mcp/catalog_61.py",
            "pilot_lead_capture": "/api/leads",
            "funnel_events": "/api/events",
            "lean_canvases": "/docs/lean/index.html",
        },
        "startups": entries,
    }
    (wk_dir / "agent.json").write_text(json.dumps(agent_manifest, indent=2) + "\n", encoding="utf-8")

    # Typed 61-startup MCP catalog module
    mcp_dir = ROOT / "packages" / "bci_mcp"
    mcp_dir.mkdir(parents=True, exist_ok=True)
    catalog_py = [
        '"""Complete 61-Startup MCP Tool Registry for NeuroForge BCI Startup Factory."""',
        "from __future__ import annotations",
        "",
        "from typing import Any, Dict, List",
        "",
        f"STARTUP_MCP_CATALOG: List[Dict[str, Any]] = {json.dumps(entries, indent=2)}",
        "",
        "def list_all_61_mcp_tools() -> List[Dict[str, Any]]:",
        '    """Return MCP tool definitions for every one of the 61 startups."""',
        "    tools: List[Dict[str, Any]] = []",
        "    for item in STARTUP_MCP_CATALOG:",
        '        slug = item["slug"]',
        '        tool_name = f"bci_{slug.replace(\'-\', \'_\')}_check"',
        "        tools.append({",
        '            "name": tool_name,',
        '            "description": f"{item[\'name\']}: {item[\'summary\']}",',
        '            "startup_slug": slug,',
        '            "kind": item["kind"],',
        '            "gateway_url": item["gateway_url"],',
        '            "primary_post": item["primary_post"],',
        '            "inputSchema": {',
        '                "type": "object",',
        '                "additionalProperties": True,',
        '                "description": f"JSON payload for POST {item[\'primary_post\']} (see {item[\'openapi_path\']}).",',
        "            },",
        "        })",
        "    return tools",
        "",
    ]
    (mcp_dir / "catalog_61.py").write_text("\n".join(catalog_py), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "OK",
                "total_startups": len(entries),
                "hardware_studios": sum(1 for e in entries if e["kind"] == "hardware_studio"),
                "software_products": sum(1 for e in entries if e["kind"] == "product"),
                "root_llms": str(ROOT / "llms.txt"),
                "agent_json": str(wk_dir / "agent.json"),
                "mcp_catalog": str(mcp_dir / "catalog_61.py"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
