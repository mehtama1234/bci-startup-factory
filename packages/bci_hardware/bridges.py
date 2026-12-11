"""BCI Hardware, Simulator & Standard-Format Bridge Exporters (zero dependencies).

Generates modality-matched, ready-to-run external engineering configs:
  - tfus / biohybrid : k-Wave transcranial acoustic simulation config + phase-correction grid
  - intracortical / ecog : NWB 2.7 / BIDS-iEEG dataset_description & LSL stream manifest
  - td-fnirs : SNIRF 1.1 MNI-152 3D optode montage compatible with NeuroFlow & Kernel Flow 2
  - retinal / cmos_afe : ISO 14708-3 bench oscilloscope & saline-soak acceptance test protocol
"""
from __future__ import annotations

from typing import Any, Dict


def export_hardware_bridge_config(
    device_name: str,
    slug: str,
    modality: str,
    physics_params: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Generate a ready-to-use external hardware/simulator bridge configuration."""
    mod = modality.strip().lower()
    params = physics_params or {}

    if mod in ("tfus", "biohybrid"):
        freq_mhz = float(params.get("frequency_mhz", 0.5))
        dx_mm = round((1.5 / max(freq_mhz, 0.1)) / 6.0, 4)
        return {
            "bridge_type": "k-Wave Transcranial Acoustic Simulation Manifest",
            "target_tool": "k-Wave (MATLAB / k-wave-python)",
            "device_name": device_name,
            "modality": mod,
            "config": {
                "grid_spacing_mm": dx_mm,
                "cfl_number": 0.3,
                "medium_skull_sound_speed_m_s": 2800.0,
                "medium_brain_sound_speed_m_s": 1540.0,
                "transducer_frequency_mhz": freq_mhz,
                "pml_size_grid_points": 20,
                "phase_aberration_correction": "time_reversal_from_ct_hu_map",
            },
            "export_filename": f"{slug}-kwave-config.json",
        }

    if mod == "td-fnirs":
        rho = float(params.get("rho_mm", 30.0))
        return {
            "bridge_type": "SNIRF 1.1 + NeuroFlow MNI-152 Optical Montage",
            "target_tool": "NeuroFlow Platform / OpenNeuro SNIRF / Kernel Flow 2",
            "device_name": device_name,
            "modality": mod,
            "config": {
                "formatVersion": "1.1",
                "wavelengths_nm": [690, 850],
                "source_detector_separation_mm": rho,
                "mni152_anchor_regions": ["L_DLPFC (-42, 34, 30)", "R_DLPFC (42, 34, 30)", "L_M1 (-38, -22, 56)"],
                "cardiac_qc_band_hz": [0.8, 1.8],
                "min_cardiac_snr_db": 3.0,
            },
            "export_filename": f"{slug}-snirf-montage.json",
        }

    if mod in ("intracortical", "ecog"):
        return {
            "bridge_type": "NWB 2.7 / BIDS-iEEG + LSL Real-Time Stream Manifest",
            "target_tool": "DANDI Archive / PyNWB / Braindecode / Lab Streaming Layer (LSL)",
            "device_name": device_name,
            "modality": mod,
            "config": {
                "BIDSVersion": "1.9.0",
                "NWBSchemaVersion": "2.7.0",
                "Name": device_name,
                "lsl_stream_name": f"{slug}-neural-stream",
                "lsl_nominal_srate_hz": 20000 if mod == "intracortical" else 2000,
                "max_clock_offset_ms": 5.0,
                "anti_leakage_split_policy": "subject_disjoint_and_chronological",
            },
            "export_filename": f"{slug}-nwb-bids-lsl.json",
        }

    return {
        "bridge_type": "ISO 14708-3 Bench Oscilloscope & Thermal Acceptance Protocol",
        "target_tool": "Automated Bench V&V Rig (Keysight / Saline Tank / Thermal Chamber)",
        "device_name": device_name,
        "modality": mod,
        "config": {
            "standard": "ISO 14708-3:2017",
            "max_surface_delta_t_c": 2.0,
            "saline_bath_temp_c": 37.0,
            "accelerated_aging_temp_c": 60.0,
            "charge_balance_dc_offset_limit_na": 100.0,
            "hermetic_leak_rate_atm_cc_s": 1e-9,
        },
        "export_filename": f"{slug}-iso14708-bench-protocol.json",
    }
