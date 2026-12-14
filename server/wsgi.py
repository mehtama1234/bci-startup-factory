"""PEP 3333 Production WSGI Application Adapter for NeuroForge OS v4.0.

Enables multi-worker production hosting via Gunicorn / uWSGI / Waitress:
    gunicorn -w 4 -b 0.0.0.0:8200 server.wsgi:application
Zero third-party runtime dependencies.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Tuple

from packages.bci_mcp import call_mcp_tool, list_mcp_tools
from packages.bci_storage import SQLiteProjectStore
from server.middleware import build_security_headers, make_request_id
from server.router import V1ApiRouter

FACTORY_ROOT = Path(__file__).resolve().parents[1]


def create_wsgi_app(data_dir: Path | None = None) -> Callable[[Dict[str, Any], Callable[..., Any]], Iterable[bytes]]:
    root_data = Path(data_dir or os.environ.get("SF_DATA_DIR", str(FACTORY_ROOT / ".data")))
    store = SQLiteProjectStore(db_path=root_data / "v4_projects.sqlite3")
    router = V1ApiRouter(store=store)

    def _app(environ: Dict[str, Any], start_response: Callable[..., Any]) -> List[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))
        req_id = make_request_id(str(environ.get("HTTP_X_REQUEST_ID", "")))
        sec_headers = build_security_headers(req_id)

        if method == "OPTIONS":
            hdrs = [(k, v) for k, v in sec_headers.items()]
            start_response("204 No Content", hdrs)
            return [b""]

        headers: Dict[str, str] = {}
        for k, v in environ.items():
            if k.startswith("HTTP_"):
                headers[k[5:].replace("_", "-")] = str(v)

        body_dict: Dict[str, Any] = {}
        if method == "POST":
            try:
                clen = int(environ.get("CONTENT_LENGTH") or "0")
                raw = environ["wsgi.input"].read(clen) if clen > 0 else b""
                if raw:
                    body_dict = json.loads(raw.decode("utf-8"))
            except Exception:
                out = json.dumps({"ok": False, "error": "invalid_json"}).encode("utf-8")
                hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
                start_response("400 Bad Request", hdrs)
                return [out]

        if path.startswith("/api/v1/"):
            res = router.dispatch(method, path, headers, body_dict)
            status_code, payload = res if res else (404, {"ok": False, "error": "not_found"})
            out = json.dumps(payload, indent=2).encode("utf-8")
            reason = {200: "OK", 201: "Created", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 429: "Too Many Requests"}.get(status_code, "OK")
            hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
            start_response(f"{status_code} {reason}", hdrs)
            return [out]

        if method == "GET" and path == "/mcp/tools":
            out = json.dumps(list_mcp_tools(), indent=2).encode("utf-8")
            hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
            start_response("200 OK", hdrs)
            return [out]

        if method == "POST" and path == "/mcp/call":
            try:
                out = json.dumps(call_mcp_tool(str(body_dict.get("tool", "")), body_dict.get("arguments") or {}), indent=2).encode("utf-8")
                hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
                start_response("200 OK", hdrs)
                return [out]
            except Exception as exc:
                out = json.dumps({"ok": False, "error": str(exc)}).encode("utf-8")
                hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
                start_response("400 Bad Request", hdrs)
                return [out]

        if method == "GET" and path == "/workspace-v4":
            ws_file = FACTORY_ROOT / "docs" / "WORKSPACE_V4.html"
            if ws_file.is_file():
                out = ws_file.read_bytes()
                hdrs = [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
                start_response("200 OK", hdrs)
                return [out]

        out = json.dumps({"service": "neuroforge-os-v4-wsgi", "status": "ok", "ts": round(time.time(), 3), "hint": "Use /api/v1/healthz, /api/v1/projects, /mcp/tools, or /workspace-v4"}).encode("utf-8")
        hdrs = [("Content-Type", "application/json"), ("Content-Length", str(len(out)))] + list(sec_headers.items())
        start_response("200 OK", hdrs)
        return [out]

    _app.store = store  # type: ignore[attr-defined]
    _app.router = router  # type: ignore[attr-defined]
    return _app


_LAZY_APP: Callable[[Dict[str, Any], Callable[..., Any]], Iterable[bytes]] | None = None


def application(environ: Dict[str, Any], start_response: Callable[..., Any]) -> Iterable[bytes]:
    """Lazy PEP 3333 WSGI entrypoint (avoids opening SQLite handles at import time)."""
    global _LAZY_APP
    if _LAZY_APP is None:
        _LAZY_APP = create_wsgi_app()
    return _LAZY_APP(environ, start_response)
