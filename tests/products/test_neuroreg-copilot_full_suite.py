"""Complete 6-Dimension QA, Security, Load & HCI Test Suite for NeuroReg Copilot.

Run directly:
    python tests/products/test_neuroreg-copilot_full_suite.py
"""
from __future__ import annotations

import concurrent.futures
import io
import json
import math
import random
import statistics
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

import importlib.util

_SERVER_PATH = FACTORY_ROOT / "products" / "neuroreg-copilot" / "server.py"
_SPEC = importlib.util.spec_from_file_location("neuroreg_copilot_server", _SERVER_PATH)
assert _SPEC and _SPEC.loader
neuroreg_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(neuroreg_server)

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

SAMPLE_OK_SBOM = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "metadata": {"component": {"name": "SpikeLink-1024-FW", "version": "2.4.1"}},
    "components": [
        {"name": "FreeRTOS-Kernel", "version": "11.1.0"},
        {"name": "mbedTLS", "version": "3.6.0"},
        {"name": "CMSIS-DSP", "version": "1.15.0"},
    ],
    "vulnerabilities": [],
}

SAMPLE_BAD_SBOM = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "metadata": {"component": {"name": "SpikeLink-1024-FW-old", "version": "1.9.0"}},
    "components": [
        {"name": "FreeRTOS-Kernel", "version": "11.1.0"},
        {"name": "mbedTLS", "version": "2.28.0"},
        {"name": "CMSIS-DSP", "version": "1.15.0"},
    ],
    "vulnerabilities": [],
}


