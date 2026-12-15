"""41st Verification Suite: Integer-Cent Usage Metering, Overage Invoicing, PDF 1.4 Statements & Live /billing Console."""
from __future__ import annotations

import http.client
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from products.unified_fleet_server import build_unified_fleet_server
from signalforge.billing_ledger import export_invoice_pdf, generate_monthly_statement, mark_invoice_paid, record_billable_usage


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_integer_cent_billing_overage_and_cli() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = Path(tmp) / "billing.sqlite3"

        # 1. Idempotent metered usage recording
        r1 = record_billable_usage(db_path, "org_acme", "audit_run", 80, period_ym="2026-12", idempotency_key="u_1")
        r1_dup = record_billable_usage(db_path, "org_acme", "audit_run", 80, period_ym="2026-12", idempotency_key="u_1")
        assert r1["deduplicated"] is False and r1_dup["deduplicated"] is True

        # 2. Record 45 more units via CLI -> 125 total units on starter plan (100 included, 25 overage @ $0.50)
        proc_rec = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "billing", "record", str(db_path),
                "--tenant", "org_acme", "--metric", "sbom_scan", "--units", "45", "--period", "2026-12",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_rec.returncode == 0, proc_rec.stderr + proc_rec.stdout

        # 3. Generate statement via CLI -> $199.00 (19900) + 25 * $0.50 (1250) = $211.50 (21150 cents)
        proc_st = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "billing", "statement", str(db_path),
                "--tenant", "org_acme", "--period", "2026-12", "--plan", "starter",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_st.returncode == 0, proc_st.stderr + proc_st.stdout
        stmt = json.loads(proc_st.stdout)
        assert stmt["total_metered_units"] == 125
        assert stmt["overage_units"] == 25
        assert stmt["base_cents"] == 19900
        assert stmt["overage_cents"] == 1250
        assert stmt["total_cents"] == 21150
        assert stmt["total_usd"] == "$211.50"
        assert len(stmt["statement_sha256"]) == 64

        # 4. PDF 1.4 export check
        pdf_bytes = export_invoice_pdf(stmt)
        assert pdf_bytes.startswith(b"%PDF-1.4")
        assert b"211.50" in pdf_bytes

        # 5. Reconcile paid via CLI
        proc_pd = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "billing", "mark-paid", str(db_path),
                "--invoice-id", stmt["invoice_id"], "--payment-ref", "wire_202612_001",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_pd.returncode == 0, proc_pd.stderr + proc_pd.stdout
        paid = json.loads(proc_pd.stdout)
        assert paid["status"] == "paid"
        assert paid["payment_ref"] == "wire_202612_001"

        stmt_after = generate_monthly_statement(db_path, "org_acme", period_ym="2026-12", plan_id="starter")
        assert stmt_after["status"] == "paid"
        assert stmt_after["statement_sha256"] == stmt["statement_sha256"]


def test_live_billing_console_and_pdf_endpoint() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/billing")
            assert st == 200
            assert b"Cryptographic Usage Metering" in html_raw

            st, rec_raw = _req(
                port,
                "POST",
                "/api/billing/record",
                {"tenant_id": "org_hosp", "metric": "orchestrator_pipeline", "units": 1050, "period_ym": "2026-12"},
            )
            assert st == 200
            assert json.loads(rec_raw.decode("utf-8"))["ok"] is True

            # Pro plan: 1000 included, 50 overage @ $0.35 = $499.00 + $17.50 = $516.50 (51650 cents)
            st, st_raw = _req(
                port,
                "POST",
                "/api/billing/statement",
                {"tenant_id": "org_hosp", "plan_id": "pro", "period_ym": "2026-12"},
            )
            assert st == 200
            stmt = json.loads(st_raw.decode("utf-8"))
            assert stmt["total_cents"] == 51650
            assert stmt["total_usd"] == "$516.50"

            st, pdf_raw = _req(
                port,
                "POST",
                "/api/billing/invoice.pdf",
                {"tenant_id": "org_hosp", "plan_id": "pro", "period_ym": "2026-12"},
            )
            assert st == 200
            assert pdf_raw.startswith(b"%PDF-1.4")
            assert b"516.50" in pdf_raw
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_integer_cent_billing_overage_and_cli()
    test_live_billing_console_and_pdf_endpoint()
    print("[PASS] 41st Suite: Integer-Cent Usage Metering, Overage Invoicing, PDF 1.4 & Live /billing Console verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
