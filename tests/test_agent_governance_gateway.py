"""47th Verification Suite: AI Agent Governance Gateway (Tool Allowlists, Budget Caps, PII/PHI Scrubbing & /agent-guard UI)."""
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
from signalforge.agent_guard import AgentPolicyGuard


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_agent_policy_budgets_and_pii_scrubber() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = Path(tmp) / "agent_guard.sqlite3"
        ag = AgentPolicyGuard(db_path)
        try:
            ag.set_policy(
                agent_id="clinical_assistant",
                tenant_id="org_hosp",
                allowed_tools=["read_status", "run_audit"],
                denied_tools=["purge_tenant"],
                max_calls_per_window=5,
                max_cost_cents_per_window=50,
                require_pii_scrub=True,
            )

            # 1. Allowed tool call with PII/PHI -> scrubbed & receipted
            r1 = ag.authorize_and_record(
                "clinical_assistant",
                "run_audit",
                arguments={"patient_name": "Jane Doe", "notes": "Call jane.doe@hosp.org or 123-45-6789", "device": "RC4"},
                estimated_cost_cents=30,
            )
            assert r1["allowed"] is True
            assert r1["pii_redactions"] >= 3
            assert r1["scrubbed_arguments"]["patient_name"] == "[REDACTED]"
            assert "123-45-6789" not in r1["scrubbed_arguments"]["notes"]
            assert "jane.doe@hosp.org" not in r1["scrubbed_arguments"]["notes"]
            assert len(r1["invocation_sha256"]) == 64

            # 2. Denied tool -> fail closed
            r_deny = ag.authorize_and_record("clinical_assistant", "purge_tenant", arguments={}, estimated_cost_cents=5)
            assert r_deny["allowed"] is False and r_deny["deny_reason"] == "policy_denied_tool"

            # 3. Unlisted tool -> fail closed
            r_unlisted = ag.authorize_and_record("clinical_assistant", "rotate_keys", arguments={}, estimated_cost_cents=5)
            assert r_unlisted["allowed"] is False and r_unlisted["deny_reason"] == "tool_not_in_allowlist"

            # 4. Budget cap exceeded (30 + 25 = 55 > 50 cents) -> fail closed!
            r_bud = ag.authorize_and_record("clinical_assistant", "read_status", arguments={}, estimated_cost_cents=25)
            assert r_bud["allowed"] is False and r_bud["deny_reason"] == "agent_budget_exceeded"

            # 5. Within remaining budget (30 + 20 = 50 <= 50 cents) -> allowed!
            r_ok = ag.authorize_and_record("clinical_assistant", "read_status", arguments={}, estimated_cost_cents=20)
            assert r_ok["allowed"] is True

            summ = ag.summary()
            assert summ["allowed_invocations"] == 2
            assert summ["blocked_invocations"] == 3
            assert summ["total_cost_cents"] == 50
        finally:
            ag.close()

        # CLI summary check
        proc = subprocess.run(
            [sys.executable, "-m", "signalforge", "agent-guard", "summary", str(db_path)],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0 and json.loads(proc.stdout)["total_cost_cents"] == 50


def test_live_agent_guard_console_and_api() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/agent-guard")
            assert st == 200
            assert b"Agent Tool Allowlists, Budgets" in html_raw

            st, p_raw = _req(
                port,
                "POST",
                "/api/agent-guard/policy",
                {"agent_id": "mcp_bot_1", "allowed_tools": ["holdings_status_summary"], "max_cost_cents_per_window": 100},
            )
            assert st == 200 and json.loads(p_raw.decode("utf-8"))["ok"] is True

            # Allowed call with PII scrubbed -> 200
            st, ok_raw = _req(
                port,
                "POST",
                "/api/agent-guard/check",
                {"agent_id": "mcp_bot_1", "tool_name": "holdings_status_summary", "arguments": {"ssn": "123-45-6789"}, "estimated_cost_cents": 20},
            )
            assert st == 200
            ok_d = json.loads(ok_raw.decode("utf-8"))
            assert ok_d["allowed"] is True and ok_d["scrubbed_arguments"]["ssn"] == "[REDACTED]"

            # Disallowed tool -> HTTP 403 fail closed!
            st_no, no_raw = _req(
                port,
                "POST",
                "/api/agent-guard/check",
                {"agent_id": "mcp_bot_1", "tool_name": "drop_database", "arguments": {}, "estimated_cost_cents": 10},
            )
            assert st_no == 403 and json.loads(no_raw.decode("utf-8"))["deny_reason"] == "tool_not_in_allowlist"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_agent_policy_budgets_and_pii_scrubber()
    test_live_agent_guard_console_and_api()
    print("[PASS] 47th Suite: AI Agent Governance Gateway (Tool Allowlists, Budgets, PII Scrubber & /agent-guard UI) verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
