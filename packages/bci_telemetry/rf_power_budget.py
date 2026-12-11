"""Implantable BCI Wireless RF Link, Compression, Battery Autonomy & FCC SAR Verifier.

Evaluates the four coupled wireless/power constraints for neural implants & wearables
(pure Python stdlib, zero PyPI deps):
  1. RF Link Budget (FCC MICS 402-405 MHz, BLE 2.4 GHz, UWB 6.5 GHz):
     - Free-space + cranial tissue path loss -> RX power (dBm) & SNR link margin (>= 10 dB).
  2. Neural Bitrate vs. On-Chip Compression:
     - Computes raw bitrate (channels * fs * bits) vs. on-implant compressed bitrate
       and verifies it fits within RF link capacity with >= 20% protocol headroom.
  3. Battery Autonomy & Inductive Charging Thermal Gate (ISO 14708-3):
     - Verifies waking-day autonomy (>= 12.0 hours) and inductive charging delta_T <= 2.0 C.
  4. FCC 47 CFR 1.1310 Head SAR Limit (<= 1.6 W/kg averaged over 1g tissue).

TRUTH-IN-EVIDENCE: Closed-form RF link & thermal engineering verification; does NOT
replace anechoic chamber RF testing, physical SAR phantom measurements, or FCC certification.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, List

_RF_BANDS: Dict[str, Dict[str, float]] = {
    "MICS_403MHZ": {
        "freq_mhz": 403.5,
        "max_eirp_dbm": -16.0,
        "tissue_loss_db_per_cm": 3.2,
        "max_capacity_mbps": 0.80,
        "rx_sensitivity_dbm": -98.0,
    },
    "BLE_2_4GHZ": {
        "freq_mhz": 2440.0,
        "max_eirp_dbm": 4.0,
        "tissue_loss_db_per_cm": 11.5,
        "max_capacity_mbps": 1.60,
        "rx_sensitivity_dbm": -92.0,
    },
    "UWB_6_5GHZ": {
        "freq_mhz": 6500.0,
        "max_eirp_dbm": -10.0,
        "tissue_loss_db_per_cm": 18.0,
        "max_capacity_mbps": 24.0,
        "rx_sensitivity_dbm": -85.0,
    },
    "WIFI_WEARABLE_5GHZ": {
        "freq_mhz": 5200.0,
        "max_eirp_dbm": 15.0,
        "tissue_loss_db_per_cm": 0.0,
        "max_capacity_mbps": 85.0,
        "rx_sensitivity_dbm": -78.0,
    },
}


def verify_wireless_rf_and_power(
    modality: str = "intracortical",
    rf_band: str = "BLE_2_4GHZ",
    channel_count: int = 1024,
    sample_rate_hz: float = 20000.0,
    adc_bits: int = 12,
    on_chip_compression_ratio: float = 250.0,
    tx_power_dbm: float = 0.0,
    tissue_depth_cm: float = 1.2,
    air_distance_m: float = 0.35,
    battery_capacity_mah: float = 120.0,
    battery_voltage_v: float = 3.7,
    implant_total_power_mw: float = 22.0,
    inductive_charge_power_mw: float = 180.0,
    inductive_coil_efficiency_pct: float = 78.0,
    head_sar_1g_w_per_kg: float = 0.42,
) -> Dict[str, Any]:
    """Verify wireless RF link margin, bitrate compression, battery autonomy, charging bioheat, and FCC SAR."""
    band_key = rf_band.strip().upper()
    band = _RF_BANDS.get(band_key, _RF_BANDS["BLE_2_4GHZ"])
    violations: List[str] = []

    # 1. RF Link Budget (FSPL + cranial tissue attenuation)
    freq_mhz = band["freq_mhz"]
    dist_km = max(air_distance_m, 0.01) / 1000.0
    fspl_db = 32.44 + 20.0 * math.log10(freq_mhz) + 20.0 * math.log10(dist_km)
    tissue_loss_db = band["tissue_loss_db_per_cm"] * max(tissue_depth_cm, 0.0)
    rx_power_dbm = tx_power_dbm - fspl_db - tissue_loss_db
    link_margin_db = rx_power_dbm - band["rx_sensitivity_dbm"]

    eirp_ok = tx_power_dbm <= band["max_eirp_dbm"]
    margin_ok = link_margin_db >= 10.0
    if not eirp_ok:
        violations.append(
            f"FCC_EIRP_EXCEEDED: TX {tx_power_dbm:.1f} dBm > {band_key} regulatory max {band['max_eirp_dbm']:.1f} dBm."
        )
    if not margin_ok:
        violations.append(
            f"RF_LINK_MARGIN_LOW: {link_margin_db:.1f} dB < 10.0 dB minimum clinical link margin (RX={rx_power_dbm:.1f} dBm)."
        )

    # 2. Raw vs. Compressed Neural Bitrate vs. RF Capacity (with 20% protocol overhead reserve)
    raw_bitrate_mbps = (channel_count * sample_rate_hz * adc_bits) / 1_000_000.0
    comp_ratio = max(on_chip_compression_ratio, 1.0)
    compressed_bitrate_mbps = raw_bitrate_mbps / comp_ratio
    usable_capacity_mbps = band["max_capacity_mbps"] * 0.80
    bitrate_ok = compressed_bitrate_mbps <= usable_capacity_mbps
    if not bitrate_ok:
        violations.append(
            f"RF_BITRATE_OVERFLOW: Compressed {compressed_bitrate_mbps:.2f} Mbps > usable {band_key} capacity {usable_capacity_mbps:.2f} Mbps "
            f"(raw {raw_bitrate_mbps:.1f} Mbps / {comp_ratio:.0f}x). Increase on-chip spike/bandpower compression or switch to UWB."
        )

    # 3. Battery Autonomy & Inductive Charging Bioheat (ISO 14708-3 <= 2.0 C)
    battery_mwh = battery_capacity_mah * battery_voltage_v
    autonomy_hours = battery_mwh / max(implant_total_power_mw, 0.1)
    autonomy_ok = autonomy_hours >= 12.0
    if not autonomy_ok:
        violations.append(
            f"BATTERY_AUTONOMY_SHORT: {autonomy_hours:.1f} h < 12.0 h waking-day minimum clinical autonomy."
        )

    eff = max(min(inductive_coil_efficiency_pct, 99.0), 10.0) / 100.0
    charge_loss_mw = inductive_charge_power_mw * (1.0 - eff)
    # Conservative scalp/cranial coil thermal impedance ~ 0.022 C/mW
    charging_delta_t_c = round(charge_loss_mw * 0.022, 3)
    charge_thermal_ok = charging_delta_t_c <= 2.0
    if not charge_thermal_ok:
        violations.append(
            f"ISO_14708_3_CHARGING_BIOHEAT: Inductive coil loss ({charge_loss_mw:.1f} mW) yields delta_T={charging_delta_t_c:.2f} C > 2.0 C limit."
        )
    recharge_minutes = round(60.0 * (battery_mwh / max(inductive_charge_power_mw * eff, 1.0)), 1)

    # 4. FCC 47 CFR 1.1310 1g Head SAR (<= 1.6 W/kg)
    sar_ok = head_sar_1g_w_per_kg <= 1.6
    if not sar_ok:
        violations.append(
            f"FCC_HEAD_SAR_EXCEEDED: {head_sar_1g_w_per_kg:.2f} W/kg > 1.60 W/kg FCC 1g tissue SAR limit."
        )

    passed = len(violations) == 0
    payload: Dict[str, Any] = {
        "schema": "neuroforge-wireless-rf-power.v1",
        "modality": modality.strip().lower(),
        "rf_band": band_key,
        "verdict": "PASS_WIRELESS_BUDGET" if passed else "BLOCKED_RF_OR_POWER_VIOLATION",
        "passed": passed,
        "violations": violations,
        "rf_link_gate": {
            "passed": eirp_ok and margin_ok,
            "freq_mhz": freq_mhz,
            "tx_power_dbm": tx_power_dbm,
            "max_eirp_dbm": band["max_eirp_dbm"],
            "fspl_db": round(fspl_db, 2),
            "tissue_loss_db": round(tissue_loss_db, 2),
            "rx_power_dbm": round(rx_power_dbm, 2),
            "rx_sensitivity_dbm": band["rx_sensitivity_dbm"],
            "link_margin_db": round(link_margin_db, 2),
            "min_margin_db": 10.0,
        },
        "bitrate_compression_gate": {
            "passed": bitrate_ok,
            "channel_count": channel_count,
            "sample_rate_hz": sample_rate_hz,
            "raw_bitrate_mbps": round(raw_bitrate_mbps, 3),
            "on_chip_compression_ratio": comp_ratio,
            "compressed_bitrate_mbps": round(compressed_bitrate_mbps, 3),
            "usable_rf_capacity_mbps": round(usable_capacity_mbps, 3),
        },
        "power_and_charging_gate": {
            "passed": autonomy_ok and charge_thermal_ok,
            "battery_mwh": round(battery_mwh, 1),
            "implant_total_power_mw": implant_total_power_mw,
            "autonomy_hours": round(autonomy_hours, 2),
            "min_autonomy_hours": 12.0,
            "inductive_charge_loss_mw": round(charge_loss_mw, 2),
            "charging_delta_t_c": charging_delta_t_c,
            "max_charging_delta_t_c": 2.0,
            "estimated_full_recharge_min": recharge_minutes,
        },
        "fcc_sar_gate": {
            "passed": sar_ok,
            "head_sar_1g_w_per_kg": head_sar_1g_w_per_kg,
            "fcc_1g_limit_w_per_kg": 1.6,
        },
        "truth_in_evidence": (
            "In-silico RF link budget, neural bitrate compression, inductive charging bioheat, "
            "and FCC SAR engineering verification. Does NOT replace physical anechoic chamber, "
            "SAR phantom, or FCC / ISO 14708-3 certification testing."
        ),
    }
    payload["verification_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload
