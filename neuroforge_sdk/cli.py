"""NeuroForge Python SDK & CLI — Run all 18 Wave 1-4 safety, equity, and hospital-billing verifiers
locally in 60 seconds (individually or as a full pre-submission suite) or against a hosted NeuroForge
multi-tenant workspace using an nf_live_ API key."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CLUSTER8_SLUGS = [
    "aged-lead-mri-guard",
    "pccp-drift-verifier",
    "cpt-bridge-simulator",
    "orphan-escrow-vault",
    "caregiver-setup-check",
    "explant-failure-lab",
]

WAVE12_SLUGS = [
    "opmmeg-shield",
    "ultrasound-gene-bbb",
    "eareeg-sleep-bench",
    "subscalp-seizure-ops",
    "home-tdcs-safety",
    "myosleeve-gait-lab",
    "graphene-film-qc",
    "saint-fmri-target",
    "cortivision-phosphene",
    "pelvic-nerve-loop",
    "tonal-speech-bci",
    "optical-helmet-snr",
]

WAVE5_SLUGS = [
    "vagus-inflam-loop",
    "sleep-apnea-hgns",
    "baro-heart-reflex",
    "spine-muscle-restore",
    "phantom-nerve-block",
    "bioneuron-dish-qc",
]

ALL_24_SLUGS = WAVE12_SLUGS + CLUSTER8_SLUGS + WAVE5_SLUGS
ALL_18_SLUGS = ALL_24_SLUGS


def _load_sample_payloads() -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for slug in ALL_18_SLUGS:
        spec_path = ROOT / "products" / slug / "startup.json"
        if not spec_path.is_file():
            continue
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        row: Dict[str, Any] = {"device_name": f"{spec['name']} Sample"}
        for g in spec.get("gates", []):
            row[g["key"]] = g["pass_val"]
        out[slug] = row
    return out


SAMPLE_PAYLOADS: Dict[str, Dict[str, Any]] = _load_sample_payloads()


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
            with opener.open(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip().startswith("{") else {"raw": raw}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            return {"ok": False, "status": exc.code, "error": body}

    def check_local(self, product_slug: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Run any of the 18 Wave 1-4 verifiers locally with zero network dependency."""
        if product_slug not in SAMPLE_PAYLOADS:
            raise ValueError(f"Unknown verifier '{product_slug}'. Choose from: {', '.join(sorted(SAMPLE_PAYLOADS))}")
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

    def run_suite(self, group: str = "cluster8") -> Dict[str, Any]:
        """Run a multi-verifier pre-submission audit suite locally and aggregate pass/fail verdicts."""
        if group == "cluster8":
            slugs: List[str] = CLUSTER8_SLUGS
        elif group == "wave12":
            slugs = WAVE12_SLUGS
        elif group == "wave5":
            slugs = WAVE5_SLUGS
        else:
            slugs = ALL_24_SLUGS
        results = {}
        passed = 0
        for s in slugs:
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            results[s] = {"verdict": r.get("verdict", "PASS" if ok else "HOLD"), "receipt_sha256": r.get("receipt_sha256", "")}
        return {
            "group": group,
            "total": len(slugs),
            "passed": passed,
            "all_passed": passed == len(slugs),
            "results": results,
        }

    def usage_summary(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/usage/summary")

    def export_diligence_csv(self) -> str:
        res = self._request("GET", "/api/v1/exports/diligence.csv")
        return str(res.get("raw", ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neuroforge-cli", description="Run NeuroForge 18-product safety, equity & billing verifiers.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List all 18 available local verifiers")
    p_list.set_defaults(cmd="list")

    p_chk = sub.add_parser("check", help="Run a local verifier with sample or custom JSON payload")
    p_chk.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_chk.add_argument("--json", dest="json_file", default="", help="Optional path to input JSON file")

    p_suite = sub.add_parser("suite", help="Run a multi-verifier pre-submission audit suite locally")
    p_suite.add_argument("--group", choices=["cluster8", "wave12", "wave5", "all"], default="all")

    p_use = sub.add_parser("usage", help="Query hosted NeuroForge organization usage via X-API-Key")
    p_use.add_argument("--url", default="http://127.0.0.1:8200")
    p_use.add_argument("--api-key", required=True)

    args = parser.parse_args(argv)
    client = NeuroForgeClient()
    if args.cmd == "list":
        print(json.dumps({"count": len(SAMPLE_PAYLOADS), "cluster8": CLUSTER8_SLUGS, "wave12": WAVE12_SLUGS, "wave5": WAVE5_SLUGS}, indent=2))
        return 0
    if args.cmd == "check":
        payload = json.loads(Path(args.json_file).read_text(encoding="utf-8")) if args.json_file else None
        out = client.check_local(args.product, payload)
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "suite":
        out = client.run_suite(args.group)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "usage":
        remote = NeuroForgeClient(base_url=args.url, api_key=args.api_key)
        print(json.dumps(remote.usage_summary(), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
