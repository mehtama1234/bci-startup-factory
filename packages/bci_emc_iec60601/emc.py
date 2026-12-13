"""IEC 60601-1-2 Ed. 4.1 EMC / ESD / RF Immunity & Defibrillator Protection (Package #129, MCP #137).

Verifies air/contact ESD immunity (>=15 kV / >=8 kV), RF radiated immunity (>=10 V/m),
ISO 14708-3 defibrillator & monopolar electrocautery survival, and conducted emissions.
Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_iec60601_emc_esd(
    device_name: str = "SpikeLink-1024",
    air_esd_kv: float = 15.0,
    contact_esd_kv: float = 8.0,
    rf_immunity_v_per_m: float = 10.0,
    defib_shock_protected: bool = True,
    electrocautery_clamp_verified: bool = True,
    cispr11_class_b_margin_db: float = 4.5,
) -> Dict[str, Any]:
    """Verify IEC 60601-1-2 EMC/ESD and ISO 14708-3 defibrillator/electrocautery protection."""
    violations: List[str] = []
    if float(air_esd_kv) < 15.0 or float(contact_esd_kv) < 8.0:
        violations.append(f"ESD_IMMUNITY_LOW: Air={air_esd_kv} kV / Contact={contact_esd_kv} kV (need >=15/8 kV IEC 60601-1-2).")
    if float(rf_immunity_v_per_m) < 10.0:
        violations.append(f"RF_IMMUNITY_LOW: {rf_immunity_v_per_m} V/m < 10 V/m home/hospital 5G/Wi-Fi immunity floor.")
    if not defib_shock_protected:
        violations.append("DEFIB_SHOCK_UNPROTECTED: ISO 14708-3 requires 5 kV defibrillation recovery without permanent reset.")
    if not electrocautery_clamp_verified:
        violations.append("CAUTERY_UNPROTECTED: Monopolar RF electrocautery diode clamp required for surgical implants.")
    if float(cispr11_class_b_margin_db) < 3.0:
        violations.append(f"CISPR11_MARGIN_THIN: {cispr11_class_b_margin_db} dB < 3.0 dB radiated emissions margin.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.iec60601_emc_esd.v2",
        "device_name": device_name,
        "air_esd_kv": air_esd_kv,
        "contact_esd_kv": contact_esd_kv,
        "rf_immunity_v_per_m": rf_immunity_v_per_m,
        "defib_shock_protected": defib_shock_protected,
        "electrocautery_clamp_verified": electrocautery_clamp_verified,
        "cispr11_class_b_margin_db": cispr11_class_b_margin_db,
        "passed": passed,
        "verdict": "IEC60601_EMC_AND_DEFIB_PASS" if passed else "IEC60601_EMC_FAILURE_BLOCK",
        "violations": violations,
    }
