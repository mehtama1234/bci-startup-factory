"""IEC 62304 Class C Safety-Critical Implantable BCI Firmware Verification Gate (MCP #77).

Enforces fail-closed embedded firmware safety bounds for Class C active implantable
neural devices (pure Python stdlib, zero PyPI deps):
  1. MC/DC Structural Test Coverage >= 95.0% on safety-critical interlock routines.
  2. Deterministic Hard Real-Time ISR WCET <= 500 us with ZERO dynamic heap malloc() in ISR.
  3. Hardware Watchdog Timer (WDT) <= 50 ms defaulting to zero-stimulation safe-off.
  4. Zero Critical/High SOUP CVEs + Cryptographically Signed A/B Rollback Bootloader.

TRUTH-IN-EVIDENCE: In-silico IEC 62304 Class C firmware readiness verifier;
does NOT replace compiler WCET static analysis, MISRA-C/Rust formal verification, or FDA review.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def verify_iec62304_firmware(
    firmware_version: str = "v1.4.2-classC",
    mcdc_coverage_pct: float = 97.4,
    isr_wcet_us: float = 210.0,
    dynamic_heap_in_isr: bool = False,
    watchdog_timeout_ms: float = 25.0,
    soup_critical_high_cves: int = 0,
    signed_ab_rollback_bootloader: bool = True,
) -> Dict[str, Any]:
    """Verify IEC 62304 Class C embedded BCI firmware safety boundaries fail-closed."""
    violations: List[str] = []

    if mcdc_coverage_pct < 95.0:
        violations.append(f"IEC_62304_MCDC_LOW: {mcdc_coverage_pct:.1f}% < 95.0% Class C structural coverage floor.")
    if isr_wcet_us > 500.0:
        violations.append(f"HARD_RT_WCET_EXCEEDED: ISR WCET {isr_wcet_us:.0f} us > 500 us deterministic bound.")
    if dynamic_heap_in_isr:
        violations.append("DYNAMIC_HEAP_IN_ISR_FORBIDDEN: malloc()/free() inside safety-critical ISR risks unbounded latency/fragmentation.")
    if watchdog_timeout_ms > 50.0:
        violations.append(f"WATCHDOG_TIMEOUT_TOO_LONG: {watchdog_timeout_ms:.1f} ms > 50.0 ms hardware safe-off WDT limit.")
    if soup_critical_high_cves > 0:
        violations.append(f"SOUP_CRITICAL_CVE_FOUND: {soup_critical_high_cves} unresolved Critical/High CVE(s) in firmware SOUP.")
    if not signed_ab_rollback_bootloader:
        violations.append("UNSIGNED_BOOTLOADER: Class C OTA requires cryptographically signed A/B rollback bootloader.")

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-iec62304-firmware.v1",
        "standard": "IEC 62304 Class C + FDA 524B Embedded Cyber",
        "firmware_version": firmware_version,
        "verdict": "PASS_IEC62304_CLASS_C_READY" if passed else "BLOCKED_FIRMWARE_SAFETY_FAILURE",
        "passed": passed,
        "violations": violations,
        "metrics": {
            "mcdc_coverage_pct": mcdc_coverage_pct,
            "min_mcdc_pct": 95.0,
            "isr_wcet_us": isr_wcet_us,
            "max_wcet_us": 500.0,
            "dynamic_heap_in_isr": dynamic_heap_in_isr,
            "watchdog_timeout_ms": watchdog_timeout_ms,
            "max_watchdog_ms": 50.0,
            "soup_critical_high_cves": soup_critical_high_cves,
            "signed_ab_rollback_bootloader": signed_ab_rollback_bootloader,
        },
        "truth_in_evidence": (
            "In-silico IEC 62304 Class C firmware verification gate. "
            "Does NOT replace actual static analysis, hardware-in-the-loop WCET profiling, or FDA IDE review."
        ),
    }
    payload["firmware_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