def _http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    hdrs = {"Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    data = None
    if raw_bytes is not None:
        data = raw_bytes
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def _http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    headers: Dict[str, str] | None = None,
) -> Tuple[int, Dict[str, str], Any]:
    status, hdrs, raw = _http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, headers=headers)
    try:
        parsed = json.loads(raw.decode("utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"non_finite_{c}")))
    except Exception:
        parsed = raw.decode("utf-8", errors="replace")
    return status, hdrs, parsed


def _start_ephemeral_server(data_dir: Path):
    srv = neuroreg_server.build_server(host="127.0.0.1", port=0, data_dir=data_dir)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}"


def _issue_token(base_url: str, tenant_id: str = "qa_tenant_1") -> str:
    st, _, data = _http_json(
        base_url,
        "POST",
        "/api/auth/token",
        body={"tenant_id": tenant_id, "actor": "qa@neuroreg.test", "role": "founder"},
    )
    assert st == 201 and data.get("token"), f"Token issuance failed: {st} {data}"
    return str(data["token"])


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    checks = 0
    http_500s = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal checks
        if not cond:
            raise AssertionError(msg)
        checks += 1

    def track(st: int) -> int:
        nonlocal http_500s
        if st >= 500:
            http_500s += 1
        return st

    # GET / HTML
    st, hdrs, raw = _http_req(base_url, "GET", "/")
    html = raw.decode("utf-8")
    check(track(st) == 200, f"GET / expected 200, got {st}")
    check("NeuroReg" in html, "GET / missing NeuroReg title")
    for banned in ("in plain english", "zero background", "no jargon", "no cliches"):
        check(banned not in html.lower(), f"Forbidden meta-copy found: {banned}")

    # GET /api/healthz & /api/pricing
    st, _, data = _http_json(base_url, "GET", "/api/healthz")
    check(track(st) == 200 and data.get("status") == "ok" and data.get("product") == "neuroreg-copilot", f"healthz bad: {st} {data}")

    st, _, data = _http_json(base_url, "GET", "/api/pricing")
    check(track(st) == 200 and isinstance(data.get("tiers"), list) and len(data["tiers"]) >= 2, f"pricing bad: {st} {data}")

    # Unauthenticated calls must return 401
    for m, p in [
        ("POST", "/api/audit/bundle"),
        ("POST", "/api/audit/upload-sbom"),
        ("GET", "/api/audit/export.pdf"),
        ("GET", "/api/audit/export.zip"),
    ]:
        st, _, _ = _http_json(base_url, m, p, body={} if m == "POST" else None)
        check(track(st) == 401, f"Unauth {m} {p} expected 401, got {st}")

    tok = _issue_token(base_url, "qa_contract_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    # Exports before any run -> 404
    st, _, data = _http_json(base_url, "GET", "/api/audit/export.pdf", headers=auth)
    check(track(st) == 404 and data.get("error") == "no_audit_runs_to_export", f"export.pdf pre-run expected 404, got {st} {data}")
    st, _, data = _http_json(base_url, "GET", "/api/audit/export.zip", headers=auth)
    check(track(st) == 404 and data.get("error") == "no_audit_runs_to_export", f"export.zip pre-run expected 404, got {st} {data}")

    # Unknown route -> 404
    st, _, _ = _http_json(base_url, "GET", "/api/nonexistent", headers=auth)
    check(track(st) == 404, f"unknown route expected 404, got {st}")

    # POST /api/audit/bundle — safe default
    st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body={"device_name": "SpikeLink-1024"}, headers=auth)
    check(track(st) == 200 and data.get("ok") is True and data.get("all_passed") is True, f"bundle safe failed: {st} {data}")
    check(len(str(data.get("receipt_sha256", ""))) == 64, "bundle missing sha256")

    # POST /api/audit/bundle — domain fail cases
    for label, payload in [
        ("unpatched_cve", {"device_name": "D1", "critical_unpatched_cves": 2}),
        ("weak_cipher", {"device_name": "D2", "telemetry_cipher": "RC4"}),
        ("low_viability", {"device_name": "D3", "cytotoxicity_viability_pct": 55.0}),
        ("high_endotoxin", {"device_name": "D4", "endotoxin_eu_per_ml": 0.15}),
    ]:
        st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body=payload, headers=auth)
        check(track(st) == 200 and data.get("all_passed") is False, f"bundle fail case {label} failed open: {st} {data}")

    # POST /api/audit/bundle — malformed & non-dict & boundary/NaN/Inf/bool/negative -> MUST be 400
    bad_raw_payloads = [
        ("malformed_json", b"{not valid json"),
        ("list_json", b"[]"),
        ("int_json", b"123"),
        ("str_json", b'"hello"'),
        ("null_json", b"null"),
        ("bool_json", b"true"),
        ("nan_viability", b'{"cytotoxicity_viability_pct": NaN}'),
        ("inf_viability", b'{"cytotoxicity_viability_pct": Infinity}'),
        ("neginf_viability", b'{"cytotoxicity_viability_pct": -Infinity}'),
        ("nan_endotoxin", b'{"endotoxin_eu_per_ml": NaN}'),
        ("neginf_endotoxin", b'{"endotoxin_eu_per_ml": -Infinity}'),
        ("nan_cves", b'{"critical_unpatched_cves": NaN}'),
    ]
    for label, raw_b in bad_raw_payloads:
        st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", raw_bytes=raw_b, headers=auth)
        check(track(st) == 400, f"bundle {label} expected 400, got {st} {data}")

    bad_dict_payloads = [
        ("neg_cves", {"critical_unpatched_cves": -1}),
        ("bool_true_cves", {"critical_unpatched_cves": True}),
        ("bool_false_cves", {"critical_unpatched_cves": False}),
        ("float_cves", {"critical_unpatched_cves": 1.5}),
        ("str_cves", {"critical_unpatched_cves": "abc"}),
        ("none_cves", {"critical_unpatched_cves": None}),
        ("neg_viability", {"cytotoxicity_viability_pct": -5.0}),
        ("over100_viability", {"cytotoxicity_viability_pct": 105.0}),
        ("bool_viability", {"cytotoxicity_viability_pct": True}),
        ("str_viability", {"cytotoxicity_viability_pct": "high"}),
        ("none_viability", {"cytotoxicity_viability_pct": None}),
        ("neg_endotoxin", {"endotoxin_eu_per_ml": -0.01}),
        ("bool_endotoxin", {"endotoxin_eu_per_ml": False}),
        ("str_endotoxin", {"endotoxin_eu_per_ml": "low"}),
        ("none_endotoxin", {"endotoxin_eu_per_ml": None}),
        ("int_cipher", {"telemetry_cipher": 123}),
        ("empty_cipher", {"telemetry_cipher": "   "}),
        ("none_cipher", {"telemetry_cipher": None}),
        ("int_device", {"device_name": 42}),
        ("empty_device", {"device_name": "   "}),
    ]
    for label, payload in bad_dict_payloads:
        st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body=payload, headers=auth)
        check(track(st) == 400, f"bundle {label} expected 400, got {st} {data}")

    # POST /api/audit/upload-sbom — valid safe (dict & string)
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": SAMPLE_OK_SBOM, "filename": "ok.cdx.json"}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is True and data["sbom_analysis"]["component_count"] == 3, f"upload-sbom safe dict failed: {st} {data}")

    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": json.dumps(SAMPLE_OK_SBOM)}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is True, f"upload-sbom safe str failed: {st} {data}")

    # Version boundary: mbedTLS 3.0 (2-part version == (3,0,0)) must NOT false-positive
    sbom_v30 = {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [{"name": "mbedTLS", "version": "3.0"}], "vulnerabilities": []}
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": sbom_v30}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is True and data["sbom_analysis"]["critical_unpatched_cves"] == 0, f"mbedTLS 3.0 boundary failed: {st} {data}")

    # Vulnerable CycloneDX (mbedTLS 2.28.0)
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": SAMPLE_BAD_SBOM}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is False and data["sbom_analysis"]["critical_unpatched_cves"] == 1, f"upload-sbom vuln failed: {st} {data}")

    # SPDX 2.3 format
    spdx = {"spdxVersion": "SPDX-2.3", "name": "Cortex-SPDX", "packages": [{"name": "CMSIS-DSP", "versionInfo": "1.15.0"}]}
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": spdx}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is True and data["sbom_analysis"]["bom_format"] == "SPDX", f"SPDX failed: {st} {data}")

    # Listed unpatched vs resolved vulnerability
    sbom_unpatched = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "components": [{"name": "CMSIS-DSP", "version": "1.15.0"}],
        "vulnerabilities": [{"id": "CVE-2025-0001", "ratings": [{"severity": "critical"}], "analysis": {"state": "exploitable"}}],
    }
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": sbom_unpatched}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is False and data["sbom_analysis"]["critical_unpatched_cves"] == 1, f"listed vuln unpatched failed: {st} {data}")

    sbom_resolved = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "components": [{"name": "CMSIS-DSP", "version": "1.15.0"}],
        "vulnerabilities": [{"id": "CVE-2025-0001", "ratings": [{"severity": "critical"}], "analysis": {"state": "resolved"}}],
    }
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": sbom_resolved}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is True and data["sbom_analysis"]["critical_unpatched_cves"] == 0, f"listed vuln resolved failed: {st} {data}")

    # Empty components must HOLD (all_passed=False)
    sbom_empty = {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [], "vulnerabilities": []}
    st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": sbom_empty}, headers=auth)
    check(track(st) == 200 and data.get("all_passed") is False, f"empty SBOM failed open: {st} {data}")

    # Invalid SBOMs -> MUST be 400, NEVER 500
    for label, raw_b in [("list_body", b"[]"), ("null_body", b"null"), ("bad_json", b"{bad")]:
        st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", raw_bytes=raw_b, headers=auth)
        check(track(st) == 400, f"upload-sbom {label} expected 400, got {st} {data}")

    invalid_sboms = [
        ("missing_sbom", {}),
        ("not_cdx_spdx", {"sbom_json": {"hello": "world"}}),
        ("bool_bomFormat", {"sbom_json": {"bomFormat": True, "components": []}}),
        ("str_components", {"sbom_json": {"bomFormat": "CycloneDX", "components": "not-a-list"}}),
        ("non_dict_comp", {"sbom_json": {"bomFormat": "CycloneDX", "components": [123, None]}}),
        ("str_vulns", {"sbom_json": {"bomFormat": "CycloneDX", "components": [], "vulnerabilities": "bad"}}),
        ("non_dict_vuln", {"sbom_json": {"bomFormat": "CycloneDX", "components": [], "vulnerabilities": ["CVE-1"]}}),
        ("bad_ratings", {"sbom_json": {"bomFormat": "CycloneDX", "components": [], "vulnerabilities": [{"ratings": "high"}]}}),
        ("bad_analysis", {"sbom_json": {"bomFormat": "CycloneDX", "components": [], "vulnerabilities": [{"severity": "high", "analysis": "resolved"}]}}),
        ("bad_metadata", {"sbom_json": {"bomFormat": "CycloneDX", "metadata": "not-a-dict", "components": []}}),
        ("nan_in_sbom_str", {"sbom_json": '{"bomFormat":"CycloneDX","components":[{"name":"a","version":NaN}]}'}),
        ("bad_cipher_type", {"sbom_json": SAMPLE_OK_SBOM, "telemetry_cipher": 999}),
    ]
    for label, payload in invalid_sboms:
        st, _, data = _http_json(base_url, "POST", "/api/audit/upload-sbom", body=payload, headers=auth)
        check(track(st) == 400, f"upload-sbom {label} expected 400, got {st} {data}")

    # Export filename sanitization & header injection defense
    evil_name = '../../evil"\r\nX-Injected: pwn'
    st, _, data = _http_json(
        base_url,
        "POST",
        "/api/audit/upload-sbom",
        body={"sbom_json": SAMPLE_OK_SBOM, "device_name": evil_name},
        headers=auth,
    )
    check(track(st) == 200, f"upload-sbom evil_name expected 200, got {st} {data}")

    st, hdrs, pdf_bytes = _http_req(base_url, "GET", "/api/audit/export.pdf", headers=auth)
    check(track(st) == 200 and pdf_bytes.startswith(b"%PDF"), f"export.pdf failed: {st}")
    cd = hdrs.get("Content-Disposition", "")
    check(".." not in cd and "/" not in cd and "\\" not in cd and "\r" not in cd and "\n" not in cd, f"Unsanitized PDF Content-Disposition: {cd!r}")
    check("X-Injected" not in hdrs, "Header injection occurred in PDF export")

    st, hdrs, zip_bytes = _http_req(base_url, "GET", "/api/audit/export.zip", headers=auth)
    check(track(st) == 200, f"export.zip failed: {st}")
    cd = hdrs.get("Content-Disposition", "")
    check(".." not in cd and "/" not in cd and "\\" not in cd and "\r" not in cd and "\n" not in cd, f"Unsanitized ZIP Content-Disposition: {cd!r}")
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = set(zf.namelist())
        check("audit_result.json" in names and any(n.endswith(".pdf") for n in names), f"ZIP missing expected entries: {names}")

    check(http_500s == 0, f"Encountered {http_500s} HTTP 500 errors in backend tests")
    return {"passed": checks, "http_500s": http_500s}


