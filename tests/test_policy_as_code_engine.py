"""54th Verification Suite: Deterministic Compliance Policy-as-Code Engine, CI Gate CLI & Live /policy Simulator."""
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
from signalforge.policy_engine import POLICY_PRESETS, evaluate_policy


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_policy_engine_allow_deny_and_cli_gate() -> None:
    good_fda = {"critical_cves": 0, "cisa_kev_hits": 0, "approvers_count": 2, "audit_chain_valid": True, "readiness_score_100": 98}
    bad_fda = {"critical_cves": 1, "cisa_kev_hits": 1, "approvers_count": 1, "audit_chain_valid": True, "readiness_score_100": 80}

    r_ok = evaluate_policy(POLICY_PRESETS["fda-524b-strict"], good_fda)
    assert r_ok["allowed"] is True and r_ok["verdict"] == "ALLOW" and len(r_ok["policy_decision_sha256"]) == 64

    r_bad = evaluate_policy(POLICY_PRESETS["fda-524b-strict"], bad_fda)
    assert r_bad["allowed"] is False and r_bad["verdict"] == "DENY" and r_bad["violations_count"] == 4

    # Missing fields MUST fail closed!
    r_empty = evaluate_policy(POLICY_PRESETS["eu-gdpr-ai-act"], {})
    assert r_empty["allowed"] is False and r_empty["violations_count"] == 5

    # CLI exit code 0 on ALLOW, exit code 1 on DENY
    p_ok = subprocess.run(
        [sys.executable, "-m", "signalforge", "policy", "eval", "--preset", "fda-524b-strict", "--input-json", json.dumps(good_fda)],
        cwd=str(FACTORY_ROOT),
        capture_output=True,
        text=True,
    )
    assert p_ok.returncode == 0 and json.loads(p_ok.stdout)["verdict"] == "ALLOW"

    p_bad = subprocess.run(
        [sys.executable, "-m", "signalforge", "policy", "eval", "--preset", "fda-524b-strict", "--input-json", json.dumps(bad_fda)],
        cwd=str(FACTORY_ROOT),
        capture_output=True,
        text=True,
    )
    assert p_bad.returncode == 1 and json.loads(p_bad.stdout)["verdict"] == "DENY"


def test_live_policy_console_and_403_deny() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/policy")
            assert st == 200 and b"Compliance Policy-as-Code Gate" in html_raw

            st, pr_raw = _req(port, "GET", "/api/policy/presets")
            assert st == 200 and json.loads(pr_raw.decode("utf-8"))["presets_count"] == 3

            # ALLOW -> HTTP 200
            st_ok, ok_raw = _req(
                port,
                "POST",
                "/api/policy/evaluate",
                {
                    "preset_id": "eu-gdpr-ai-act",
                    "workload": {"region": "eu-central-1", "cross_border_export": False, "pii_scrub_enabled": True, "agent_cost_cents": 100, "hitl_oversight": True},
                },
            )
            assert st_ok == 200 and json.loads(ok_raw.decode("utf-8"))["verdict"] == "ALLOW"

            # DENY -> HTTP 403 fail closed!
            st_no, no_raw = _req(
                port,
                "POST",
                "/api/policy/evaluate",
                {
                    "preset_id": "eu-gdpr-ai-act",
                    "workload": {"region": "us-east-1", "cross_border_export": True, "pii_scrub_enabled": False, "agent_cost_cents": 999, "hitl_oversight": False},
                },
            )
            assert st_no == 403 and json.loads(no_raw.decode("utf-8"))["verdict"] == "DENY"
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_policy_engine_allow_deny_and_cli_gate()
    test_live_policy_console_and_403_deny()
    print("[PASS] 54th Suite: Deterministic Compliance Policy-as-Code Engine, CI Gate CLI & Live /policy Simulator verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
