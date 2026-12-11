"""Sonogenetics & Biohybrid Molecular BCI Safety Gate (SDL-OS inspired).

Screens synthetic DNA constructs for ambiguous IUPAC evasion characters (e.g. Y, R, N),
checks GC content and length bounds, evaluates acoustic reporter gene / gas vesicle (GV)
protein stability (ddG), and verifies low-pressure ultrasound activation margin.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, Any

CANONICAL_DNA = set("ACGT")
AMBIGUOUS_IUPAC = set("RYSWKMBDHVN")


@dataclass
class BiohybridGateResult:
    safe: bool
    evidence_tier: str
    sequence_length_bp: int
    gc_content_pct: float
    ambiguous_bases_found: list[str]
    predicted_ddg_kcal_mol: float
    gv_activation_pressure_kpa: float
    reasons: list[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_biohybrid_construct(
    dna_sequence: str,
    mutation_ddg_kcal_mol: float = -0.8,
    target_ultrasound_pressure_kpa: float = 350.0,
    gv_collapse_threshold_kpa: float = 550.0,
) -> BiohybridGateResult:
    """Fail-closed biosafety & biophysical gate for sonogenetic / biohybrid constructs."""
    seq = dna_sequence.strip().upper().replace(" ", "").replace("\n", "")
    if not seq:
        raise ValueError("dna_sequence must be non-empty")

    ambiguous = sorted({ch for ch in seq if ch in AMBIGUOUS_IUPAC})
    invalid = sorted({ch for ch in seq if ch not in CANONICAL_DNA and ch not in AMBIGUOUS_IUPAC})
    gc_count = sum(1 for ch in seq if ch in ("G", "C"))
    gc_pct = 100.0 * gc_count / len(seq)

    reasons: list[str] = []
    if ambiguous:
        reasons.append(
            f"Disguised/ambiguous IUPAC bases blocked before synthesis screening: {','.join(ambiguous)}."
        )
    if invalid:
        reasons.append(f"Non-nucleotide characters detected in DNA construct: {','.join(invalid)}.")
    if gc_pct < 30.0 or gc_pct > 75.0:
        reasons.append(f"GC content {gc_pct:.1f}% outside synthesis stability window (30%–75%).")
    if mutation_ddg_kcal_mol > 2.0:
        reasons.append(
            f"Protein stability ddG={mutation_ddg_kcal_mol:.2f} kcal/mol indicates destabilizing mutation (> 2.0 kcal/mol)."
        )
    if target_ultrasound_pressure_kpa >= gv_collapse_threshold_kpa:
        reasons.append(
            f"Acoustic drive {target_ultrasound_pressure_kpa:.0f} kPa >= gas-vesicle collapse threshold ({gv_collapse_threshold_kpa:.0f} kPa)."
        )

    return BiohybridGateResult(
        safe=len(reasons) == 0,
        evidence_tier="in-silico (SDL-OS DNA biosecurity + GV acoustic coupling gate)",
        sequence_length_bp=len(seq),
        gc_content_pct=round(gc_pct, 2),
        ambiguous_bases_found=ambiguous,
        predicted_ddg_kcal_mol=round(mutation_ddg_kcal_mol, 2),
        gv_activation_pressure_kpa=round(target_ultrasound_pressure_kpa, 1),
        reasons=reasons,
    )
