"""NeuroForge Holdings — 20-Startup Standalone SaaS Fleet Command Center (Port 8300)."""
from __future__ import annotations

import io
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server
from products.fleet_hub_catalog import FLEET_SERVICES
from products.fleet_ops_cli import audit_fleet_production_readiness
from server.middleware import make_request_id

FLEET_CATALOG: List[Dict[str, Any]] = [s for s in FLEET_SERVICES if s["slug"] != "fleet-hub"]

MIN_FLEET_READY_COUNT = 40
MAX_ACCOUNTS_PER_PRODUCT = 100_000
MIN_GROSS_MARGIN_PCT = 0.0
MAX_GROSS_MARGIN_PCT = 100.0
MIN_ARR_MULTIPLE = 0.1
MAX_ARR_MULTIPLE = 100.0
MAX_REQUEST_BODY_BYTES = 1_048_576

PRICING = [
    {
        "id": "holdings_suite_pass",
        "name": "NeuroForge All-20 Suite Pass",
        "price_usd_mo": 7999,
        "seats": 50,
        "features": [
            "Unified Access to All 20 Standalone Neurotech SaaS Products",
            "Cross-Product SSO / HS256 JWT & Consolidated Billing",
            "Holding-Company Portfolio Analytics & SHA-256 Audit Ledger",
        ],
    },
    {
        "id": "holdings_sovereign",
        "name": "Sovereign Enterprise Cluster",
        "price_usd_mo": 24999,
        "seats": 250,
        "features": [
            "Dedicated VPC / Kubernetes 20-Product Deployment",
            "PostgreSQL RLS Multi-Tenant Isolation & BAA Support",
            "21 CFR Part 11 Full-Fleet Regulatory Sign-Off Vault",
        ],
    },
]


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"non_finite_json_number:{token}")


def _parse_nonneg_int(payload: Dict[str, Any], key: str, default: int, max_val: int) -> int:
    if key not in payload:
        return default
    raw = payload[key]
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"{key}_must_be_integer")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(f"{key}_must_be_finite_integer")
        val = int(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"{key}_must_be_integer")
        try:
            val = int(s)
        except ValueError as exc:
            raise ValueError(f"{key}_must_be_integer") from exc
    else:
        raise ValueError(f"{key}_must_be_integer")

    if val < 0:
        raise ValueError(f"{key}_must_be_non_negative")
    if val > max_val:
        raise ValueError(f"{key}_exceeds_maximum")
    return val


def _parse_bounded_float(
    payload: Dict[str, Any],
    key: str,
    default: float,
    min_val: float,
    max_val: float,
) -> float:
    if key not in payload:
        return default
    raw = payload[key]
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"{key}_must_be_number")
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        s = raw.strip()
        if not s:
            raise ValueError(f"{key}_must_be_number")
        try:
            val = float(s)
        except ValueError as exc:
            raise ValueError(f"{key}_must_be_number") from exc
    else:
        raise ValueError(f"{key}_must_be_number")

    if not math.isfinite(val):
        raise ValueError(f"{key}_must_be_finite")
    if val < min_val or val > max_val:
        raise ValueError(f"{key}_out_of_range")
    return val


