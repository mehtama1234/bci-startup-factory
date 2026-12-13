"""1-Click Boardroom Investment Committee (IC) & FDA Diligence Memo (Package #118, MCP #126).

Synthesizes Coupled Physics-to-P&L Co-Design, FDA eSTAR Manifest, EU MDR + HIPAA Audit,
and 60-Company Comparable Positioning into one SHA-256 signed executive IC diligence memo.
Zero third-party dependencies.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from packages.bci_coupled_codesign import run_coupled_physics_to_pnl
from packages.bci_fda_estar_export import generate_fda_estar_manifest
from packages.bci_eu_mdr_gspr import audit_eu_mdr_gspr_and_hipaa
from packages.bci_foundry_wizard import match_startup_to_60_leaders


def generate_boardroom_ic_memo(
    startup_slug: str = "venolink-stent",
    startup_name: str = "VenoLink Stent-16",
    modality: str = "endovascular",
    goal_description: str = "No-craniotomy endovascular stent-electrode BCI for ALS speech and cursor control",
) -> Dict[str, Any]:
    """Generate a SHA-256 signed Boardroom Investment Committee & FDA Diligence Memo."""
    codesign = run_coupled_physics_to_pnl(modality=modality, channel_count=1024, asic_power_mw=14.0, die_area_mm2=48.0, compression_ratio=120.0, cohort_size=36, asp_usd=34000.0)
    estar = generate_fda_estar_manifest(startup_slug=startup_slug)
    eu_hipaa = audit_eu_mdr_gspr_and_hipaa(device_name=startup_name)
    match60 = match_startup_to_60_leaders(goal_description=goal_description, proposed_name=startup_name)

    ic_ready = codesign["all_passed"] and eu_hipaa["passed"] and estar["verdict"] == "FDA_ESTAR_MANIFEST_GENERATED"
    payload: Dict[str, Any] = {
        "schema": "neuroforge.boardroom_ic_memo.v2",
        "startup_slug": startup_slug,
        "startup_name": startup_name,
        "modality": modality,
        "ic_diligence_ready": ic_ready,
        "verdict": "BOARDROOM_IC_DILIGENCE_PACK_READY" if ic_ready else "BOARDROOM_IC_REMEDIATION_REQUIRED",
        "executive_highlights": {
            "coupled_5_domain_verdict": codesign["verdict"],
            "projected_gross_margin_pct": codesign["domains"]["economics"]["gross_margin_pct"],
            "bioheat_delta_t_c": codesign["domains"]["bioheat"]["delta_t_c"],
            "fda_estar_sections": estar["estar_sections_count"],
            "eu_mdr_hipaa_verdict": eu_hipaa["verdict"],
            "closest_60_galaxy_comparables": match60["closest_real_world_comparables"],
            "primary_bottleneck": match60["primary_engineering_bottleneck"],
        },
        "artifacts": {
            "coupled_codesign": codesign,
            "fda_estar_sha256": estar["manifest_sha256"],
            "eu_mdr_hipaa": eu_hipaa,
        },
        "truth_in_evidence": (
            "In-silico engineering and regulatory diligence synthesis for boardroom planning; "
            "not FDA clearance, clinical efficacy proof, or investment advice."
        ),
    }
    payload["ic_memo_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    return payload
