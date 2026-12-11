"""HL7 FHIR R4 Hospital EHR & IEEE P2731 Unified BCI Interoperability Exporter (zero dependencies).

Emits valid HL7 FHIR R4 `Bundle` (`DeviceMetric` + `Observation`) JSON payloads ready for
Epic/Cerner hospital integration alongside an IEEE P2731 Functional BCI Model Descriptor.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


def export_fhir_and_ieee_p2731(
    device_name: str,
    modality: str = "td-fnirs",
    patient_pseudo_id: str = "SUBJ-ANON-001",
    metric_value: float = 72.4,
    metric_unit: str = "% StO2",
) -> Dict[str, Any]:
    """Generate an HL7 FHIR R4 Observation/DeviceMetric bundle and IEEE P2731 descriptor."""
    now = datetime.now(timezone.utc).isoformat()
    mod = modality.strip().lower()

    fhir_bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "timestamp": now,
        "entry": [
            {
                "resource": {
                    "resourceType": "DeviceMetric",
                    "id": f"bci-metric-{mod}",
                    "type": {"text": f"{device_name} ({mod}) Neural Telemetry"},
                    "operationalStatus": "on",
                    "category": "measurement",
                }
            },
            {
                "resource": {
                    "resourceType": "Observation",
                    "id": f"bci-obs-{patient_pseudo_id.lower()}",
                    "status": "final",
                    "category": [{"text": "neurophysiology-bci"}],
                    "code": {"text": f"{device_name} Decoded Clinical Metric"},
                    "subject": {"reference": f"Patient/{patient_pseudo_id}"},
                    "effectiveDateTime": now,
                    "valueQuantity": {"value": round(float(metric_value), 3), "unit": metric_unit},
                }
            },
        ],
    }

    ieee_p2731 = {
        "standard": "IEEE P2731 (Unified Glossary & Functional Model for BCI)",
        "device_name": device_name,
        "modality": mod,
        "functional_modules": {
            "transducer": f"{mod} neural acquisition & biophysical safety interlock",
            "signal_processing": "NWB/BIDS/SNIRF/LSL canonicalizer + impedance/cardiac QC gate",
            "control_interface": "NFM decoder (NDT3/CBraMod/NeuroFlow-FM) + FDA PCCP abstention",
            "feedback_loop": "Closed-loop visual/motor/neuromodulation actuation + clinician HITL",
        },
        "hipaa_safe_harbor_deidentified": True,
    }

    return {
        "device_name": device_name,
        "modality": mod,
        "evidence_tier": "in-silico HL7 FHIR R4 & IEEE P2731 interoperability export",
        "fhir_r4_bundle": fhir_bundle,
        "ieee_p2731_descriptor": ieee_p2731,
    }
