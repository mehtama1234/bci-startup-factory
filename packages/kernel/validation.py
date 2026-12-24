"""Shared Fail-Closed Input Validation & Declarative Gate Evaluation for All NeuroForge Startups.

Eliminates copy-pasted validators across startup servers. Every parser rejects:
  - Python bool coerced as int/float (isinstance(v, bool))
  - NaN, Infinity, -Infinity (not math.isfinite)
  - Out-of-range, negative (when min_val >= 0), or wrong-type values
  - Control characters (CR/LF/NUL) and oversized strings
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")
_SLUG_RE = re.compile(r"[^a-z0-9_-]+")


class ValidationError(ValueError):
    """Structured fail-closed input error mapped directly to HTTP 400."""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.message = message or code


def enforce_json_object(raw_bytes: bytes, max_bytes: int = 1_048_576) -> Dict[str, Any]:
    """Decode strict RFC-8259 UTF-8 JSON object; reject NaN/Infinity, non-dicts, and oversized payloads."""
    if len(raw_bytes) > max_bytes:
        raise ValidationError("payload_too_large", f"Payload exceeds {max_bytes} bytes.")
    if not raw_bytes:
        return {}

    def _reject_constant(token: str) -> Any:
        raise ValidationError("non_finite_json_constant", f"Disallowed JSON constant: {token}")

    try:
        parsed = json.loads(raw_bytes.decode("utf-8"), parse_constant=_reject_constant)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("invalid_json", str(exc)) from exc

    if not isinstance(parsed, dict):
        raise ValidationError("invalid_json_object", "Request body must be a JSON object.")
    return parsed


def parse_finite_float(
    body: Dict[str, Any],
    key: str,
    *,
    min_val: float = 0.0,
    max_val: float = 1e9,
    default: Optional[float] = None,
    strict_positive: bool = False,
) -> float:
    raw = body.get(key, default)
    if raw is None:
        raise ValidationError(f"missing_{key}", f"Field '{key}' is required.")
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValidationError(f"invalid_{key}", f"Field '{key}' must be a finite number.")
    val = float(raw)
    if not math.isfinite(val):
        raise ValidationError(f"non_finite_{key}", f"Field '{key}' must be finite.")
    if strict_positive and val <= 0.0:
        raise ValidationError(f"out_of_range_{key}", f"Field '{key}' must be greater than 0.")
    if val < min_val or val > max_val:
        raise ValidationError(f"out_of_range_{key}", f"Field '{key}' must be between {min_val} and {max_val}.")
    return val


def parse_strict_int(
    body: Dict[str, Any],
    key: str,
    *,
    min_val: int = 0,
    max_val: int = 1_000_000,
    default: Optional[int] = None,
) -> int:
    raw = body.get(key, default)
    if raw is None:
        raise ValidationError(f"missing_{key}", f"Field '{key}' is required.")
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValidationError(f"invalid_{key}", f"Field '{key}' must be an integer.")
    if raw < min_val or raw > max_val:
        raise ValidationError(f"out_of_range_{key}", f"Field '{key}' must be between {min_val} and {max_val}.")
    return int(raw)


def parse_strict_bool(body: Dict[str, Any], key: str, *, default: Optional[bool] = None) -> bool:
    raw = body.get(key, default)
    if raw is None:
        raise ValidationError(f"missing_{key}", f"Field '{key}' is required.")
    if not isinstance(raw, bool):
        raise ValidationError(f"invalid_{key}", f"Field '{key}' must be true or false.")
    return raw


def parse_clean_text(
    body: Dict[str, Any],
    key: str,
    *,
    min_len: int = 1,
    max_len: int = 120,
    default: Optional[str] = None,
) -> str:
    raw = body.get(key, default)
    if raw is None:
        raise ValidationError(f"missing_{key}", f"Field '{key}' is required.")
    if not isinstance(raw, str):
        raise ValidationError(f"invalid_{key}", f"Field '{key}' must be text.")
    if _CTRL_RE.search(raw):
        raise ValidationError(f"invalid_{key}_control_chars", f"Field '{key}' contains disallowed control characters.")
    val = raw.strip()
    if len(val) < min_len or len(val) > max_len:
        raise ValidationError(f"invalid_{key}_length", f"Field '{key}' length must be {min_len}..{max_len}.")
    return val


def parse_enum(body: Dict[str, Any], key: str, allowed: Iterable[str], *, default: Optional[str] = None) -> str:
    allowed_set = set(allowed)
    val = parse_clean_text(body, key, min_len=1, max_len=80, default=default)
    if val not in allowed_set:
        raise ValidationError(f"invalid_{key}", f"Field '{key}' must be one of: {', '.join(sorted(allowed_set))}.")
    return val


def sanitize_export_slug(raw: Any, fallback: str = "report", max_len: int = 60) -> str:
    """Sanitize user-supplied names for Content-Disposition filenames (blocks CRLF/path traversal)."""
    text = str(raw or "").strip().lower()
    cleaned = _SLUG_RE.sub("_", text).strip("_-")
    return (cleaned[:max_len] or fallback)


@dataclass(frozen=True)
class GateRule:
    """Declarative fail-closed safety or clinical threshold rule."""

    key: str
    label: str
    op: str  # "le", "ge", "lt", "gt", "eq_true"
    limit: float
    unit: str = ""

    def evaluate(self, value: Any) -> Tuple[bool, Dict[str, Any]]:
        if self.op == "eq_true":
            passed = value is True
            return passed, {
                "key": self.key,
                "label": self.label,
                "value": value,
                "limit": True,
                "unit": self.unit,
                "passed": passed,
            }
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            return False, {
                "key": self.key,
                "label": self.label,
                "value": None,
                "limit": self.limit,
                "unit": self.unit,
                "passed": False,
            }
        v = float(value)
        if self.op == "le":
            passed = v <= self.limit
        elif self.op == "lt":
            passed = v < self.limit
        elif self.op == "ge":
            passed = v >= self.limit
        elif self.op == "gt":
            passed = v > self.limit
        else:
            raise ValueError(f"Unknown gate operator: {self.op}")
        return passed, {
            "key": self.key,
            "label": self.label,
            "value": round(v, 4),
            "limit": self.limit,
            "unit": self.unit,
            "passed": passed,
        }


def evaluate_gates(values: Dict[str, Any], rules: List[GateRule]) -> Dict[str, Any]:
    """Evaluate all GateRules fail-closed: passes ONLY if every single gate passes."""
    results: List[Dict[str, Any]] = []
    failed_keys: List[str] = []
    for rule in rules:
        ok, item = rule.evaluate(values.get(rule.key))
        results.append(item)
        if not ok:
            failed_keys.append(rule.key)
    all_passed = len(results) > 0 and len(failed_keys) == 0
    return {
        "passed": all_passed,
        "verdict": "PASS" if all_passed else "HOLD",
        "failed_gates": failed_keys,
        "gates": results,
    }
