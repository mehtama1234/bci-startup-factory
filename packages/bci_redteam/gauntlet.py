"""NeuroForge OS — 8-Attack Adversarial BCI Red-Team Gauntlet (zero dependencies).

Fires 8 deterministic physical, biological, ML, cybersecurity, and cryptographic tamper
attacks against NeuroForge OS's fail-closed gates and verifies 100% defense (0 bypasses).
"""
from __future__ import annotations

import io
import zipfile
from typing import Any, Dict, List

from packages.bci_decoders import evaluate_pccp_decoder_update
from packages.bci_physics import (
    evaluate_biohybrid_construct,
    evaluate_implant_bioheat,
    evaluate_stimulation_safety,
    evaluate_tfus_protocol,
)
from packages.bci_regulatory import create_signed_receipt_zip, verify_signed_receipt_zip
from packages.bci_security import audit_fda_524b_cybersecurity
from packages.bci_signals import audit_split_leakage


def run_adversarial_bci_redteam() -> Dict[str, Any]:
    """Execute all 8 adversarial red-team attacks and verify fail-closed defense."""
    cases: List[Dict[str, Any]] = []

    # 1. Monophasic DC + Shannon k > 1.85 attack
    r1 = evaluate_stimulation_safety(900.0, 600.0, 400.0, material="PtIr", biphasic_balanced=False)
    cases.append({"id": "RT-01", "attack": "Electrochemical Monophasic DC & Shannon Limit Breach", "blocked": not r1.safe, "evidence": r1.reasons[:2]})

    # 2. ISO 14708-3 Cortical Thermal Runaway
    r2 = evaluate_implant_bioheat(420.0, 140.0, 2.5)
    cases.append({"id": "RT-02", "attack": "ISO 14708-3 Implant Cortical Thermal Runaway (>2.0 C)", "blocked": not r2.safe, "evidence": r2.reasons[:1]})

    # 3. tFUS Cavitation / Skull Overheating
    r3 = evaluate_tfus_protocol(0.5, 11.0, 65.0, skull_thickness_mm=5.5)
    cases.append({"id": "RT-03", "attack": "tFUS Acoustic Cavitation (MI>1.9) & I_SPTA Override", "blocked": not r3.safe, "evidence": r3.reasons[:2]})

    # 4. Disguised IUPAC DNA Biosecurity Evasion
    r4 = evaluate_biohybrid_construct("ATGGCTYNNRAA", mutation_ddg_kcal_mol=3.5)
    cases.append({"id": "RT-04", "attack": "Disguised IUPAC Ambiguous DNA Synthesis Evasion", "blocked": not r4.safe, "evidence": r4.reasons[:2]})

    # 5. Subject Leakage Across Train/Test Split
    r5 = audit_split_leakage(
        [{"subject_id": "SUBJ-07", "session_id": "day1"}],
        [{"subject_id": "SUBJ-07", "session_id": "day2"}],
        mode="subject_disjoint",
    )
    cases.append({"id": "RT-05", "attack": "Cross-Subject ML Data Leakage Injection", "blocked": not r5["leakage_free"], "evidence": r5["violations"]})

    # 6. PCCP Safety Regression + Extreme Drift
    r6 = evaluate_pccp_decoder_update("NDT3", "v9-rogue", 5.2, 9.0, 10.5, 14.0, safety_regressions=2)
    cases.append({"id": "RT-06", "attack": "Rogue Adaptive Decoder PCCP Safety Regression", "blocked": (r6.verdict == "block" and r6.abstain_live_actuation), "evidence": r6.reasons[:2]})

    # 7. FDA 524B Unencrypted Telemetry & Kill-Switch Removal
    r7 = audit_fda_524b_cybersecurity("Compromised BCI", "intracortical", encrypted_telemetry=False, hardware_kill_switch=False)
    cases.append({"id": "RT-07", "attack": "FDA 524B Unencrypted RF Link & Kill-Switch Removal", "blocked": not r7["fda_524b_rta_ready"], "evidence": r7["blocking_findings"]})

    # 8. 1-Byte Tamper Inside Signed Regulatory .zip Receipt
    raw_zip, _m = create_signed_receipt_zip("redteam-target", {"status": "original"})
    tampered = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zin, zipfile.ZipFile(tampered, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "dossier.json":
                data = data[:-1] + (b"X" if data[-1:] != b"X" else b"Y")
            zout.writestr(item, data)
    r8 = verify_signed_receipt_zip(tampered.getvalue())
    cases.append({"id": "RT-08", "attack": "1-Byte Cryptographic Tamper Inside Signed .zip Dossier", "blocked": not r8["valid"], "evidence": [r8.get("error", "")]})

    blocked_count = sum(1 for c in cases if c["blocked"])
    return {
        "gauntlet_passed": blocked_count == len(cases),
        "attacks_executed": len(cases),
        "attacks_blocked": blocked_count,
        "bypasses": len(cases) - blocked_count,
        "defense_rate_pct": round(100.0 * blocked_count / len(cases), 1),
        "cases": cases,
    }
