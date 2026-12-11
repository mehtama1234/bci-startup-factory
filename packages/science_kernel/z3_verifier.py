"""Real Z3 SMT Formal Contract & Mechanism-Chain Verifier (with honest exact-Fraction fallback)."""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Dict, Tuple

try:
    import z3  # type: ignore

    _HAS_Z3 = True
    _Z3_VERSION = z3.get_version_string()
except Exception:  # noqa: BLE001
    z3 = None
    _HAS_Z3 = False
    _Z3_VERSION = None


def verify_contract_z3(
    *,
    unit_a: str,
    unit_b: str,
    range_a: Tuple[float, float],
    range_b: Tuple[float, float],
) -> Dict[str, Any]:
    """Verify unit equality and interval containment [a_lo, a_hi] ⊆ [b_lo, b_hi] using Z3 SMT."""
    u_a = str(unit_a or "").strip()
    u_b = str(unit_b or "").strip()
    unit_match = bool(u_a) and (u_a.lower() == u_b.lower())

    a_lo_f = Fraction(str(range_a[0]))
    a_hi_f = Fraction(str(range_a[1]))
    b_lo_f = Fraction(str(range_b[0]))
    b_hi_f = Fraction(str(range_b[1]))

    inverted_a = a_lo_f > a_hi_f
    inverted_b = b_lo_f > b_hi_f

    counterexample: Any = None
    z3_status = "not_executed"
    z3_executed = False

    if inverted_a or inverted_b:
        range_contained = False
        counterexample = (
            f"Inverted interval: range_a=[{range_a[0]}, {range_a[1]}], range_b=[{range_b[0]}, {range_b[1]}]"
        )
    elif _HAS_Z3 and z3 is not None:
        z3_executed = True
        ctx = z3.Context()
        solver = z3.Solver(ctx=ctx)
        x = z3.Real("x", ctx=ctx)
        a_lo_q = z3.Q(a_lo_f.numerator, a_lo_f.denominator, ctx=ctx)
        a_hi_q = z3.Q(a_hi_f.numerator, a_hi_f.denominator, ctx=ctx)
        b_lo_q = z3.Q(b_lo_f.numerator, b_lo_f.denominator, ctx=ctx)
        b_hi_q = z3.Q(b_hi_f.numerator, b_hi_f.denominator, ctx=ctx)
        # Prove ∀x: (a_lo <= x <= a_hi) => (b_lo <= x <= b_hi) by checking UNSAT of negation.
        solver.add(x >= a_lo_q, x <= a_hi_q, z3.Or(x < b_lo_q, x > b_hi_q, ctx))
        res = solver.check()
        z3_status = str(res)
        if res == z3.unsat:
            range_contained = True
        else:
            range_contained = False
            model = solver.model()
            val = model.eval(x, model_completion=True)
            counterexample = f"Z3 counterexample x = {val} lies in [{range_a[0]}, {range_a[1]}] but outside [{range_b[0]}, {range_b[1]}]"
    else:
        range_contained = (a_lo_f >= b_lo_f) and (a_hi_f <= b_hi_f)
        if not range_contained:
            bad_x = range_a[0] if a_lo_f < b_lo_f else range_a[1]
            counterexample = f"Exact-fraction counterexample x = {bad_x} outside [{range_b[0]}, {range_b[1]}]"

    passed = unit_match and range_contained and (not inverted_a) and (not inverted_b)
    if passed and z3_executed:
        summary = (
            f"Z3 SMT Verified (z3 {_Z3_VERSION}): units match ({u_a}) and "
            f"[{range_a[0]}, {range_a[1]}] is contained inside [{range_b[0]}, {range_b[1]}] (UNSAT negation). "
            f"Note: Lean 4 binary not executed."
        )
    elif passed:
        summary = (
            f"Exact-fraction interval check passed: units match ({u_a}) and "
            f"[{range_a[0]}, {range_a[1]}] <= [{range_b[0]}, {range_b[1]}]. Lean 4 not executed."
        )
    else:
        reasons = []
        if not unit_match:
            reasons.append(f"unit mismatch ({u_a!r} != {u_b!r})")
        if counterexample:
            reasons.append(str(counterexample))
        summary = f"Contract failed: {'; '.join(reasons)}."

    return {
        "passed": passed,
        "unit_match": unit_match,
        "range_contained": range_contained,
        "counterexample": counterexample,
        "solver": "z3-smt" if z3_executed else "python-fraction",
        "z3_executed": z3_executed,
        "z3_version": _Z3_VERSION,
        "z3_status": z3_status,
        "lean4_executed": False,
        "evidence_label": "Measured" if z3_executed else "Checked in simulation",
        "plain_summary": summary,
    }
