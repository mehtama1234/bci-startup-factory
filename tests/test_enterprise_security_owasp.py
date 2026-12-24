"""Comprehensive Enterprise, OWASP Security, Rate-Limit, Agent, OpenAPI, Lead/Funnel & Chaos/Durability Test Suite.

Tests across:
  1. Hardware Studio (apps/spikelink-os/server.py)
  2. Software Product (products/neurodecoder-cloud/server.py)
  3. Unified Gateway (gateway.py)
  4. All 61 Startups static Developer + Agent + MCP contract completeness
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load_mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    headers: Dict[str, str] | None = None,
    raw_bytes: bytes | None = None,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = dict(headers or {})
    data: bytes | None = raw_bytes
    if raw_bytes is None and body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=15) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def _assert_security_headers(headers: Dict[str, str], label: str) -> None:
    required = [
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
        "permissions-policy",
        "strict-transport-security",
        "content-security-policy",
    ]
    for h in required:
        assert h in headers and headers[h].strip(), f"[{label}] Missing security header: {h}"
    assert headers["x-content-type-options"].lower() == "nosniff", f"[{label}] Bad nosniff header"


def _exercise_enterprise_surface(base_url: str, label: str, health_path: str, slug: str) -> int:
    checks = 0

    # 1. Health + Security headers
    st, hdrs, raw = _req(base_url, "GET", health_path)
    assert st == 200, f"[{label}] health returned {st}: {raw[:300]!r}"
    _assert_security_headers(hdrs, label)
    checks += 2

    # 2. Agent discovery: /llms.txt, /.well-known/agent.json, /openapi.json, /metrics
    st, _, raw = _req(base_url, "GET", "/llms.txt")
    assert st == 200 and len(raw) > 80 and b"/openapi.json" in raw, f"[{label}] bad /llms.txt"
    checks += 1

    st, _, raw = _req(base_url, "GET", "/.well-known/agent.json")
    assert st == 200
    card = json.loads(raw.decode("utf-8"))
    assert card.get("schema_version") == "1.0" and "capabilities" in card
    checks += 1

    st, _, raw = _req(base_url, "GET", "/openapi.json")
    assert st == 200
    oa = json.loads(raw.decode("utf-8"))
    assert oa.get("openapi", "").startswith("3.") and "paths" in oa
    checks += 1

    st, _, raw = _req(base_url, "GET", "/metrics")
    assert st == 200 and b"neuroforge_requests_total" in raw
    checks += 1

    # 3. Lean Startup Pilot Lead Capture + Zero-PII Summary + OWASP Negative Inputs
    st, _, raw = _req(
        base_url,
        "POST",
        "/api/leads",
        {
            "startup_slug": slug,
            "email": "clinic.director@hospital.org",
            "name": "Dr. Maya Patel",
            "organization": "Metro Neuro Center",
            "role": "clinician",
            "use_case": "Pre-IDE thermal & battery bench verification",
            "consent": True,
        },
    )
    assert st == 201, f"[{label}] valid lead returned {st}: {raw}"
    lead_resp = json.loads(raw.decode("utf-8"))
    assert lead_resp.get("ok") is True and lead_resp.get("lead_id", "").startswith("lead_")
    checks += 1

    # Summary must expose counts and ZERO PII
    st, _, raw = _req(base_url, "GET", "/api/leads/summary")
    assert st == 200
    assert b"clinic.director@hospital.org" not in raw and b"Maya Patel" not in raw, f"[{label}] PII leaked in summary!"
    summ = json.loads(raw.decode("utf-8"))
    assert summ["total_leads"] >= 1 and summ["by_role"].get("clinician", 0) >= 1
    checks += 2

    # OWASP adversarial lead inputs -> must fail closed with 400 (0 HTTP 500s)
    bad_leads = [
        {"email": "not-an-email", "consent": True},
        {"email": "a@b.com", "consent": False},
        {"email": "a@b.com", "role": "superadmin", "consent": True},
        {"email": "a@b.com", "name": "evil\r\nSet-Cookie: pwn=1", "consent": True},
        {"email": "' OR 1=1 --@evil.com", "consent": True},
        {"email": "a@b.com", "organization": "x" * 500, "consent": True},
    ]
    for bad in bad_leads:
        st, _, _ = _req(base_url, "POST", "/api/leads", bad)
        assert st == 400, f"[{label}] bad lead {bad} returned {st}"
        checks += 1

    # Non-dict JSON body on /api/leads
    for raw_bad in (b"[]", b'"str"', b"null", b"123"):
        st, _, _ = _req(base_url, "POST", "/api/leads", raw_bytes=raw_bad, headers={"Content-Type": "application/json"})
        assert st == 400, f"[{label}] non-dict {raw_bad!r} returned {st}"
        checks += 1

    # 4. Funnel Events
    st, _, raw = _req(base_url, "POST", "/api/events", {"startup_slug": slug, "event_type": "pilot_submit", "step": "landing"})
    assert st == 201
    st, _, raw = _req(base_url, "POST", "/api/events", {"startup_slug": slug, "event_type": "<script>alert(1)</script>"})
    assert st == 400
    st, _, raw = _req(base_url, "GET", "/api/events/summary")
    assert st == 200 and json.loads(raw.decode("utf-8"))["total_events"] >= 1
    checks += 3

    # 5. Path traversal attempt -> must never return 200 or 500
    st, _, _ = _req(base_url, "GET", "/../../etc/passwd")
    assert st in (400, 401, 403, 404), f"[{label}] path traversal returned {st}"
    checks += 1

    # 6. Rate limiting (429 + Retry-After) on isolated bucket with low env limit
    old_rl = os.environ.get("SF_RATE_LIMIT_PER_MIN")
    os.environ["SF_RATE_LIMIT_PER_MIN"] = "3"
    try:
        statuses = []
        last_hdrs: Dict[str, str] = {}
        for _ in range(5):
            st, h, _ = _req(base_url, "GET", health_path, headers={"X-RateLimit-Bucket": f"rl_test_{label}"})
            statuses.append(st)
            last_hdrs = h
        assert 429 in statuses, f"[{label}] expected 429 under rate limit, got {statuses}"
        assert "retry-after" in last_hdrs, f"[{label}] missing Retry-After on 429"
        checks += 2
    finally:
        if old_rl is None:
            os.environ.pop("SF_RATE_LIMIT_PER_MIN", None)
        else:
            os.environ["SF_RATE_LIMIT_PER_MIN"] = old_rl

    return checks


def test_hardware_studio_and_durability() -> int:
    mod = _load_mod(ROOT / "apps" / "spikelink-os" / "server.py", "spikelink_owasp_mod")
    tmp_dir = Path(tempfile.mkdtemp(prefix="nf_hw_owasp_"))
    try:
        old_env = os.environ.get("SF_DATA_DIR")
        os.environ["SF_DATA_DIR"] = str(tmp_dir)
        try:
            app = mod.build_app()
            srv = app.build_http_server("127.0.0.1", 0)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{port}"
            checks = _exercise_enterprise_surface(base, "hardware:spikelink-os", "/health", "spikelink-os")
            srv.shutdown()
            srv.server_close()
            app.ledger.close()

            # Chaos / Durability: restart server on same SQLite directory and confirm lead & event survived
            app2 = mod.build_app()
            srv2 = app2.build_http_server("127.0.0.1", 0)
            port2 = srv2.server_address[1]
            t2 = threading.Thread(target=srv2.serve_forever, daemon=True)
            t2.start()
            base2 = f"http://127.0.0.1:{port2}"
            st, _, raw = _req(base2, "GET", "/api/leads/summary")
            assert st == 200 and json.loads(raw.decode("utf-8"))["total_leads"] >= 1, "Lead lost across restart!"
            st, _, raw = _req(base2, "GET", "/api/events/summary")
            assert st == 200 and json.loads(raw.decode("utf-8"))["total_events"] >= 1, "Event lost across restart!"
            leads_db = Path(app2.lead_store._db_path)
            srv2.shutdown()
            srv2.server_close()
            app2.ledger.close()

            # SQLite backup round-trip check
            backup_db = tmp_dir / "backup_leads.sqlite3"
            src_conn = sqlite3.connect(str(leads_db))
            dst_conn = sqlite3.connect(str(backup_db))
            src_conn.backup(dst_conn)
            cnt = dst_conn.execute("SELECT COUNT(*) FROM pilot_leads").fetchone()[0]
            dst_conn.close()
            src_conn.close()
            assert cnt >= 1, "SQLite backup lost lead rows"
            checks += 3
            return checks
        finally:
            if old_env is None:
                os.environ.pop("SF_DATA_DIR", None)
            else:
                os.environ["SF_DATA_DIR"] = old_env
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_software_product_owasp_and_jwt_tampering() -> int:
    mod = _load_mod(ROOT / "products" / "neurodecoder-cloud" / "server.py", "ndc_owasp_mod")
    tmp_dir = Path(tempfile.mkdtemp(prefix="nf_prod_owasp_"))
    try:
        srv = mod.build_server(host="127.0.0.1", port=0, data_dir=tmp_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        base = f"http://127.0.0.1:{port}"
        try:
            checks = _exercise_enterprise_surface(base, "product:neurodecoder-cloud", "/api/healthz", "neurodecoder-cloud")
            # JWT tampering checks -> must return 401 (never 200 or 500)
            tampered_tokens = [
                "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJzdWIiOiJhZG1pbiIsInRlbmFudF9pZCI6ImFkbWluIn0.",
                "not.a.jwt",
                "nf_live_forged_key_1234567890",
            ]
            for tok in tampered_tokens:
                st, _, _ = _req(base, "GET", "/api/runs/history", headers={"Authorization": f"Bearer {tok}"})
                assert st == 401, f"Tampered token accepted with status {st}"
                checks += 1
            return checks
        finally:
            srv.shutdown()
            srv.server_close()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_all_61_static_dev_and_agent_contracts() -> int:
    from packages.bci_mcp.catalog_61 import list_all_61_mcp_tools

    tools = list_all_61_mcp_tools()
    assert len(tools) == 61, f"Expected 61 MCP tools, got {len(tools)}"
    assert (ROOT / "llms.txt").is_file()
    agent_json = json.loads((ROOT / "docs" / ".well-known" / "agent.json").read_text(encoding="utf-8"))
    assert agent_json["startup_count"] == 61

    checks = 3
    for folder in sorted(p for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file()):
        for req_file in ("README.md", "openapi.json", "llms.txt", "Dockerfile"):
            f = folder / req_file
            assert f.is_file() and f.stat().st_size > 40, f"Missing/empty {f}"
        oa = json.loads((folder / "openapi.json").read_text(encoding="utf-8"))
        assert oa.get("openapi") == "3.1.0" and "/api/leads" in oa.get("paths", {})
        checks += 1

    for folder in sorted(p for p in (ROOT / "products").iterdir() if p.is_dir() and (p / "server.py").is_file()):
        for req_file in ("README.md", "openapi.json", "llms.txt", "Dockerfile"):
            f = folder / req_file
            assert f.is_file() and f.stat().st_size > 40, f"Missing/empty {f}"
        oa = json.loads((folder / "openapi.json").read_text(encoding="utf-8"))
        assert oa.get("openapi") == "3.1.0" and "/api/leads" in oa.get("paths", {})
        checks += 1

    return checks


def main() -> None:
    t0 = time.perf_counter()
    c1 = test_hardware_studio_and_durability()
    c2 = test_software_product_owasp_and_jwt_tampering()
    c3 = test_all_61_static_dev_and_agent_contracts()
    print(
        json.dumps(
            {
                "status": "PASS",
                "hardware_owasp_and_chaos_checks": c1,
                "software_owasp_and_jwt_checks": c2,
                "all_61_dev_agent_mcp_contracts": c3,
                "total_assertions": c1 + c2 + c3,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