# =============================================================================
# 2. PROPERTY-BASED FUZZING (80 deterministic seeded cases)
# =============================================================================
def run_property_fuzz_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(20261224)
    tok = _issue_token(base_url, "qa_fuzz_tenant")
    auth = {"Authorization": f"Bearer {tok}"}
    cases = 0
    http_500s = 0

    ciphers = ["AES-256-GCM", "CHACHA20-POLY1305", "AES-128-GCM", "RC4", "DES", "NONE"]
    allowed_ciphers = {"AES-256-GCM", "CHACHA20-POLY1305", "AES-128-GCM"}

    # 40 randomized /api/audit/bundle cases
    for i in range(40):
        cases += 1
        mode = rng.choice(["valid_safe", "valid_mixed", "invalid_numeric", "invalid_type"])
        if mode == "valid_safe":
            cves = 0
            cipher = rng.choice(list(allowed_ciphers))
            viab = round(rng.uniform(70.0, 100.0), 2)
            endo = round(rng.uniform(0.0, 0.06), 4)
            payload = {
                "device_name": f"Implant-{i}",
                "telemetry_cipher": cipher,
                "critical_unpatched_cves": cves,
                "cytotoxicity_viability_pct": viab,
                "endotoxin_eu_per_ml": endo,
            }
            st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body=payload, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 200 and data.get("all_passed") is True, f"Fuzz safe case {i} failed: {payload} -> {st} {data}"
        elif mode == "valid_mixed":
            cves = rng.choice([0, 0, 1, 3, 7])
            cipher = rng.choice(ciphers)
            viab = round(rng.uniform(0.0, 100.0), 2)
            endo = round(rng.uniform(0.0, 0.25), 4)
            payload = {
                "device_name": f"Implant-{i}",
                "telemetry_cipher": cipher,
                "critical_unpatched_cves": cves,
                "cytotoxicity_viability_pct": viab,
                "endotoxin_eu_per_ml": endo,
            }
            expected_pass = (cves == 0) and (cipher in allowed_ciphers) and (viab >= 70.0) and (endo <= 0.06)
            st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body=payload, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 200, f"Fuzz mixed {i} unexpected status {st}: {data}"
            assert data.get("all_passed") is expected_pass, f"Fuzz mixed {i} invariant violation: {payload} expected={expected_pass} got={data.get('all_passed')}"
        elif mode == "invalid_numeric":
            bad_choice = rng.choice([
                b'{"cytotoxicity_viability_pct": NaN}',
                b'{"cytotoxicity_viability_pct": Infinity}',
                b'{"cytotoxicity_viability_pct": -12.5}',
                b'{"cytotoxicity_viability_pct": 120.0}',
                b'{"endotoxin_eu_per_ml": NaN}',
                b'{"endotoxin_eu_per_ml": -0.5}',
                b'{"critical_unpatched_cves": -2}',
                b'{"critical_unpatched_cves": 2.5}',
            ])
            st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", raw_bytes=bad_choice, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid_numeric {i} failed open: {bad_choice!r} -> {st} {data}"
        else:
            bad_payload = rng.choice([
                {"critical_unpatched_cves": True},
                {"cytotoxicity_viability_pct": False},
                {"endotoxin_eu_per_ml": "0.01x"},
                {"telemetry_cipher": None},
                {"device_name": ["bad"]},
            ])
            st, _, data = _http_json(base_url, "POST", "/api/audit/bundle", body=bad_payload, headers=auth)
            if st >= 500:
                http_500s += 1
            assert st == 400, f"Fuzz invalid_type {i} failed open: {bad_payload} -> {st} {data}"

    # 40 randomized /api/audit/upload-sbom cases
    pkg_pool = [
        ("mbedTLS", (3, 0, 0)),
        ("OpenSSL", (3, 0, 0)),
        ("FreeRTOS-Kernel", (10, 4, 3)),
        ("Zephyr", (3, 4, 0)),
        ("lwIP", (2, 2, 0)),
        ("wolfSSL", (5, 6, 0)),
        ("CMSIS-DSP", None),
    ]
    for i in range(40):
        cases += 1
        n_comps = rng.randint(0, 5)
        comps = []
        expect_fw_vuln = False
        for _ in range(n_comps):
            name, fixed = rng.choice(pkg_pool)
            if fixed and rng.random() < 0.4:
                ver = f"{max(0, fixed[0] - 1)}.{rng.randint(0, 9)}.{rng.randint(0, 9)}"
                expect_fw_vuln = True
            elif fixed:
                ver = f"{fixed[0] + rng.randint(0, 2)}.{fixed[1]}.{fixed[2]}"
            else:
                ver = f"{rng.randint(1, 5)}.{rng.randint(0, 9)}.0"
            comps.append({"name": name, "version": ver})

        vulns = []
        expect_listed_vuln = False
        if rng.random() < 0.4:
            sev = rng.choice(["critical", "high", "medium", "low"])
            state = rng.choice(["exploitable", "in_triage", "resolved", "not_affected"])
            vulns.append({"id": f"CVE-2025-{1000 + i}", "severity": sev, "analysis": {"state": state}})
            if sev in ("critical", "high") and state not in ("resolved", "not_affected"):
                expect_listed_vuln = True

        cipher = rng.choice(ciphers)
        sbom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": comps, "vulnerabilities": vulns}
        st, _, data = _http_json(
            base_url,
            "POST",
            "/api/audit/upload-sbom",
            body={"sbom_json": sbom, "telemetry_cipher": cipher, "device_name": f"FuzzDev-{i}"},
            headers=auth,
        )
        if st >= 500:
            http_500s += 1
        assert st == 200, f"Fuzz SBOM {i} unexpected status {st}: {data}"
        sa = data["sbom_analysis"]
        assert sa["critical_unpatched_cves"] >= len(sa["detected_firmware_cves"]) >= 0
        assert sa["vulnerability_count"] >= len(sa["detected_firmware_cves"])
        should_pass = (n_comps > 0) and (not expect_fw_vuln) and (not expect_listed_vuln) and (cipher in allowed_ciphers)
        assert data["all_passed"] is should_pass, (
            f"Fuzz SBOM {i} invariant mismatch: comps={comps} vulns={vulns} cipher={cipher} "
            f"expected={should_pass} got={data['all_passed']}"
        )

    assert http_500s == 0, f"Fuzzing hit {http_500s} HTTP 500s"
    return {"cases": cases, "http_500s": http_500s}


