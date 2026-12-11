"""Zero-dependency stdlib multi-provider LLM client routed via ai_mesh MultiModelRouter."""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence

from packages.ai_mesh.router import (
    BackendConfig,
    CircuitBreaker,
    MultiModelRouter,
    NoHealthyBackendError,
    TransportFn,
    TransportResponse,
)


DEFAULT_MODELS: Dict[str, str] = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
}

DEFAULT_BASE_URLS: Dict[str, str] = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
}


@dataclass(frozen=True)
class LLMResponse:
    """Normalized LLM completion response."""

    text: str
    provider: str
    model: str
    mode: str  # "live" | "offline_deterministic"
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str = "stop"
    raw: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _detect_provider(cfg: BackendConfig) -> str:
    name = cfg.name.lower()
    url = cfg.base_url.lower()
    if "gemini" in name or "generativelanguage.googleapis.com" in url:
        return "gemini"
    if "anthropic" in name or "anthropic.com" in url:
        return "anthropic"
    return "openai"


def _build_provider_request(
    provider: str,
    cfg: BackendConfig,
    payload: Dict[str, Any],
) -> tuple[str, Dict[str, Any], Dict[str, str]]:
    messages: List[Dict[str, str]] = list(payload.get("messages") or [])
    temperature = float(payload.get("temperature", 0.2))
    max_tokens = int(payload.get("max_tokens", 512))

    if provider == "gemini":
        base = cfg.base_url.rstrip("/")
        url = (
            base
            if ":generateContent" in base
            else f"{base}/models/{cfg.model}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": cfg.api_key,
        }
        system_parts = [m["content"] for m in messages if m.get("role") == "system" and m.get("content")]
        contents = [
            {
                "role": "model" if m.get("role") == "assistant" else "user",
                "parts": [{"text": str(m.get("content", ""))}],
            }
            for m in messages
            if m.get("role") != "system"
        ]
        body: Dict[str, Any] = {
            "contents": contents or [{"role": "user", "parts": [{"text": ""}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_parts:
            body["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
        return url, body, headers

    if provider == "anthropic":
        base = cfg.base_url.rstrip("/")
        url = base if base.endswith("/messages") else f"{base}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": cfg.api_key,
            "anthropic-version": "2023-06-01",
        }
        system_parts = [m["content"] for m in messages if m.get("role") == "system" and m.get("content")]
        chat_msgs = [
            {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
            for m in messages
            if m.get("role") != "system"
        ]
        body = {
            "model": cfg.model,
            "messages": chat_msgs or [{"role": "user", "content": ""}],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_parts:
            body["system"] = "\n\n".join(system_parts)
        return url, body, headers

    # Default: OpenAI chat completions
    base = cfg.base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        url = base
    elif base.endswith("/v1"):
        url = f"{base}/chat/completions"
    else:
        url = f"{base}/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {cfg.api_key}",
    }
    body = {
        "model": cfg.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    return url, body, headers


def _normalize_provider_response(provider: str, raw_body: Dict[str, Any]) -> Dict[str, Any]:
    if provider == "gemini":
        candidates = raw_body.get("candidates") or []
        parts = (((candidates[0].get("content") or {}).get("parts")) or []) if candidates else []
        text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
        usage_meta = raw_body.get("usageMetadata") or {}
        prompt_tokens = int(usage_meta.get("promptTokenCount", 0))
        completion_tokens = int(usage_meta.get("candidatesTokenCount", 0))
        finish_reason = str(candidates[0].get("finishReason", "stop")).lower() if candidates else "stop"
    elif provider == "anthropic":
        blocks = raw_body.get("content") or []
        text = "".join(
            str(b.get("text", ""))
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "text"
        )
        usage_meta = raw_body.get("usage") or {}
        prompt_tokens = int(usage_meta.get("input_tokens", 0))
        completion_tokens = int(usage_meta.get("output_tokens", 0))
        finish_reason = str(raw_body.get("stop_reason") or "stop")
    else:
        choices = raw_body.get("choices") or []
        msg = (choices[0].get("message") or {}) if choices else {}
        text = str(msg.get("content", ""))
        usage_meta = raw_body.get("usage") or {}
        prompt_tokens = int(usage_meta.get("prompt_tokens", 0))
        completion_tokens = int(usage_meta.get("completion_tokens", 0))
        finish_reason = str(choices[0].get("finish_reason") or "stop") if choices else "stop"

    return {
        "text": text,
        "finish_reason": finish_reason,
        "choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": finish_reason}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        },
        "raw": raw_body,
    }


def _urllib_provider_transport(
    cfg: BackendConfig,
    _router_url: str,
    payload: Dict[str, Any],
    _router_headers: Dict[str, str],
) -> TransportResponse:
    provider = _detect_provider(cfg)
    url, body, headers = _build_provider_request(provider, cfg, payload)
    encoded = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, headers=headers, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=cfg.timeout_s) as resp:
            raw = resp.read().decode("utf-8")
            elapsed = (time.perf_counter() - t0) * 1000.0
            parsed = json.loads(raw) if raw else {}
            normalized = _normalize_provider_response(provider, parsed)
            return TransportResponse(
                status_code=int(resp.status),
                body=normalized,
                latency_ms=elapsed,
            )
    except urllib.error.HTTPError as exc:
        elapsed = (time.perf_counter() - t0) * 1000.0
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            parsed = json.loads(raw) if raw else {"error": raw}
        except json.JSONDecodeError:
            parsed = {"error": raw}
        return TransportResponse(status_code=int(exc.code), body=parsed, latency_ms=elapsed)
    except urllib.error.URLError as exc:
        raise OSError(str(exc.reason)) from exc


class LLMProviderClient:
    """Multi-provider LLM client backed by MultiModelRouter, CircuitBreaker, and offline fallback."""

    def __init__(
        self,
        *,
        api_keys: Optional[Mapping[str, str]] = None,
        models: Optional[Mapping[str, str]] = None,
        backends: Optional[Sequence[BackendConfig]] = None,
        transport: Optional[TransportFn] = None,
        fallback_on_error: bool = False,
        timeout_s: float = 30.0,
    ) -> None:
        self._fallback_on_error = fallback_on_error
        self._transport = transport or _urllib_provider_transport
        self._offline_breaker = CircuitBreaker()
        self._offline_requests = 0
        self._live_requests = 0

        resolved_keys: Dict[str, str] = {
            "gemini": (api_keys.get("gemini") if api_keys is not None else os.environ.get("GEMINI_API_KEY", "")) or "",
            "openai": (api_keys.get("openai") if api_keys is not None else os.environ.get("OPENAI_API_KEY", "")) or "",
            "anthropic": (api_keys.get("anthropic") if api_keys is not None else os.environ.get("ANTHROPIC_API_KEY", "")) or "",
        }
        resolved_keys = {k: v.strip() for k, v in resolved_keys.items()}
        resolved_models = {**DEFAULT_MODELS, **(dict(models) if models else {})}

        if backends is not None:
            cfg_list = list(backends)
        else:
            cfg_list = []
            specs = [
                ("gemini", "fast", 0.15, 0.60, 40.0),
                ("openai", "balanced", 0.15, 0.60, 50.0),
                ("anthropic", "quality", 0.80, 4.00, 60.0),
            ]
            for provider, tier, in_cost, out_cost, init_ms in specs:
                key = resolved_keys.get(provider, "")
                if key:
                    cfg_list.append(
                        BackendConfig(
                            name=provider,
                            base_url=DEFAULT_BASE_URLS[provider],
                            model=resolved_models[provider],
                            api_key=key,
                            tier=tier,
                            input_cost_per_1m=in_cost,
                            output_cost_per_1m=out_cost,
                            timeout_s=timeout_s,
                            initial_latency_ms=init_ms,
                        )
                    )

        self._backends = cfg_list
        self.router: Optional[MultiModelRouter] = (
            MultiModelRouter(cfg_list, transport=self._transport) if cfg_list else None
        )

    @property
    def mode(self) -> str:
        return "live" if self.router is not None else "offline_deterministic"

    @property
    def configured_providers(self) -> List[str]:
        return [cfg.name for cfg in self._backends]

    def _normalize_messages(
        self,
        prompt_or_messages: str | Sequence[Mapping[str, str]],
        system: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        msgs: List[Dict[str, str]] = []
        if system:
            msgs.append({"role": "system", "content": str(system)})
        if isinstance(prompt_or_messages, str):
            msgs.append({"role": "user", "content": prompt_or_messages})
        else:
            for m in prompt_or_messages:
                msgs.append({
                    "role": str(m.get("role", "user")),
                    "content": str(m.get("content", "")),
                })
        return msgs

    def _offline_complete(self, messages: List[Dict[str, str]]) -> LLMResponse:
        t0 = time.perf_counter()
        self._offline_requests += 1
        canonical = json.dumps(messages, separators=(",", ":"), sort_keys=True).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()[:12]
        user_text = " ".join(
            m["content"].strip() for m in messages if m.get("role") != "system" and m.get("content")
        ).strip()
        preview = user_text[:160] + ("..." if len(user_text) > 160 else "")
        text = f"[offline-deterministic:{digest}] {preview or 'empty prompt'}"
        prompt_tokens = max(1, sum(len(m.get("content", "").split()) for m in messages))
        completion_tokens = max(1, len(text.split()))
        self._offline_breaker.record_success()
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return LLMResponse(
            text=text,
            provider="offline",
            model="deterministic-fallback",
            mode="offline_deterministic",
            latency_ms=elapsed_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            finish_reason="deterministic_fallback",
            raw={"digest": digest, "message_count": len(messages)},
        )

    def complete(
        self,
        prompt_or_messages: str | Sequence[Mapping[str, str]],
        *,
        system: Optional[str] = None,
        tier: Optional[str] = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
        max_cost_per_1m: Optional[float] = None,
    ) -> LLMResponse:
        """Execute a completion via MultiModelRouter, or deterministic offline fallback."""
        messages = self._normalize_messages(prompt_or_messages, system=system)
        if self.router is None:
            return self._offline_complete(messages)

        payload: Dict[str, Any] = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        try:
            body, provider_name, elapsed_ms = self.router.route(
                payload,
                tier=tier,
                max_cost_per_1m=max_cost_per_1m,
            )
            self._live_requests += 1
            text = str(body.get("text") or "")
            if not text:
                choices = body.get("choices") or []
                if choices:
                    text = str((choices[0].get("message") or {}).get("content", ""))
            usage = body.get("usage") or {}
            model = self.router.backends[provider_name].config.model
            return LLMResponse(
                text=text,
                provider=provider_name,
                model=model,
                mode="live",
                latency_ms=round(elapsed_ms, 3),
                prompt_tokens=int(usage.get("prompt_tokens", 0)),
                completion_tokens=int(usage.get("completion_tokens", 0)),
                finish_reason=str(body.get("finish_reason", "stop")),
                raw=body,
            )
        except NoHealthyBackendError:
            if self._fallback_on_error:
                return self._offline_complete(messages)
            raise

    generate = complete

    def circuit_states(self) -> Dict[str, Dict[str, Any]]:
        if self.router is None:
            return {"offline": self._offline_breaker.snapshot()}
        return {
            name: rt.breaker.snapshot()
            for name, rt in self.router.backends.items()
        }

    def telemetry(self) -> Dict[str, Any]:
        router_snapshot = (
            self.router.get_metrics_snapshot()
            if self.router is not None
            else {
                "total_routed_requests": 0,
                "total_failovers": 0,
                "admission_active": 0,
                "admission_queued": 0,
                "backends": [],
            }
        )
        return {
            "mode": self.mode,
            "configured_providers": self.configured_providers,
            "live_requests": self._live_requests,
            "offline_requests": self._offline_requests,
            "circuits": self.circuit_states(),
            "router": router_snapshot,
        }
