"""Self-Supervised Continual Neural Decoder Adaptation & Forgetting Guard (Package #131, MCP #139).

Verifies nightly self-supervised BCI decoder adaptation against catastrophic forgetting,
KL-divergence drift bounds, FDA PCCP locked-envelope compliance, and automatic rollback
to last-known-good checkpoint. Zero third-party dependencies.
"""
from __future__ import annotations

from typing import Any, Dict, List


def verify_continual_decoder_stability(
    decoder_id: str = "CBraMod-Nightly-v3",
    baseline_accuracy_pct: float = 91.5,
    adapted_accuracy_pct: float = 93.2,
    prior_task_retention_pct: float = 90.4,
    weight_kl_divergence: float = 0.08,
    pccp_envelope_kl_max: float = 0.20,
    auto_rollback_enabled: bool = True,
) -> Dict[str, Any]:
    """Verify continual neural decoder adaptation stability, retention, and PCCP bounds."""
    forgetting_drop = round(max(0.0, float(baseline_accuracy_pct) - float(prior_task_retention_pct)), 2)
    violations: List[str] = []
    if forgetting_drop > 3.0:
        violations.append(f"CATASTROPHIC_FORGETTING: Prior-task retention dropped {forgetting_drop}% > 3.0% limit.")
    if float(adapted_accuracy_pct) < float(baseline_accuracy_pct) - 1.0:
        violations.append(f"ADAPTATION_REGRESSION: Adapted accuracy {adapted_accuracy_pct}% degraded below baseline {baseline_accuracy_pct}%.")
    if float(weight_kl_divergence) > float(pccp_envelope_kl_max):
        violations.append(f"PCCP_DRIFT_BREACH: KL={weight_kl_divergence} > {pccp_envelope_kl_max} FDA PCCP locked envelope.")
    if not auto_rollback_enabled:
        violations.append("NO_AUTO_ROLLBACK: Continual home-use decoder requires automatic shadow-parity rollback.")

    passed = len(violations) == 0
    return {
        "schema": "neuroforge.continual_decoder_stability.v2",
        "decoder_id": decoder_id,
        "baseline_accuracy_pct": baseline_accuracy_pct,
        "adapted_accuracy_pct": adapted_accuracy_pct,
        "prior_task_retention_pct": prior_task_retention_pct,
        "forgetting_drop_pct": forgetting_drop,
        "weight_kl_divergence": weight_kl_divergence,
        "pccp_envelope_kl_max": pccp_envelope_kl_max,
        "passed": passed,
        "verdict": "CONTINUAL_DECODER_PCCP_STABLE" if passed else "CONTINUAL_DECODER_ROLLBACK_BLOCK",
        "violations": violations,
    }
