"""Deterministic Policy & Confidence Guardrail Gate (ws_03 pattern)."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Callable, Dict, List


@dataclass
class PolicyRule:
    rule_id: str
    description: str
    severity: str  # block | escalate | warn
    predicate: Callable[[Dict[str, Any]], bool]


@dataclass
class GateDecision:
    allowed: bool
    action: str  # allow | escalate | halt
    triggered_rules: List[Dict[str, str]]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PolicyGate:
    """Evaluates ordered deterministic guardrails before any automated action executes."""

    def __init__(self, rules: List[PolicyRule] | None = None):
        self._rules: List[PolicyRule] = list(rules or [])

    def add_rule(self, rule: PolicyRule) -> None:
        self._rules.append(rule)

    def evaluate(self, event: Dict[str, Any]) -> GateDecision:
        triggered: List[Dict[str, str]] = []
        highest = "allow"
        for rule in self._rules:
            if rule.predicate(event):
                triggered.append(
                    {
                        "rule_id": rule.rule_id,
                        "severity": rule.severity,
                        "description": rule.description,
                    }
                )
                if rule.severity == "block":
                    highest = "halt"
                elif rule.severity == "escalate" and highest != "halt":
                    highest = "escalate"
        return GateDecision(
            allowed=(highest == "allow"),
            action=highest,
            triggered_rules=triggered,
        )
