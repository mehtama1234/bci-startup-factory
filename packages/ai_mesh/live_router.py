"""Live multi-provider LLM router with fail-closed firewall, budget gate, and VeriCite verification.

Zero-external-dependency Python 3 stdlib module supporting ``gemini``, ``openai``,
``anthropic``, ``vllm``, and ``offline_deterministic`` modes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Callable, Mapping, Optional

from packages.ai_mesh.vericite import EvidenceIndex, _split_passage_sentences, verify_claims
from packages.ip_intel import reference_security_guard

SUPPORTED_PROVIDERS: frozenset[str] = frozenset(
    {"gemini", "openai", "anthropic", "vllm", "offline_deterministic"}
)

DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "vllm": "meta-llama/Llama-3.1-8B-Instruct",
    "offline_deterministic": "vericite-grounded-offline-v1",
}

DEFAULT_BASE_URLS: dict[str, str] = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
}

# USD per 1M tokens (input, output)
PROVIDER_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gemini": (0.15, 0.60),
    "openai": (0.15, 0.60),
    "anthropic": (0.80, 4.00),
    "vllm": (0.05, 0.15),
    "offline_deterministic": (0.15, 0.60),
}


class BudgetExceededError(ValueError):
    """Raised when projected or actual completion cost exceeds ``max_cost_usd``."""


@dataclass(frozen=True)
class LLMResponse:
    """Normalized LLM completion outcome with security and citation groundedness metrics."""

    provider: str
    model: str
    text: str
    tokens_in: int
    tokens_out: int
    estimated_cost_usd: float
    firewall_blocked: bool
    groundedness_score: float
    grounded: bool
    mode: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _estimate_tokens(text: str) -> int:
    cleaned = str(text or "").strip()
    if not cleaned:
        return 0
    return max(1, (len(cleaned) + 3) // 4)


def _compute_cost_usd(provider: str, tokens_in: int, tokens_out: int) -> float:
    in_rate, out_rate = PROVIDER_PRICING_PER_1M.get(provider, (0.15, 0.60))
    cost = (max(0, tokens_in) / 1_000_000.0) * in_rate + (max(0, tokens_out) / 1_000_000.0) * out_rate
    return round(cost, 8)


def _format_passages_for_prompt(passages: Any) -> str:
    idx = passages if isinstance(passages, EvidenceIndex) else EvidenceIndex(passages)
    if len(idx) == 0:
        return ""
    lines = ["Evidence Passages:"]
    for p in idx.passages:
        lines.append(f"[{p.source_id}] {p.text}")
    return "\n".join(lines)


def _build_grounded_offline_response(prompt: str, passages: Any) -> str:
    """Construct a deterministic answer strictly grounded in supplied passages (or prompt digest)."""
    if passages is not None:
        index = passages if isinstance(passages, EvidenceIndex) else EvidenceIndex(passages)
        if len(index) > 0:
            hits = index.search(prompt, top_k=2)
            selected = [h.passage for h in hits] if hits else index.passages[:2]
            snippets: list[str] = []
            for p in selected:
                sents = _split_passage_sentences(p.text)
                sent_text = sents[0][0].strip() if sents else p.text.strip()
                if sent_text:
                    if not re.search(r"[.!?]$", sent_text):
                        sent_text = f"{sent_text}."
                    snippets.append(f"{sent_text} [{p.source_id}]")
            if snippets:
                return " ".join(snippets)

    digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
    preview = " ".join(prompt.strip().split())[:160]
    return f"[offline_deterministic:{digest}] {preview or 'empty prompt'}"


def _build_http_request(
    provider: str,
    model: str,
    api_key: str,
    base_url: str,
    full_prompt: str,
    max_tokens: int,
    temperature: float,
) -> tuple[str, dict[str, Any], dict[str, str]]:
    base = base_url.rstrip("/")
    if provider == "gemini":
        url = base if ":generateContent" in base else f"{base}/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": full_prompt}]}],
            "generationConfig": {
                "temperature": float(temperature),
                "maxOutputTokens": int(max_tokens),
            },
        }
        return url, body, headers

    if provider == "anthropic":
        url = base if base.endswith("/messages") else f"{base}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        body = {
            "model": model,
            "messages": [{"role": "user", "content": full_prompt}],
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
        }
        return url, body, headers

    # openai & vllm (OpenAI-compatible chat completions)
    if base.endswith("/chat/completions"):
        url = base
    elif base.endswith("/v1"):
        url = f"{base}/chat/completions"
    else:
        url = f"{base}/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": full_prompt}],
        "temperature": float(temperature),
        "max_tokens": int(max_tokens),
        "stream": False,
    }
    return url, body, headers


def _parse_provider_response(
    provider: str,
    raw_body: dict[str, Any],
    fallback_tokens_in: int,
) -> tuple[str, int, int]:
    if provider == "gemini":
        candidates = raw_body.get("candidates") or []
        parts = (((candidates[0].get("content") or {}).get("parts")) or []) if candidates else []
        text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
        usage = raw_body.get("usageMetadata") or {}
        tok_in = int(usage.get("promptTokenCount") or fallback_tokens_in)
        tok_out = int(usage.get("candidatesTokenCount") or _estimate_tokens(text))
        return text, tok_in, tok_out

    if provider == "anthropic":
        blocks = raw_body.get("content") or []
        text = "".join(
            str(b.get("text", ""))
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "text"
        )
        usage = raw_body.get("usage") or {}
        tok_in = int(usage.get("input_tokens") or fallback_tokens_in)
        tok_out = int(usage.get("output_tokens") or _estimate_tokens(text))
        return text, tok_in, tok_out

    choices = raw_body.get("choices") or []
    msg = (choices[0].get("message") or {}) if choices else {}
    text = str(msg.get("content", ""))
    usage = raw_body.get("usage") or {}
    tok_in = int(usage.get("prompt_tokens") or fallback_tokens_in)
    tok_out = int(usage.get("completion_tokens") or _estimate_tokens(text))
    return text, tok_in, tok_out


class LiveLLMRouter:
    """Multi-provider LLM router with fail-closed firewall, budget gate, and VeriCite check."""

    def __init__(
        self,
        *,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        api_keys: Optional[Mapping[str, str]] = None,
        base_url: Optional[str] = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
        timeout_s: float = 30.0,
        min_groundedness: float = 0.80,
        transport: Optional[Callable[[urllib.request.Request, float], tuple[int, dict[str, Any]]]] = None,
    ) -> None:
        self.max_tokens = max(1, int(max_tokens))
        self.temperature = float(temperature)
        self.timeout_s = max(0.5, float(timeout_s))
        self.min_groundedness = float(min_groundedness)
        self._transport = transport

        env_keys: dict[str, str] = {
            "gemini": (
                (api_keys.get("gemini") if api_keys is not None else None)
                or os.environ.get("GEMINI_API_KEY", "")
            ).strip(),
            "openai": (
                (api_keys.get("openai") if api_keys is not None else None)
                or os.environ.get("OPENAI_API_KEY", "")
            ).strip(),
            "anthropic": (
                (api_keys.get("anthropic") if api_keys is not None else None)
                or os.environ.get("ANTHROPIC_API_KEY", "")
            ).strip(),
            "vllm": (
                (api_keys.get("vllm") if api_keys is not None else None)
                or os.environ.get("VLLM_API_KEY", "")
            ).strip(),
        }
        vllm_url = (base_url or os.environ.get("VLLM_BASE_URL", "")).strip()

        requested = str(provider or "").strip().lower() or None
        if requested is not None and requested not in SUPPORTED_PROVIDERS:
            raise ValueError(
                f"Unsupported provider {provider!r}; expected one of {sorted(SUPPORTED_PROVIDERS)}"
            )

        if requested is not None:
            resolved_provider = requested
        elif env_keys["gemini"]:
            resolved_provider = "gemini"
        elif env_keys["openai"]:
            resolved_provider = "openai"
        elif env_keys["anthropic"]:
            resolved_provider = "anthropic"
        elif vllm_url:
            resolved_provider = "vllm"
        else:
            resolved_provider = "offline_deterministic"

        resolved_key = (api_key.strip() if api_key is not None else env_keys.get(resolved_provider, ""))

        # Determine whether live HTTP transport is actually configured
        live_ready = False
        resolved_base = ""
        if resolved_provider == "vllm":
            resolved_base = vllm_url
            live_ready = bool(resolved_base)
        elif resolved_provider in {"gemini", "openai", "anthropic"}:
            resolved_base = (base_url or DEFAULT_BASE_URLS[resolved_provider]).strip()
            live_ready = bool(resolved_key)

        if not live_ready:
            self.provider = "offline_deterministic"
            self.api_key = ""
            self.base_url = ""
            self.model = model or DEFAULT_MODELS["offline_deterministic"]
            self.mode = "offline_deterministic"
        else:
            self.provider = resolved_provider
            self.api_key = resolved_key
            self.base_url = resolved_base
            if resolved_provider == "vllm" and not model:
                self.model = os.environ.get("VLLM_MODEL", DEFAULT_MODELS["vllm"]).strip() or DEFAULT_MODELS["vllm"]
            else:
                self.model = model or DEFAULT_MODELS[resolved_provider]
            self.mode = "live"

    def _call_live_provider(self, full_prompt: str, tokens_in: int) -> tuple[str, int, int]:
        url, body, headers = _build_http_request(
            self.provider,
            self.model,
            self.api_key,
            self.base_url,
            full_prompt,
            self.max_tokens,
            self.temperature,
        )
        encoded = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url=url, data=encoded, headers=headers, method="POST")

        if self._transport is not None:
            status_code, parsed = self._transport(req, self.timeout_s)
        else:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    status_code = int(resp.status)
                    raw = resp.read().decode("utf-8")
                    parsed = json.loads(raw) if raw else {}
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
                raise RuntimeError(f"{self.provider} HTTP {exc.code}: {detail}") from exc
            except urllib.error.URLError as exc:
                raise RuntimeError(f"{self.provider} connection error: {exc.reason}") from exc

        if status_code >= 400:
            raise RuntimeError(f"{self.provider} HTTP {status_code}: {parsed}")
        return _parse_provider_response(self.provider, parsed, tokens_in)

    def complete(
        self,
        prompt: str,
        passages: Any = None,
        max_cost_usd: float = 0.05,
    ) -> LLMResponse:
        """Run firewall pre-check, cost budget enforcement, provider routing, and VeriCite verification."""
        prompt_text = str(prompt or "")

        # (a) Fail-closed security firewall pre-check before any budget/API work
        try:
            blocked = bool(reference_security_guard(prompt_text))
        except Exception:  # noqa: BLE001
            blocked = True

        if blocked:
            return LLMResponse(
                provider=self.provider,
                model=self.model,
                text="",
                tokens_in=0,
                tokens_out=0,
                estimated_cost_usd=0.0,
                firewall_blocked=True,
                groundedness_score=0.0,
                grounded=False,
                mode="blocked",
            )

        # Build prompt context when evidence passages are supplied
        passages_block = _format_passages_for_prompt(passages) if passages is not None else ""
        full_prompt = f"{prompt_text}\n\n{passages_block}".strip() if passages_block else prompt_text

        # (b) Enforce max_cost_usd budget check prior to any external API call
        budget = float(max_cost_usd)
        if budget <= 0.0:
            raise BudgetExceededError(f"max_cost_usd ({budget}) must be > 0")

        est_tokens_in = _estimate_tokens(full_prompt)
        projected_tokens_out = min(self.max_tokens, max(64, est_tokens_in))
        projected_cost = _compute_cost_usd(self.provider, est_tokens_in, projected_tokens_out)
        if projected_cost > budget:
            raise BudgetExceededError(
                f"Projected cost ${projected_cost:.6f} exceeds max_cost_usd=${budget:.6f} "
                f"for provider={self.provider!r}"
            )

        # (c) Route to live provider via urllib.request if configured, else deterministic grounded offline
        if self.mode == "live":
            text, tokens_in, tokens_out = self._call_live_provider(full_prompt, est_tokens_in)
            actual_cost = _compute_cost_usd(self.provider, tokens_in, tokens_out)
            if actual_cost > budget:
                raise BudgetExceededError(
                    f"Completion cost ${actual_cost:.6f} exceeded max_cost_usd=${budget:.6f}"
                )
            response_mode = "live"
        else:
            text = _build_grounded_offline_response(prompt_text, passages)
            tokens_in = est_tokens_in
            tokens_out = _estimate_tokens(text)
            actual_cost = 0.0
            response_mode = "offline_deterministic"

        # (d) Post-verify output with VeriCite when passages are supplied
        groundedness_score = 0.0
        grounded = False
        if passages is not None:
            idx = passages if isinstance(passages, EvidenceIndex) else EvidenceIndex(passages)
            if len(idx) > 0:
                report = verify_claims(text, idx)
                groundedness_score = float(report.groundedness_score)
                grounded = bool(report.is_grounded(min_score=self.min_groundedness))

        return LLMResponse(
            provider=self.provider,
            model=self.model,
            text=text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            estimated_cost_usd=actual_cost,
            firewall_blocked=False,
            groundedness_score=groundedness_score,
            grounded=grounded,
            mode=response_mode,
        )


__all__ = [
    "BudgetExceededError",
    "DEFAULT_BASE_URLS",
    "DEFAULT_MODELS",
    "LLMResponse",
    "LiveLLMRouter",
    "PROVIDER_PRICING_PER_1M",
    "SUPPORTED_PROVIDERS",
]
