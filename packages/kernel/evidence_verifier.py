"""Unified Cryptographic Evidence Verifier & Audit Ledger Aggregator.

Provides constant-time Hash-Based Message Authentication Code (HMAC) with
Secure Hash Algorithm 256-bit (SHA-256) verification across all six signed
Startup Factory artifact formats, plus unified read-only health aggregation
across kernel ``AuditLedger`` hash chains.

Zero external dependencies (Python 3 standard library only).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[2]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

SUPPORTED_ARTIFACT_TYPES: Tuple[str, ...] = (
    "fleet_audit",
    "security_scan",
    "cloud_preflight",
    "release_certificate",
    "governance_attestation",
    "billing_receipt",
)

_GENESIS_HASH = "0" * 64


def _extract_hmac_prefix(artifact: Dict[str, Any]) -> str:
    raw = artifact.get("hmac_sha256")
    if isinstance(raw, str):
        return raw.strip()[:16]
    return ""


def _detect_artifact_type(artifact: Dict[str, Any]) -> str:
    """Heuristically identify which of the 6 signed artifact schemas applies."""
    if isinstance(artifact.get("attestation"), dict):
        return "governance_attestation"
    if isinstance(artifact.get("receipt"), dict):
        return "billing_receipt"
    if "scanner_version" in artifact or (
        "apps_scanned" in artifact and "critical_findings_count" in artifact
    ):
        return "security_scan"
    if "deploy_targets" in artifact or (
        "passed_checks" in artifact
        and "total_checks" in artifact
        and "readiness_pct" in artifact
    ):
        return "cloud_preflight"
    if "gates" in artifact and (
        "control_planes" in artifact
        or "exporters" in artifact
        or artifact.get("verdict") in ("RELEASE_CERTIFIED", "RELEASE_BLOCKED")
    ):
        return "release_certificate"
    if "total_apps" in artifact and (
        "stdlib_reuse_matrix" in artifact
        or "avg_readiness_score" in artifact
        or "ready_count" in artifact
    ):
        return "fleet_audit"
    return "unknown"


def _verify_by_type(artifact: Dict[str, Any], resolved_type: str) -> Tuple[bool, str]:
    """Dispatch to the real constant-time HMAC-SHA256 verifier for ``resolved_type``."""
    if resolved_type == "fleet_audit":
        from cli.fleet_audit import verify_report_signature

        ok = bool(verify_report_signature(artifact))
        if not ok and type(artifact.get("avg_readiness_score")) is int:
            normalized = dict(artifact)
            normalized["avg_readiness_score"] = float(artifact["avg_readiness_score"])
            ok = bool(verify_report_signature(normalized))
        return ok, (
            "Fleet Audit report HMAC-SHA256 signature verified in constant time."
            if ok
            else "Fleet Audit report HMAC-SHA256 signature mismatch or payload tampered."
        )

    if resolved_type == "security_scan":
        from cli.fleet_security_scan import verify_security_scan_hmac

        ok = bool(verify_security_scan_hmac(artifact))
        return ok, (
            "Fleet Security Scan report HMAC-SHA256 signature verified in constant time."
            if ok
            else "Fleet Security Scan report HMAC-SHA256 signature mismatch or payload tampered."
        )

    if resolved_type == "cloud_preflight":
        from packages.kernel.cloud_launch_readiness import verify_preflight_hmac

        ok = bool(verify_preflight_hmac(artifact))
        if not ok and type(artifact.get("readiness_pct")) is int:
            normalized = dict(artifact)
            normalized["readiness_pct"] = float(artifact["readiness_pct"])
            ok = bool(verify_preflight_hmac(normalized))
        return ok, (
            "Cloud Launch Preflight report HMAC-SHA256 signature verified in constant time."
            if ok
            else "Cloud Launch Preflight report HMAC-SHA256 signature mismatch or payload tampered."
        )

    if resolved_type == "release_certificate":
        from cli.release_certify import verify_certificate_hmac

        ok = bool(verify_certificate_hmac(artifact))
        return ok, (
            "Master Release Certificate HMAC-SHA256 signature verified in constant time."
            if ok
            else "Master Release Certificate HMAC-SHA256 signature mismatch or payload tampered."
        )

    if resolved_type == "governance_attestation":
        from packages.kernel.governance_hub import GovernanceHubService

        svc = GovernanceHubService(db_path=":memory:")
        try:
            ok = bool(svc.verify_compliance_attestation(artifact))
        finally:
            svc.close()
        return ok, (
            "Governance Compliance Attestation HMAC-SHA256 signature verified in constant time."
            if ok
            else "Governance Compliance Attestation HMAC-SHA256 signature mismatch or payload tampered."
        )

    if resolved_type == "billing_receipt":
        from packages.kernel.commercial_billing import CommercialBillingService

        svc = CommercialBillingService(db_path=":memory:")
        try:
            ok = bool(svc.verify_usage_receipt(artifact))
        finally:
            svc.close()
        return ok, (
            "Commercial Billing Usage Receipt HMAC-SHA256 signature verified in constant time."
            if ok
            else "Commercial Billing Usage Receipt HMAC-SHA256 signature mismatch or payload tampered."
        )

    return False, f"Unsupported artifact type: {resolved_type}"


def verify_signed_artifact(
    artifact: dict,
    artifact_type: str = "auto",
) -> Dict[str, Any]:
    """Verify a signed Startup Factory JSON artifact using its real HMAC-SHA256 verifier.

    Args:
        artifact: Parsed JSON object representing a signed report, certificate,
            attestation, or billing receipt.
        artifact_type: Explicit artifact type name or ``"auto"`` for automatic
            schema detection.

    Returns:
        Dictionary with keys ``valid``, ``verdict`` (``SIGNATURE_VALID``,
        ``TAMPER_DETECTED``, or ``UNKNOWN_FORMAT``), ``detected_type``,
        ``hmac_prefix``, and ``detail``.
    """
    if not isinstance(artifact, dict):
        return {
            "valid": False,
            "verdict": "UNKNOWN_FORMAT",
            "detected_type": "unknown",
            "hmac_prefix": "",
            "detail": "Artifact must be a JSON object (dictionary).",
        }

    hmac_prefix = _extract_hmac_prefix(artifact)
    req_type = (artifact_type or "auto").strip().lower()

    if req_type == "auto":
        resolved_type = _detect_artifact_type(artifact)
    elif req_type in SUPPORTED_ARTIFACT_TYPES:
        resolved_type = req_type
    else:
        return {
            "valid": False,
            "verdict": "UNKNOWN_FORMAT",
            "detected_type": req_type,
            "hmac_prefix": hmac_prefix,
            "detail": (
                f"Unknown artifact_type '{req_type}'. Expected 'auto' or one of: "
                + ", ".join(SUPPORTED_ARTIFACT_TYPES)
                + "."
            ),
        }

    if resolved_type == "unknown":
        return {
            "valid": False,
            "verdict": "UNKNOWN_FORMAT",
            "detected_type": "unknown",
            "hmac_prefix": hmac_prefix,
            "detail": (
                "Could not identify signed artifact schema automatically. "
                "Supported formats: " + ", ".join(SUPPORTED_ARTIFACT_TYPES) + "."
            ),
        }

    try:
        is_valid, detail = _verify_by_type(artifact, resolved_type)
    except Exception as exc:  # noqa: BLE001
        return {
            "valid": False,
            "verdict": "TAMPER_DETECTED",
            "detected_type": resolved_type,
            "hmac_prefix": hmac_prefix,
            "detail": f"Verification error for {resolved_type}: {exc}",
        }

    return {
        "valid": bool(is_valid),
        "verdict": "SIGNATURE_VALID" if is_valid else "TAMPER_DETECTED",
        "detected_type": resolved_type,
        "hmac_prefix": hmac_prefix,
        "detail": detail,
    }


def _extract_ledger(service_or_ledger: Any) -> Any:
    if service_or_ledger is None:
        return None
    if hasattr(service_or_ledger, "verify_chain") and hasattr(service_or_ledger, "list_entries"):
        return service_or_ledger
    if hasattr(service_or_ledger, "ledger"):
        return getattr(service_or_ledger, "ledger")
    return None


def collect_unified_ledger_summary(
    services: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Aggregate real ``AuditLedger`` chain integrity and recent entries across subsystems.

    Args:
        services: Optional mapping of subsystem name (e.g. ``billing``,
            ``governance``, ``auth``, ``webhooks``) to either a kernel service
            exposing ``.ledger`` or a direct ``AuditLedger`` instance. When
            omitted, fresh read-only in-memory subsystem instances are checked
            and closed cleanly.

    Returns:
        Dictionary with keys ``chains``, ``all_chains_valid``,
        ``total_entries``, ``supported_artifact_types``, and ``recent_entries``.
    """
    owned_services: List[Any] = []
    target_services: Dict[str, Any]

    if services is not None:
        target_services = dict(services)
    else:
        from packages.kernel.commercial_billing import CommercialBillingService
        from packages.kernel.enterprise_auth import EnterpriseAuthService
        from packages.kernel.governance_hub import GovernanceHubService
        from packages.kernel.webhook_dispatcher import WebhookDispatcher

        billing_svc = CommercialBillingService(db_path=":memory:")
        governance_svc = GovernanceHubService(db_path=":memory:")
        auth_svc = EnterpriseAuthService(db_path=":memory:")
        webhooks_svc = WebhookDispatcher(db_path=":memory:")
        owned_services = [billing_svc, governance_svc, auth_svc, webhooks_svc]
        target_services = {
            "billing": billing_svc,
            "governance": governance_svc,
            "auth": auth_svc,
            "webhooks": webhooks_svc,
        }

    chains: List[Dict[str, Any]] = []
    recent_entries: List[Dict[str, Any]] = []

    try:
        for subsystem_name, svc in target_services.items():
            ledger = _extract_ledger(svc)
            if ledger is None:
                chains.append(
                    {
                        "subsystem": str(subsystem_name),
                        "valid": False,
                        "entry_count": 0,
                        "head_hash": _GENESIS_HASH,
                        "failed_seq": None,
                        "reason": "ledger_unavailable",
                    }
                )
                continue

            verification = ledger.verify_chain()
            entry_count = int(verification.get("entries_checked", 0))
            head_hash = str(verification.get("head_hash") or _GENESIS_HASH)
            chains.append(
                {
                    "subsystem": str(subsystem_name),
                    "valid": bool(verification.get("valid", False)),
                    "entry_count": entry_count,
                    "head_hash": head_hash,
                    "failed_seq": verification.get("failed_seq"),
                    "reason": verification.get("reason"),
                }
            )

            entries = ledger.list_entries(limit=25)
            for item in entries:
                recent_entries.append(
                    {
                        "subsystem": str(subsystem_name),
                        "seq": int(item.get("seq", 0)),
                        "timestamp": float(item.get("timestamp", 0.0)),
                        "tenant_id": str(item.get("tenant_id") or ""),
                        "domain": str(item.get("domain") or ""),
                        "actor": str(item.get("actor") or ""),
                        "action": str(item.get("action") or ""),
                        "resource_id": str(item.get("resource_id") or ""),
                        "prev_hash": str(item.get("prev_hash") or ""),
                        "entry_hash": str(item.get("entry_hash") or ""),
                    }
                )
    finally:
        for svc in owned_services:
            try:
                svc.close()
            except Exception:  # noqa: BLE001
                pass

    recent_entries.sort(
        key=lambda row: (row["timestamp"], row["seq"]),
        reverse=True,
    )
    recent_entries = recent_entries[:50]

    total_entries = sum(int(c["entry_count"]) for c in chains)
    all_chains_valid = all(bool(c["valid"]) for c in chains) if chains else True

    return {
        "chains": chains,
        "all_chains_valid": all_chains_valid,
        "total_entries": total_entries,
        "supported_artifact_types": list(SUPPORTED_ARTIFACT_TYPES),
        "recent_entries": recent_entries,
    }
