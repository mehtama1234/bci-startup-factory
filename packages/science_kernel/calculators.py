"""RDKit and SciPy scientific calculators backed dynamically by sdl_registry."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Optional


FACTORY_ROOT = Path(__file__).resolve().parents[2]


def resolve_ai_for_sciences_root(explicit_root: Optional[str | Path] = None) -> Path:
    """Resolve `ai-for-sciences-gh` root and add `sdl_registry` / `sdl_common` to `sys.path`."""
    if explicit_root is not None:
        sdl_root = Path(explicit_root).resolve()
    else:
        env_root = os.environ.get("SDL_REPO_ROOT", "").strip()
        if env_root:
            sdl_root = Path(env_root).resolve()
        else:
            sdl_root = (FACTORY_ROOT.parent / "ai-for-sciences-gh").resolve()

    for rel in (("packages", "sdl_registry"), ("packages", "sdl_common")):
        candidate = str((sdl_root / rel[0] / rel[1]).resolve())
        if Path(candidate).exists() and candidate not in sys.path:
            sys.path.insert(0, candidate)
    return sdl_root


def analyze_smiles_rdkit(smiles: str) -> dict[str, Any]:
    """Compute real RDKit drug-likeness descriptors and archival 2D SVG for a SMILES string."""
    resolve_ai_for_sciences_root()
    from sdl_registry.practitioner_engine_v92 import run_smiles_drug_likeness

    return run_smiles_drug_likeness(smiles)


def fit_ic50_curve(csv_text: str) -> dict[str, Any]:
    """Fit a real SciPy 4-parameter Hill dose-response IC50 curve to concentration,response pairs."""
    resolve_ai_for_sciences_root()
    from sdl_registry.practitioner_engine_v92 import run_ic50_hill_fit

    return run_ic50_hill_fit(csv_text)


def evaluate_plate_zprime(pos_values: list[float], neg_values: list[float]) -> dict[str, Any]:
    """Compute Zhang et al. (1999) Z'-factor, SSMD, and signal-to-background ratio."""
    resolve_ai_for_sciences_root()
    from sdl_registry.practitioner_engine_v92 import run_assay_zprime_qc

    return run_assay_zprime_qc(pos_values=pos_values, neg_values=neg_values)


def evaluate_plate_csv(csv_text: str) -> dict[str, Any]:
    """Parse a 96-well plate CSV and compute Z'-factor QC across uploaded candidates."""
    resolve_ai_for_sciences_root()
    from sdl_registry.practitioner_engine_v92 import evaluate_plate_csv_qc

    return evaluate_plate_csv_qc(csv_text)
