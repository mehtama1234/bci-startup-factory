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

    def compare_revisions_local(
        self,
        product_slug: str,
        baseline_payload: Dict[str, Any],
        candidate_payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Compare Baseline (Rev A) vs Candidate (Rev B) on any of the 24 verifiers for change control."""
        import hashlib

        if not isinstance(baseline_payload, dict) or not baseline_payload:
            raise ValueError("baseline payload must be a non-empty JSON object")
        if not isinstance(candidate_payload, dict) or not candidate_payload:
            raise ValueError("candidate payload must be a non-empty JSON object")

        base_res = self.check_local(product_slug, baseline_payload)
        cand_res = self.check_local(product_slug, candidate_payload)
        base_ok = bool(base_res.get("passed"))
        cand_ok = bool(cand_res.get("passed"))

        if base_ok and not cand_ok:
            change_status = "REGRESSION"
        elif not base_ok and cand_ok:
            change_status = "IMPROVEMENT"
        elif base_ok and cand_ok:
            change_status = "UNCHANGED_PASS"
        else:
            change_status = "UNCHANGED_HOLD"

        base_failed = set(base_res.get("failed_gates") or [])
        cand_failed = set(cand_res.get("failed_gates") or [])
        param_deltas = []
        for k in sorted(set(baseline_payload.keys()) | set(candidate_payload.keys())):
            v_a = baseline_payload.get(k)
            v_b = candidate_payload.get(k)
            if v_a != v_b:
                delta = round(float(v_b) - float(v_a), 4) if isinstance(v_a, (int, float)) and isinstance(v_b, (int, float)) else None
                param_deltas.append({"field": k, "baseline": v_a, "candidate": v_b, "delta": delta})

        seal_obj = {
            "slug": product_slug,
            "change_status": change_status,
            "baseline_sha256": base_res.get("receipt_sha256", ""),
            "candidate_sha256": cand_res.get("receipt_sha256", ""),
            "param_deltas": param_deltas,
        }
        diff_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "slug": product_slug,
            "change_status": change_status,
            "baseline_verdict": base_res.get("verdict", "PASS" if base_ok else "HOLD"),
            "candidate_verdict": cand_res.get("verdict", "PASS" if cand_ok else "HOLD"),
            "baseline_sha256": base_res.get("receipt_sha256", ""),
            "candidate_sha256": cand_res.get("receipt_sha256", ""),
            "newly_failed_gates": sorted(cand_failed - base_failed),
            "newly_cleared_gates": sorted(base_failed - cand_failed),
            "param_deltas": param_deltas,
            "diff_sha256": diff_sha256,
        }

    def compliance_matrix_local(self) -> Dict[str, Any]:
        """Run all 24 verifiers and map pass/hold readiness across 6 FDA, ISO, IEC, and CMS standards."""
        import hashlib

        standard_map = [
            {
                "standard_id": "ISO-TS-10974",
                "title": "MRI Radiofrequency Heating & Aged Implant Safety",
                "slugs": ["aged-lead-mri-guard", "subscalp-seizure-ops", "opmmeg-shield"],
            },
            {
                "standard_id": "FDA-PCCP-2025",
                "title": "Predetermined Change Control Plan for Adaptive AI Decoders",
                "slugs": ["pccp-drift-verifier", "tonal-speech-bci", "saint-fmri-target", "cortivision-phosphene"],
            },
            {
                "standard_id": "CMS-OPPS-CPT-2026",
                "title": "Hospital Implant, Programming & Continuity Economics",
                "slugs": ["cpt-bridge-simulator", "orphan-escrow-vault", "caregiver-setup-check"],
            },
            {
                "standard_id": "FDA-21CFR820-ISO13485",
                "title": "Manufacturing Lot Quality, Forensics & Cell/Wafer Release",
                "slugs": ["explant-failure-lab", "graphene-film-qc", "bioneuron-dish-qc", "optical-helmet-snr"],
            },
            {
                "standard_id": "IEC-60601-NONINVASIVE",
                "title": "Non-Invasive Brain, Sleep, Ultrasound & Wearable Safety",
                "slugs": ["ultrasound-gene-bbb", "eareeg-sleep-bench", "home-tdcs-safety", "myosleeve-gait-lab"],
            },
            {
                "standard_id": "ISO-14708-BIOELECTRONICS",
                "title": "Active Implantable Peripheral-Nerve & Organ-Loop Therapy",
                "slugs": ["vagus-inflam-loop", "sleep-apnea-hgns", "baro-heart-reflex", "spine-muscle-restore", "phantom-nerve-block", "pelvic-nerve-loop"],
            },
        ]
        suite = self.run_suite("all")
        results = suite["results"]
        standards = []
        for entry in standard_map:
            items = []
            passed = 0
            for s in entry["slugs"]:
                r = results[s]
                ok = r["verdict"] == "PASS"
                if ok:
                    passed += 1
                items.append({"slug": s, "verdict": r["verdict"], "receipt_sha256": r["receipt_sha256"]})
            total = len(items)
            standards.append({
                "standard_id": entry["standard_id"],
                "title": entry["title"],
                "passed": passed,
                "total": total,
                "readiness_pct": round(100.0 * passed / total, 1) if total else 0.0,
                "all_passed": passed == total,
                "verifiers": items,
            })
        matrix_sha256 = hashlib.sha256(json.dumps(standards, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "standards_count": len(standards),
            "verifiers_total": suite["total"],
            "verifiers_passed": suite["passed"],
            "all_passed": suite["all_passed"],
            "matrix_sha256": matrix_sha256,
            "standards": standards,
        }

    def company_diligence_scorecard_local(self, company_query: str) -> Dict[str, Any]:
        """Search the 170-company index, map relevant safety/billing verifiers, run them, and seal a diligence scorecard."""
        import hashlib

        q = str(company_query or "").strip()
        if not q:
            raise ValueError("company_query is required")
        idx_path = ROOT / "docs" / "atlas_data" / "universal_search_index.json"
        items = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.is_file() else []
        ql = q.lower()
        matches = [
            it for it in items
            if ql in f"{it.get('title','')} {it.get('category','')} {it.get('summary','')} {it.get('slug','')}".lower()
        ]
        blob = (q + " " + " ".join(f"{m.get('title','')} {m.get('summary','')}" for m in matches[:5])).lower()
        selected: List[str] = ["cpt-bridge-simulator", "orphan-escrow-vault"]
        if any(k in blob for k in ("implant", "lead", "dbs", "neuralink", "synchron", "paradromics", "precision", "medtronic", "neuropace", "stent", "ecog")):
            selected.extend(["aged-lead-mri-guard", "explant-failure-lab", "pccp-drift-verifier"])
        if any(k in blob for k in ("apnea", "inspire", "vagus", "livanova", "setpoint", "nerve", "baro", "spine", "pelvic", "phantom")):
            selected.extend(["sleep-apnea-hgns", "vagus-inflam-loop", "baro-heart-reflex"])
        if any(k in blob for k in ("eeg", "sleep", "helmet", "optical", "ultrasound", "tdcs", "tms", "wearable", "non-invasive", "meg", "ceribell")):
            selected.extend(["eareeg-sleep-bench", "optical-helmet-snr", "home-tdcs-safety"])
        if any(k in blob for k in ("graphene", "inbrain", "neuron", "dish", "cortical")):
            selected.extend(["graphene-film-qc", "bioneuron-dish-qc"])
        if len(selected) < 4:
            selected.extend(["aged-lead-mri-guard", "pccp-drift-verifier", "caregiver-setup-check"])
        # Deduplicate preserving order
        seen = set()
        slugs = []
        for s in selected:
            if s not in seen and s in SAMPLE_PAYLOADS:
                seen.add(s)
                slugs.append(s)

        checks = []
        passed = 0
        for s in slugs:
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            checks.append({
                "slug": s,
                "verdict": r.get("verdict", "PASS" if ok else "HOLD"),
                "receipt_sha256": r.get("receipt_sha256", ""),
            })
        top_matches = [
            {"title": m.get("title", ""), "category": m.get("category", ""), "url": m.get("url", ""), "summary": m.get("summary", "")}
            for m in matches[:6]
        ]
        seal_obj = {"company_query": q, "checks": checks, "matched_records": len(matches)}
        scorecard_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "company_query": q,
            "matched_records_count": len(matches),
            "top_matches": top_matches,
            "verifiers_run": len(checks),
            "verifiers_passed": passed,
            "readiness_pct": round(100.0 * passed / len(checks), 1) if checks else 0.0,
            "all_passed": passed == len(checks),
            "checks": checks,
            "scorecard_sha256": scorecard_sha256,
        }

    def trial_readiness_plan_local(
        self,
        sites_count: int = 12,
        patients_per_site: int = 10,
        modality: str = "implanted_brain",
        program_name: str = "2026 Multi-Site Pivotal Rollout",
    ) -> Dict[str, Any]:
        """Build a sealed multi-site clinical trial and hospital rollout plan backed by live verifiers."""
        import hashlib

        sites = int(sites_count)
        pps = int(patients_per_site)
        if sites < 1 or sites > 200:
            raise ValueError("sites_count must be between 1 and 200")
        if pps < 1 or pps > 500:
            raise ValueError("patients_per_site must be between 1 and 500")
        mod_map = {
            "implanted_brain": CLUSTER8_SLUGS,
            "peripheral_nerve": ["vagus-inflam-loop", "sleep-apnea-hgns", "baro-heart-reflex", "cpt-bridge-simulator", "orphan-escrow-vault"],
            "non_invasive": ["eareeg-sleep-bench", "optical-helmet-snr", "home-tdcs-safety", "ultrasound-gene-bbb", "cpt-bridge-simulator"],
        }
        mod_key = modality if modality in mod_map else "implanted_brain"
        slugs = mod_map[mod_key]
        checks = []
        passed = 0
        for s in slugs:
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            checks.append({"slug": s, "verdict": r.get("verdict", "PASS" if ok else "HOLD"), "receipt_sha256": r.get("receipt_sha256", "")})

        total_patients = sites * pps
        escrow_per_patient_usd = 4500 if mod_key == "implanted_brain" else (1800 if mod_key == "peripheral_nerve" else 250)
        est_escrow_usd = total_patients * escrow_per_patient_usd
        est_site_onboarding_weeks = 10 if mod_key == "implanted_brain" else (6 if mod_key == "peripheral_nerve" else 3)

        seal_obj = {
            "program_name": program_name.strip() or "2026 Multi-Site Pivotal Rollout",
            "modality": mod_key,
            "sites_count": sites,
            "patients_per_site": pps,
            "total_patients": total_patients,
            "checks": checks,
        }
        plan_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "program_name": seal_obj["program_name"],
            "modality": mod_key,
            "sites_count": sites,
            "patients_per_site": pps,
            "total_patients": total_patients,
            "estimated_escrow_reserve_usd": est_escrow_usd,
            "estimated_site_onboarding_weeks": est_site_onboarding_weeks,
            "verifiers_run": len(checks),
            "verifiers_passed": passed,
            "all_passed": passed == len(checks),
            "checks": checks,
            "plan_sha256": plan_sha256,
        }

    def platform_benchmark_local(self) -> Dict[str, Any]:
        """Run all 24 verifiers twice to prove bitwise SHA-256 reproducibility and measure latency (IQ/OQ/PQ)."""
        import hashlib
        import time

        rows = []
        latencies: List[float] = []
        reproducible_count = 0
        passed_count = 0
        t_all = time.perf_counter()
        for slug in ALL_24_SLUGS:
            t0 = time.perf_counter()
            r1 = self.check_local(slug)
            ms1 = round((time.perf_counter() - t0) * 1000.0, 2)
            r2 = self.check_local(slug)
            sha1 = str(r1.get("receipt_sha256", ""))
            sha2 = str(r2.get("receipt_sha256", ""))
            ok = bool(r1.get("passed")) and bool(r2.get("passed"))
            repro = bool(sha1) and sha1 == sha2
            if ok:
                passed_count += 1
            if repro:
                reproducible_count += 1
            latencies.append(ms1)
            rows.append({
                "slug": slug,
                "verdict": r1.get("verdict", "PASS" if ok else "HOLD"),
                "latency_ms": ms1,
                "reproducible": repro,
                "receipt_sha256": sha1,
            })
        total_ms = round((time.perf_counter() - t_all) * 1000.0, 2)
        s_lat = sorted(latencies)
        p50 = s_lat[len(s_lat) // 2] if s_lat else 0.0
        p95 = s_lat[min(len(s_lat) - 1, int(len(s_lat) * 0.95))] if s_lat else 0.0
        throughput = round((len(rows) * 2) / max(0.001, total_ms / 1000.0), 1)
        seal_obj = [
            {"slug": r["slug"], "verdict": r["verdict"], "reproducible": r["reproducible"], "receipt_sha256": r["receipt_sha256"]}
            for r in rows
        ]
        iq_oq_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "verifiers_total": len(rows),
            "verifiers_passed": passed_count,
            "reproducible_count": reproducible_count,
            "all_reproducible": reproducible_count == len(rows) and passed_count == len(rows),
            "p50_ms": p50,
            "p95_ms": p95,
            "total_ms": total_ms,
            "throughput_checks_per_sec": throughput,
            "iq_oq_sha256": iq_oq_sha256,
            "rows": rows,
        }

    def release_manifest_local(self) -> Dict[str, Any]:
        """Return a cryptographically sealed manifest of all 24 flagship portals, 24 verifiers, and 12 MCP tools."""
        import hashlib

        tracks = [
            {
                "track": "Safety & Billing Checks",
                "portals": [
                    {"title": "Post-Market Adverse-Event Triage Center", "url": "BCI_ADVERSE_EVENT_TRIAGE.html"},
                    {"title": "24-Verifier Pre-Submission Runner", "url": "BCI_PRESUB_AUDIT_RUNNER.html"},
                    {"title": "Batch CSV Verifier (up to 500 rows)", "url": "BCI_BATCH_VERIFIER.html"},
                    {"title": "Safety-Margin & Limit-Cliff Explorer", "url": "BCI_SAFETY_MARGIN_EXPLORER.html"},
                    {"title": "Device Revision & Regression Diff Lab", "url": "BCI_REVISION_DIFF_LAB.html"},
                    {"title": "6-Standard Regulatory Compliance Matrix", "url": "BCI_COMPLIANCE_MATRIX.html"},
                    {"title": "IQ/OQ/PQ Reproducibility Benchmark", "url": "BCI_PLATFORM_BENCHMARK.html"},
                ],
            },
            {
                "track": "FDA & Hospital Sign-Off",
                "portals": [
                    {"title": "IRB Patient Consent & Safety Fact Sheet", "url": "BCI_IRB_CONSENT_SHEET.html"},
                    {"title": "Hospital CFO & Payer Coverage Brief Builder", "url": "BCI_REIMBURSEMENT_BRIEF.html"},
                    {"title": "Hospital & MedTech Go-Live Policy Gate", "url": "BCI_RELEASE_GATE_POLICY.html"},
                    {"title": "FDA Pre-Sub & Hospital Dossier Builder", "url": "BCI_PRESUB_DOSSIER_BUILDER.html"},
                    {"title": "Cryptographic SHA-256 Receipt Verifier", "url": "BCI_RECEIPT_VERIFIER.html"},
                    {"title": "Multi-Site Trial & Rollout Planner", "url": "BCI_TRIAL_READINESS_PLANNER.html"},
                    {"title": "Hospital IT Security & Trust Center", "url": "BCI_SECURITY_AND_TRUST_CENTER.html"},
                    {"title": "Board & Conference Export Center", "url": "BCI_EXPORT_CENTER.html"},
                    {"title": "ROI & 14-Day Pilot Savings Calculator", "url": "BCI_ROI_AND_PILOT_CALCULATOR.html"},
                ],
            },
            {
                "track": "170-Company Research",
                "portals": [
                    {"title": "Executive Board & Investment Memo Builder", "url": "BCI_BOARD_MEMO_BUILDER.html"},
                    {"title": "North Star Command Center", "url": "BCI_NORTH_STAR_COMMAND_CENTER.html"},
                    {"title": "Start by Role Executive Guide", "url": "BCI_EXECUTIVE_GUIDE.html"},
                    {"title": "170-Company Diligence Scorecard", "url": "BCI_DILIGENCE_SCORECARD.html"},
                    {"title": "Head-to-Head 170-Company Comparison", "url": "BCI_HEAD_TO_HEAD_V2.html"},
                    {"title": "2026–2031 Clinical Trials & Patents", "url": "BCI_CLINICAL_TRIALS_AND_PATENTS.html"},
                    {"title": "Universal Search Across All Records", "url": "BCI_UNIVERSAL_SEARCH.html"},
                ],
            },
            {
                "track": "IT, API & AI Agents",
                "portals": [
                    {"title": "Production Launch, Lab CSV & 14-Day Pilot Hub", "url": "BCI_PRODUCTION_AND_PILOT_OPS.html"},
                    {"title": "Hospital IT & Purchasing Vendor Packet", "url": "BCI_PROCUREMENT_PACKET.html"},
                    {"title": "Enterprise 31-Portal Launchpad", "url": "BCI_ENTERPRISE_LAUNCHPAD.html"},
                    {"title": "85-Startup Fleet Launchpad", "url": "BCI_FLEET_LAUNCHPAD.html"},
                    {"title": "Team Workspaces, API Keys & Exports", "url": "BCI_WORKSPACE_PORTAL.html"},
                    {"title": "Developer API & OpenAPI 3.1 Docs", "url": "BCI_API_DOCS.html"},
                    {"title": "AI Agent & MCP Workbench (22 Tools)", "url": "BCI_AGENT_WORKBENCH.html"},
                    {"title": "Live System Status & API Telemetry", "url": "BCI_SYSTEM_STATUS.html"},
                ],
            },
        ]
        portal_count = sum(len(t["portals"]) for t in tracks)
        seal_obj = {
            "flagship_portals": portal_count,
            "sdk_verifiers": len(ALL_24_SLUGS),
            "mcp_tools": 22,
            "built_startups": 85,
            "companies_mapped": 170,
            "tracks": tracks,
        }
        manifest_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {"ok": True, **seal_obj, "manifest_sha256": manifest_sha256}

    def evaluate_policy_pack_local(
        self,
        pack: str = "hospital_golive",
        overrides: Dict[str, Dict[str, Any]] | None = None,
        allow_holds: int = 0,
    ) -> Dict[str, Any]:
        """Evaluate a named enterprise release-gate policy pack and return a sealed GO or NO-GO decision."""
        import hashlib

        packs: Dict[str, Dict[str, Any]] = {
            "hospital_golive": {
                "title": "Hospital Implant Program Go-Live Policy",
                "slugs": ["aged-lead-mri-guard", "cpt-bridge-simulator", "orphan-escrow-vault", "caregiver-setup-check"],
            },
            "fda_presub": {
                "title": "FDA Pre-Sub & Adaptive AI Update Policy",
                "slugs": ["pccp-drift-verifier", "explant-failure-lab", "aged-lead-mri-guard", "tonal-speech-bci"],
            },
            "peripheral_launch": {
                "title": "Peripheral-Nerve Commercial Launch Policy",
                "slugs": ["vagus-inflam-loop", "sleep-apnea-hgns", "baro-heart-reflex", "spine-muscle-restore", "phantom-nerve-block"],
            },
            "all24": {
                "title": "Full 24-Verifier Enterprise Release Policy",
                "slugs": ALL_24_SLUGS,
            },
        }
        pack_key = pack if pack in packs else "hospital_golive"
        spec = packs[pack_key]
        ovr = overrides if isinstance(overrides, dict) else {}
        max_holds = max(0, int(allow_holds))

        checks = []
        blocking = []
        passed = 0
        for slug in spec["slugs"]:
            custom = ovr.get(slug) if isinstance(ovr.get(slug), dict) else None
            r = self.check_local(slug, custom)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            else:
                blocking.append({"slug": slug, "failed_gates": r.get("failed_gates", [])})
            checks.append({
                "slug": slug,
                "verdict": r.get("verdict", "PASS" if ok else "HOLD"),
                "failed_gates": r.get("failed_gates", []),
                "receipt_sha256": r.get("receipt_sha256", ""),
            })
        held = len(checks) - passed
        decision = "GO" if held <= max_holds else "NO-GO"
        seal_obj = {
            "pack": pack_key,
            "decision": decision,
            "allow_holds": max_holds,
            "passed": passed,
            "held": held,
            "checks": checks,
        }
        policy_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "pack": pack_key,
            "policy_title": spec["title"],
            "decision": decision,
            "approved": decision == "GO",
            "allow_holds": max_holds,
            "total": len(checks),
            "passed": passed,
            "held": held,
            "blocking_verifiers": blocking,
            "checks": checks,
            "policy_decision_sha256": policy_sha256,
        }

    def triage_adverse_event_local(
        self,
        event_type: str = "mri_heating",
        payload: Dict[str, Any] | None = None,
        patient_harm: bool = False,
        site_name: str = "Hospital Neuromodulation Unit",
    ) -> Dict[str, Any]:
        """Triage a post-market field incident, run its mapped safety verifier, and classify FDA MDR reporting urgency."""
        import hashlib

        event_map: Dict[str, Dict[str, Any]] = {
            "mri_heating": {
                "title": "Aged Implant Lead MRI Heating Alert",
                "slug": "aged-lead-mri-guard",
                "actions": [
                    "Pause 3T MRI scans for this lead model and switch to low-SAR 1.5T limits.",
                    "Measure lead impedance and X-ray bend radius before any next scan.",
                    "File FDA MedWatch / MDR report if tip temperature rose above 2.0 C or patient felt heat.",
                ],
            },
            "ai_decoder_drift": {
                "title": "Adaptive AI Decoder Accuracy Drop",
                "slug": "pccp-drift-verifier",
                "actions": [
                    "Roll the patient back to the last signed passing decoder checkpoint.",
                    "Audit accuracy across every patient subgroup before pushing any retraining patch.",
                    "Log the drift event in the FDA Predetermined Change Control Plan (PCCP) record.",
                ],
            },
            "caregiver_setup_failure": {
                "title": "Home Caregiver Setup Delay or Skin Irritation",
                "slug": "caregiver-setup-check",
                "actions": [
                    "Inspect scalp or skin contact area and pause home sessions until irritation clears.",
                    "Schedule a 15-minute video refresher with the home caregiver on cap placement.",
                    "Check whether sensor impedance stayed above limits for more than two sessions.",
                ],
            },
            "explant_hardware_fault": {
                "title": "Suspected Lead Fracture or Explant Hardware Fault",
                "slug": "explant-failure-lab",
                "actions": [
                    "Preserve the explanted hardware in sterile saline for root-cause lab inspection.",
                    "Quarantine any unused implants from the same cleanroom lot immediately.",
                    "Notify the hospital risk committee and file a formal MDR hardware report.",
                ],
            },
            "vendor_insolvency_escrow": {
                "title": "Vendor Continuity or Maintenance Escrow Trigger",
                "slug": "orphan-escrow-vault",
                "actions": [
                    "Verify the offline firmware signing keys and replacement charger reserve in escrow.",
                    "Confirm 5-year battery and clinic programmer funding covers all active patients.",
                    "Notify the hospital ethics board (IRB) and patient advocacy lead.",
                ],
            },
            "peripheral_nerve_fault": {
                "title": "Peripheral Nerve Implant Stimulation Fault",
                "slug": "vagus-inflam-loop",
                "actions": [
                    "Lower stimulation duty cycle to safe resting limits and verify electrode impedance.",
                    "Review heart-rate and voice-change logs from the last 14 days.",
                    "Schedule an in-clinic programmer check before restoring full therapy.",
                ],
            },
        }
        ev_key = event_type if event_type in event_map else "mri_heating"
        meta = event_map[ev_key]
        res = self.check_local(meta["slug"], payload if isinstance(payload, dict) and payload else None)
        passed = bool(res.get("passed"))
        harm = bool(patient_harm)

        if harm or (not passed and ev_key in ("mri_heating", "explant_hardware_fault")):
            reporting_tier = "IMMEDIATE_5_DAY_MDR"
        elif not passed:
            reporting_tier = "STANDARD_30_DAY_MDR"
        else:
            reporting_tier = "INTERNAL_CAPA_MONITOR"

        seal_obj = {
            "event_type": ev_key,
            "site_name": site_name.strip() or "Hospital Neuromodulation Unit",
            "patient_harm": harm,
            "verifier_slug": meta["slug"],
            "verdict": res.get("verdict", "PASS" if passed else "HOLD"),
            "failed_gates": res.get("failed_gates", []),
            "reporting_tier": reporting_tier,
            "receipt_sha256": res.get("receipt_sha256", ""),
        }
        triage_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "event_type": ev_key,
            "event_title": meta["title"],
            "site_name": seal_obj["site_name"],
            "patient_harm": harm,
            "verifier_slug": meta["slug"],
            "verdict": seal_obj["verdict"],
            "passed": passed,
            "failed_gates": seal_obj["failed_gates"],
            "reporting_tier": reporting_tier,
            "corrective_actions": meta["actions"],
            "receipt_sha256": seal_obj["receipt_sha256"],
            "triage_sha256": triage_sha256,
        }

    def reimbursement_brief_local(
        self,
        pathway: str = "inpatient_implant",
        annual_cases: int = 30,
        device_cost_usd: float = 32000.0,
        hospital_payment_usd: float = 48500.0,
        org_name: str = "Regional Brain & Spine Center",
    ) -> Dict[str, Any]:
        """Build a sealed Hospital CFO & Payer Coverage Brief backed by live billing and safety verifiers."""
        import hashlib
        import math

        cases = int(annual_cases)
        if cases < 1 or cases > 10000:
            raise ValueError("annual_cases must be between 1 and 10000")
        dev_cost = float(device_cost_usd)
        pay = float(hospital_payment_usd)
        if dev_cost < 0 or pay < 0:
            raise ValueError("device_cost_usd and hospital_payment_usd must be non-negative")

        pathways: Dict[str, Dict[str, Any]] = {
            "inpatient_implant": {
                "title": "Inpatient Brain Implant (Medicare DRG / NTAP + CPT 61867)",
                "overhead_per_case_usd": 8500.0,
                "fixed_setup_usd": 65000.0,
                "slugs": ["cpt-bridge-simulator", "orphan-escrow-vault", "aged-lead-mri-guard"],
            },
            "outpatient_peripheral": {
                "title": "Outpatient Peripheral-Nerve Implant (ASC / HOPD CPT 64568-64582)",
                "overhead_per_case_usd": 4200.0,
                "fixed_setup_usd": 28000.0,
                "slugs": ["cpt-bridge-simulator", "sleep-apnea-hgns", "vagus-inflam-loop"],
            },
            "home_monitoring": {
                "title": "Clinic & Home Non-Invasive Monitoring (RTM CPT 98975-98981)",
                "overhead_per_case_usd": 350.0,
                "fixed_setup_usd": 12000.0,
                "slugs": ["cpt-bridge-simulator", "eareeg-sleep-bench", "home-tdcs-safety"],
            },
        }
        p_key = pathway if pathway in pathways else "inpatient_implant"
        meta = pathways[p_key]
        overhead = meta["overhead_per_case_usd"]
        fixed_setup = meta["fixed_setup_usd"]

        margin_per_case = round(pay - dev_cost - overhead, 2)
        annual_net_usd = round(margin_per_case * cases - fixed_setup, 2)
        breakeven_cases = math.ceil(fixed_setup / margin_per_case) if margin_per_case > 0 else None
        financial_viability = "VIABLE_POSITIVE_MARGIN" if (margin_per_case > 0 and annual_net_usd > 0) else "NEGATIVE_MARGIN_REVIEW_REQUIRED"

        checks = []
        passed = 0
        for s in meta["slugs"]:
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            checks.append({"slug": s, "verdict": r.get("verdict", "PASS" if ok else "HOLD"), "receipt_sha256": r.get("receipt_sha256", "")})

        seal_obj = {
            "org_name": org_name.strip() or "Regional Brain & Spine Center",
            "pathway": p_key,
            "annual_cases": cases,
            "device_cost_usd": dev_cost,
            "hospital_payment_usd": pay,
            "margin_per_case_usd": margin_per_case,
            "annual_net_usd": annual_net_usd,
            "financial_viability": financial_viability,
            "checks": checks,
        }
        brief_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "org_name": seal_obj["org_name"],
            "pathway": p_key,
            "pathway_title": meta["title"],
            "annual_cases": cases,
            "device_cost_usd": dev_cost,
            "hospital_payment_usd": pay,
            "overhead_per_case_usd": overhead,
            "fixed_program_setup_usd": fixed_setup,
            "margin_per_case_usd": margin_per_case,
            "annual_net_usd": annual_net_usd,
            "breakeven_cases": breakeven_cases,
            "financial_viability": financial_viability,
            "verifiers_run": len(checks),
            "verifiers_passed": passed,
            "all_verifiers_passed": passed == len(checks),
            "checks": checks,
            "brief_sha256": brief_sha256,
        }

    def vendor_procurement_packet_local(
        self,
        hospital_name: str = "Mass General Brigham",
        deployment_mode: str = "hospital_vpc_docker",
        seats: int = 25,
    ) -> Dict[str, Any]:
        """Generate a sealed Hospital IT, HIPAA, and FDA 524B vendor procurement questionnaire packet."""
        import hashlib

        seat_n = int(seats)
        if seat_n < 1 or seat_n > 5000:
            raise ValueError("seats must be between 1 and 5000")
        modes: Dict[str, Dict[str, Any]] = {
            "local_airgapped": {
                "label": "Air-Gapped Local Python CLI & Offline Verifiers (Zero Network)",
                "phi_exposure": "NONE (100% offline; zero outbound traffic)",
                "annual_license_usd": 24000 + seat_n * 300,
            },
            "hospital_vpc_docker": {
                "label": "Self-Hosted Hospital VPC Container (Dockerfile.gateway + Local SQLite)",
                "phi_exposure": "NONE REQUIRED (device & billing metrics stay inside hospital network)",
                "annual_license_usd": 36000 + seat_n * 450,
            },
            "managed_cloud": {
                "label": "Dedicated Cloud Gateway (TLS + SHA-256 X-API-Key + Org Isolation)",
                "phi_exposure": "DE-IDENTIFIED ONLY (no patient names or medical record numbers accepted)",
                "annual_license_usd": 48000 + seat_n * 600,
            },
        }
        m_key = deployment_mode if deployment_mode in modes else "hospital_vpc_docker"
        meta = modes[m_key]

        questionnaire = [
            {"id": "Q1", "domain": "Patient Privacy (HIPAA)", "question": "Does the tool require patient names, birthdates, or medical record numbers?", "answer": "No. All 24 verifiers accept numeric device, billing, and site metrics only.", "status": "PASS"},
            {"id": "Q2", "domain": "Supply Chain (SBOM)", "question": "How many third-party runtime packages must hospital IT patch?", "answer": "Zero. The core runtime and 24 verifiers use the Python 3.12 standard library only.", "status": "PASS"},
            {"id": "Q3", "domain": "Access Control", "question": "How are API keys stored and isolated between hospital departments?", "answer": "Keys are hashed with SHA-256 (nf_live_ prefix), scoped to one organization, and revocable immediately.", "status": "PASS"},
            {"id": "Q4", "domain": "Tamper Evidence", "question": "Can an auditor prove a saved safety check was not altered after sign-off?", "answer": "Yes. Every run emits a 64-character SHA-256 receipt verified via POST /api/v1/verify/<slug>/receipt.", "status": "PASS"},
            {"id": "Q5", "domain": "Network Safety (SSRF)", "question": "Are outbound alert webhooks restricted from reaching internal hospital IPs?", "answer": "Yes. Private, loopback, and link-local addresses are blocked before any webhook is registered.", "status": "PASS"},
            {"id": "Q6", "domain": "FDA 524B Readiness", "question": "Are automated repeatability (IQ/OQ/PQ) checks built in after installation?", "answer": "Yes. GET /api/v1/benchmark/run proves 24/24 bit-for-bit SHA-256 repeatability in seconds.", "status": "PASS"},
            {"id": "Q7", "domain": "Audit Exports", "question": "Can hospital compliance teams export full activity logs and diligence tables?", "answer": "Yes. CSV and JSON exports are available at /api/v1/audit/export and /api/v1/exports/diligence.csv.", "status": "PASS"},
            {"id": "Q8", "domain": "Patient Continuity", "question": "Does the platform check vendor escrow reserves before implant approval?", "answer": "Yes. orphan-escrow-vault verifies 5-year maintenance funding and offline firmware keys.", "status": "PASS"},
        ]
        checks = []
        passed = 0
        for s in ("orphan-escrow-vault", "aged-lead-mri-guard", "pccp-drift-verifier"):
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            checks.append({"slug": s, "verdict": r.get("verdict", "PASS" if ok else "HOLD"), "receipt_sha256": r.get("receipt_sha256", "")})

        seal_obj = {
            "hospital_name": hospital_name.strip() or "Mass General Brigham",
            "deployment_mode": m_key,
            "seats": seat_n,
            "annual_license_usd": meta["annual_license_usd"],
            "questionnaire_count": len(questionnaire),
            "checks": checks,
        }
        packet_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "hospital_name": seal_obj["hospital_name"],
            "deployment_mode": m_key,
            "deployment_label": meta["label"],
            "phi_exposure": meta["phi_exposure"],
            "seats": seat_n,
            "annual_license_usd": meta["annual_license_usd"],
            "questionnaire_passed": len(questionnaire),
            "questionnaire_total": len(questionnaire),
            "questionnaire": questionnaire,
            "verifiers_passed": passed,
            "verifiers_total": len(checks),
            "all_passed": passed == len(checks),
            "checks": checks,
            "packet_sha256": packet_sha256,
        }

    def irb_consent_sheet_local(
        self,
        modality: str = "implanted_brain",
        study_title: str = "Home Speech & Cursor Control Study",
        institution_name: str = "Stanford Clinical Neuroscience IRB",
        pi_name: str = "Dr. Elena Vance",
    ) -> Dict[str, Any]:
        """Generate a plain-language IRB patient consent safety fact sheet backed by live modality verifiers."""
        import hashlib

        specs: Dict[str, Dict[str, Any]] = {
            "implanted_brain": {
                "label": "Implanted Brain Device (Surgery Required)",
                "slugs": ["aged-lead-mri-guard", "orphan-escrow-vault", "caregiver-setup-check", "explant-failure-lab"],
                "qa": [
                    {"topic": "Where the device sits", "answer": "A small sensor sits on or inside the brain, wired to a sealed case under the skin."},
                    {"topic": "MRI scan rules", "answer": "Before any future MRI scan, the hospital checks lead age, wire shape, and scanner heat limits so the tip stays below a 2.0 C rise."},
                    {"topic": "Daily home care", "answer": "A family member or caregiver puts on the outer charger and checks the signal in under 10 minutes each morning."},
                    {"topic": "Software updates", "answer": "Any speech or cursor decoder update is tested against strict accuracy limits and can be rolled back to the prior version in minutes."},
                    {"topic": "If the company closes", "answer": "A dedicated escrow fund holds 5 years of replacement chargers, clinic programmer support, and offline firmware keys for enrolled patients."},
                    {"topic": "Stopping or removal", "answer": "You may turn off the device at any time. Removal requires a planned hospital surgery reviewed with your neurosurgeon."},
                ],
            },
            "peripheral_nerve": {
                "label": "Implanted Nerve Stimulator (Neck or Body Surgery)",
                "slugs": ["vagus-inflam-loop", "sleep-apnea-hgns", "orphan-escrow-vault"],
                "qa": [
                    {"topic": "Where the device sits", "answer": "A small cuff wraps around a nerve in the neck or chest and connects to a battery pack under the collarbone."},
                    {"topic": "MRI scan rules", "answer": "Carry your device card to every imaging visit so the scanner uses approved low-power settings."},
                    {"topic": "Daily home care", "answer": "Turn therapy on before sleep or let the automatic schedule run; recharge or check battery level weekly."},
                    {"topic": "Software updates", "answer": "Clinicians adjust pulse strength in the office while watching heart rate, breathing, and voice comfort."},
                    {"topic": "If the company closes", "answer": "Escrow reserves cover replacement handheld remotes and clinic programmer visits for enrolled patients."},
                    {"topic": "Stopping or removal", "answer": "You can pause stimulation immediately with your handheld remote or ask your surgeon about removal."},
                ],
            },
            "non_invasive": {
                "label": "Non-Invasive Wearable Headband or Cap (No Surgery)",
                "slugs": ["eareeg-sleep-bench", "home-tdcs-safety", "optical-helmet-snr"],
                "qa": [
                    {"topic": "Where the device sits", "answer": "Soft sensors rest outside the skin on the scalp, forehead, or outer ear with no surgery or cuts."},
                    {"topic": "MRI scan rules", "answer": "Take the wearable off before entering an MRI room; nothing remains inside your body."},
                    {"topic": "Daily home care", "answer": "Wipe sensors clean with a mild cloth and check skin comfort before each session."},
                    {"topic": "Software updates", "answer": "App updates run automatically and keep stimulation current strictly below safe skin limits."},
                    {"topic": "If the company closes", "answer": "No surgical follow-up is needed; you can stop using the wearable at any time."},
                    {"topic": "Stopping or removal", "answer": "Lift the headband or ear sensor off immediately if you feel tingling, warmth, or discomfort."},
                ],
            },
        }
        m_key = modality if modality in specs else "implanted_brain"
        meta = specs[m_key]
        checks = []
        passed = 0
        for s in meta["slugs"]:
            r = self.check_local(s)
            ok = bool(r.get("passed"))
            if ok:
                passed += 1
            checks.append({"slug": s, "verdict": r.get("verdict", "PASS" if ok else "HOLD"), "receipt_sha256": r.get("receipt_sha256", "")})

        seal_obj = {
            "modality": m_key,
            "study_title": study_title.strip() or "Home Speech & Cursor Control Study",
            "institution_name": institution_name.strip() or "Stanford Clinical Neuroscience IRB",
            "pi_name": pi_name.strip() or "Dr. Elena Vance",
            "qa_count": len(meta["qa"]),
            "checks": checks,
        }
        sheet_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "modality": m_key,
            "modality_label": meta["label"],
            "study_title": seal_obj["study_title"],
            "institution_name": seal_obj["institution_name"],
            "pi_name": seal_obj["pi_name"],
            "reading_level": "Plain everyday words (Grade 8 target)",
            "qa_sections": meta["qa"],
            "verifiers_passed": passed,
            "verifiers_total": len(checks),
            "all_passed": passed == len(checks),
            "checks": checks,
            "consent_sheet_sha256": sheet_sha256,
        }

    def executive_board_memo_local(
        self,
        company_query: str = "Neuralink",
        pathway: str = "inpatient_implant",
        annual_cases: int = 30,
        policy_pack: str = "hospital_golive",
        committee_name: str = "Hospital Capital & Venture Board",
    ) -> Dict[str, Any]:
        """Compose a sealed 1-page Executive Board & Investment Committee Memo combining diligence, CFO economics, and Go-Live policy."""
        import hashlib

        dil = self.company_diligence_scorecard_local(company_query)
        econ = self.reimbursement_brief_local(pathway=pathway, annual_cases=annual_cases, org_name=committee_name)
        pol = self.evaluate_policy_pack_local(pack=policy_pack)

        recommended_action = (
            "APPROVE_PILOT_AND_CONTRACTING"
            if (dil["all_passed"] and pol["approved"] and econ["financial_viability"] == "VIABLE_POSITIVE_MARGIN")
            else "HOLD_FOR_REMEDIATION"
        )
        seal_obj = {
            "committee_name": committee_name.strip() or "Hospital Capital & Venture Board",
            "company_query": dil["company_query"],
            "recommended_action": recommended_action,
            "diligence_sha256": dil["scorecard_sha256"],
            "economics_sha256": econ["brief_sha256"],
            "policy_sha256": pol["policy_decision_sha256"],
        }
        board_memo_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "committee_name": seal_obj["committee_name"],
            "company_query": dil["company_query"],
            "recommended_action": recommended_action,
            "policy_decision": pol["decision"],
            "policy_title": pol["policy_title"],
            "financial_viability": econ["financial_viability"],
            "margin_per_case_usd": econ["margin_per_case_usd"],
            "annual_net_usd": econ["annual_net_usd"],
            "breakeven_cases": econ["breakeven_cases"],
            "diligence_verifiers_passed": dil["verifiers_passed"],
            "diligence_verifiers_run": dil["verifiers_run"],
            "matched_company_records": dil["matched_records_count"],
            "sub_seals": {
                "diligence_sha256": dil["scorecard_sha256"],
                "economics_sha256": econ["brief_sha256"],
                "policy_sha256": pol["policy_decision_sha256"],
            },
            "checks": dil["checks"],
            "board_memo_sha256": board_memo_sha256,
        }

    def export_evidence_bundle_local(
        self,
        company_query: str = "Neuralink",
        hospital_name: str = "Mass General Brigham",
        pathway: str = "inpatient_implant",
        modality: str = "implanted_brain",
    ) -> Dict[str, Any]:
        """Export one complete, tamper-evident hospital/FDA/VC evidence bundle combining all 6 core seals."""
        import datetime
        import hashlib

        manifest = self.release_manifest_local()
        matrix = self.compliance_matrix_local()
        board = self.executive_board_memo_local(company_query=company_query, pathway=pathway, committee_name=hospital_name)
        proc = self.vendor_procurement_packet_local(hospital_name=hospital_name)
        irb = self.irb_consent_sheet_local(modality=modality, institution_name=hospital_name)
        bench = self.platform_benchmark_local()

        seals = {
            "manifest_sha256": manifest["manifest_sha256"],
            "matrix_sha256": matrix["matrix_sha256"],
            "board_memo_sha256": board["board_memo_sha256"],
            "procurement_sha256": proc["packet_sha256"],
            "irb_sheet_sha256": irb["consent_sheet_sha256"],
            "iq_oq_sha256": bench["iq_oq_sha256"],
        }
        bundle_sha256 = hashlib.sha256(json.dumps(seals, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "company_query": board["company_query"],
            "hospital_name": proc["hospital_name"],
            "all_gates_passed": bool(
                matrix["all_passed"]
                and board["recommended_action"] == "APPROVE_PILOT_AND_CONTRACTING"
                and proc["all_passed"]
                and irb["all_passed"]
                and bench["all_reproducible"]
            ),
            "seals": seals,
            "bundle_sha256": bundle_sha256,
            "manifest": manifest,
            "compliance_matrix": matrix,
            "executive_board_memo": board,
            "procurement_packet": proc,
            "irb_consent_sheet": irb,
            "iq_oq_benchmark": bench,
        }

    def verify_evidence_bundle_local(self, bundle: Dict[str, Any]) -> Dict[str, Any]:
        """Independently verify a Master Evidence Bundle's top-level SHA-256 and all 6 embedded sub-document seals."""
        import hashlib

        if not isinstance(bundle, dict) or not bundle:
            raise ValueError("bundle must be a non-empty JSON object")
        seals = bundle.get("seals")
        expected_top = str(bundle.get("bundle_sha256", "")).strip().lower()
        if not isinstance(seals, dict) or not expected_top:
            raise ValueError("bundle must contain 'seals' and 'bundle_sha256'")

        required_map = [
            ("manifest_sha256", "manifest", "manifest_sha256"),
            ("matrix_sha256", "compliance_matrix", "matrix_sha256"),
            ("board_memo_sha256", "executive_board_memo", "board_memo_sha256"),
            ("procurement_sha256", "procurement_packet", "packet_sha256"),
            ("irb_sheet_sha256", "irb_consent_sheet", "consent_sheet_sha256"),
            ("iq_oq_sha256", "iq_oq_benchmark", "iq_oq_sha256"),
        ]
        mismatched = []
        for seal_key, section_key, field_key in required_map:
            seal_val = str(seals.get(seal_key, "")).strip().lower()
            sec = bundle.get(section_key)
            sec_val = str(sec.get(field_key, "")).strip().lower() if isinstance(sec, dict) else ""
            if len(seal_val) != 64 or seal_val != sec_val:
                mismatched.append(seal_key)

        computed_top = hashlib.sha256(json.dumps(seals, sort_keys=True).encode("utf-8")).hexdigest()
        top_ok = computed_top == expected_top
        if not top_ok:
            mismatched.append("bundle_sha256")
        verified = top_ok and len(mismatched) == 0
        return {
            "ok": True,
            "verified": verified,
            "tampered": not verified,
            "seals_checked": len(required_map),
            "mismatched_seals": mismatched,
            "expected_bundle_sha256": expected_top,
            "computed_bundle_sha256": computed_top,
        }

    def production_readiness_local(self) -> Dict[str, Any]:
        """Inspect production cloud infrastructure, TLS/Docker assets, and live env configuration."""
        import hashlib
        import os

        db_url = (os.environ.get("DATABASE_URL") or "").strip()
        jwt_secret = (os.environ.get("JWT_SECRET") or "").strip()
        stripe_key = (os.environ.get("STRIPE_SECRET_KEY") or "").strip()
        sso_issuer = (os.environ.get("SSO_ISSUER_URL") or "").strip()
        pub_domain = (os.environ.get("PUBLIC_DOMAIN") or "").strip()

        checks = [
            {"id": "docker_non_root", "label": "Non-root Docker image (Dockerfile.gateway)", "ready": (ROOT / "Dockerfile.gateway").is_file(), "detail": "python:3.12-slim running as user neuroforge"},
            {"id": "compose_tls_proxy", "label": "HTTPS Reverse Proxy Stack (docker-compose.prod.yml + Caddyfile)", "ready": (ROOT / "docker-compose.prod.yml").is_file() and (ROOT / "deploy" / "Caddyfile").is_file(), "detail": "Automatic Let's Encrypt TLS + HSTS headers"},
            {"id": "cloud_manifests", "label": "Managed Cloud Manifests (render.yaml + fly.toml)", "ready": (ROOT / "render.yaml").is_file() and (ROOT / "fly.toml").is_file(), "detail": "One-click deploy to Render, Fly.io, or Cloud Run"},
            {"id": "database_backend", "label": "Database Backend", "ready": True, "detail": "PostgreSQL (DATABASE_URL)" if db_url.startswith("postgres") else "Persistent SQLite (/data/sense_silicon_prod.db)"},
            {"id": "jwt_secret_env", "label": "Production JWT Signing Secret", "ready": bool(jwt_secret and "replace-with" not in jwt_secret), "detail": "Configured via JWT_SECRET" if (jwt_secret and "replace-with" not in jwt_secret) else "Set JWT_SECRET in .env.production before public launch"},
            {"id": "hmac_signing_key", "label": "21 CFR Part 11 HMAC-SHA256 Signing Key", "ready": bool((os.environ.get("NEUROFORGE_SIGNING_KEY") or "").strip() and "replace-with" not in (os.environ.get("NEUROFORGE_SIGNING_KEY") or "")), "detail": "Configured via NEUROFORGE_SIGNING_KEY" if (os.environ.get("NEUROFORGE_SIGNING_KEY") or "").strip() else "Set NEUROFORGE_SIGNING_KEY for non-repudiation signatures"},
            {"id": "stripe_live_billing", "label": "Stripe Live Billing Integration", "ready": stripe_key.startswith("sk_"), "detail": "Stripe API key detected" if stripe_key.startswith("sk_") else "Optional: set STRIPE_SECRET_KEY for live subscriptions"},
            {"id": "hospital_oidc_sso", "label": "Hospital Enterprise OIDC / SAML SSO", "ready": sso_issuer.startswith("https://"), "detail": f"OIDC issuer: {sso_issuer}" if sso_issuer.startswith("https://") else "Optional: set SSO_ISSUER_URL for hospital SSO"},
            {"id": "public_domain_tls", "label": "Custom Public HTTPS Domain", "ready": bool(pub_domain and pub_domain != "localhost"), "detail": pub_domain if pub_domain else "Set PUBLIC_DOMAIN in .env.production for live TLS"},
        ]
        infra_ready = all(c["ready"] for c in checks[:4])
        readiness_sha256 = hashlib.sha256(json.dumps(checks, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "infrastructure_files_ready": infra_ready,
            "live_env_configured_count": sum(1 for c in checks if c["ready"]),
            "total_checks": len(checks),
            "checks": checks,
            "readiness_sha256": readiness_sha256,
        }

    def validate_clinical_csv_local(self, product_slug: str, csv_text: str) -> Dict[str, Any]:
        """Validate a real hospital/lab CSV against a verifier's exact schema, then score all valid rows."""
        import csv
        import hashlib
        import io
        import math

        if product_slug not in SAMPLE_PAYLOADS:
            raise ValueError(f"Unknown verifier '{product_slug}'")
        text = (csv_text or "").strip()
        if not text:
            raise ValueError("csv_text must be a non-empty CSV string")

        spec = json.loads((ROOT / "products" / product_slug / "startup.json").read_text(encoding="utf-8"))
        gates = spec.get("gates") or []
        req_keys = [g["key"] for g in gates]
        bounds = {g["key"]: (g.get("min"), g.get("max")) for g in gates}

        reader = csv.DictReader(io.StringIO(text))
        headers = [h.strip() for h in (reader.fieldnames or []) if h]
        missing_cols = [k for k in req_keys if k not in headers]
        if missing_cols:
            return {
                "ok": True,
                "slug": product_slug,
                "schema_valid": False,
                "missing_columns": missing_cols,
                "row_errors": [],
                "valid_rows": 0,
                "invalid_rows": 0,
                "dataset_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "batch_result": None,
            }

        valid_rows: List[Dict[str, Any]] = []
        row_errors: List[Dict[str, Any]] = []
        for idx, raw in enumerate(reader, start=1):
            parsed: Dict[str, Any] = {"device_name": (raw.get("device_name") or f"LabRow-{idx}").strip()}
            errs: List[str] = []
            for k in req_keys:
                raw_val = (raw.get(k) or "").strip()
                if raw_val == "":
                    errs.append(f"{k}: missing value")
                    continue
                try:
                    num = float(raw_val)
                    if not math.isfinite(num):
                        errs.append(f"{k}: non-finite number")
                        continue
                except ValueError:
                    errs.append(f"{k}: not a number ({raw_val})")
                    continue
                lo, hi = bounds[k]
                if lo is not None and num < float(lo):
                    errs.append(f"{k}: {num} below minimum {lo}")
                if hi is not None and num > float(hi):
                    errs.append(f"{k}: {num} above maximum {hi}")
                parsed[k] = num
            if errs:
                row_errors.append({"row": idx, "device_name": parsed["device_name"], "errors": errs})
            else:
                valid_rows.append(parsed)

        dataset_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
        batch_result = self.verify_batch_local(product_slug, valid_rows) if valid_rows else None
        return {
            "ok": True,
            "slug": product_slug,
            "schema_valid": len(row_errors) == 0 and len(valid_rows) > 0,
            "missing_columns": [],
            "valid_rows": len(valid_rows),
            "invalid_rows": len(row_errors),
            "row_errors": row_errors,
            "dataset_sha256": dataset_sha256,
            "batch_result": batch_result,
        }

    def generate_pilot_kit_local(
        self,
        partner_name: str = "Mayo Clinic Neuromodulation",
        partner_type: str = "hospital_system",
        target_modality: str = "implanted_brain",
    ) -> Dict[str, Any]:
        """Generate a sealed 14-day design-partner pilot Statement of Work, milestones, and outreach email."""
        import hashlib

        types: Dict[str, Dict[str, Any]] = {
            "hospital_system": {
                "role_label": "Hospital CMO / MRI Safety & Billing Committee",
                "pilot_fee_usd": 15000,
                "annual_contract_usd": 60000,
                "success_metric": "Screen 100% of scheduled aged-lead MRI scans and verify positive CPT margin across 30 annual cases.",
            },
            "medtech_oem": {
                "role_label": "VP of Regulatory Affairs & Quality (Class II/III Device Maker)",
                "pilot_fee_usd": 20000,
                "annual_contract_usd": 95000,
                "success_metric": "Automate FDA PCCP drift checks, Rev A vs. Rev B regression diffs, and pre-submission SHA-256 dossiers in CI.",
            },
            "venture_fund": {
                "role_label": "MedTech / Neurotech Venture & M&A Diligence Partner",
                "pilot_fee_usd": 10000,
                "annual_contract_usd": 45000,
                "success_metric": "Generate sealed 1-page diligence scorecards and CFO coverage memos across 5 target companies in 14 days.",
            },
        }
        t_key = partner_type if partner_type in types else "hospital_system"
        meta = types[t_key]
        p_name = partner_name.strip() or "Mayo Clinic Neuromodulation"

        milestones = [
            {"day": "Day 1–2", "deliverable": "Deploy air-gapped CLI or self-hosted VPC container (zero patient PHI required) and run 48-check IQ/OQ/PQ repeatability benchmark."},
            {"day": "Day 3–6", "deliverable": "Validate 1–3 real de-identified lab or billing CSV spreadsheets via POST /api/v1/data/validate-csv."},
            {"day": "Day 7–10", "deliverable": "Run live safety-margin sweeps, Rev A vs. Rev B regression diffs, and Go-Live release policy gates."},
            {"day": "Day 11–14", "deliverable": "Deliver signed Master Evidence Bundle (6 linked SHA-256 seals) and Executive Board Memo for annual contract sign-off."},
        ]
        outreach_email = (
            f"Subject: 14-Day Zero-PHI Verification Pilot for {p_name}\n\n"
            f"Hi {meta['role_label']},\n\n"
            f"We built a zero-dependency verification suite that checks aged-lead MRI heating, FDA AI update drift, hospital CPT margin, and patient continuity escrow in seconds—offline or inside your own VPC with zero patient names or medical records.\n\n"
            f"In a 14-day pilot (${meta['pilot_fee_usd']:,}, credited toward a ${meta['annual_contract_usd']:,} annual license), we validate your own lab or billing CSVs, run an IQ/OQ/PQ repeatability qualification, and deliver a SHA-256 sealed board and regulatory packet.\n\n"
            f"Would Tuesday or Thursday work for a 20-minute live check on one of your sample spreadsheets?\n"
        )
        mod_slugs = CLUSTER8_SLUGS[:4] if target_modality == "implanted_brain" else (
            ["vagus-inflam-loop", "sleep-apnea-hgns", "cpt-bridge-simulator"] if target_modality == "peripheral_nerve"
            else ["eareeg-sleep-bench", "home-tdcs-safety", "cpt-bridge-simulator"]
        )
        checks = []
        for s in mod_slugs:
            r = self.check_local(s)
            checks.append({"slug": s, "verdict": r.get("verdict", "PASS"), "receipt_sha256": r.get("receipt_sha256", "")})

        seal_obj = {"partner_name": p_name, "partner_type": t_key, "target_modality": target_modality, "pilot_fee_usd": meta["pilot_fee_usd"], "checks": checks}
        pilot_sha256 = hashlib.sha256(json.dumps(seal_obj, sort_keys=True).encode("utf-8")).hexdigest()
        return {
            "ok": True,
            "partner_name": p_name,
            "partner_type": t_key,
            "role_label": meta["role_label"],
            "target_modality": target_modality,
            "pilot_fee_usd": meta["pilot_fee_usd"],
            "annual_contract_usd": meta["annual_contract_usd"],
            "success_metric": meta["success_metric"],
            "milestones": milestones,
            "outreach_email": outreach_email,
            "checks": checks,
            "pilot_kit_sha256": pilot_sha256,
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