# =============================================================================
# 3. MUTATION TESTING (>= 5 targeted mutants, assert 100% kill score)
# =============================================================================
def _run_gate_oracle(store) -> None:
    claims = {"tenant_id": "mut_tenant", "sub": "mut_actor"}
    # Oracle 1: old mbedTLS must be caught
    st, res = neuroreg_server._handle_api("POST", "/api/audit/upload-sbom", {"sbom_json": SAMPLE_BAD_SBOM}, claims, store)
    assert st == 200 and res["all_passed"] is False and res["sbom_analysis"]["critical_unpatched_cves"] >= 1, "Oracle 1 failed: missed old mbedTLS"

    # Oracle 2: clean SBOM must pass
    st, res = neuroreg_server._handle_api("POST", "/api/audit/upload-sbom", {"sbom_json": SAMPLE_OK_SBOM}, claims, store)
    assert st == 200 and res["all_passed"] is True and res["sbom_analysis"]["critical_unpatched_cves"] == 0, "Oracle 2 failed: false positive on clean SBOM"

    # Oracle 3: empty SBOM must fail closed
    empty_sbom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "components": [], "vulnerabilities": []}
    st, res = neuroreg_server._handle_api("POST", "/api/audit/upload-sbom", {"sbom_json": empty_sbom}, claims, store)
    assert st == 200 and res["all_passed"] is False, "Oracle 3 failed: empty SBOM failed open"

    # Oracle 4: NaN cytotoxicity must be rejected with 400
    st, res = neuroreg_server._handle_api("POST", "/api/audit/bundle", {"cytotoxicity_viability_pct": float("nan")}, claims, store)
    assert st == 400, f"Oracle 4 failed: NaN viability accepted ({st})"

    # Oracle 5: negative CVE count must be rejected with 400
    st, res = neuroreg_server._handle_api("POST", "/api/audit/bundle", {"critical_unpatched_cves": -3}, claims, store)
    assert st == 400, f"Oracle 5 failed: negative CVE count accepted ({st})"


