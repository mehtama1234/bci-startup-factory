"""Hardware-in-the-Loop (HIL) BCI benchtop verification (EIS, Arrhenius aging, ISO/TS 10974 MRI, IEC 60601-1 CF)."""
from .bench_verifier import run_hil_bench_verification

__all__ = ["run_hil_bench_verification"]
