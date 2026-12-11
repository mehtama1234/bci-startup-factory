"""Global Multi-Jurisdiction BCI Regulatory Pathway Comparator (2026 Reality, zero dependencies).

Compares US FDA CDRH, EU MDR 2017/745 (CE Mark), UK MHRA, and China NMPA across
timeline to First-in-Human (FIH), timeline to commercial authorization, relative clinical
trial cost, QMS requirements, and optimal global launch sequencing.
"""
from __future__ import annotations

from typing import Any, Dict, List


def compare_global_bci_regulatory_paths(modality: str = "intracortical") -> Dict[str, Any]:
    """Compare US FDA, EU MDR, UK MHRA, and China NMPA pathways for a given BCI modality."""
    mod = modality.strip().lower()
    is_class3 = mod in ("intracortical", "retinal", "biohybrid")

    jurisdictions: List[Dict[str, Any]] = [
        {
            "jurisdiction": "US FDA (CDRH / CBER)",
            "pathway": "Breakthrough Device + 21 CFR 812 IDE (EFS -> Pivotal -> PMA)" if is_class3 else "Q-Sub -> 510(k) / De Novo",
            "qms_standard": "QMSR (21 CFR 820 harmonized with ISO 13485) + FDA 524B Cyber",
            "est_months_to_fih": 24 if is_class3 else 12,
            "est_months_to_commercial": 60 if is_class3 else 28,
            "relative_trial_cost_index": 1.0,
            "strategic_advantage": "Highest reimbursement ASP (Medicare NTAP / CPT) & global gold-standard label.",
        },
        {
            "jurisdiction": "EU MDR 2017/745 (CE Mark)",
            "pathway": "Annex XV Clinical Investigation -> Class III Notified Body Conformity" if is_class3 else "Class IIa/IIb Notified Body CE Mark",
            "qms_standard": "ISO 13485 + EU AI Act Annex III High-Risk Medical AI",
            "est_months_to_fih": 18 if is_class3 else 10,
            "est_months_to_commercial": 44 if is_class3 else 22,
            "relative_trial_cost_index": 0.72,
            "strategic_advantage": "Proven early commercial launch path for Class III neurotech (e.g., Science PRIMA CE Mark).",
        },
        {
            "jurisdiction": "UK MHRA (UKCA)",
            "pathway": "MHRA Clinical Investigation + ILAP (Innovative Licensing & Access Pathway)",
            "qms_standard": "ISO 13485 + NHS DTAC / Cyber Essentials",
            "est_months_to_fih": 14 if is_class3 else 9,
            "est_months_to_commercial": 40 if is_class3 else 20,
            "relative_trial_cost_index": 0.65,
            "strategic_advantage": "Fast academic NHS neuro-ICU / neurology trial activation (e.g., CoMind London sites).",
        },
        {
            "jurisdiction": "China NMPA",
            "pathway": "NMPA Innovative Medical Device Green Channel -> Class III Registration",
            "qms_standard": "NMPA Medical Device GMP + local type-testing",
            "est_months_to_fih": 15 if is_class3 else 10,
            "est_months_to_commercial": 38 if is_class3 else 20,
            "relative_trial_cost_index": 0.55,
            "strategic_advantage": "Rapid domestic implantable BCI clinical enrollment & commercial clearance velocity.",
        },
    ]

    recommended_sequence = (
        ["UK MHRA / EU MDR (Fast FIH & Early CE Mark Commercial)", "US FDA Breakthrough IDE -> Pivotal PMA (Highest Reimbursement ASP)"]
        if is_class3
        else ["US FDA 510(k) / De Novo (Fast Commercial)", "EU MDR & UK MHRA Parallel Expansion"]
    )

    return {
        "modality": mod,
        "risk_tier": "Class III / High-Risk Implantable or Combination" if is_class3 else "Class II / Non-Invasive or Minimally Invasive",
        "evidence_tier": "2026 global regulatory strategy benchmark (not legal/regulatory counsel)",
        "recommended_global_sequence": recommended_sequence,
        "jurisdictions": jurisdictions,
    }
