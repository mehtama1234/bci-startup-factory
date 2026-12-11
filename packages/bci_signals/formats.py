"""Canonical BCI Data Format Validators (NWB, BIDS, SNIRF, LSL)."""
from __future__ import annotations

from typing import Dict, Any, List

FORMAT_REQUIRED_FIELDS: Dict[str, List[str]] = {
    "NWB": ["identifier", "session_description", "session_start_time", "sampling_rate_hz", "channel_count"],
    "BIDS": ["subject_id", "session_id", "task", "modality", "sampling_rate_hz"],
    "SNIRF": ["format_version", "wavelengths_nm", "source_pos_3d", "detector_pos_3d", "sampling_rate_hz"],
    "LSL": ["stream_name", "stream_type", "channel_count", "nominal_srate_hz", "clock_offset_ms"],
}


def validate_neural_manifest(fmt: str, manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Validate canonical neural dataset or real-time stream metadata."""
    key = fmt.strip().upper()
    if key not in FORMAT_REQUIRED_FIELDS:
        return {
            "valid": False,
            "format": key,
            "missing_fields": [],
            "errors": [f"Unsupported neural format '{fmt}'. Supported: {', '.join(FORMAT_REQUIRED_FIELDS)}"],
        }
    req = FORMAT_REQUIRED_FIELDS[key]
    missing = [f for f in req if f not in manifest or manifest[f] in (None, "", [])]
    errors: List[str] = []
    if missing:
        errors.append(f"Missing required {key} fields: {', '.join(missing)}")
    if key == "LSL" and "clock_offset_ms" in manifest:
        if abs(float(manifest["clock_offset_ms"])) > 5.0:
            errors.append(f"LSL clock drift {manifest['clock_offset_ms']} ms exceeds 5.0 ms sync budget.")
    return {
        "valid": len(errors) == 0,
        "format": key,
        "missing_fields": missing,
        "errors": errors,
    }
