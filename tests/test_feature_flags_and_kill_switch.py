"""43rd Verification Suite: Deterministic Feature Flags, Canary Rollouts, Emergency Kill-Switches & Live /flags Console."""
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
from signalforge.flags import FeatureFlagStore


def _req(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", "Content-Length": str(len(body))} if body is not None else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    raw = resp.read()
    conn.close()
    return resp.status, raw


def test_deterministic_canary_precedence_and_kill_switch() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_path = Path(tmp) / "flags.sqlite3"
        ff = FeatureFlagStore(db_path)
        try:
            # Unknown flag fails closed
            assert ff.evaluate("nonexistent_flag", "org_1")["active"] is False

            # Set 25% canary flag with explicit allowlist & denylist
            res = ff.set_flag(
                "strict_cve_gate_v2",
                enabled=True,
                rollout_pct=25,
                allow_tenants=["org_vip_pilot"],
                deny_tenants=["org_frozen_legacy"],
                actor="release_eng",
                reason="Initial 25% canary",
            )
            assert res["ok"] is True and len(res["change_sha256"]) == 64

            # Precedence checks
            assert ff.evaluate("strict_cve_gate_v2", "org_vip_pilot")["active"] is True
            assert ff.evaluate("strict_cve_gate_v2", "org_vip_pilot")["reason"] == "tenant_allowlisted"
            assert ff.evaluate("strict_cve_gate_v2", "org_frozen_legacy")["active"] is False
            assert ff.evaluate("strict_cve_gate_v2", "org_frozen_legacy")["reason"] == "tenant_denied"

            # Deterministic bucketing across 100 tenants
            first_pass = [ff.evaluate("strict_cve_gate_v2", f"org_cohort_{i}")["active"] for i in range(100)]
            second_pass = [ff.evaluate("strict_cve_gate_v2", f"org_cohort_{i}")["active"] for i in range(100)]
            assert first_pass == second_pass, "Cohort evaluation must be 100% deterministic!"
            active_count = sum(1 for x in first_pass if x)
            assert 10 <= active_count <= 45, f"Unexpected 25% canary distribution: {active_count}/100"

            # Emergency kill-switch overrides even allowlisted VIP tenants!
            ks = ff.trip_kill_switch("strict_cve_gate_v2", actor="oncall_sre", reason="Regression detected")
            assert ks["kill_switch"] is True
            vip_after = ff.evaluate("strict_cve_gate_v2", "org_vip_pilot")
            assert vip_after["active"] is False
            assert vip_after["reason"] == "kill_switch_active"

            # Immutable change audit log recorded both changes
            log = ff.audit_log()
            assert len(log) == 2
            assert log[0]["action"] == "kill_switch"
        finally:
            ff.close()

        # CLI set + eval + kill check
        proc_set = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "flags", "set", str(db_path),
                "--flag-key", "pdf_watermark_v3", "--rollout", "0", "--allow", "org_alpha",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_set.returncode == 0, proc_set.stderr + proc_set.stdout

        proc_eval = subprocess.run(
            [
                sys.executable, "-m", "signalforge", "flags", "eval", str(db_path),
                "--flag-key", "pdf_watermark_v3", "--tenant", "org_alpha",
            ],
            cwd=str(FACTORY_ROOT),
            capture_output=True,
            text=True,
        )
        assert proc_eval.returncode == 0, proc_eval.stderr + proc_eval.stdout
        assert json.loads(proc_eval.stdout)["active"] is True


def test_live_flags_console_and_api() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        srv = build_unified_fleet_server(port=0, data_dir=Path(tmp) / "fleet_data")
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            st, html_raw = _req(port, "GET", "/flags")
            assert st == 200
            assert b"Feature Flags &amp; Emergency Kill-Switches" in html_raw

            st, set_raw = _req(
                port,
                "POST",
                "/api/flags/set",
                {"flag_key": "fast_edf_fft", "enabled": True, "rollout_pct": 10, "allow_tenants": ["org_pilot_1"]},
            )
            assert st == 200
            assert json.loads(set_raw.decode("utf-8"))["ok"] is True

            st, ev_raw = _req(port, "POST", "/api/flags/eval", {"tenant_id": "org_pilot_1"})
            assert st == 200
            ev = json.loads(ev_raw.decode("utf-8"))
            assert ev["flags"]["fast_edf_fft"]["active"] is True
            assert len(ev["evaluation_sha256"]) == 64

            st, kill_raw = _req(port, "POST", "/api/flags/kill", {"flag_key": "fast_edf_fft", "reason": "Drill"})
            assert st == 200
            assert json.loads(kill_raw.decode("utf-8"))["kill_switch"] is True

            st, ev2_raw = _req(port, "POST", "/api/flags/eval", {"tenant_id": "org_pilot_1"})
            assert st == 200
            assert json.loads(ev2_raw.decode("utf-8"))["flags"]["fast_edf_fft"]["active"] is False
        finally:
            srv.shutdown()
            srv.server_close()


def main() -> int:
    test_deterministic_canary_precedence_and_kill_switch()
    test_live_flags_console_and_api()
    print("[PASS] 43rd Suite: Deterministic Feature Flags, Canary Rollouts, Kill-Switches & Live /flags Console verified!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
