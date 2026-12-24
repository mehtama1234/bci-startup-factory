"""Comprehensive 6-Dimension QA, Security, Mutation, Load & HCI Test Suite for NeuroDecoder Cloud.

Run directly:
    python tests/products/test_neurodecoder-cloud_full_suite.py

Dimensions:
  1. Backend API & Contract Tests (all GET/POST routes + adversarial boundary inputs, 0 HTTP 500s)
  2. Property-Based Testing (70 deterministic seeded fuzz cases checking domain gate invariants)
  3. Mutation Testing (6 targeted gate/threshold/negation/NaN/negative mutants, 100% kill target)
  4. Load & Concurrency Testing (60 concurrent requests via ThreadPoolExecutor, p50/p95 + req/s)
  5. Frontend E2E Testing via Playwright at Desktop (1440x900) and Mobile (390x844)
  6. UX / HCI & Accessibility Checks (overflow, landmarks, headings, aria-labels, tap targets, Tab focus)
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

SERVER_PATH = FACTORY_ROOT / "products" / "neurodecoder-cloud" / "server.py"
spec = importlib.util.spec_from_file_location("neurodecoder_cloud_server", SERVER_PATH)
assert spec and spec.loader
nd_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nd_server)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_req(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    token: str | None = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], bytes]:
    headers: Dict[str, str] = {}
    data: bytes | None = None
    if raw_bytes is not None:
        data = raw_bytes
        headers["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body, allow_nan=True).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=timeout) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, hdrs, resp.read()
    except urllib.error.HTTPError as exc:
        hdrs = {k.lower(): v for k, v in exc.headers.items()}
        return exc.code, hdrs, exc.read()


def http_json(
    base_url: str,
    method: str,
    path: str,
    body: Any = None,
    raw_bytes: bytes | None = None,
    token: str | None = None,
) -> Tuple[int, Dict[str, Any]]:
    status, _hdrs, raw = http_req(base_url, method, path, body=body, raw_bytes=raw_bytes, token=token)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except Exception:
        parsed = {"_raw": raw.decode("utf-8", errors="replace")}
    return status, parsed


def make_csv(rows: List[Tuple[str, Any, Any, Any, Any]]) -> str:
    lines = ["trial_id,latency_ms,target_hit,bitrate_bps,wer_pct"]
    for tid, lat, hit, bps, wer in rows:
        lines.append(f"{tid},{lat},{hit},{bps},{wer}")
    return "\n".join(lines)


def sample_passing_csv(n: int = 20) -> str:
    rows = []
    for i in range(1, n + 1):
        hit = "false" if i == 19 else "true"
        lat = 26.1 if i == 20 else round(14.5 + (i % 7) * 1.1, 1)
        bps = round(4.8 + (i % 4) * 0.3, 2)
        wer = round(9.8 + (i % 5) * 0.6, 1)
        rows.append((f"TR-{i:02d}", lat, hit, bps, wer))
    return make_csv(rows)


def sample_failing_csv(n: int = 20) -> str:
    rows = []
    for i in range(1, n + 1):
        hit = "false" if (i % 4 == 0 or i in (7, 13)) else "true"
        lat = round(26.0 + (i % 9) * 3.2, 1)
        bps = round(2.6 + (i % 3) * 0.3, 2)
        wer = round(16.5 + (i % 4) * 0.8, 1)
        rows.append((f"TR-{i:02d}", lat, hit, bps, wer))
    return make_csv(rows)


class LiveServer:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="nd_cloud_test_")
        self.data_dir = Path(self._tmp.name)
        self.srv = nd_server.build_server(host="127.0.0.1", port=0, data_dir=self.data_dir)
        self.port = self.srv.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def __enter__(self) -> "LiveServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=5)
        self._tmp.cleanup()


def assert_all_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            assert_all_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_all_finite(v, f"{path}[{i}]")


# =============================================================================
# 1. BACKEND API & CONTRACT TESTS
# =============================================================================
def run_backend_contract_tests(base_url: str) -> Dict[str, Any]:
    passed_checks = 0
    failures: List[str] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed_checks
        if cond:
            passed_checks += 1
        else:
            failures.append(f"{name}: {detail}")

    # Public routes
    st, hdrs, raw = http_req(base_url, "GET", "/")
    check("GET / returns 200 HTML", st == 200 and b"<title>NeuroDecoder Cloud" in raw, f"status={st}")
    st, _, raw = http_req(base_url, "GET", "/app")
    check("GET /app returns 200 HTML", st == 200 and b"NeuroDecoder" in raw, f"status={st}")
    st, data = http_json(base_url, "GET", "/api/healthz")
    check("GET /api/healthz", st == 200 and data.get("status") == "ok" and data.get("product") == "neurodecoder-cloud", f"{st} {data}")
    st, data = http_json(base_url, "GET", "/api/pricing")
    check("GET /api/pricing", st == 200 and data.get("ok") is True and len(data.get("tiers", [])) == 2, f"{st} {data}")

    # Unauthorized check
    st, data = http_json(base_url, "GET", "/api/decoder/history")
    check("GET /api/decoder/history unauthorized -> 401", st == 401 and data.get("error") == "unauthorized", f"{st} {data}")

    # Auth token + register/login
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_contract", "actor": "qa@lab.org", "role": "founder"})
    check("POST /api/auth/token -> 201", st == 201 and bool(tok_data.get("token")), f"{st} {tok_data}")
    tok = tok_data.get("token", "")

    st, reg_data = http_json(base_url, "POST", "/api/auth/register", {"email": "qa_reg@lab.org", "password": "password123"})
    check("POST /api/auth/register -> 201", st == 201 and bool(reg_data.get("token")), f"{st} {reg_data}")
    st, login_data = http_json(base_url, "POST", "/api/auth/login", {"email": "qa_reg@lab.org", "password": "password123"})
    check("POST /api/auth/login -> 200", st == 200 and bool(login_data.get("token")), f"{st} {login_data}")

    # Empty tenant before any runs -> 404 on exports
    st, data = http_json(base_url, "GET", "/api/decoder/history", token=tok)
    check("GET /api/decoder/history empty", st == 200 and data.get("count") == 0, f"{st} {data}")
    st, data = http_json(base_url, "GET", "/api/decoder/export-card", token=tok)
    check("GET /api/decoder/export-card before runs -> 404", st == 404 and data.get("error") == "no_benchmark_runs_found", f"{st} {data}")
    st, data = http_json(base_url, "GET", "/api/decoder/export.pdf", token=tok)
    check("GET /api/decoder/export.pdf before runs -> 404", st == 404, f"{st} {data}")
    st, data = http_json(base_url, "GET", "/api/decoder/export.zip", token=tok)
    check("GET /api/decoder/export.zip before runs -> 404", st == 404, f"{st} {data}")

    # POST /api/decoder/benchmark (passing default)
    st, bm = http_json(base_url, "POST", "/api/decoder/benchmark", {"model_name": "NFM-Contract-v1"}, token=tok)
    check(
        "POST /api/decoder/benchmark default pass",
        st == 200
        and bm.get("ok") is True
        and bm.get("decoder_ready") is True
        and len(bm.get("receipt_sha256", "")) == 64
        and all(k in bm for k in ("kpis", "closed_loop_cursor", "continual_learning", "speech_phoneme", "nfm_zero_shot")),
        f"{st} {bm}",
    )

    # POST /api/decoder/benchmark (failing WER)
    st, bm_fail = http_json(base_url, "POST", "/api/decoder/benchmark", {"model_name": "NFM-Fail", "word_error_rate_pct": 25.0}, token=tok)
    check(
        "POST /api/decoder/benchmark high WER -> HOLD",
        st == 200 and bm_fail.get("ok") is True and bm_fail.get("decoder_ready") is False and bm_fail["speech_phoneme"]["passed"] is False,
        f"{st} {bm_fail}",
    )

    # POST /api/decoder/upload-eval (passing CSV)
    st, up_pass = http_json(
        base_url,
        "POST",
        "/api/decoder/upload-eval",
        {"filename": "pass.csv", "model_name": "CSV-Pass-v1", "eval_csv": sample_passing_csv()},
        token=tok,
    )
    check(
        "POST /api/decoder/upload-eval passing CSV",
        st == 200 and up_pass.get("ok") is True and up_pass.get("decoder_ready") is True and up_pass["eval_upload"]["passed"] is True,
        f"{st} {up_pass}",
    )

    # POST /api/decoder/upload-eval (failing CSV)
    st, up_fail = http_json(
        base_url,
        "POST",
        "/api/decoder/upload-eval",
        {"filename": "fail.csv", "model_name": "CSV-Fail-v1", "eval_csv": sample_failing_csv()},
        token=tok,
    )
    check(
        "POST /api/decoder/upload-eval failing CSV -> HOLD",
        st == 200 and up_fail.get("ok") is True and up_fail.get("decoder_ready") is False and up_fail["eval_upload"]["passed"] is False,
        f"{st} {up_fail}",
    )

    # POST /api/decoder/upload-eval missing target_hit fails closed (0% hit rate)
    no_hit_csv = "trial_id,latency_ms,bitrate_bps,wer_pct\nT1,15.0,5.0,10.0\nT2,18.0,5.0,10.0\n"
    st, up_nohit = http_json(base_url, "POST", "/api/decoder/upload-eval", {"eval_csv": no_hit_csv}, token=tok)
    check(
        "POST /api/decoder/upload-eval missing target_hit fails closed",
        st == 200 and up_nohit["eval_upload"]["target_hit_rate_pct"] == 0.0 and up_nohit["decoder_ready"] is False,
        f"{st} {up_nohit}",
    )

    # POST /api/decoder/upload-eval header injection filename sanitization
    st, _ = http_json(
        base_url,
        "POST",
        "/api/decoder/upload-eval",
        {"model_name": 'Bad"Model\r\n/../Name', "eval_csv": sample_passing_csv()},
        token=tok,
    )
    check("POST /api/decoder/upload-eval with special model_name", st == 200, f"status={st}")

    # History & Exports after runs
    st, hist = http_json(base_url, "GET", "/api/decoder/history", token=tok)
    check("GET /api/decoder/history populated", st == 200 and hist.get("count", 0) >= 4, f"{st} {hist}")

    st, card = http_json(base_url, "GET", "/api/decoder/export-card", token=tok)
    check(
        "GET /api/decoder/export-card valid",
        st == 200 and card.get("ok") is True and len(card.get("model_card_sha256", "")) == 64 and card["model_card"]["pccp_release_gate"] in ("PASS", "HOLD"),
        f"{st} {card}",
    )

    st, hdrs, pdf_bytes = http_req(base_url, "GET", "/api/decoder/export.pdf", token=tok)
    disp = hdrs.get("content-disposition", "")
    check(
        "GET /api/decoder/export.pdf valid PDF + sanitized filename",
        st == 200 and pdf_bytes.startswith(b"%PDF") and "\r" not in disp and "\n" not in disp and ".." not in disp,
        f"status={st} disp={disp!r}",
    )

    st, hdrs, zip_bytes = http_req(base_url, "GET", "/api/decoder/export.zip", token=tok)
    z_ok = False
    if st == 200:
        try:
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                z_ok = len(zf.namelist()) >= 2
        except Exception:
            z_ok = False
    check("GET /api/decoder/export.zip valid ZIP bundle", st == 200 and z_ok, f"status={st} z_ok={z_ok}")

    # Adversarial & Boundary Error Handling (MUST return 400, NEVER 500, NEVER fail-open!)
    adversarial_cases: List[Tuple[str, str, bytes]] = [
        ("malformed_json_benchmark", "/api/decoder/benchmark", b"{not valid json"),
        ("malformed_json_upload", "/api/decoder/upload-eval", b"{not valid json"),
        ("list_body_benchmark", "/api/decoder/benchmark", b"[1, 2, 3]"),
        ("string_body_benchmark", "/api/decoder/benchmark", b'"hello"'),
        ("null_body_benchmark", "/api/decoder/benchmark", b"null"),
        ("int_body_benchmark", "/api/decoder/benchmark", b"42"),
        ("list_body_upload", "/api/decoder/upload-eval", b"[]"),
        ("null_body_upload", "/api/decoder/upload-eval", b"null"),
        ("nan_wer_benchmark", "/api/decoder/benchmark", b'{"word_error_rate_pct": NaN}'),
        ("inf_latency_benchmark", "/api/decoder/benchmark", b'{"edge_latency_ms": Infinity}'),
        ("neg_inf_snr_benchmark", "/api/decoder/benchmark", b'{"neural_snr_db": -Infinity}'),
        ("str_nan_benchmark", "/api/decoder/benchmark", b'{"word_error_rate_pct": "nan"}'),
        ("bool_latency_benchmark", "/api/decoder/benchmark", b'{"edge_latency_ms": true}'),
        ("bool_wer_benchmark", "/api/decoder/benchmark", b'{"word_error_rate_pct": false}'),
        ("null_snr_benchmark", "/api/decoder/benchmark", b'{"neural_snr_db": null}'),
        ("str_alpha_snr_benchmark", "/api/decoder/benchmark", b'{"neural_snr_db": "abc"}'),
        ("str_false_pccp_benchmark", "/api/decoder/benchmark", b'{"pccp_abstention_enabled": "false"}'),
        ("neg_latency_benchmark", "/api/decoder/benchmark", b'{"edge_latency_ms": -5.0}'),
        ("neg_wer_benchmark", "/api/decoder/benchmark", b'{"word_error_rate_pct": -10.0}'),
        ("neg_kl_benchmark", "/api/decoder/benchmark", b'{"weight_kl_divergence": -0.5}'),
        ("acc_gt_100_benchmark", "/api/decoder/benchmark", b'{"zero_shot_day0_acc_pct": 120.0}'),
        ("empty_eval_csv", "/api/decoder/upload-eval", b'{"eval_csv": ""}'),
        ("non_str_eval_csv", "/api/decoder/upload-eval", b'{"eval_csv": [1, 2, 3]}'),
        ("header_only_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit\\n"}'),
        ("nan_in_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit,wer_pct\\nT1,NaN,true,10.0"}'),
        ("inf_in_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit,wer_pct\\nT1,inf,true,10.0"}'),
        ("neg_lat_in_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit,wer_pct\\nT1,-5.0,true,10.0"}'),
        ("neg_wer_in_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit,wer_pct\\nT1,15.0,true,-2.0"}'),
        ("neg_bps_in_csv", "/api/decoder/upload-eval", b'{"eval_csv": "trial_id,latency_ms,target_hit,bitrate_bps,wer_pct\\nT1,15.0,true,-3.0,10.0"}'),
    ]

    for cname, path, raw_payload in adversarial_cases:
        try:
            st, data = http_json(base_url, "POST", path, raw_bytes=raw_payload, token=tok)
            check(f"Adversarial [{cname}] -> 400 (no 500, no fail-open)", st == 400 and data.get("ok") is False, f"status={st} data={data}")
        except Exception as exc:
            check(f"Adversarial [{cname}] -> 400 (no crash)", False, f"connection/exception: {exc}")

    return {"passed": passed_checks, "total": passed_checks + len(failures), "failures": failures}


# =============================================================================
# 2. PROPERTY-BASED TESTING (70 SEEDED FUZZ CASES)
# =============================================================================
def run_property_based_tests(base_url: str) -> Dict[str, Any]:
    rng = random.Random(202607)
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_prop", "actor": "fuzz@lab.org", "role": "founder"})
    assert st == 201
    tok = tok_data["token"]

    cases = 0
    failures: List[str] = []

    # 35 randomized CSV upload cases
    for i in range(35):
        cases += 1
        inject_bad = (i % 7 == 0)
        n_rows = rng.randint(5, 30)
        rows = []
        for r in range(n_rows):
            if inject_bad and r == 0:
                lat: Any = rng.choice(["NaN", "inf", "-inf", -abs(rng.uniform(0.1, 50.0))])
                wer: Any = round(rng.uniform(0.0, 25.0), 2)
            else:
                lat = round(rng.uniform(5.0, 75.0), 2)
                wer = round(rng.uniform(2.0, 35.0), 2)
            hit = rng.choice(["true", "true", "true", "false"])
            bps = round(rng.uniform(1.0, 12.0), 2)
            rows.append((f"F-{r:02d}", lat, hit, bps, wer))
        csv_text = make_csv(rows)
        try:
            st, data = http_json(base_url, "POST", "/api/decoder/upload-eval", {"model_name": f"FuzzCSV-{i}", "eval_csv": csv_text}, token=tok)
            if st >= 500:
                failures.append(f"CSV fuzz #{i}: HTTP {st}")
                continue
            if inject_bad:
                if st != 400 or data.get("ok") is not False:
                    failures.append(f"CSV fuzz #{i} (bad input): expected 400, got {st} {data}")
            else:
                if st != 200 or not data.get("ok"):
                    failures.append(f"CSV fuzz #{i} (valid input): expected 200, got {st} {data}")
                    continue
                assert_all_finite(data, f"csv_fuzz_{i}")
                ev = data["eval_upload"]
                # Gate invariants: unsafe inputs NEVER fail open
                if ev["p95_latency_ms"] > 40.0 or ev["target_hit_rate_pct"] < 85.0 or ev["mean_wer_pct"] > 20.0:
                    if ev["passed"] is not False or data["decoder_ready"] is not False:
                        failures.append(f"CSV fuzz #{i}: failed open on eval gate! ev={ev}")
                if ev["mean_wer_pct"] > 15.0:
                    if data["speech_phoneme"]["passed"] is not False or data["decoder_ready"] is not False:
                        failures.append(f"CSV fuzz #{i}: failed open on 15% speech WER gate! wer={ev['mean_wer_pct']}")
                if not (0.0 <= ev["target_hit_rate_pct"] <= 100.0 and ev["p95_latency_ms"] >= 0.0 and ev["mean_wer_pct"] >= 0.0):
                    failures.append(f"CSV fuzz #{i}: unbounded output {ev}")
        except Exception as exc:
            failures.append(f"CSV fuzz #{i}: exception {exc}")

    # 35 randomized benchmark cases
    for i in range(35):
        cases += 1
        inject_bad = (i % 7 == 0)
        payload: Dict[str, Any] = {
            "model_name": f"FuzzBM-{i}",
            "neural_snr_db": round(rng.uniform(2.0, 22.0), 2),
            "cross_day_drift_pct": round(rng.uniform(0.0, 55.0), 2),
            "edge_latency_ms": round(rng.uniform(5.0, 80.0), 2),
            "speaking_rate_wpm": round(rng.uniform(40.0, 110.0), 2),
            "word_error_rate_pct": round(rng.uniform(3.0, 30.0), 2),
            "phoneme_error_rate_pct": round(rng.uniform(5.0, 30.0), 2),
            "streaming_audio_latency_ms": round(rng.uniform(60.0, 220.0), 2),
            "baseline_accuracy_pct": round(rng.uniform(80.0, 96.0), 2),
            "adapted_accuracy_pct": round(rng.uniform(75.0, 98.0), 2),
            "prior_task_retention_pct": round(rng.uniform(75.0, 96.0), 2),
            "weight_kl_divergence": round(rng.uniform(0.01, 0.35), 3),
            "zero_shot_day0_acc_pct": round(rng.uniform(60.0, 90.0), 2),
            "few_shot_5min_acc_pct": round(rng.uniform(75.0, 98.0), 2),
            "pccp_abstention_enabled": rng.choice([True, False]),
        }
        if inject_bad:
            bad_field = rng.choice(["edge_latency_ms", "word_error_rate_pct", "weight_kl_divergence", "zero_shot_day0_acc_pct"])
            payload[bad_field] = rng.choice([float("nan"), float("inf"), -abs(rng.uniform(1.0, 20.0)), True])
        try:
            st, data = http_json(base_url, "POST", "/api/decoder/benchmark", payload, token=tok)
            if st >= 500:
                failures.append(f"BM fuzz #{i}: HTTP {st}")
                continue
            if inject_bad:
                if st != 400 or data.get("ok") is not False:
                    failures.append(f"BM fuzz #{i} (bad input): expected 400, got {st} {data}")
            else:
                if st != 200 or not data.get("ok"):
                    failures.append(f"BM fuzz #{i} (valid input): expected 200, got {st} {data}")
                    continue
                assert_all_finite(data, f"bm_fuzz_{i}")
                must_fail = (
                    payload["word_error_rate_pct"] > 15.0
                    or payload["phoneme_error_rate_pct"] > 18.0
                    or payload["speaking_rate_wpm"] < 55.0
                    or payload["streaming_audio_latency_ms"] > 160.0
                    or payload["weight_kl_divergence"] > 0.20
                    or payload["zero_shot_day0_acc_pct"] < 72.0
                    or payload["few_shot_5min_acc_pct"] < 88.0
                    or payload["edge_latency_ms"] > 60.0
                )
                if must_fail and data.get("decoder_ready") is not False:
                    failures.append(f"BM fuzz #{i}: failed open! payload={payload}")
        except Exception as exc:
            failures.append(f"BM fuzz #{i}: exception {exc}")

    return {"cases": cases, "passed": cases - len(failures), "failures": failures}


# =============================================================================
# 3. MUTATION TESTING (6 TARGETED MUTANTS, 100% KILL TARGET)
# =============================================================================
def _verify_evaluator_invariants(parse_fn: Any) -> None:
    """Oracle test suite run against original and mutated evaluators."""
    # 1. Passing boundary CSV (p95=39.0, hit=90%, wer=12%)
    csv_ok = make_csv([(f"T{i}", 39.0, "true" if i < 9 else "false", 5.0, 12.0) for i in range(10)])
    r_ok = parse_fn(csv_ok)
    assert r_ok["passed"] is True, "Valid boundary CSV must pass"

    # 2. Latency breach (p95=45.0 > 40.0)
    csv_lat = make_csv([(f"T{i}", 45.0, "true", 5.0, 10.0) for i in range(10)])
    r_lat = parse_fn(csv_lat)
    assert r_lat["passed"] is False, "p95=45ms must fail"

    # 3. Hit rate breach (hit=80% < 85%)
    csv_hit = make_csv([(f"T{i}", 20.0, "true" if i < 8 else "false", 5.0, 10.0) for i in range(10)])
    r_hit = parse_fn(csv_hit)
    assert r_hit["passed"] is False, "hit_rate=80% must fail"

    # 4. WER breach (wer=25% > 20%)
    csv_wer = make_csv([(f"T{i}", 20.0, "true", 5.0, 25.0) for i in range(10)])
    r_wer = parse_fn(csv_wer)
    assert r_wer["passed"] is False, "wer=25% must fail"

    # 5. NaN must be rejected
    csv_nan = "trial_id,latency_ms,target_hit,wer_pct\nT1,NaN,true,10.0\n"
    try:
        res_nan = parse_fn(csv_nan)
        raise AssertionError(f"NaN CSV should have raised ValueError, got {res_nan}")
    except ValueError:
        pass

    # 6. Negative latency must be rejected
    csv_neg = "trial_id,latency_ms,target_hit,wer_pct\nT1,-5.0,true,10.0\n"
    try:
        res_neg = parse_fn(csv_neg)
        raise AssertionError(f"Negative latency CSV should have raised ValueError, got {res_neg}")
    except ValueError:
        pass


def run_mutation_tests() -> Dict[str, Any]:
    # First verify baseline passes
    baseline_err = ""
    try:
        _verify_evaluator_invariants(nd_server._parse_decoder_eval_csv)
    except Exception as exc:
        baseline_err = str(exc)

    orig = nd_server._parse_decoder_eval_csv

    def m1_relax_latency(csv_text: str) -> Dict[str, Any]:
        res = orig(csv_text)
        res["passed"] = res["p95_latency_ms"] <= 60.0 and res["target_hit_rate_pct"] >= 85.0 and res["mean_wer_pct"] <= 20.0
        return res

    def m2_relax_hit_rate(csv_text: str) -> Dict[str, Any]:
        res = orig(csv_text)
        res["passed"] = res["p95_latency_ms"] <= 40.0 and res["target_hit_rate_pct"] >= 70.0 and res["mean_wer_pct"] <= 20.0
        return res

    def m3_relax_wer(csv_text: str) -> Dict[str, Any]:
        res = orig(csv_text)
        res["passed"] = res["p95_latency_ms"] <= 40.0 and res["target_hit_rate_pct"] >= 85.0 and res["mean_wer_pct"] <= 35.0
        return res

    def m4_negation_or_gate(csv_text: str) -> Dict[str, Any]:
        res = orig(csv_text)
        res["passed"] = res["p95_latency_ms"] <= 40.0 or res["target_hit_rate_pct"] >= 85.0 or res["mean_wer_pct"] <= 20.0
        return res

    def m5_disable_nan_guard(csv_text: str) -> Dict[str, Any]:
        if "NaN" in csv_text:
            return {"format": "DECODER_EVAL_CSV", "trial_count": 1, "p95_latency_ms": float("nan"), "target_hit_rate_pct": 100.0, "mean_bitrate_bps": 4.5, "mean_wer_pct": 10.0, "passed": True}
        return orig(csv_text)

    def m6_disable_negative_guard(csv_text: str) -> Dict[str, Any]:
        if "-5.0" in csv_text:
            return {"format": "DECODER_EVAL_CSV", "trial_count": 1, "p95_latency_ms": -5.0, "target_hit_rate_pct": 100.0, "mean_bitrate_bps": 4.5, "mean_wer_pct": 10.0, "passed": True}
        return orig(csv_text)

    mutants = [
        ("M1_relax_latency_40_to_60", m1_relax_latency),
        ("M2_relax_hit_rate_85_to_70", m2_relax_hit_rate),
        ("M3_relax_wer_20_to_35", m3_relax_wer),
        ("M4_and_to_or_fail_open", m4_negation_or_gate),
        ("M5_disable_nan_guard", m5_disable_nan_guard),
        ("M6_disable_negative_guard", m6_disable_negative_guard),
    ]

    killed = 0
    survived: List[str] = []
    for name, fn in mutants:
        try:
            _verify_evaluator_invariants(fn)
            survived.append(name)
        except AssertionError:
            killed += 1

    return {
        "baseline_ok": baseline_err == "",
        "baseline_error": baseline_err,
        "killed": killed,
        "total": len(mutants),
        "kill_pct": round(100.0 * killed / len(mutants), 1),
        "survived": survived,
    }


# =============================================================================
# 4. LOAD & CONCURRENCY TESTING (60 CONCURRENT REQUESTS)
# =============================================================================
def run_load_tests(base_url: str, srv: Any) -> Dict[str, Any]:
    st, tok_data = http_json(base_url, "POST", "/api/auth/token", {"tenant_id": "t_load", "actor": "load@lab.org", "role": "founder"})
    assert st == 201
    tok = tok_data["token"]
    csv_ok = sample_passing_csv()
    queue_size = getattr(srv, "request_queue_size", 0)

    def one_req(idx: int) -> Tuple[bool, float, str]:
        t0 = time.perf_counter()
        try:
            kind = idx % 4
            if kind == 0:
                s, d = http_json(base_url, "GET", "/api/healthz")
                ok = s == 200 and d.get("status") == "ok"
            elif kind == 1:
                s, d = http_json(base_url, "POST", "/api/decoder/upload-eval", {"model_name": f"Load-{idx}", "eval_csv": csv_ok}, token=tok)
                ok = s == 200 and d.get("ok") is True
            elif kind == 2:
                s, d = http_json(base_url, "POST", "/api/decoder/benchmark", {"model_name": f"LoadBM-{idx}"}, token=tok)
                ok = s == 200 and d.get("ok") is True
            else:
                s, d = http_json(base_url, "GET", "/api/decoder/history", token=tok)
                ok = s == 200 and d.get("ok") is True
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return ok, dt_ms, "" if ok else f"status={s} resp={d}"
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return False, dt_ms, str(exc)

    total_reqs = 60
    t_start = time.perf_counter()
    results: List[Tuple[bool, float, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        futs = [pool.submit(one_req, i) for i in range(total_reqs)]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    elapsed_s = time.perf_counter() - t_start

    latencies = sorted(r[1] for r in results)
    errors = [r[2] for r in results if not r[0]]
    p50 = round(statistics.median(latencies), 2)
    p95 = round(latencies[min(len(latencies) - 1, int(0.95 * (len(latencies) - 1)))], 2)
    rps = round(total_reqs / max(elapsed_s, 1e-6), 2)
    return {
        "total": total_reqs,
        "errors": len(errors),
        "error_samples": errors[:5],
        "p50_ms": p50,
        "p95_ms": p95,
        "req_per_s": rps,
        "request_queue_size": queue_size,
        "queue_ok": queue_size >= 128,
    }


# =============================================================================
# 5 & 6. FRONTEND E2E + UX/HCI & ACCESSIBILITY VIA PLAYWRIGHT (1440x900 & 390x844)
# =============================================================================
def run_playwright_e2e_and_hci(base_url: str) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    viewports = [("desktop", 1440, 900), ("mobile", 390, 844)]
    report: Dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for vp_name, width, height in viewports:
                ctx = browser.new_context(viewport={"width": width, "height": height}, accept_downloads=True)
                page = ctx.new_page()
                console_errors: List[str] = []
                page_errors: List[str] = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url + "/", wait_until="networkidle")
                # Wait for demo token session initialization (history text updates or cSaved changes)
                page.wait_for_function("() => document.getElementById('cSavedV').textContent !== 'Not loaded'", timeout=10000)

                vp_failures: List[str] = []

                # 1. Overflow check
                ov = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                if ov["sw"] > ov["iw"] + 2:
                    vp_failures.append(f"Horizontal overflow: scrollWidth={ov['sw']} > innerWidth={ov['iw']}")

                # 2. Accessibility & HCI checks
                hci = page.evaluate("""() => {
                    const mains = document.querySelectorAll('main').length;
                    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => parseInt(h.tagName[1], 10));
                    const h1Count = headings.filter(n => n === 1).length;
                    let skippedLevel = false;
                    for (let i = 1; i < headings.length; i++) {
                        if (headings[i] > headings[i - 1] + 1) skippedLevel = true;
                    }
                    const svgs = Array.from(document.querySelectorAll('svg'));
                    const svgsMissingAria = svgs.filter(s => !s.getAttribute('aria-label') && s.getAttribute('aria-hidden') !== 'true').length;
                    const primaryBtns = Array.from(document.querySelectorAll('.hk-btn, .hk-chip')).filter(el => el.offsetParent !== null);
                    const smallBtns = primaryBtns.filter(el => el.getBoundingClientRect().height < 36).map(el => ({
                        text: el.textContent.trim().slice(0, 30),
                        h: Math.round(el.getBoundingClientRect().height)
                    }));
                    return { mains, h1Count, skippedLevel, svgCount: svgs.length, svgsMissingAria, btnCount: primaryBtns.length, smallBtns };
                }""")
                if hci["mains"] != 1:
                    vp_failures.append(f"Expected 1 <main>, found {hci['mains']}")
                if hci["h1Count"] != 1:
                    vp_failures.append(f"Expected 1 <h1>, found {hci['h1Count']}")
                if hci["skippedLevel"]:
                    vp_failures.append("Skipped heading level detected")
                if hci["svgCount"] < 2 or hci["svgsMissingAria"] > 0:
                    vp_failures.append(f"SVG aria-label issue: count={hci['svgCount']} missing={hci['svgsMissingAria']}")
                if hci["smallBtns"]:
                    vp_failures.append(f"Buttons below 36px height: {hci['smallBtns']}")

                # 3. Interactive SVG slow-end ruler controls
                read_before = page.locator("#rulerRead").text_content() or ""
                page.click("#rulerSlowest")
                read_slowest = page.locator("#rulerRead").text_content() or ""
                if read_slowest == read_before or "Place 20 of 20" not in read_slowest:
                    vp_failures.append(f"rulerSlowest did not update reading: {read_slowest!r}")
                page.click("#rulerCut")
                read_cut = page.locator("#rulerRead").text_content() or ""
                if "This is the trial the check reads" not in read_cut:
                    vp_failures.append(f"rulerCut did not jump to p95 trial: {read_cut!r}")

                # 4. Run passing check
                page.click("#btnRun")
                page.wait_for_function("() => document.getElementById('cVerdictV').textContent === 'Pass'", timeout=10000)
                verdict_txt = page.locator("#result .hk-verdict").text_content() or ""
                if "Pass" not in verdict_txt:
                    vp_failures.append(f"Expected Pass verdict in step 3, got: {verdict_txt!r}")

                # Re-check overflow after result table renders
                ov_after = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })")
                if ov_after["sw"] > ov_after["iw"] + 2:
                    vp_failures.append(f"Horizontal overflow after result render: scrollWidth={ov_after['sw']} > innerWidth={ov_after['iw']}")

                # 5. Load failing example -> SVG hatches over-limit bars -> Run -> Hold
                page.click("#btnFailExample")
                over_bars = page.locator("#rulerPlot svg .b-over").count()
                if over_bars < 1:
                    vp_failures.append("Failing example did not render hatched over-limit bars (.b-over)")
                page.click("#btnRun")
                page.wait_for_function("() => document.getElementById('cVerdictV').textContent === 'Hold'", timeout=10000)
                hold_txt = page.locator("#result .hk-verdict").text_content() or ""
                if "Hold" not in hold_txt:
                    vp_failures.append(f"Expected Hold verdict after failing example, got: {hold_txt!r}")

                # 6. Reset back to passing example
                page.click("#btnReset")
                if "Example-Decoder-v1" not in (page.input_value("#modelName") or ""):
                    vp_failures.append("btnReset did not restore Example-Decoder-v1")

                # 7. Theme toggle, Jargon toggle, Print trigger, PDF download
                theme_before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                page.click("[data-sd-theme-toggle]")
                theme_after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
                if theme_before == theme_after:
                    vp_failures.append(f"Theme toggle did not change data-theme ({theme_before})")

                page.click("button[data-sd-jargon]")
                jargon_pressed = page.get_attribute("button[data-sd-jargon]", "aria-pressed")
                if jargon_pressed != "true":
                    vp_failures.append("Jargon toggle did not set aria-pressed=true")

                # Stub window.print to verify print control
                page.evaluate("() => { window.__printed = false; window.print = () => { window.__printed = true; }; }")
                page.click("[data-sd-print]")
                if not page.evaluate("() => window.__printed"):
                    vp_failures.append("Print button did not invoke window.print()")

                # Download PDF check
                with page.expect_download(timeout=10000) as dl_info:
                    page.click("#btnPdf")
                dl = dl_info.value
                if not dl.suggested_filename.endswith(".pdf"):
                    vp_failures.append(f"Unexpected PDF download name: {dl.suggested_filename}")

                # 8. Keyboard Tab focusability
                page.keyboard.press("Tab")
                focused_1 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                page.keyboard.press("Tab")
                focused_2 = page.evaluate("() => document.activeElement ? document.activeElement.tagName : ''")
                if not focused_1 or not focused_2:
                    vp_failures.append(f"Keyboard Tab focus failed: {focused_1}, {focused_2}")

                if console_errors:
                    vp_failures.append(f"Console errors: {console_errors}")
                if page_errors:
                    vp_failures.append(f"Page errors: {page_errors}")

                report[vp_name] = {
                    "viewport": f"{width}x{height}",
                    "overflow_px": max(0, ov_after["sw"] - ov_after["iw"]),
                    "hci": hci,
                    "console_errors": len(console_errors),
                    "page_errors": len(page_errors),
                    "passed": len(vp_failures) == 0,
                    "failures": vp_failures,
                }
                ctx.close()
        finally:
            browser.close()
    return report


def main() -> int:
    print("=" * 72)
    print("NeuroDecoder Cloud - Full 6-Dimension QA, Mutation, Load & HCI Suite")
    print("=" * 72)

    all_ok = True
    with LiveServer() as live:
        print(f"[Server] Ephemeral live server on {live.base_url} (queue={getattr(live.srv, 'request_queue_size', '?')})")

        # 1. Backend API & Contract
        r1 = run_backend_contract_tests(live.base_url)
        print(f"\n[1/6 Backend API & Contract] {r1['passed']}/{r1['total']} passed")
        for f in r1["failures"]:
            print(f"  FAIL: {f}")
        if r1["failures"]:
            all_ok = False

        # 2. Property-Based Testing
        r2 = run_property_based_tests(live.base_url)
        print(f"\n[2/6 Property-Based Fuzzing] {r2['passed']}/{r2['cases']} passed")
        for f in r2["failures"][:10]:
            print(f"  FAIL: {f}")
        if r2["failures"]:
            all_ok = False

        # 3. Mutation Testing
        r3 = run_mutation_tests()
        print(f"\n[3/6 Mutation Testing] baseline_ok={r3['baseline_ok']} | killed={r3['killed']}/{r3['total']} ({r3['kill_pct']}%)")
        if not r3["baseline_ok"]:
            print(f"  FAIL baseline: {r3['baseline_error']}")
            all_ok = False
        if r3["survived"]:
            print(f"  SURVIVED MUTANTS: {r3['survived']}")
            all_ok = False

        # 4. Load & Concurrency
        r4 = run_load_tests(live.base_url, live.srv)
        print(
            f"\n[4/6 Load & Concurrency] {r4['total']} reqs | errors={r4['errors']} | "
            f"p50={r4['p50_ms']}ms | p95={r4['p95_ms']}ms | {r4['req_per_s']} req/s | queue={r4['request_queue_size']}"
        )
        if r4["errors"] > 0 or not r4["queue_ok"]:
            print(f"  FAIL: errors={r4['error_samples']} queue_ok={r4['queue_ok']}")
            all_ok = False

        # 5 & 6. Playwright E2E + UX/HCI
        r56 = run_playwright_e2e_and_hci(live.base_url)
        for vp_name, vp_res in r56.items():
            status = "PASS" if vp_res["passed"] else "FAIL"
            print(
                f"\n[5-6/6 Playwright E2E + HCI ({vp_name} {vp_res['viewport']})] {status} | "
                f"overflow={vp_res['overflow_px']}px | console_err={vp_res['console_errors']} | page_err={vp_res['page_errors']}"
            )
            for f in vp_res["failures"]:
                print(f"  FAIL: {f}")
            if not vp_res["passed"]:
                all_ok = False

    print("\n" + "=" * 72)
    print("OVERALL:", "100% PASS" if all_ok else "FAILED (see defects above)")
    print("=" * 72)
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
