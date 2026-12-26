"""NeuroForge Python SDK & CLI — Run Cluster-8 MRI, FDA PCCP, CPT Billing, and Orphan-Escrow checks
locally in 60 seconds or against a hosted NeuroForge multi-tenant workspace using an nf_live_ API key."""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LOCAL_VERIFIERS = {
    "aged-lead-mri-guard": ("products.aged_lead_mri_guard.engine", "verify"),
    "pccp-drift-verifier": ("products.pccp_drift_verifier.engine", "verify"),
    "cpt-bridge-simulator": ("products.cpt_bridge_simulator.engine", "verify"),
    "orphan-escrow-vault": ("products.orphan_escrow_vault.engine", "verify"),
}

SAMPLE_PAYLOADS: Dict[str, Dict[str, Any]] = {
    "aged-lead-mri-guard": {
        "device_name": "Clinic-5Yr-DBS-Lead",
        "lead_tip_temp_rise_c": 1.1,
        "impedance_drift_pct": 8.5,
        "mri_b1_rms_ut": 1.4,
        "min_bend_radius_mm": 7.5,
    },
    "pccp-drift-verifier": {
        "device_name": "HomeSpeech-v2.4",
        "false_trigger_rate_pct": 0.18,
        "subgroup_accuracy_drop_pct": 1.1,
        "decoder_latency_ms": 64.0,
        "charge_density_increase_pct": 0.0,
    },
    "cpt-bridge-simulator": {
        "device_name": "Outpatient-NerveLoop",
        "hospital_margin_pct": 24.0,
        "or_duration_min": 62.0,
        "cpt_bridge_coverage_pct": 92.0,
        "prior_auth_days": 7.0,
    },
    "orphan-escrow-vault": {
        "device_name": "Trial-Cohort-A",
        "escrow_reserve_months": 48.0,
        "spare_hardware_ratio": 2.0,
        "firmware_escrow_age_days": 10.0,
        "restore_drill_pass_pct": 100.0,
    },
    "caregiver-setup-check": {
        "device_name": "HomeKit-Gen2",
        "morning_setup_sec": 75.0,
        "first_try_contact_pct": 98.0,
        "auto_cal_duration_sec": 22.0,
        "monthly_reboot_calls": 0.5,
    },
    "explant-failure-lab": {
        "device_name": "Explant-Batch-09",
        "intake_delay_hours": 10.0,
        "coating_delam_pct": 1.8,
        "seal_moisture_ppm": 1400.0,
        "root_cause_report_days": 8.0,
    },
}


class NeuroForgeClient:
    """Lightweight stdlib client for local offline checks and hosted NeuroForge multi-tenant APIs."""

    def __init__(self, base_url: str = "http://127.0.0.1:8200", api_key: str = "") -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()

    def _request(self, method: str, path: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        headers = {}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip().startswith("{") else {"raw": raw}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            return {"ok": False, "status": exc.code, "error": body}

    def check_local(self, product_slug: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Run a Cluster-8 verifier locally with zero network dependency."""
        if product_slug not in SAMPLE_PAYLOADS:
            raise ValueError(f"Unknown verifier '{product_slug}'. Choose from: {', '.join(SAMPLE_PAYLOADS)}")
        # Dynamically import hyphenated product directory via importlib
        import importlib.util

        engine_path = ROOT / "products" / product_slug / "server.py"
        spec = importlib.util.spec_from_file_location(f"nf_{product_slug.replace('-', '_')}", engine_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not load verifier at {engine_path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, "evaluate_payload", None)
        if fn is None:
            raise RuntimeError(f"No evaluate_payload function found in {engine_path}")
        status_code, result = fn(payload or SAMPLE_PAYLOADS[product_slug])
        if isinstance(result, dict):
            result = {"http_status": status_code, **result}
        return result

    def usage_summary(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/usage/summary")

    def export_diligence_csv(self) -> str:
        res = self._request("GET", "/api/v1/exports/diligence.csv")
        return str(res.get("raw", ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neuroforge-cli", description="Run NeuroForge Cluster-8 safety & billing checks.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List available local Cluster-8 verifiers")
    p_list.set_defaults(cmd="list")

    p_chk = sub.add_parser("check", help="Run a local verifier with sample or custom JSON payload")
    p_chk.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_chk.add_argument("--json", dest="json_file", default="", help="Optional path to input JSON file")

    p_use = sub.add_parser("usage", help="Query hosted NeuroForge organization usage via X-API-Key")
    p_use.add_argument("--url", default="http://127.0.0.1:8200")
    p_use.add_argument("--api-key", required=True)

    args = parser.parse_args(argv)
    client = NeuroForgeClient()
    if args.cmd == "list":
        print(json.dumps({"verifiers": sorted(SAMPLE_PAYLOADS.keys())}, indent=2))
        return 0
    if args.cmd == "check":
        payload = json.loads(Path(args.json_file).read_text(encoding="utf-8")) if args.json_file else None
        out = client.check_local(args.product, payload)
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "usage":
        remote = NeuroForgeClient(base_url=args.url, api_key=args.api_key)
        print(json.dumps(remote.usage_summary(), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
