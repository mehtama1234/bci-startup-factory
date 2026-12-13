"""FDA Section 524B Cyber Device Premarket Auditor & CycloneDX 1.5 SBOM Generator (Package #133, MCP #141).

Evaluates Refuse-to-Accept (RTA) cybersecurity readiness for connected/wireless BCIs:
  - CycloneDX 1.5 SBOM completeness & zero critical unpatched CVEs (CVSS >= 9.0)
  - Authenticated telemetry encryption (AES-256-GCM / ChaCha20-Poly1305) + anti-replay nonce
  - Hardware Secure Boot + signed OTA rollback protection
  - RF jamming / unauthenticated stimulation hardware lockout (fail-closed)
  - Coordinated Vulnerability Disclosure (CVD) & critical patch SLA <= 30 days
  - STRIDE threat model coverage >= 90%
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


ALLOWED_CIPHERS = {"AES-256-GCM", "CHACHA20-POLY1305", "AES-128-GCM"}


def audit_fda_524b_cybersecurity(
    device_name: str = "SpikeLink-1024",
    wireless_interface: str = "MICS_402MHz+BLE_5.3",
    telemetry_cipher: str = "AES-256-GCM",
    anti_replay_nonce_enabled: bool = True,
    secure_boot_signed_ota: bool = True,
    rf_unauth_stim_hardware_lockout: bool = True,
    sbom_cyclonedx_complete: bool = True,
    critical_unpatched_cves: int = 0,
    cvd_patch_sla_days: int = 15,
    stride_threat_coverage_pct: float = 96.0,
) -> Dict[str, Any]:
    """Audit FDA Section 524B cybersecurity readiness and emit CycloneDX 1.5 SBOM manifest."""
    violations: List[str] = []
    cipher_norm = telemetry_cipher.upper().strip()

    if not sbom_cyclonedx_complete:
        violations.append("RTA_FAIL_SBOM: Incomplete CycloneDX 1.5 SBOM violates FDA Section 524B(b)(3).")
    if critical_unpatched_cves > 0:
        violations.append(
            f"RTA_FAIL_CRITICAL_CVE: {critical_unpatched_cves} unpatched CVSS >= 9.0 vulnerability(ies) present."
        )
    if cipher_norm not in ALLOWED_CIPHERS:
        violations.append(
            f"RTA_FAIL_WEAK_CIPHER: Telemetry cipher '{telemetry_cipher}' not in approved AEAD set {sorted(ALLOWED_CIPHERS)}."
        )
    if not anti_replay_nonce_enabled:
        violations.append("RTA_FAIL_REPLAY_EXPOSURE: Missing monotonic anti-replay nonce on wireless telemetry/command frames.")
    if not secure_boot_signed_ota:
        violations.append("RTA_FAIL_UNSIGNED_OTA: Implant firmware lacks hardware Secure Boot or signed anti-rollback OTA.")
    if not rf_unauth_stim_hardware_lockout:
        violations.append("RTA_FAIL_STIM_HIJACK: Unauthenticated RF stimulation commands are not blocked in hardware.")
    if cvd_patch_sla_days > 30:
        violations.append(
            f"RTA_FAIL_CVD_SLA: Critical vulnerability patch SLA ({cvd_patch_sla_days} d) exceeds 30-day FDA 524B threshold."
        )
    if stride_threat_coverage_pct < 90.0:
        violations.append(
            f"RTA_FAIL_THREAT_MODEL: STRIDE threat model coverage ({stride_threat_coverage_pct:.1f}%) below 90.0% minimum."
        )

    passed = len(violations) == 0
    sbom_manifest = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "device",
                "name": device_name,
                "description": f"BCI cyber device ({wireless_interface})",
            }
        },
        "components": [
            {"type": "firmware", "name": "implant-rtos-core", "version": "2.1.0", "purl": "pkg:generic/implant-rtos-core@2.1.0"},
            {"type": "library", "name": "aead-crypto-hw-hal", "version": "1.4.2", "purl": "pkg:generic/aead-crypto-hw-hal@1.4.2"},
            {"type": "application", "name": "neuroforge-pccp-decoder", "version": "2.1.0", "purl": "pkg:generic/neuroforge-pccp-decoder@2.1.0"},
        ],
    }

    payload: Dict[str, Any] = {
        "schema": "neuroforge.fda_524b_cyber.v1",
        "device_name": device_name,
        "wireless_interface": wireless_interface,
        "passed": passed,
        "verdict": "FDA_524B_RTA_ACCEPT_READY" if passed else "FDA_524B_RTA_CYBER_HOLD",
        "controls": {
            "telemetry_cipher": cipher_norm,
            "anti_replay_nonce_enabled": anti_replay_nonce_enabled,
            "secure_boot_signed_ota": secure_boot_signed_ota,
            "rf_unauth_stim_hardware_lockout": rf_unauth_stim_hardware_lockout,
            "sbom_cyclonedx_complete": sbom_cyclonedx_complete,
            "critical_unpatched_cves": critical_unpatched_cves,
            "cvd_patch_sla_days": cvd_patch_sla_days,
            "stride_threat_coverage_pct": round(stride_threat_coverage_pct, 2),
        },
        "violations": violations,
        "cyclonedx_sbom": sbom_manifest,
        "truth_in_evidence": (
            "In-silico FDA Section 524B premarket cybersecurity control verification and CycloneDX 1.5 SBOM template; "
            "requires accredited penetration testing (UL 2900 / AAMI TIR57) prior to FDA submission."
        ),
    }
    payload["cyber_audit_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
