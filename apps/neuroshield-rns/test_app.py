"""Automated E2E verification suite for neuroshield-rns."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = APP_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_receipt_zip


def run_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        import importlib.util
        spec = importlib.util.spec_from_file_location("srv_neuroshield_rns", APP_DIR / "server.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        app = mod.build_app()

        from packages.kernel import TenantContext
        ctx = TenantContext(tenant_id="tenant-test", actor="neuroengineer", role="admin")
        try:
            # 1. Meta, DHF & FDA Q-Sub / Clinical SAP endpoints
            st, meta = app._routes[("GET", "/api/meta")]({}, ctx, {})
            assert st == 200 and meta["slug"] == 'neuroshield-rns'
            st, dhf = app._routes[("GET", "/api/regulatory/dhf")]({}, ctx, {})
            assert st == 200 and 0.0 <= dhf["overall_readiness_pct"] <= 100.0
            st, qsub = app._routes[("GET", "/api/regulatory/qsub")]({}, ctx, {})
            assert st == 200 and qsub["statistical_power"]["recommended_sample_size_n"] >= 10

            # 2. Physics gate: nominal passes, unsafe hard-blocks & enqueues HITL
            st, ok = app._routes[("POST", "/api/physics/evaluate")]({}, ctx, {})
            assert st == 200 and ok["result"]["safe"] is True, f"Nominal physics should pass: {ok}"
            st, bad = app._routes[("POST", "/api/physics/evaluate")]({'detection_latency_ms': 220.0, 'false_stim_per_day': 6.5, 'quiescent_current_ua': 45.0}, ctx, {})
            assert st == 200 and bad["result"]["safe"] is False, f"Unsafe physics must hard-block: {bad}"

            # 3. Clinician HITL sign-off & SHA-256 AuditLedger integrity
            st, hlist = app._routes[("GET", "/api/hitl")]({}, ctx, {})
            assert st == 200 and len(hlist["items"]) >= 1
            first_id = hlist["items"][0]["item_id"]
            st, decided = app._routes[("POST", "/api/hitl/decide")]({"item_id": first_id, "status": "rejected", "note": "Blocked per safety policy"}, ctx, {})
            assert st == 200 and decided["audit_valid"] is True

            # 4. Signal QC, live neural waveform simulator & latency
            st, qc = app._routes[("POST", "/api/signals/qc")]({}, ctx, {})
            assert st == 200 and qc["qc"]["passed"] is True
            assert qc["latency"]["within_budget"] is True
            st, sim_ok = app._routes[("POST", "/api/signals/simulate")]({"inject_artifact": False}, ctx, {})
            assert st == 200 and sim_ok["qc"]["passed"] is True and len(sim_ok["samples"]) == 120
            st, sim_bad = app._routes[("POST", "/api/signals/simulate")]({"inject_artifact": True}, ctx, {})
            assert st == 200 and sim_bad["qc"]["passed"] is False

            # 5. PCCP promote vs high-drift safe abstention
            st, prom = app._routes[("POST", "/api/decoders/pccp")]({"drift_zscore": 1.0, "safety_regressions": 0}, ctx, {})
            assert st == 200 and prom["verdict"] == "promote"
            st, hold = app._routes[("POST", "/api/decoders/pccp")]({"drift_zscore": 4.2, "safety_regressions": 0}, ctx, {})
            assert st == 200 and hold["abstain_live_actuation"] is True

            # 6. Publication-grade BCI benchmarks (Wolpaw ITR, Fitts, ICC(2,1)) & printable dossier
            st, bench = app._routes[("GET", "/api/benchmarks/run")]({}, ctx, {})
            assert st == 200 and bench["longitudinal_icc"]["icc_2_1"] > 0.75
            dossier_resp = app._routes[("GET", "/dossier")]({}, ctx, {})
            assert dossier_resp.status == 200 and b"Printable Signed BCI Dossier" in dossier_resp.body

            # 7. Tamper-evident signed .zip receipt verification
            raw_resp = app._routes[("GET", "/api/regulatory/receipt.zip")]({}, ctx, {})
            verified = verify_signed_receipt_zip(raw_resp.body)
            assert verified["valid"] is True, f"Signed receipt failed verification: {verified}"
        finally:
            app.ledger.close()
        print(f"[PASS] neuroshield-rns E2E suite passed all 7 gates (incl. ICC(2,1) benchmarks, dossier, Q-Sub & HITL).")


if __name__ == "__main__":
    run_tests()
