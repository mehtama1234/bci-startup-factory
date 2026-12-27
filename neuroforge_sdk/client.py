"""NeuroForge Python SDK Client — Zero-dependency local 24-verifier runner and hosted multi-tenant API client."""
from __future__ import annotations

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


def _load_sample_payloads() -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for slug in ALL_24_SLUGS:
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
        """Run any of the 24 Wave 1-5 verifiers locally with zero network dependency."""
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

    def verify_batch_local(self, product_slug: str, rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Run any of the 24 verifiers across a batch of up to 500 device/hospital rows."""
        import hashlib

        if not isinstance(rows, list) or not rows:
            raise ValueError("rows must be a non-empty list of JSON objects")
        if len(rows) > 500:
            raise ValueError("batch size exceeds 500 rows")
        out_rows = []
        passed = 0
        for idx, row in enumerate(rows):
            r = self.check_local(product_slug, row)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            out_rows.append({
                "row_index": idx,
                "device_name": r.get("device_name", row.get("device_name", f"Row-{idx+1}")),
                "passed": ok,
                "verdict": r.get("verdict", "PASS" if ok else "HOLD"),
                "failed_gates": r.get("failed_gates", []),
                "receipt_sha256": r.get("receipt_sha256", ""),
            })
        digest = hashlib.sha256(json.dumps(out_rows, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "slug": product_slug,
            "total": len(out_rows),
            "passed": passed,
            "held": len(out_rows) - passed,
            "batch_sha256": digest,
            "rows": out_rows,
        }

    def verify_receipt_local(self, product_slug: str, payload: Dict[str, Any], expected_sha256: str) -> Dict[str, Any]:
        """Re-run a verifier on a saved payload and confirm its SHA-256 receipt has not been changed."""
        if not isinstance(payload, dict) or not payload:
            raise ValueError("payload must be a non-empty JSON object")
        exp = str(expected_sha256 or "").strip().lower()
        if not exp:
            raise ValueError("expected_sha256 is required")
        r = self.check_local(product_slug, payload)
        computed = str(r.get("receipt_sha256", "")).strip().lower()
        verified = bool(computed and computed == exp)
        return {
            "ok": True,
            "slug": product_slug,
            "verified": verified,
            "tampered": not verified,
            "expected_sha256": exp,
            "computed_sha256": computed,
            "verdict": r.get("verdict", "PASS" if r.get("passed") else "HOLD"),
            "passed": bool(r.get("passed")),
            "failed_gates": r.get("failed_gates", []),
        }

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

    def build_presub_dossier(
        self,
        group: str = "cluster8",
        org_name: str = "Hospital Neuromodulation Team",
        program_name: str = "2026 Implant Safety Review",
    ) -> Dict[str, Any]:
        """Run a verifier group and seal all verdicts and receipt hashes into one signed dossier."""
        import datetime
        import hashlib

        suite = self.run_suite(group)
        items = []
        for slug, info in sorted(suite["results"].items()):
            items.append({
                "slug": slug,
                "verdict": info["verdict"],
                "receipt_sha256": info["receipt_sha256"],
            })
        seal_payload = {
            "org_name": org_name.strip() or "Hospital Neuromodulation Team",
            "program_name": program_name.strip() or "2026 Implant Safety Review",
            "group": suite["group"],
            "items": items,
        }
        dossier_sha256 = hashlib.sha256(json.dumps(seal_payload, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "org_name": seal_payload["org_name"],
            "program_name": seal_payload["program_name"],
            "group": suite["group"],
            "total": suite["total"],
            "passed": suite["passed"],
            "held": suite["total"] - suite["passed"],
            "all_passed": suite["all_passed"],
            "dossier_sha256": dossier_sha256,
            "items": items,
        }

    def sensitivity_sweep_local(
        self,
        product_slug: str,
        field: str,
        start: float,
        stop: float,
        steps: int = 11,
        base_payload: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Sweep one numeric input across evenly spaced points to locate where PASS flips to HOLD."""
        if product_slug not in SAMPLE_PAYLOADS:
            raise ValueError(f"Unknown verifier '{product_slug}'")
        if not field or not isinstance(field, str):
            raise ValueError("field name is required")
        steps_int = int(steps)
        if steps_int < 3 or steps_int > 51:
            raise ValueError("steps must be between 3 and 51")
        base = dict(SAMPLE_PAYLOADS[product_slug])
        if isinstance(base_payload, dict):
            base.update(base_payload)
        if field not in base:
            raise ValueError(f"Unknown field '{field}' for verifier '{product_slug}'")
        points = []
        last_pass = None
        first_hold = None
        for i in range(steps_int):
            val = round(float(start) + (float(stop) - float(start)) * (i / (steps_int - 1)), 4)
            row = dict(base)
            row[field] = val
            r = self.check_local(product_slug, row)
            ok = bool(r.get("passed"))
            if ok:
                last_pass = val
            elif first_hold is None:
                first_hold = val
            points.append({
                "step": i + 1,
                "value": val,
                "passed": ok,
                "verdict": r.get("verdict", "PASS" if ok else "HOLD"),
                "failed_gates": r.get("failed_gates", []),
            })
        pass_count = sum(1 for p in points if p["passed"])
        return {
            "ok": True,
            "slug": product_slug,
            "field": field,
            "start": float(start),
            "stop": float(stop),
            "steps": steps_int,
            "pass_count": pass_count,
            "hold_count": steps_int - pass_count,
            "last_pass_value": last_pass,
            "first_hold_value": first_hold,
            "points": points,
        }

    def check_remote(self, product_slug: str, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Run any of the 24 verifiers against a hosted NeuroForge gateway using X-API-Key."""
        body = payload if payload is not None else SAMPLE_PAYLOADS.get(product_slug, {})
        return self._request("POST", f"/api/v1/verify/{product_slug}", body)

    def usage_summary(self) -> Dict[str, Any]:
        return self._request("GET", "/api/v1/usage/summary")

    def export_diligence_csv(self) -> str:
        res = self._request("GET", "/api/v1/exports/diligence.csv")
        return str(res.get("raw", ""))
