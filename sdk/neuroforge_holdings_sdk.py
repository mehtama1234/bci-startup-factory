"""NeuroForge Holdings — Zero-Dependency Python Client SDK & CLI for All 40 Standalone Neurotech SaaS Startups.

Usage:
    from sdk.neuroforge_holdings_sdk import NeuroForgeHoldingsClient

    client = NeuroForgeHoldingsClient("http://127.0.0.1:8380")
    print(client.healthz())
    print(client.list_startups()["fleet_count"])
    res = client.call_startup("neuroreg-copilot", "/api/audit/bundle", {"device_name": "SpikeLink-1024"})
    print(res["receipt_sha256"])

CLI smoke check:
    python sdk/neuroforge_holdings_sdk.py --base-url http://127.0.0.1:8380 --smoke
"""
from __future__ import annotations

import argparse
import http.client
import json
from typing import Any, Dict, Optional
from urllib.parse import urlparse


class NeuroForgeHoldingsClient:
    """Zero-PyPI-dependency HTTP/JSON client for NeuroForge Holdings (Fleet Hub + 40 Standalone SaaS Startups)."""

    def __init__(self, base_url: str = "http://127.0.0.1:8380", timeout: float = 15.0) -> None:
        parsed = urlparse(base_url.rstrip("/"))
        self.scheme = parsed.scheme or "http"
        self.host = parsed.hostname or "127.0.0.1"
        self.port = parsed.port or (443 if self.scheme == "https" else 80)
        self.timeout = float(timeout)
        self._tokens: Dict[str, str] = {}

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        token: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn_cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(self.host, self.port, timeout=self.timeout)
        try:
            headers: Dict[str, str] = {}
            raw = None
            if body is not None:
                raw = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            if token:
                headers["Authorization"] = f"Bearer {token}"
            conn.request(method, path, body=raw, headers=headers)
            resp = conn.getresponse()
            text = resp.read().decode("utf-8")
            data = json.loads(text) if text else {}
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status} on {method} {path}: {data}")
            return data
        finally:
            conn.close()

    def _prefix(self, slug: str) -> str:
        return "" if slug == "fleet-hub" else f"/p/{slug}"

    def healthz(self) -> Dict[str, Any]:
        return self._request("GET", "/healthz")

    def authenticate(
        self,
        slug: str = "fleet-hub",
        tenant_id: str = "sdk_tenant",
        actor: str = "dev@neuroforge.io",
        role: str = "founder",
        tier: str = "pro",
    ) -> str:
        res = self._request(
            "POST",
            f"{self._prefix(slug)}/api/auth/token",
            {"tenant_id": tenant_id, "actor": actor, "role": role, "tier": tier},
        )
        tok = str(res["token"])
        self._tokens[slug] = tok
        return tok

    def register(self, slug: str, email: str, password: str, role: str = "founder") -> Dict[str, Any]:
        res = self._request(
            "POST",
            f"{self._prefix(slug)}/api/auth/register",
            {"email": email, "password": password, "role": role},
        )
        if res.get("token"):
            self._tokens[slug] = str(res["token"])
        return res

    def login(self, slug: str, email: str, password: str) -> Dict[str, Any]:
        res = self._request(
            "POST",
            f"{self._prefix(slug)}/api/auth/login",
            {"email": email, "password": password},
        )
        if res.get("token"):
            self._tokens[slug] = str(res["token"])
        return res

    def download_bytes(self, slug: str, api_path: str) -> bytes:
        tok = self._ensure_token(slug)
        clean = api_path if api_path.startswith("/") else f"/{api_path}"
        path = f"{self._prefix(slug)}{clean}"
        conn_cls = http.client.HTTPSConnection if self.scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(self.host, self.port, timeout=self.timeout)
        try:
            conn.request("GET", path, headers={"Authorization": f"Bearer {tok}"})
            resp = conn.getresponse()
            raw = resp.read()
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status} on GET {path}: {raw.decode('utf-8', 'replace')}")
            return raw
        finally:
            conn.close()

    def use_api_key(self, slug: str, api_key: str) -> None:
        self._tokens[slug] = api_key

    def create_api_key(self, slug: str, label: str = "SDK Key") -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("POST", f"{self._prefix(slug)}/api/keys", {"label": label}, token=tok)

    def list_api_keys(self, slug: str) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("GET", f"{self._prefix(slug)}/api/keys", token=tok)

    def revoke_api_key(self, slug: str, key_id: str) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("DELETE", f"{self._prefix(slug)}/api/keys/{key_id}", token=tok)

    def run_history(self, slug: str) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("GET", f"{self._prefix(slug)}/api/runs/history", token=tok)

    def verify_run(self, slug: str, run_id: str) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("GET", f"{self._prefix(slug)}/api/runs/{run_id}/verify", token=tok)

    def create_webhook(self, slug: str, url: str, events: Optional[list] = None) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("POST", f"{self._prefix(slug)}/api/webhooks", {"url": url, "events": events or ["run.completed"]}, token=tok)

    def test_webhook(self, slug: str, webhook_id: str, event_type: str = "run.completed") -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        return self._request("POST", f"{self._prefix(slug)}/api/webhooks/test", {"webhook_id": webhook_id, "event_type": event_type}, token=tok)

    def _ensure_token(self, slug: str) -> str:
        if slug not in self._tokens:
            return self.authenticate(slug=slug)
        return self._tokens[slug]

    def list_startups(self) -> Dict[str, Any]:
        tok = self._ensure_token("fleet-hub")
        return self._request("GET", "/api/fleet/catalog", token=tok)

    def simulate_arr(
        self,
        pro_customers_per_product: int = 8,
        ent_customers_per_product: int = 2,
        gross_margin_pct: float = 84.0,
        arr_multiple: float = 10.0,
    ) -> Dict[str, Any]:
        tok = self._ensure_token("fleet-hub")
        return self._request(
            "POST",
            "/api/fleet/simulate-arr",
            {
                "pro_customers_per_product": pro_customers_per_product,
                "ent_customers_per_product": ent_customers_per_product,
                "gross_margin_pct": gross_margin_pct,
                "arr_multiple": arr_multiple,
            },
            token=tok,
        )

    def ops_audit(self) -> Dict[str, Any]:
        tok = self._ensure_token("fleet-hub")
        return self._request("GET", "/api/fleet/ops-audit", token=tok)

    def create_checkout(self, slug: str, plan_id: str, email: str = "buyer@neuroforge.io") -> Dict[str, Any]:
        return self._request(
            "POST",
            f"{self._prefix(slug)}/api/billing/checkout",
            {"plan_id": plan_id, "email": email},
        )

    def call_startup(
        self,
        slug: str,
        api_path: str,
        payload: Optional[Dict[str, Any]] = None,
        method: str = "POST",
    ) -> Dict[str, Any]:
        tok = self._ensure_token(slug)
        clean_path = api_path if api_path.startswith("/") else f"/{api_path}"
        return self._request(method, f"{self._prefix(slug)}{clean_path}", payload if method == "POST" else None, token=tok)


def main() -> int:
    ap = argparse.ArgumentParser(description="NeuroForge Holdings 40-Startup Python SDK CLI")
    ap.add_argument("--base-url", default="http://127.0.0.1:8380", help="Unified Fleet base URL")
    ap.add_argument("--smoke", action="store_true", help="Run live smoke check against Fleet Hub + sample startups")
    args = ap.parse_args()
    client = NeuroForgeHoldingsClient(args.base_url)
    if args.smoke:
        hz = client.healthz()
        cat = client.list_startups()
        aud = client.ops_audit()
        print(json.dumps({"healthz": hz, "fleet_count": cat["fleet_count"], "ops_verdict": aud["verdict"]}, indent=2))
        return 0
    print(json.dumps(client.healthz(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