def run_mutation_tests(data_dir: Path) -> Dict[str, Any]:
    from packages.bci_storage import SQLiteProjectStore

    store = SQLiteProjectStore(db_path=data_dir / "mutation.sqlite3")
    try:
        # Baseline must pass
        _run_gate_oracle(store)

        mutants = []

        # Mutant 1: Invert version comparison (< -> >) in _scan_sbom_components
        def m1_scan(components):
            detected = []
            for c in components:
                cname = str(c.get("name") or "").strip().lower()
                cver = str(c.get("version") or c.get("versionInfo") or "0.0.0").strip()
                vt = neuroreg_server._ver_tuple(cver)
                for adv in neuroreg_server._FIRMWARE_CVE_DB:
                    if adv["pkg"] in cname and vt > adv["fixed_in"]:
                        detected.append({"component": c.get("name"), "version": cver, "cve_id": adv["cve"], "severity": adv["severity"], "source": "mut", "remediation": adv["remediation"]})
            return detected

        mutants.append(("M1_invert_version_gate", "_scan_sbom_components", m1_scan))

        # Mutant 2: Disable firmware CVE scan (always returns empty)
        mutants.append(("M2_disable_firmware_scan", "_scan_sbom_components", lambda comps: []))

        # Mutant 3: Bypass finite float check (allow NaN fail-open)
        orig_parse_float = getattr(neuroreg_server, "_parse_bounded_float", None)
        if orig_parse_float is not None:
            mutants.append((
                "M3_nan_fail_open",
                "_parse_bounded_float",
                lambda val, name, default, lo, hi=None: float(default if val is None else val),
            ))

        # Mutant 4: Bypass non-negative int check (allow negative CVE count fail-open)
        orig_parse_int = getattr(neuroreg_server, "_parse_nonneg_int", None)
        if orig_parse_int is not None:
            mutants.append((
                "M4_negative_cve_fail_open",
                "_parse_nonneg_int",
                lambda val, name, default: int(default if val is None else val),
            ))

        # Mutant 5: Empty SBOM returns component_count=1 so empty SBOM fails open
        orig_parse_sbom = neuroreg_server._parse_sbom

        def m5_empty_sbom_pass(sbom_raw):
            res = orig_parse_sbom(sbom_raw)
            if res["component_count"] == 0:
                res["component_count"] = 1
            return res

        mutants.append(("M5_empty_sbom_fail_open", "_parse_sbom", m5_empty_sbom_pass))

        killed = 0
        details = []
        for mname, attr, replacement in mutants:
            orig = getattr(neuroreg_server, attr)
            setattr(neuroreg_server, attr, replacement)
            try:
                _run_gate_oracle(store)
                details.append((mname, "SURVIVED"))
            except AssertionError:
                killed += 1
                details.append((mname, "KILLED"))
            finally:
                setattr(neuroreg_server, attr, orig)

        total = len(mutants)
        score = (killed / total) * 100.0 if total else 0.0
        assert total >= 5 and killed == total, f"Mutation kill score {killed}/{total} ({score:.1f}%) < 100%: {details}"
        return {"killed": killed, "total": total, "score_pct": score, "details": details}
    finally:
        store.close()


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 concurrent requests)
# =============================================================================
def run_load_tests(base_url: str) -> Dict[str, Any]:
    tok = _issue_token(base_url, "qa_load_tenant")
    auth = {"Authorization": f"Bearer {tok}"}

    # Seed one run so export.pdf is always 200
    st, _, _ = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": SAMPLE_OK_SBOM}, headers=auth)
    assert st == 200

    latencies_ms: List[float] = []
    errors: List[str] = []

    def worker(i: int) -> None:
        t0 = time.perf_counter()
        try:
            kind = i % 4
            if kind == 0:
                st, _, _ = _http_req(base_url, "GET", "/api/healthz")
            elif kind == 1:
                st, _, _ = _http_json(base_url, "POST", "/api/audit/bundle", body={"device_name": f"Load-{i}"}, headers=auth)
            elif kind == 2:
                st, _, _ = _http_json(base_url, "POST", "/api/audit/upload-sbom", body={"sbom_json": SAMPLE_OK_SBOM, "device_name": f"LoadSBOM-{i}"}, headers=auth)
            else:
                st, _, _ = _http_req(base_url, "GET", "/api/audit/export.pdf", headers=auth)
            dt = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt)
            if st != 200:
                errors.append(f"req {i} kind={kind} status={st}")
        except Exception as exc:
            errors.append(f"req {i} exc={exc}")

    t_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        futs = [ex.submit(worker, i) for i in range(60)]
        for f in futs:
            f.result()
    elapsed = time.perf_counter() - t_start

    latencies_ms.sort()
    p50 = statistics.median(latencies_ms) if latencies_ms else 0.0
    p95 = latencies_ms[min(len(latencies_ms) - 1, int(math.ceil(0.95 * len(latencies_ms))) - 1)] if latencies_ms else 0.0
    rps = 60.0 / elapsed if elapsed > 0 else 0.0
    err_rate = (len(errors) / 60.0) * 100.0

    assert len(errors) == 0, f"Load test had {len(errors)} errors: {errors[:5]}"
    return {"requests": 60, "error_rate_pct": err_rate, "p50_ms": round(p50, 1), "p95_ms": round(p95, 1), "rps": round(rps, 1)}


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI TESTING VIA PLAYWRIGHT (Desktop 1440 + Mobile 390)
# =============================================================================
def run_playwright_e2e_hci_tests(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    summary: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, width, height in viewports:
                ctx = browser.new_context(viewport={"width": width, "height": height}, accept_downloads=True)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function(
                    "() => document.getElementById('auth-status').textContent.includes('demo space') && !document.getElementById('auth-status').textContent.includes('Connecting')",
                    timeout=10000,
                )

                # 1. Zero horizontal overflow on initial load
                ov_init = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov_init["sw"] <= ov_init["iw"] + 2, f"[{vp_name}] Initial overflow: {ov_init}"

                # 2. Accessibility & HCI audit
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main');
                    const h1s = document.querySelectorAll('h1');
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    let skipped = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skipped = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const badSvgs = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const btns = ['#runBtn', '#rc-ex-safe', '#rc-ex-fail', '#pdfBtn', '#zipBtn', '[data-sd-theme-toggle]', '[data-sd-jargon]', '[data-sd-print]'];
                    const smallBtns = [];
                    for (const sel of btns) {
                        const el = document.querySelector(sel);
                        if (!el) { smallBtns.push(sel + ':missing'); continue; }
                        const r = el.getBoundingClientRect();
                        if (r.height < 36) smallBtns.push(sel + ':' + Math.round(r.height) + 'px');
                    }
                    return {mains: mains.length, h1s: h1s.length, skipped, svgCount: svgs.length, badSvgs, smallBtns};
                }""")
                assert hci["mains"] == 1, f"[{vp_name}] Expected 1 <main>, got {hci}"
                assert hci["h1s"] == 1, f"[{vp_name}] Expected 1 <h1>, got {hci}"
                assert not hci["skipped"], f"[{vp_name}] Skipped heading level: {hci}"
                assert hci["badSvgs"] == 0, f"[{vp_name}] SVGs missing aria-label: {hci}"
                assert len(hci["smallBtns"]) == 0, f"[{vp_name}] Tap targets < 36px: {hci['smallBtns']}"

                # 3. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_tag = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                assert focused_tag in ("A", "BUTTON", "INPUT", "SUMMARY", "SELECT", "TEXTAREA"), f"[{vp_name}] Tab did not focus interactive element: {focused_tag}"

                # 4. Run SBOM check with vulnerable preset (sample-bad)
                page.locator('input[name="src"][value="sample-bad"]').check()
                page.click("#runBtn")
                page.wait_for_function("() => document.getElementById('resultBody').textContent.includes('CVE-2023-45199')", timeout=10000)
                assert not page.locator("#pdfBtn").is_disabled(), f"[{vp_name}] pdfBtn still disabled after check"
                assert not page.locator("#zipBtn").is_disabled(), f"[{vp_name}] zipBtn still disabled after check"

                # Check zero overflow AFTER result + receipt SHA-256 + ledger render
                ov_after = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                assert ov_after["sw"] <= ov_after["iw"] + 2, f"[{vp_name}] Post-check overflow: {ov_after}"

                # 5. Interactive Parts Ledger: edit held mbedTLS line -> recheck -> verify cleared
                held_input = page.locator('.line[data-state="held"] input[type="text"]').first
                held_input.fill("3.6.0")
                assert not page.locator("#recheckBtn").is_disabled(), f"[{vp_name}] recheckBtn not enabled after edit"
                page.click("#recheckBtn")
                page.wait_for_function("() => !document.getElementById('compare').hidden", timeout=10000)
                compare_txt = page.locator("#compare").inner_text()
                assert "1" in compare_txt and "0" in compare_txt, f"[{vp_name}] compare summary unexpected: {compare_txt}"

                # 6. FDA 524B Simulator presets & slider redraw
                page.click("#rc-ex-fail")
                assert "RTA HOLD" in page.locator("#rc-pill").inner_text()
                assert "65 DAYS" in page.locator("#rc-svg").inner_html()
                page.click("#rc-ex-safe")
                assert "524B READY" in page.locator("#rc-pill").inner_text()
                assert "21 DAYS" in page.locator("#rc-svg").inner_html()
                page.locator("#rc-sl").fill("45")
                page.locator("#rc-sl").dispatch_event("input")
                assert "SLA BREACH" in page.locator("#rc-pill").inner_text()

                # 7. Theme toggle, jargon toggle, print button, PDF download
                t_before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                t_after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                assert t_before != t_after, f"[{vp_name}] Theme toggle did not change data-theme"
                page.click("[data-sd-theme-toggle]")

                page.click("[data-sd-jargon]")
                assert page.evaluate("() => document.body.getAttribute('data-jargon')") == "tech"
                page.click("[data-sd-jargon]")

                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("[data-sd-print]")
                assert page.evaluate("() => window.__printed === true"), f"[{vp_name}] Print button did not invoke window.print"

                with page.expect_download(timeout=10000) as dl_info:
                    page.click("#pdfBtn")
                dl = dl_info.value
                assert dl.suggested_filename.endswith(".pdf"), f"[{vp_name}] Unexpected PDF filename: {dl.suggested_filename}"

                assert len(console_errors) == 0, f"[{vp_name}] Console errors: {console_errors}"
                assert len(page_errors) == 0, f"[{vp_name}] Page errors: {page_errors}"

                summary[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "overflow_init": ov_init,
                    "overflow_after": ov_after,
                    "hci": hci,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                }
                ctx.close()
        finally:
            browser.close()
    return summary


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="neuroreg_qa_") as tmp:
        data_dir = Path(tmp)
        srv, base_url = _start_ephemeral_server(data_dir)
        try:
            print("=== [1/6] Backend API & Contract Tests ===")
            r1 = run_backend_contract_tests(base_url)
            print(f"PASS: {r1['passed']} assertions, {r1['http_500s']} HTTP 500s")

            print("=== [2/6] Property-Based Fuzzing ===")
            r2 = run_property_fuzz_tests(base_url)
            print(f"PASS: {r2['cases']} randomized cases, {r2['http_500s']} HTTP 500s")

            print("=== [3/6] Mutation Testing ===")
            r3 = run_mutation_tests(data_dir)
            print(f"PASS: {r3['killed']}/{r3['total']} mutants killed ({r3['score_pct']:.1f}%) -> {r3['details']}")

            print("=== [4/6] Load & Concurrency Testing ===")
            r4 = run_load_tests(base_url)
            print(f"PASS: {r4['requests']} concurrent reqs, {r4['error_rate_pct']:.1f}% err, p50={r4['p50_ms']}ms, p95={r4['p95_ms']}ms, {r4['rps']} req/s")

            print("=== [5&6/6] Frontend E2E + UX/HCI (Playwright Desktop 1440 + Mobile 390) ===")
            r5 = run_playwright_e2e_hci_tests(base_url)
            for vp, info in r5.items():
                print(f"PASS [{vp} {info['viewport']}]: overflow_init={info['overflow_init']}, overflow_after={info['overflow_after']}, console_err={info['console_errors']}, page_err={info['page_errors']}")

            print("\nALL 6 DIMENSIONS PASSED 100%.")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
