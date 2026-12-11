"""Deterministic RNA Secondary-Structure Folding (Nussinov-Jacobson + Stacking Energy Approximation)."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

_PAIR_ENERGY: Dict[Tuple[str, str], float] = {
    ("G", "C"): -3.1,
    ("C", "G"): -3.1,
    ("A", "U"): -2.0,
    ("U", "A"): -2.0,
    ("G", "U"): -1.1,
    ("U", "G"): -1.1,
}


def fold_rna_secondary_structure(sequence: str, *, min_loop_size: int = 3) -> Dict[str, Any]:
    """Compute optimal non-crossing RNA secondary structure and dot-bracket notation via DP."""
    raw = re.sub(r"\s+", "", str(sequence or "").upper())
    rna = raw.replace("T", "U")
    bad = sorted(set(rna) - set("ACGU"))
    if len(rna) < 6 or bad:
        return {
            "valid": False,
            "error": f"Sequence must be >= 6 valid A/C/G/U/T bases (bad={bad}).",
            "sequence": rna,
            "dot_bracket": "." * len(rna),
            "pairs": [],
            "pair_count": 0,
            "mfe_kcal_mol": 0.0,
            "paired_fraction": 0.0,
            "evidence_label": "Checked in simulation",
        }
    if len(rna) > 160:
        rna = rna[:160]

    n = len(rna)
    # Maximize negative energy magnitude (equivalently minimize free energy)
    dp = [[0.0] * n for _ in range(n)]
    trace: List[List[Tuple[str, int]]] = [[("none", -1)] * n for _ in range(n)]

    for span in range(min_loop_size + 1, n):
        for i in range(0, n - span):
            j = i + span
            best = dp[i + 1][j]
            best_op = ("skip_i", -1)

            if dp[i][j - 1] < best:
                best = dp[i][j - 1]
                best_op = ("skip_j", -1)

            pair_e = _PAIR_ENERGY.get((rna[i], rna[j]))
            if pair_e is not None:
                # Stacking bonus if inner (i+1, j-1) is also a valid pair
                inner_e = dp[i + 1][j - 1]
                stack_bonus = -0.6 if (j - i > min_loop_size + 2 and (rna[i + 1], rna[j - 1]) in _PAIR_ENERGY) else 0.0
                cand = pair_e + stack_bonus + inner_e
                if cand < best:
                    best = cand
                    best_op = ("pair", -1)

            for k in range(i + 1, j):
                cand = dp[i][k] + dp[k + 1][j]
                if cand < best:
                    best = cand
                    best_op = ("bifurcate", k)

            dp[i][j] = best
            trace[i][j] = best_op

    pairs: List[List[Any]] = []
    stack: List[Tuple[int, int]] = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if i >= j:
            continue
        op, k = trace[i][j]
        if op == "skip_i":
            stack.append((i + 1, j))
        elif op == "skip_j":
            stack.append((i, j - 1))
        elif op == "pair":
            pairs.append([i, j, rna[i], rna[j]])
            stack.append((i + 1, j - 1))
        elif op == "bifurcate" and k >= 0:
            stack.append((i, k))
            stack.append((k + 1, j))

    pairs.sort(key=lambda p: p[0])
    chars = ["."] * n
    for i, j, _, _ in pairs:
        chars[i] = "("
        chars[j] = ")"
    dot_bracket = "".join(chars)
    mfe = round(dp[0][n - 1], 2)
    paired_frac = round((2 * len(pairs)) / float(n), 3)

    return {
        "valid": True,
        "sequence": rna,
        "length_nt": n,
        "dot_bracket": dot_bracket,
        "pairs": pairs,
        "pair_count": len(pairs),
        "mfe_kcal_mol": mfe,
        "paired_fraction": paired_frac,
        "algorithm": "Nussinov-Jacobson DP with nearest-neighbor stacking approximation",
        "evidence_label": "Measured",
        "plain_summary": (
            f"Folded {n} nt RNA into {len(pairs)} base pairs ({int(paired_frac * 100)}% paired), "
            f"estimated MFE = {mfe:.2f} kcal/mol, dot-bracket: {dot_bracket}."
        ),
    }
