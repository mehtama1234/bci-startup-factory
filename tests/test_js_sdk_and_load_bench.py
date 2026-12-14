"""25th Verification Suite: ESM JS/TS SDK & Concurrent 41-Service Fleet Load Benchmark."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cli.bci_fleet_load_bench import run_fleet_load_benchmark  # noqa: E402
from products.unified_fleet_server import build_unified_fleet_server  # noqa: E402


def main() -> None:
    mjs_path = ROOT / "sdk" / "neuroforge_holdings_sdk.mjs"
    dts_path = ROOT / "sdk" / "neuroforge_holdings_sdk.d.ts"
    assert mjs_path.is_file() and dts_path.is_file()
    mjs_txt = mjs_path.read_text(encoding="utf-8")
    dts_txt = dts_path.read_text(encoding="utf-8")
    for fn in ("healthz", "authenticate", "listStartups", "simulateArr", "opsAudit", "createCheckout", "callStartup"):
        assert fn in mjs_txt and fn in dts_txt

    with tempfile.TemporaryDirectory() as tmp:
        srv = build_unified_fleet_server(host="127.0.0.1", port=0, data_dir=Path(tmp))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            # 1. Run concurrent 41-service load benchmark (84 concurrent requests across 8 workers)
            bench = run_fleet_load_benchmark(f"http://127.0.0.1:{port}", workers=8, rounds=2)
            assert bench["passed"] is True, f"Load bench failed: {bench}"
            assert bench["verdict"] == "FLEET_LOAD_SLA_PASS"
            assert bench["total_requests"] == 84 and bench["errors"] == 0
            assert len(bench["benchmark_sha256"]) == 64

            # 2. If Node.js 18+ is available, run live ESM JS SDK smoke test against the running server
            node_bin = shutil.which("node")
            if node_bin:
                js_url = mjs_path.as_uri()
                script = (
                    f"import {{ NeuroForgeHoldingsClient }} from '{js_url}';"
                    f"const c = new NeuroForgeHoldingsClient('http://127.0.0.1:{port}');"
                    "const hz = await c.healthz();"
                    "const cat = await c.listStartups();"
                    "const res = await c.callStartup('neuroreg-copilot', '/api/audit/bundle', { device_name: 'NodeSDK-1' });"
                    "if (hz.services !== 41 || cat.fleet_count !== 40 || !res.all_passed) process.exit(2);"
                    "console.log('NODE_JS_SDK_LIVE_PASS');"
                )
                proc = subprocess.run([node_bin, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=20)
                assert proc.returncode == 0 and "NODE_JS_SDK_LIVE_PASS" in proc.stdout, f"Node SDK failed: {proc.stderr}"
        finally:
            srv.shutdown()
            srv.server_close()

    print(
        f"[PASS] ESM JS/TS SDK & 41-Service Concurrent Load Benchmark passed "
        f"({bench['total_requests']} reqs, 0 errors, p50={bench['latency_ms']['p50']} ms, p95={bench['latency_ms']['p95']} ms, {bench['throughput_req_per_sec']} req/s)!"
    )


if __name__ == "__main__":
    main()
