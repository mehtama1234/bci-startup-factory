"""Zero-dependency Stripe Billing, Usage Metering & Webhook Verification Engine."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

from .metering import MeteringTracker


PLANS: Dict[str, Dict[str, Any]] = {
    "pilot": {
        "plan_id": "pilot",
        "name": "Pilot",
        "price_usd": 3500,
        "interval": "month",
        "included_actions": 100_000,
        "overage_rate_usd": 0.005,
        "sla": "Standard 99.9%",
    },
    "growth": {
        "plan_id": "growth",
        "name": "Growth",
        "price_usd": 12000,
        "interval": "month",
        "included_actions": 500_000,
        "overage_rate_usd": 0.003,
        "sla": "Priority 99.95%",
    },
    "enterprise": {
        "plan_id": "enterprise",
        "name": "Enterprise",
        "price_usd": 45000,
        "interval": "year",
        "included_actions": None,
        "overage_rate_usd": 0.0,
        "sla": "Custom SLA / Dedicated",
    },
}


def _default_stripe_transport(url: str, body_bytes: bytes, headers: Dict[str, str], timeout_s: float) -> Dict[str, Any]:
    req = urllib.request.Request(url, data=body_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Stripe API error {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Stripe API connection error: {exc.reason}") from exc


class BillingEngine:
    """Manages subscription plans, Stripe checkout sessions, usage overage, and webhooks."""

    STRIPE_CHECKOUT_URL = "https://api.stripe.com/v1/checkout/sessions"

    def __init__(
        self,
        metering: MeteringTracker,
        stripe_api_key: Optional[str] = None,
        webhook_secret: str = "whsec_factory_dev",
        *,
        transport: Optional[Callable[[str, bytes, Dict[str, str], float], Dict[str, Any]]] = None,
    ) -> None:
        self.metering = metering
        resolved_key = stripe_api_key if stripe_api_key is not None else os.environ.get("STRIPE_API_KEY", "")
        self.stripe_api_key: Optional[str] = resolved_key.strip() or None
        if not webhook_secret or not str(webhook_secret).strip():
            raise ValueError("webhook_secret must be non-empty")
        self.webhook_secret = str(webhook_secret).strip()
        self._transport = transport or _default_stripe_transport

    def create_checkout_session(
        self,
        tenant_id: str,
        plan_id: str,
        success_url: str,
        cancel_url: str,
    ) -> Dict[str, Any]:
        """Create a Stripe Checkout session (live via urllib.request or deterministic offline_test)."""
        clean_tenant = str(tenant_id or "").strip()
        clean_plan = str(plan_id or "").strip().lower()
        clean_success = str(success_url or "").strip()
        clean_cancel = str(cancel_url or "").strip()

        if not clean_tenant:
            raise ValueError("tenant_id must be non-empty")
        if clean_plan not in PLANS:
            raise ValueError(f"Unknown plan_id: {plan_id}")
        if not clean_success or not clean_cancel:
            raise ValueError("success_url and cancel_url must be non-empty")

        plan = PLANS[clean_plan]
        amount_usd = plan["price_usd"]

        if self.stripe_api_key:
            form_fields = {
                "mode": "subscription",
                "success_url": clean_success,
                "cancel_url": clean_cancel,
                "client_reference_id": clean_tenant,
                "metadata[tenant_id]": clean_tenant,
                "metadata[plan_id]": clean_plan,
                "line_items[0][price_data][currency]": "usd",
                "line_items[0][price_data][unit_amount]": str(int(amount_usd) * 100),
                "line_items[0][price_data][recurring][interval]": plan["interval"],
                "line_items[0][price_data][product_data][name]": f"Startup Factory {plan['name']} Plan",
                "line_items[0][quantity]": "1",
            }
            encoded = urllib.parse.urlencode(form_fields).encode("utf-8")
            headers = {
                "Authorization": f"Bearer {self.stripe_api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            resp = self._transport(self.STRIPE_CHECKOUT_URL, encoded, headers, 15.0)
            return {
                "mode": "stripe_live",
                "session_id": str(resp.get("id", "")),
                "checkout_url": str(resp.get("url", "")),
                "amount_usd": amount_usd,
                "currency": "usd",
                "tenant_id": clean_tenant,
                "plan_id": clean_plan,
                "interval": plan["interval"],
                "status": str(resp.get("status", "open")),
                "success_url": clean_success,
                "cancel_url": clean_cancel,
            }

        seed = f"{clean_tenant}|{clean_plan}|{clean_success}|{clean_cancel}".encode("utf-8")
        digest = hashlib.sha256(seed).hexdigest()[:24]
        session_id = f"cs_test_{digest}"
        return {
            "mode": "offline_test",
            "session_id": session_id,
            "checkout_url": f"https://checkout.stripe.com/c/pay/{session_id}#offline_test",
            "amount_usd": amount_usd,
            "currency": "usd",
            "tenant_id": clean_tenant,
            "plan_id": clean_plan,
            "interval": plan["interval"],
            "status": "open",
            "success_url": clean_success,
            "cancel_url": clean_cancel,
        }

    def usage_summary(self, tenant_id: str, plan_id: str = "pilot") -> Dict[str, Any]:
        """Compute included vs overage actions and estimated bill from MeteringTracker.snapshot()."""
        clean_tenant = str(tenant_id or "").strip()
        clean_plan = str(plan_id or "pilot").strip().lower()
        if not clean_tenant:
            raise ValueError("tenant_id must be non-empty")
        if clean_plan not in PLANS:
            raise ValueError(f"Unknown plan_id: {plan_id}")

        plan = PLANS[clean_plan]
        snap = self.metering.snapshot()
        counters = snap.get("counters", {})
        actions_used = int(counters.get("requests_total", 0))
        included = plan["included_actions"]

        if included is None:
            included_used = actions_used
            remaining_actions: Optional[int] = None
            overage_actions = 0
            overage_cost_usd = 0.0
        else:
            included_used = min(actions_used, included)
            remaining_actions = max(0, included - actions_used)
            overage_actions = max(0, actions_used - included)
            overage_cost_usd = round(overage_actions * float(plan["overage_rate_usd"]), 4)

        base_price_usd = float(plan["price_usd"])
        estimated_bill_usd = round(base_price_usd + overage_cost_usd, 4)

        return {
            "tenant_id": clean_tenant,
            "plan_id": clean_plan,
            "interval": plan["interval"],
            "base_price_usd": base_price_usd,
            "actions_used": actions_used,
            "included_actions": included,
            "included_used": included_used,
            "remaining_actions": remaining_actions,
            "overage_actions": overage_actions,
            "overage_rate_usd": plan["overage_rate_usd"],
            "overage_cost_usd": overage_cost_usd,
            "estimated_bill_usd": estimated_bill_usd,
            "unlimited": included is None,
            "metering": snap,
        }

    def sign_webhook(self, payload_bytes: bytes | str, timestamp: Optional[int] = None) -> str:
        """Generate a Stripe-style `t=<ts>,v1=<hmac_sha256>` signature header."""
        raw = payload_bytes.encode("utf-8") if isinstance(payload_bytes, str) else bytes(payload_bytes)
        ts = int(time.time()) if timestamp is None else int(timestamp)
        signed_payload = f"{ts}.".encode("utf-8") + raw
        digest = hmac.new(self.webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
        return f"t={ts},v1={digest}"

    def verify_webhook(
        self,
        payload_bytes: bytes | str,
        sig_header: str,
        *,
        tolerance_seconds: Optional[int] = None,
    ) -> bool:
        """Verify Stripe-style `t=<ts>,v1=<hmac_sha256>` header using constant-time hmac.compare_digest."""
        if not isinstance(sig_header, str) or not sig_header.strip():
            return False

        ts_str: Optional[str] = None
        v1_sigs: list[str] = []
        for part in sig_header.split(","):
            item = part.strip()
            if "=" not in item:
                continue
            k, v = item.split("=", 1)
            key = k.strip()
            val = v.strip()
            if key == "t" and val:
                ts_str = val
            elif key == "v1" and val:
                v1_sigs.append(val.lower())

        if not ts_str or not v1_sigs:
            return False

        try:
            ts_num = float(ts_str)
        except ValueError:
            return False
        if ts_num <= 0:
            return False

        if tolerance_seconds is not None and abs(time.time() - ts_num) > float(tolerance_seconds):
            return False

        raw = payload_bytes.encode("utf-8") if isinstance(payload_bytes, str) else bytes(payload_bytes)
        signed_payload = f"{ts_str}.".encode("utf-8") + raw
        expected = hmac.new(self.webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()

        matched = False
        for candidate in v1_sigs:
            if hmac.compare_digest(expected, candidate):
                matched = True
        return matched
