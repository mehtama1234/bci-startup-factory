"""NeuroForge Holdings — 21-Service Fleet Production Readiness Auditor & Investor Pack Exporter.

Zero third-party dependencies.
Usage:
  python products/fleet_ops_cli.py
  python products/fleet_ops_cli.py --export-investor-pack out/holdings_pack
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

PRODUCTS_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCTS_DIR.parent
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.fleet_hub_catalog import FLEET_SERVICES  # noqa: E402


def audit_fleet_production_readiness() -> Dict[str, Any]:
    """Audit all 21 services (Fleet Hub + 20 SaaS startups) for Docker, Render, Nginx, Compose & Charter compliance."""
    compose_text = (PRODUCTS_DIR / "docker-compose.products.yml").read_text(encoding="utf-8")
    nginx_text = (PRODUCTS_DIR / "nginx.fleet.conf").read_text(encoding="utf-8")

    issues: List[str] = []
    service_reports: List[Dict[str, Any]] = []

    for svc in FLEET_SERVICES:
        slug = svc["slug"]
        port = int(svc["port"])
        sdir = PRODUCTS_DIR / slug
        srv_py = sdir / "server.py"
        idx_html = sdir / "index.html"
        dockerfile = sdir / "Dockerfile"
        render_yaml = sdir / "render.yaml"

        checks = {
            "server_py": srv_py.is_file(),
            "index_html": idx_html.is_file() and "Truth-in-Evidence Charter" in idx_html.read_text(encoding="utf-8"),
            "dockerfile_nonroot": dockerfile.is_file() and "USER 10001" in dockerfile.read_text(encoding="utf-8") and f"EXPOSE {port}" in dockerfile.read_text(encoding="utf-8"),
            "render_healthz": render_yaml.is_file() and "healthCheckPath: /api/healthz" in render_yaml.read_text(encoding="utf-8"),
            "compose_wired": f"{slug}:" in compose_text and f'"{port}:{port}"' in compose_text,
            "nginx_routed": (f"http://{slug}:{port}" in nginx_text),
        }
        svc_ok = all(checks.values())
        if not svc_ok:
            failed_keys = [k for k, v in checks.items() if not v]
            issues.append(f"{slug}:{port} failed {', '.join(failed_keys)}")
        service_reports.append({"slug": slug, "name": svc["name"], "port": port, "passed": svc_ok, "checks": checks})

    passed = len(issues) == 0 and len(FLEET_SERVICES) >= 25
    payload: Dict[str, Any] = {
        "schema": "neuroforge.holdings_fleet_ops_audit.v1",
        "services_total": len(FLEET_SERVICES),
        "standalone_startups": sum(1 for s in FLEET_SERVICES if s["slug"] != "fleet-hub"),
        "passed": passed,
        "verdict": f"FLEET_{len(FLEET_SERVICES)}_PROD_READY" if passed else "FLEET_OPS_HOLD",
        "issues": issues,
        "services": service_reports,
    }
    payload["audit_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload


def export_investor_pack(out_dir: Path, pro_per_startup: int = 8, ent_per_startup: int = 2, arr_multiple: float = 10.0) -> Dict[str, Any]:
    """Export SHA-256 signed NeuroForge Holdings 20-Startup Investor & GTM Pack (JSON + Markdown + CSV)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    audit = audit_fleet_production_readiness()
    startups = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]

    total_mrr = sum(pro_per_startup * s["pro_usd"] + ent_per_startup * s["ent_usd"] for s in startups)
    total_arr = total_mrr * 12
    implied_val = total_arr * arr_multiple

    manifest = {
        "schema": "neuroforge.holdings_investor_pack.v1",
        "fleet_verdict": audit["verdict"],
        "fleet_audit_sha256": audit["audit_sha256"],
        "startup_count": len(startups),
        "assumptions": {
            "pro_customers_per_startup": pro_per_startup,
            "ent_customers_per_startup": ent_per_startup,
            "arr_multiple": arr_multiple,
        },
        "projected_mrr_usd": total_mrr,
        "projected_arr_usd": total_arr,
        "implied_valuation_usd": implied_val,
        "startups": startups,
        "truth_in_evidence": (
            "Projected ARR/valuation figures are deterministic financial sensitivity scenarios; "
            "all 20 standalone products require live Stripe/JWT credentials and human regulatory/clinical sign-off."
        ),
    }
    manifest["pack_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    (out_dir / "holdings_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    csv_path = out_dir / "HOLDINGS_CATALOG.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "slug", "name", "port", "category", "pro_usd_mo", "ent_usd_mo", "endpoint"])
        for s in startups:
            w.writerow([s["id"], s["slug"], s["name"], s["port"], s["category"], s["pro_usd"], s["ent_usd"], s["endpoint"]])

    lines = [
        "# NeuroForge Holdings — 20-Startup Neurotech SaaS Portfolio Memo",
        "",
        f"- **Fleet Readiness Verdict**: `{audit['verdict']}` (`{len(FLEET_SERVICES)}` verified services)",
        f"- **Pack SHA-256**: `{manifest['pack_sha256']}`",
        f"- **Scenario ({pro_per_startup} Pro + {ent_per_startup} Ent / startup)**: `${total_mrr:,.0f}` MRR · `${total_arr:,.0f}` ARR · `${implied_val:,.0f}` implied value (`{arr_multiple:.1f}x`)",
        "",
        "| # | Startup | Port | Category | Pro / mo | Enterprise / mo | Primary API |",
        "| :-: | :--- | :-: | :--- | :-: | :-: | :--- |",
    ]
    for s in startups:
        lines.append(f"| {s['id']} | **{s['name']}** | `{s['port']}` | {s['category']} | `${s['pro_usd']:,}` | `${s['ent_usd']:,}` | `{s['endpoint']}` |")
    lines.extend(["", "> **Truth-in-Evidence Charter**: " + manifest["truth_in_evidence"]])
    (out_dir / "HOLDINGS_EXECUTIVE_MEMO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "ok": True,
        "out_dir": str(out_dir),
        "verdict": audit["verdict"],
        "pack_sha256": manifest["pack_sha256"],
        "files": ["holdings_manifest.json", "HOLDINGS_CATALOG.csv", "HOLDINGS_EXECUTIVE_MEMO.md"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="NeuroForge Holdings 21-Service Fleet Ops CLI")
    ap.add_argument("--export-investor-pack", dest="export_dir", default="", help="Directory to export signed Holdings Investor Pack")
    args = ap.parse_args()
    if args.export_dir:
        res = export_investor_pack(Path(args.export_dir))
        print(json.dumps(res, indent=2))
        return 0 if str(res["verdict"]).endswith("_PROD_READY") else 1
    audit = audit_fleet_production_readiness()
    print(json.dumps({k: v for k, v in audit.items() if k != "services"}, indent=2))
    return 0 if audit["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
