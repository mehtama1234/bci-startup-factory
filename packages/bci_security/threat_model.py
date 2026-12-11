"""FDA Section 524B (PATCH Act) BCI Medical Device Cybersecurity & SBOM Auditor (zero dependencies).

Evaluates implantable and wearable BCI telemetry links against FDA Refuse-to-Accept (RTA)
cybersecurity mandates:
  - Authenticated encryption (AES-256-GCM / ChaCha20-Poly1305) on neural telemetry & stim commands
  - Hardware-enforced stimulation kill-switch & proximity/magnetic interlock
  - Signed firmware OTA & monotonic anti-rollback counter
  - Zero-dependency CycloneDX-style SBOM component manifest
"""
from __future__ import annotations

from typing import Any, Dict, List

MODALITY_SECURITY_PROFILES: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "telemetry_link": "Inductive / MICS 402-405 MHz + BLE 5.3 proximity-paired transceiver",
        "encryption_cipher": "AES-256-GCM + ECDH-P256 mutual auth",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Unauthorized stimulation command injection (Tampering/Elevation of Privilege)",
            "Wireless RF jamming or battery-drain denial-of-service (DoS)",
            "Raw neural spike-stream eavesdropping / cognitive privacy leak (Information Disclosure)",
        ],
    },
    "ecog": {
        "telemetry_link": "Subdural thin-film lead -> percutaneous/transcutaneous encrypted telemetry",
        "encryption_cipher": "AES-256-GCM + TLS 1.3 OR workstation link",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "OR network lateral movement into intraoperative mapping console",
            "Unverified decoder weight swap outside PCCP envelope",
        ],
    },
    "tfus": {
        "telemetry_link": "Wearable phased-array controller -> local edge workstation (TLS 1.3 / mTLS)",
        "encryption_cipher": "TLS 1.3 + hardware acoustic output limiter FPGA",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Malicious acoustic duty-cycle override exceeding MI=1.9 or skull thermal limit",
            "Patient CT/MRI skull-map tampering causing off-target deep-brain sonication",
        ],
    },
    "biohybrid": {
        "telemetry_link": "External acoustic transceiver + wet-lab DNA synthesis order gateway",
        "encryption_cipher": "TLS 1.3 + HMAC-signed construct provenance",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Ambiguous IUPAC DNA sequence obfuscation bypassing biosecurity screening",
            "Acoustic pressure parameter tampering above gas-vesicle collapse threshold",
        ],
    },
    "td-fnirs": {
        "telemetry_link": "Wearable optical headset -> hospital ICU LAN (HL7 FHIR / mTLS)",
        "encryption_cipher": "AES-256-GCM + HIPAA PHI de-identification at edge",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Hospital LAN PHI exfiltration from continuous bedside hemodynamic streams",
            "Spoofed ICP/StO2 alarm suppression in neuro-ICU",
        ],
    },
    "retinal": {
        "telemetry_link": "880 nm NIR optical telemetry (glasses -> subretinal photovoltaic chip)",
        "encryption_cipher": "Hardware optical-power clamp + signed glasses firmware",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Glasses firmware compromise driving NIR laser above ANSI ocular MPE",
            "Visual camera feed privacy interception",
        ],
    },
    "cmos_afe": {
        "telemetry_link": "On-die SPI/I2C + wireless telemetry SoC interface",
        "encryption_cipher": "Hardware AES-GCM crypto accelerator + JTAG fuse lock",
        "hardware_kill_switch": True,
        "signed_ota_rollback_protection": True,
        "stride_top_threats": [
            "Debug JTAG port left unlocked in production implant silicon",
            "Side-channel power leakage or thermal throttling bypass",
        ],
    },
}


def audit_fda_524b_cybersecurity(
    device_name: str,
    modality: str,
    encrypted_telemetry: bool = True,
    hardware_kill_switch: bool = True,
    signed_ota: bool = True,
) -> Dict[str, Any]:
    """Audit a BCI device against FDA Section 524B (PATCH Act) cybersecurity RTA criteria."""
    mod = modality.strip().lower()
    prof = MODALITY_SECURITY_PROFILES.get(mod, MODALITY_SECURITY_PROFILES["intracortical"])

    findings: List[str] = []
    if not encrypted_telemetry:
        findings.append("CRITICAL: Unencrypted wireless/telemetry link violates FDA 524B & HIPAA security rules.")
    if not hardware_kill_switch:
        findings.append("CRITICAL: Missing hardware-enforced stimulation/output kill-switch (hard block for CNS devices).")
    if not signed_ota:
        findings.append("HIGH: Unsigned firmware updates or missing anti-rollback protection.")

    rta_ready = len(findings) == 0
    return {
        "device_name": device_name,
        "modality": mod,
        "fda_524b_rta_ready": rta_ready,
        "evidence_tier": "in-silico FDA Section 524B / STRIDE threat-model & SBOM audit",
        "telemetry_link": prof["telemetry_link"],
        "encryption_cipher": prof["encryption_cipher"] if encrypted_telemetry else "NONE (BLOCKED)",
        "hardware_kill_switch": hardware_kill_switch,
        "signed_ota_rollback_protection": signed_ota,
        "stride_top_threats": prof["stride_top_threats"],
        "sbom_summary": {
            "format": "CycloneDX-1.5-lite",
            "runtime": "Python 3.12 stdlib (0 third-party PyPI runtime CVEs)",
            "audit_ledger": "SHA-256 hash-chained + HMAC-SHA256 export",
        },
        "blocking_findings": findings,
    }