def simulate_fleet_arr(
    payload: Any,
    catalog: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """Deterministic portfolio ARR & valuation evaluator with fail-closed validation."""
    if not isinstance(payload, dict):
        raise ValueError("json_body_must_be_object")

    pro_per = _parse_nonneg_int(payload, "pro_customers_per_product", 8, MAX_ACCOUNTS_PER_PRODUCT)
    ent_per = _parse_nonneg_int(payload, "ent_customers_per_product", 2, MAX_ACCOUNTS_PER_PRODUCT)
    gm_pct = _parse_bounded_float(
        payload,
        "gross_margin_pct",
        84.0,
        MIN_GROSS_MARGIN_PCT,
        MAX_GROSS_MARGIN_PCT,
    )
    multiple = _parse_bounded_float(
        payload,
        "arr_multiple",
        10.0,
        MIN_ARR_MULTIPLE,
        MAX_ARR_MULTIPLE,
    )

    items = FLEET_CATALOG if catalog is None else catalog
    mrr_total = 0.0
    breakdown = []
    for item in items:
        mrr = pro_per * item["pro_usd"] + ent_per * item["ent_usd"]
        mrr_total += mrr
        breakdown.append(
            {
                "slug": item["slug"],
                "name": item["name"],
                "port": item["port"],
                "mrr_usd": mrr,
                "arr_usd": mrr * 12,
            }
        )

    arr_total = round(mrr_total * 12.0, 2)
    gross_profit_arr = round(arr_total * (gm_pct / 100.0), 2)
    implied_val = round(arr_total * multiple, 2)

    if not (
        math.isfinite(mrr_total)
        and math.isfinite(arr_total)
        and math.isfinite(gross_profit_arr)
        and math.isfinite(implied_val)
    ):
        raise ValueError("simulation_output_non_finite")

    fleet_ready = len(items) >= MIN_FLEET_READY_COUNT and arr_total > 0.0 and gross_profit_arr > 0.0
    return {
        "fleet_ready": fleet_ready,
        "fleet_count": len(items),
        "summary": {
            "pro_customers_per_product": pro_per,
            "ent_customers_per_product": ent_per,
            "total_paying_accounts": (pro_per + ent_per) * len(items),
            "mrr_total_usd": round(mrr_total, 2),
            "arr_total_usd": arr_total,
            "gross_margin_pct": gm_pct,
            "gross_profit_arr_usd": gross_profit_arr,
            "arr_multiple": multiple,
            "implied_valuation_usd": implied_val,
        },
        "breakdown": breakdown,
    }


def _handle_api(
    method: str,
    path: str,
    body: Dict[str, Any],
    claims: Dict[str, Any],
    store: SQLiteProjectStore,
) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])

    if method == "GET" and path == "/api/fleet/catalog":
        return 200, {"ok": True, "fleet_count": len(FLEET_CATALOG), "products": FLEET_CATALOG}

    if method == "GET" and path == "/api/fleet/ops-audit":
        audit = audit_fleet_production_readiness()
        return 200, {"ok": True, **audit}

    if method == "POST" and path == "/api/fleet/simulate-arr":
        try:
            sim = simulate_fleet_arr(body)
        except ValueError as exc:
            return 400, {"ok": False, "error": str(exc)}

        summary = sim["summary"]
        proj = store.create_project(tid, actor, "NeuroForge-Holdings-20", "saas-holdings", "20-Startup Portfolio ARR", 20)
        rec = store.record_run(
            tid,
            proj["project_id"],
            actor,
            "fleet_arr_simulation",
            body,
            {
                "fleet_ready": sim["fleet_ready"],
                "arr_total_usd": summary["arr_total_usd"],
                "implied_valuation_usd": summary["implied_valuation_usd"],
            },
        )
        store.record_usage(tid, actor, "fleet_arr_sim", 1)
        return 200, {
            "ok": True,
            "fleet_ready": sim["fleet_ready"],
            "fleet_count": sim["fleet_count"],
            "project_id": proj["project_id"],
            "receipt_sha256": rec["receipt_sha256"],
            "summary": summary,
            "breakdown": sim["breakdown"],
        }
    return None


def build_server(host: str = "0.0.0.0", port: int = 8300, data_dir: Path | None = None):
    srv = build_standalone_product_server(
        product_slug="fleet-hub",
        product_name="NeuroForge Holdings 20-Startup Fleet Hub",
        pricing_tiers=PRICING,
        ui_html_path=PRODUCT_DIR / "index.html",
        api_handler=_handle_api,
        host=host,
        port=port,
        data_dir=data_dir,
    )
    srv.request_queue_size = 128
    srv.socket.listen(128)

    orig_handler_cls = srv.RequestHandlerClass

    class _HardenedFleetHandler(orig_handler_cls):
        def do_POST(self) -> None:
            req_id = make_request_id(self.headers.get("X-Request-Id", ""))
            raw_clen = self.headers.get("Content-Length", "0") or "0"
            try:
                clen = int(raw_clen)
            except ValueError:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen < 0:
                self._send_json(400, {"ok": False, "error": "invalid_content_length"}, req_id)
                return
            if clen > MAX_REQUEST_BODY_BYTES:
                self._send_json(413, {"ok": False, "error": "payload_too_large"}, req_id)
                return

            raw_body = self.rfile.read(clen) if clen > 0 else b""
            if clen > 0:
                try:
                    parsed = json.loads(raw_body.decode("utf-8"), parse_constant=_reject_non_finite_json)
                except ValueError as exc:
                    err = str(exc) if "non_finite_json_number" in str(exc) else "invalid_json"
                    self._send_json(400, {"ok": False, "error": err}, req_id)
                    return
                except Exception:
                    self._send_json(400, {"ok": False, "error": "invalid_json"}, req_id)
                    return
                if not isinstance(parsed, dict):
                    self._send_json(400, {"ok": False, "error": "json_body_must_be_object"}, req_id)
                    return

            self.rfile = io.BytesIO(raw_body)
            super().do_POST()

    srv.RequestHandlerClass = _HardenedFleetHandler
    return srv


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "8300"))
    srv = build_server(port=p)
    print(f"NeuroForge Holdings 20-Startup Fleet Hub live on http://127.0.0.1:{p}/")
    srv.serve_forever()
