"""Cross-Vendor Neural OS Interoperability & Zero-Trust Intent Sandbox Auditor (Package #150, MCP #158).

Audits v3.0 Neural OS interoperability across assistive ecosystems (iOS/macOS/Windows/Android/XR):
  - IEEE P2731 unified BCI metadata compliance & LSL clock jitter <= 1.0 ms
  - Native OS HID / Switch-Control bridge latency <= 15.0 ms
  - Zero-trust third-party app sandbox (blocks raw neural stream access; exposes only decoded intent)
  - Offline local-inference fallback verified (zero cloud dependency for basic cursor/speech)
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def audit_neural_os_interop(
    os_bridge_name: str = "NeuroForge-HID-P2731-Bridge",
    ieee_p2731_compliant: bool = True,
    lsl_clock_jitter_ms: float = 0.35,
    hid_bridge_latency_ms: float = 8.2,
    raw_stream_sandbox_blocked: bool = True,
    offline_fallback_verified: bool = True,
    supported_os_targets: int = 4,
) -> Dict[str, Any]:
    """Audit Neural OS IEEE P2731 interoperability, HID latency, and zero-trust raw-stream sandboxing."""
    violations: List[str] = []
    if not ieee_p2731_compliant:
        violations.append("IEEE_P2731_NONCOMPLIANT: Neural OS bridge lacks IEEE P2731 standardized BCI metadata export.")
    if lsl_clock_jitter_ms > 1.0:
        violations.append(
            f"LSL_JITTER_HIGH: Lab Streaming Layer sync jitter ({lsl_clock_jitter_ms:.2f} ms) > 1.00 ms ceiling."
        )
    if hid_bridge_latency_ms > 15.0:
        violations.append(
            f"HID_LATENCY_HIGH: Native OS HID/Switch-Control bridge latency ({hid_bridge_latency_ms:.1f} ms) > 15.0 ms."
        )
    if not raw_stream_sandbox_blocked:
        violations.append("SANDBOX_LEAK_RISK: Third-party apps can read raw neural waveforms instead of intent-only tokens.")
    if not offline_fallback_verified:
        violations.append("CLOUD_DEPENDENCY_RISK: Assistive cursor/speech fails without live cloud connectivity.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge.neural_os_interop.v1",
        "os_bridge_name": os_bridge_name,
        "supported_os_targets": supported_os_targets,
        "passed": passed,
        "verdict": "NEURAL_OS_INTEROP_PASS" if passed else "NEURAL_OS_INTEROP_HOLD",
        "interop_checks": {
            "ieee_p2731_compliant": ieee_p2731_compliant,
            "lsl_clock_jitter_ms": round(lsl_clock_jitter_ms, 3),
            "hid_bridge_latency_ms": round(hid_bridge_latency_ms, 2),
            "raw_stream_sandbox_blocked": raw_stream_sandbox_blocked,
            "offline_fallback_verified": offline_fallback_verified,
        },
        "violations": violations,
        "truth_in_evidence": (
            "In-silico Neural OS HID/P2731 interoperability and zero-trust sandbox audit; "
            "requires OS platform certification (Apple MFi / Bluetooth SIG HID) for commercial release."
        ),
    }
    payload["interop_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
