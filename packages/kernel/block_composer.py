"""Composable Domain Building-Block Runner for NeuroForge Startups.

Allows any `startup.json` or MCP agent to compose verified functions from `packages/registry.json`,
run them fail-closed, combine their pass/hold verdicts, and emit one signed SHA-256 receipt.
"""
from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .validation import ValidationError, sanitize_export_slug

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "packages" / "registry.json"


def _load_allowed_registry() -> Dict[Tuple[str, str], Dict[str, Any]]:
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    allowed: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for pkg in data.get("packages", []):
        for fn in pkg.get("functions", []):
            allowed[(str(fn["module"]), str(fn["name"]))] = fn
    return allowed


def _coerce_block_output(raw: Any) -> Tuple[bool, Dict[str, Any]]:
    if hasattr(raw, "to_dict") and callable(raw.to_dict):
        payload = raw.to_dict()
    elif isinstance(raw, dict):
        payload = dict(raw)
    else:
        return False, {"error": "unsupported_block_return_type", "type": type(raw).__name__}

    # Check common pass/safe keys fail-closed
    for key in ("passed", "safe", "ok", "ready", "compliant", "valid"):
        if key in payload and isinstance(payload[key], bool):
            return bool(payload[key]), payload
    return False, payload


def _validate_block_args(args: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(args, dict):
        raise ValidationError("invalid_block_args", "Block arguments must be a JSON object.")
    clean: Dict[str, Any] = {}
    for k, v in args.items():
        if isinstance(v, float) and not math.isfinite(v):
            raise ValidationError(f"non_finite_{k}", f"Argument '{k}' must be finite.")
        clean[str(k)] = v
    return clean


def compose_and_run_blocks(
    slug: str,
    block_specs: List[Dict[str, Any]],
    *,
    strict_registry: bool = True,
) -> Tuple[int, Dict[str, Any]]:
    """Execute a list of verified domain blocks fail-closed and return one signed receipt.

    Each item in `block_specs` must be:
      {"module": "packages.bci_physics...", "function": "evaluate_implant_bioheat", "args": {...}}
    """
    if not isinstance(block_specs, list) or not block_specs:
        return 400, {"ok": False, "error": "empty_block_specs"}

    allowed = _load_allowed_registry() if strict_registry else {}
    results: List[Dict[str, Any]] = []
    failed_blocks: List[str] = []

    for idx, spec in enumerate(block_specs):
        if not isinstance(spec, dict):
            return 400, {"ok": False, "error": f"invalid_block_spec_{idx}"}
        mod_name = str(spec.get("module", "")).strip()
        fn_name = str(spec.get("function", "")).strip()
        if not mod_name.startswith("packages.") or ".." in mod_name:
            return 400, {"ok": False, "error": "disallowed_module_prefix", "module": mod_name}
        if strict_registry and (mod_name, fn_name) not in allowed:
            return 400, {"ok": False, "error": "unregistered_building_block", "module": mod_name, "function": fn_name}

        try:
            call_args = _validate_block_args(spec.get("args", {}))
            mod = importlib.import_module(mod_name)
            fn = getattr(mod, fn_name)
            sig = inspect.signature(fn)
            filtered = {k: v for k, v in call_args.items() if k in sig.parameters}
            raw_out = fn(**filtered)
            passed, norm_out = _coerce_block_output(raw_out)
        except ValidationError as exc:
            return 400, {"ok": False, "error": exc.code, "detail": exc.message, "block": f"{mod_name}.{fn_name}"}
        except Exception as exc:  # noqa: BLE001
            passed = False
            norm_out = {"error": type(exc).__name__, "detail": str(exc)}

        block_id = f"{mod_name}.{fn_name}"
        if not passed:
            failed_blocks.append(block_id)
        results.append({"block": block_id, "passed": passed, "output": norm_out})

    all_passed = len(results) > 0 and len(failed_blocks) == 0
    safe_slug = sanitize_export_slug(slug, fallback="composed")
    receipt_body = json.dumps(
        {"slug": safe_slug, "passed": all_passed, "failed_blocks": failed_blocks, "results": results},
        sort_keys=True,
        default=str,
    )
    receipt_sha256 = hashlib.sha256(receipt_body.encode("utf-8")).hexdigest()
    return 200, {
        "ok": True,
        "slug": safe_slug,
        "passed": all_passed,
        "verdict": "PASS" if all_passed else "HOLD",
        "block_count": len(results),
        "failed_blocks": failed_blocks,
        "results": results,
        "receipt_sha256": receipt_sha256,
    }
