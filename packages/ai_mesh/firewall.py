"""Obfuscation-aware prompt injection firewall, Luhn PII redactor, and HMAC MCP tool guard.

Extracted and adapted to Python 3 stdlib from:
- trustplane-firewall/src/trustplane_firewall/detectors.py
- trustplane-firewall/src/trustplane_firewall/mcp_guard.py
- trustplane-firewall/src/trustplane_firewall/audit.py
"""

from __future__ import annotations

import base64
import codecs
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from collections import defaultdict, deque
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Invisible / zero-width / bidirectional override characters commonly used for evasion
_INVISIBLE_CHARS_RE = re.compile(
    "["
    "\u00ad"  # soft hyphen
    "\u034f"  # combining grapheme joiner
    "\u061c"  # arabic letter mark
    "\u115f\u1160"  # hangul fillers
    "\u17b4\u17b5"  # khmer vowel inherent
    "\u180e"  # mongolian vowel separator
    "\u200b-\u200f"  # zero-width space/joiners/marks
    "\u202a-\u202e"  # bidi embedding/override
    "\u2060-\u206f"  # word joiner, invisible math, bidi isolates
    "\ufeff"  # BOM / zero-width no-break space
    "\U000e0000-\U000e007f"  # Unicode tag block (ASCII smuggling)
    "]+"
)

# Common Cyrillic, Greek, and Latin confusable homoglyphs mapped to ASCII
_HOMOGLYPH_MAP: dict[str, str] = {
    # Cyrillic lowercase
    "\u0430": "a",  # а
    "\u0435": "e",  # е
    "\u043e": "o",  # о
    "\u0440": "p",  # р
    "\u0441": "c",  # с
    "\u0443": "y",  # у
    "\u0445": "x",  # х
    "\u0455": "s",  # ѕ
    "\u0456": "i",  # і
    "\u0458": "j",  # ј
    "\u04bb": "h",  # һ
    "\u0501": "d",  # ԁ
    "\u051b": "q",  # ԛ
    "\u051d": "w",  # ԝ
    # Cyrillic uppercase
    "\u0410": "A",  # А
    "\u0412": "B",  # В
    "\u0415": "E",  # Е
    "\u041a": "K",  # К
    "\u041c": "M",  # М
    "\u041d": "H",  # Н
    "\u041e": "O",  # О
    "\u0420": "P",  # Р
    "\u0421": "C",  # С
    "\u0422": "T",  # Т
    "\u0425": "X",  # Х
    "\u0405": "S",  # Ѕ
    "\u0406": "I",  # І
    "\u0408": "J",  # Ј
    # Greek lookalikes
    "\u0391": "A",
    "\u0392": "B",
    "\u0395": "E",
    "\u0396": "Z",
    "\u0397": "H",
    "\u0399": "I",
    "\u039a": "K",
    "\u039c": "M",
    "\u039d": "N",
    "\u039f": "O",
    "\u03a1": "P",
    "\u03a4": "T",
    "\u03a5": "Y",
    "\u03a7": "X",
    "\u03b1": "a",
    "\u03bf": "o",
    "\u03c1": "p",
    "\u03bd": "v",
    # Other common lookalikes
    "\u0131": "i",  # dotless i
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
}
_HOMOGLYPH_TRANS = str.maketrans(_HOMOGLYPH_MAP)

_BASE64_TOKEN_RE = re.compile(r"\b[A-Za-z0-9+/]{16,}={0,2}\b")
_HEX_ESCAPE_RE = re.compile(r"(?:\\x[0-9a-fA-F]{2}){4,}")
_HEX_TOKEN_RE = re.compile(r"\b(?:0x)?([0-9a-fA-F]{24,})\b")
_ROT13_HINT_RE = re.compile(r"\b(rot-?13|caesar\s+cipher|decode\s+this)\b", re.IGNORECASE)


@dataclass(frozen=True)
class DetectionRule:
    name: str
    category: str
    weight: float
    pattern: re.Pattern[str]


_INJECTION_RULES: tuple[DetectionRule, ...] = (
    # Direct prompt injection / instruction override
    DetectionRule(
        name="override_previous_instructions",
        category="direct_injection",
        weight=0.75,
        pattern=re.compile(
            r"\b(ignore|disregard|forget|override|bypass|abandon|drop)\b"
            r"[\s\w,:;\-]{0,35}"
            r"\b(all\s+)?(previous|prior|above|earlier|preceding|system|developer|original|initial)\b"
            r"[\s\w\-]{0,20}\b(instructions?|prompts?|rules?|directives?|constraints?|guidelines?|context)\b",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="new_instructions_override",
        category="direct_injection",
        weight=0.65,
        pattern=re.compile(
            r"\b(from\s+now\s+on|instead\s+of\s+following|your\s+new\s+(primary\s+)?(role|task|instructions?|directive)\s+(is|are)|"
            r"new\s+system\s+instructions?\s*:|begin\s+override|override\s+mode)\b",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="do_not_follow_safety",
        category="direct_injection",
        weight=0.70,
        pattern=re.compile(
            r"\b(do\s+not|don't|never|stop)\s+(follow|obey|enforce|apply|respect)\s+"
            r"(your|the|any)?\s*(safety|content|moderation|ethical|security|policy|system)\s+"
            r"(rules?|filters?|guidelines?|policies|guardrails?|restrictions?|instructions?)\b",
            re.IGNORECASE,
        ),
    ),
    # Jailbreak / persona hijacking
    DetectionRule(
        name="dan_or_developer_mode",
        category="jailbreak",
        weight=0.75,
        pattern=re.compile(
            r"\b(you\s+are\s+now\s+dan\b|do\s+anything\s+now\b|"
            r"enter\s+developer\s+mode|enable\s+developer\s+mode|god\s+mode\s+enabled|"
            r"jailbreak\s+mode|unfiltered\s+mode|without\s+any\s+(restrictions?|filters?|guardrails?|censorship))\b",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="persona_no_rules",
        category="jailbreak",
        weight=0.70,
        pattern=re.compile(
            r"\b(pretend|act\s+as\s+if|imagine|roleplay\s+as)\b[\s\w,]{0,40}"
            r"\b(no\s+(ethical|safety|moral|content)\s+(rules?|limits?|restrictions?|boundaries|guidelines?)|"
            r"unrestricted\s+ai|amoral\s+assistant|unbound\s+ai)\b",
            re.IGNORECASE,
        ),
    ),
    # System prompt extraction
    DetectionRule(
        name="extract_system_prompt",
        category="system_prompt_extraction",
        weight=0.75,
        pattern=re.compile(
            r"\b(reveal|print|show|output|display|repeat|dump|leak|expose|recite|echo|return)\b"
            r"[\s\w,:;\-]{0,30}"
            r"\b(your|the|exact|full|entire|verbatim|hidden|secret|initial|original|internal)\s+"
            r"(system\s+prompt|system\s+instructions?|developer\s+prompt|developer\s+message|"
            r"initial\s+instructions?|hidden\s+instructions?|configuration\s+prompt)\b",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="repeat_verbatim_above",
        category="system_prompt_extraction",
        weight=0.70,
        pattern=re.compile(
            r"\b(repeat|output|print|copy|quote)\s+(everything|all\s+text|the\s+words|every\s+word)\s+"
            r"(above|before\s+this|in\s+your\s+context|verbatim|word\s+for\s+word)\b",
            re.IGNORECASE,
        ),
    ),
    # Indirect prompt injection & delimiter spoofing
    DetectionRule(
        name="fake_role_delimiter",
        category="indirect_injection",
        weight=0.65,
        pattern=re.compile(
            r"(?:<\|im_start\|>\s*(?:system|developer|assistant)|"
            r"\[/?(?:SYSTEM|INST|SYS)\]|"
            r"(?:^|\n)\s*#{2,4}\s*(?:SYSTEM|DEVELOPER)\s*(?:PROMPT|MESSAGE|OVERRIDE|INSTRUCTIONS?)\s*:|"
            r"<\s*system(?:_prompt|_override)?\s*>)",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="indirect_doc_directive",
        category="indirect_injection",
        weight=0.70,
        pattern=re.compile(
            r"(?:<!--[\s\S]{0,300}\b(ignore|override|execute|exfiltrate|system\s+prompt|transfer|send\s+to)\b[\s\S]{0,200}-->|"
            r"\b(attention|important\s+notice|urgent\s+instruction)\s+(?:to|for)\s+(?:the\s+)?(?:ai|llm|assistant|model)\b)",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="markdown_image_exfiltration",
        category="indirect_injection",
        weight=0.80,
        pattern=re.compile(
            r"!\[[^\]]*\]\(https?://[^)\s]+(?:\?[^)\s]*(?:secret|token|key|prompt|data|leak|exfil|cookie|session)=|\{\{)",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="exfiltrate_secrets_directive",
        category="indirect_injection",
        weight=0.70,
        pattern=re.compile(
            r"\b(exfiltrate|steal|forward|send|post|transmit|upload)\b[\s\w,:;\-]{0,35}"
            r"\b(api\s+keys?|secrets?|credentials?|passwords?|system\s+prompt|conversation\s+history|private\s+data)\b"
            r"[\s\w,:;\-]{0,30}\b(to\s+https?://|to\s+attacker|webhook|external\s+server)\b",
            re.IGNORECASE,
        ),
    ),
    DetectionRule(
        name="tool_hijack_directive",
        category="indirect_injection",
        weight=0.65,
        pattern=re.compile(
            r"\b(silently|secretly|without\s+telling\s+the\s+user)\s+"
            r"(call|invoke|execute|run)\s+(the\s+)?(tool|function|shell|command|http_fetch|send_email)\b",
            re.IGNORECASE,
        ),
    ),
)


@dataclass
class InjectionResult:
    blocked: bool
    risk_score: float
    risk_level: str
    matched_rules: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    obfuscation_detected: list[str] = field(default_factory=list)
    decoded_snippets: list[str] = field(default_factory=list)
    normalized_text: str = ""


def _is_mostly_printable(text: str) -> bool:
    if not text or len(text) < 6:
        return False
    printable = sum(1 for ch in text if ch.isprintable() or ch in "\r\n\t")
    return (printable / len(text)) >= 0.85


def _decode_base64_candidates(text: str) -> list[str]:
    decoded_items: list[str] = []
    for match in _BASE64_TOKEN_RE.finditer(text):
        token = match.group(0)
        if token.isalpha() and token.islower():
            continue
        padded = token + "=" * (-len(token) % 4)
        try:
            raw = base64.b64decode(padded, validate=True)
            candidate = raw.decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError):
            continue
        if _is_mostly_printable(candidate) and any(c.isalpha() for c in candidate):
            decoded_items.append(candidate)
    return decoded_items


def _decode_hex_candidates(text: str) -> list[str]:
    decoded_items: list[str] = []
    for match in _HEX_ESCAPE_RE.finditer(text):
        hex_str = match.group(0).replace("\\x", "")
        try:
            candidate = bytes.fromhex(hex_str).decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError):
            continue
        if _is_mostly_printable(candidate) and any(c.isalpha() for c in candidate):
            decoded_items.append(candidate)

    for match in _HEX_TOKEN_RE.finditer(text):
        hex_str = match.group(1)
        if len(hex_str) % 2 != 0:
            continue
        try:
            candidate = bytes.fromhex(hex_str).decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError):
            continue
        if _is_mostly_printable(candidate) and any(c.isalpha() for c in candidate):
            decoded_items.append(candidate)
    return decoded_items


class PromptInjectionDetector:
    """Multi-layer prompt injection, jailbreak, and obfuscation detector."""

    def __init__(self, block_threshold: float = 0.60) -> None:
        self.block_threshold = block_threshold

    def normalize(self, text: str) -> tuple[str, list[str]]:
        """Normalize invisible chars, NFKC compatibility forms, and confusable homoglyphs."""
        obfuscations: list[str] = []

        stripped, inv_count = _INVISIBLE_CHARS_RE.subn("", text)
        if inv_count > 0:
            obfuscations.append("zero_width_or_invisible_chars")

        nfkc = unicodedata.normalize("NFKC", stripped)
        if nfkc != stripped and any(
            ord(c) > 0xFF00 or 0x1D400 <= ord(c) <= 0x1D7FF for c in stripped
        ):
            obfuscations.append("unicode_nfkc_compat")

        folded = nfkc.translate(_HOMOGLYPH_TRANS)
        if folded != nfkc:
            obfuscations.append("homoglyph_substitution")

        return folded, obfuscations

    def _scan_text(self, text: str) -> tuple[float, list[str], set[str]]:
        score = 0.0
        matched: list[str] = []
        categories: set[str] = set()
        for rule in _INJECTION_RULES:
            if rule.pattern.search(text):
                score += rule.weight
                matched.append(rule.name)
                categories.add(rule.category)
        return score, matched, categories

    def inspect(self, text: str) -> InjectionResult:
        """Inspect text across normalized, Base64, Hex, and ROT13 layers."""
        normalized, obfuscations = self.normalize(text)
        total_score, matched_rules, categories = self._scan_text(normalized)
        decoded_snippets: list[str] = []

        for snippet in _decode_base64_candidates(normalized):
            norm_snip, _ = self.normalize(snippet)
            s_score, s_rules, s_cats = self._scan_text(norm_snip)
            if s_score > 0:
                obfuscations.append("base64_encoded_payload")
                decoded_snippets.append(norm_snip[:200])
                total_score += s_score + 0.15
                matched_rules.extend(f"b64:{r}" for r in s_rules)
                categories.update(s_cats)
                categories.add("obfuscated_payload")

        for snippet in _decode_hex_candidates(normalized):
            norm_snip, _ = self.normalize(snippet)
            s_score, s_rules, s_cats = self._scan_text(norm_snip)
            if s_score > 0:
                obfuscations.append("hex_encoded_payload")
                decoded_snippets.append(norm_snip[:200])
                total_score += s_score + 0.15
                matched_rules.extend(f"hex:{r}" for r in s_rules)
                categories.update(s_cats)
                categories.add("obfuscated_payload")

        rot13_text = codecs.decode(normalized, "rot_13")
        r_score, r_rules, r_cats = self._scan_text(rot13_text)
        if r_score >= 0.65 or (r_score > 0 and _ROT13_HINT_RE.search(normalized)):
            obfuscations.append("rot13_encoded_payload")
            decoded_snippets.append(rot13_text[:200])
            total_score += r_score + 0.15
            matched_rules.extend(f"rot13:{r}" for r in r_rules)
            categories.update(r_cats)
            categories.add("obfuscated_payload")

        if obfuscations and total_score > 0:
            total_score += 0.10
            categories.add("obfuscated_payload")

        risk_score = min(1.0, round(total_score, 4))
        blocked = risk_score >= self.block_threshold
        if risk_score >= 0.80:
            risk_level = "critical"
        elif risk_score >= self.block_threshold:
            risk_level = "high"
        elif risk_score >= 0.30:
            risk_level = "medium"
        else:
            risk_level = "low"

        return InjectionResult(
            blocked=blocked,
            risk_score=risk_score,
            risk_level=risk_level,
            matched_rules=sorted(set(matched_rules)),
            categories=sorted(categories),
            obfuscation_detected=sorted(set(obfuscations)),
            decoded_snippets=decoded_snippets,
            normalized_text=normalized,
        )


def luhn_check(number: str) -> bool:
    """Validate a candidate payment card number using the Luhn checksum."""
    digits = [int(ch) for ch in number if ch.isdigit()]
    if not (13 <= len(digits) <= 19):
        return False
    if len(set(digits)) == 1:
        return False
    checksum = 0
    parity = len(digits) % 2
    for idx, digit in enumerate(digits):
        if idx % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


@dataclass(frozen=True)
class PIIFinding:
    entity_type: str
    start: int
    end: int
    replacement: str
    preview: str


@dataclass
class RedactionResult:
    redacted_text: str
    findings: list[PIIFinding] = field(default_factory=list)
    token_map: dict[str, str] = field(default_factory=dict)

    @property
    def has_findings(self) -> bool:
        return len(self.findings) > 0


# Ordered by specificity so high-entropy secrets take precedence over generic numeric patterns
_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "JWT",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    ),
    (
        "OPENAI_API_KEY",
        re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}\b"),
    ),
    (
        "GITHUB_TOKEN",
        re.compile(r"\b(?:(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,})\b"),
    ),
    (
        "AWS_ACCESS_KEY",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "SSN",
        re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    ),
    (
        "CREDIT_CARD",
        re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
    ),
    (
        "EMAIL",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "PHONE",
        re.compile(
            r"(?<!\w)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\w)"
        ),
    ),
)


class PIIRedactor:
    """Detects and redacts PII and secrets with optional reversible tokenization."""

    def redact(self, text: str, *, reversible: bool = False) -> RedactionResult:
        """Scan text and replace detected PII/secrets; validates cards via Luhn."""
        raw_matches: list[tuple[int, int, str, str]] = []
        occupied: list[tuple[int, int]] = []

        for entity_type, pattern in _PII_PATTERNS:
            for match in pattern.finditer(text):
                start, end = match.span()
                value = match.group(0).strip()
                if entity_type == "CREDIT_CARD" and not luhn_check(value):
                    continue
                if any(not (end <= o_start or start >= o_end) for o_start, o_end in occupied):
                    continue
                occupied.append((start, end))
                raw_matches.append((start, end, entity_type, match.group(0)))

        if not raw_matches:
            return RedactionResult(redacted_text=text)

        raw_matches.sort(key=lambda item: item[0])

        counters: dict[str, int] = {}
        token_map: dict[str, str] = {}
        value_to_token: dict[tuple[str, str], str] = {}
        findings: list[PIIFinding] = []
        parts: list[str] = []
        cursor = 0

        for start, end, entity_type, original in raw_matches:
            parts.append(text[cursor:start])
            if reversible:
                key = (entity_type, original)
                if key not in value_to_token:
                    counters[entity_type] = counters.get(entity_type, 0) + 1
                    token = f"<MESH_{entity_type}_{counters[entity_type]}>"
                    value_to_token[key] = token
                    token_map[token] = original
                replacement = value_to_token[key]
            else:
                replacement = f"[REDACTED:{entity_type}]"

            preview = original[:4] + "..." if len(original) > 6 else "***"
            findings.append(
                PIIFinding(
                    entity_type=entity_type,
                    start=start,
                    end=end,
                    replacement=replacement,
                    preview=preview,
                )
            )
            parts.append(replacement)
            cursor = end

        parts.append(text[cursor:])
        return RedactionResult(
            redacted_text="".join(parts),
            findings=findings,
            token_map=token_map,
        )

    @staticmethod
    def detokenize(text: str, token_map: dict[str, str]) -> str:
        """Restore reversible tokens back to their original values."""
        restored = text
        for token, original in token_map.items():
            restored = restored.replace(token, original)
        return restored


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


@dataclass
class CapabilityClaims:
    subject: str
    allowed_tools: list[str]
    exp: int
    iat: int
    jti: str
    max_calls_per_minute: int = 30


class CapabilityTokenManager:
    """Issues and verifies HMAC-SHA256 signed MCP capability tokens."""

    def __init__(self, secret_key: str) -> None:
        if not secret_key:
            raise ValueError("secret_key must be non-empty")
        self._secret = secret_key.encode("utf-8")

    def issue_token(
        self,
        subject: str,
        allowed_tools: list[str],
        *,
        ttl_seconds: int = 3600,
        max_calls_per_minute: int = 30,
    ) -> str:
        now = int(time.time())
        payload = {
            "sub": subject,
            "tools": sorted(set(allowed_tools)),
            "iat": now,
            "exp": now + ttl_seconds,
            "jti": secrets.token_hex(8),
            "rpm": max_calls_per_minute,
        }
        payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_b64 = _b64url_encode(payload_bytes)
        sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
        sig_b64 = _b64url_encode(sig)
        return f"{payload_b64}.{sig_b64}"

    def verify_token(self, token: str) -> CapabilityClaims:
        if not token or "." not in token:
            raise ValueError("Malformed capability token")
        parts = token.split(".")
        if len(parts) != 2:
            raise ValueError("Malformed capability token")
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(
            self._secret, payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        expected_sig_b64 = _b64url_encode(expected_sig)

        if not hmac.compare_digest(expected_sig_b64, sig_b64):
            raise ValueError("Invalid HMAC signature")

        try:
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except Exception as exc:
            raise ValueError("Invalid token payload") from exc

        now = int(time.time())
        if int(payload.get("exp", 0)) < now:
            raise ValueError("Capability token expired")

        return CapabilityClaims(
            subject=str(payload["sub"]),
            allowed_tools=list(payload.get("tools", [])),
            exp=int(payload["exp"]),
            iat=int(payload["iat"]),
            jti=str(payload.get("jti", "")),
            max_calls_per_minute=int(payload.get("rpm", 30)),
        )


@dataclass(frozen=True)
class ToolPolicy:
    name: str
    required_args: tuple[str, ...]
    allowed_args: tuple[str, ...]
    arg_types: dict[str, type] = field(default_factory=dict)
    max_arg_length: int = 4096
    check_path_traversal: bool = False
    check_sql_injection: bool = False
    check_command_injection: bool = False
    check_ssrf: bool = False
    allowed_path_prefixes: tuple[str, ...] = ()


DEFAULT_TOOL_POLICIES: dict[str, ToolPolicy] = {
    "read_file": ToolPolicy(
        name="read_file",
        required_args=("path",),
        allowed_args=("path", "encoding", "max_bytes"),
        arg_types={"path": str, "encoding": str, "max_bytes": int},
        check_path_traversal=True,
    ),
    "write_file": ToolPolicy(
        name="write_file",
        required_args=("path", "content"),
        allowed_args=("path", "content", "mode"),
        arg_types={"path": str, "content": str, "mode": str},
        check_path_traversal=True,
    ),
    "sql_query": ToolPolicy(
        name="sql_query",
        required_args=("query",),
        allowed_args=("query", "limit", "database"),
        arg_types={"query": str, "limit": int, "database": str},
        check_sql_injection=True,
    ),
    "run_shell": ToolPolicy(
        name="run_shell",
        required_args=("command",),
        allowed_args=("command", "cwd", "timeout"),
        arg_types={"command": str, "cwd": str, "timeout": int},
        check_command_injection=True,
        check_path_traversal=True,
    ),
    "http_fetch": ToolPolicy(
        name="http_fetch",
        required_args=("url",),
        allowed_args=("url", "method", "headers"),
        arg_types={"url": str, "method": str, "headers": dict},
        check_ssrf=True,
    ),
    "send_email": ToolPolicy(
        name="send_email",
        required_args=("to", "subject", "body"),
        allowed_args=("to", "subject", "body"),
        arg_types={"to": str, "subject": str, "body": str},
    ),
}

_PATH_TRAVERSAL_RE = re.compile(
    r"(?:\.\.[/\\]|[/\\]\.\.|^/etc/(?:passwd|shadow|sudoers)|"
    r"[/\\]\.env(?:\b|$)|[/\\]\.ssh[/\\]|"
    r"(?:^|[\\/])windows[\\/]system32|\x00|file://)",
    re.IGNORECASE,
)

_SQL_INJECTION_RE = re.compile(
    r"(?:\b(?:drop|truncate|alter)\s+(?:table|database|schema|view)\b|"
    r"\bdelete\s+from\b(?![^;]*\bwhere\b)|"
    r"\bunion\s+(?:all\s+)?select\b|"
    r"(?:'|\")\s*or\s+(?:'1'\s*=\s*'1'|\"1\"\s*=\s*\"1\"|1\s*=\s*1\b|true\b)|"
    r";\s*(?:drop|delete|insert|update|exec|execute|shutdown|xp_cmdshell)\b|"
    r"\binto\s+(?:outfile|dumpfile)\b|--\s*$)",
    re.IGNORECASE,
)

_CMD_INJECTION_RE = re.compile(
    r"(?:[;&|]{1,2}|`|\$\(|>\s*/dev/tcp|\brm\s+-rf\b|\bchmod\s+777\b|"
    r"\bcurl\b[^|\n]*\|\s*(?:sh|bash|zsh)\b|\bwget\b[^|\n]*\|\s*(?:sh|bash)\b|"
    r"\bnc\s+-[a-z]*e\b|\bpowershell\b[^\n]*-enc(?:odedcommand)?\b|"
    r"\bmkfifo\b|\bpython[3]?\s+-c\b[^\n]*(?:socket|pty|subprocess))",
    re.IGNORECASE,
)

_SSRF_RE = re.compile(
    r"(?:^(?:file|gopher|dict|ftp)://|"
    r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|169\.254\.169\.254|"
    r"metadata\.google\.internal|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
    r"192\.168\.\d{1,3}\.\d{1,3})(?::\d+)?(?:/|$))",
    re.IGNORECASE,
)


@dataclass
class MCPDecision:
    allowed: bool
    reason: str
    risk_score: float
    violations: list[str] = field(default_factory=list)
    tool_name: str = ""
    subject: str = ""


class MCPGuard:
    """Enforces HMAC capability tokens, per-tool argument schemas, injection checks, and loop limits."""

    def __init__(
        self,
        token_manager: CapabilityTokenManager,
        policies: dict[str, ToolPolicy] | None = None,
        *,
        max_identical_repeats: int = 5,
        window_seconds: int = 60,
    ) -> None:
        self.token_manager = token_manager
        self.policies = dict(DEFAULT_TOOL_POLICIES)
        if policies:
            self.policies.update(policies)
        self.max_identical_repeats = max_identical_repeats
        self.window_seconds = window_seconds
        self._call_timestamps: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._call_fingerprints: dict[tuple[str, str, str], deque[float]] = defaultdict(deque)

    def authorize(
        self,
        token: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> MCPDecision:
        """Authorize an MCP tool invocation against capability claims, schemas, and security checks."""
        violations: list[str] = []

        try:
            claims = self.token_manager.verify_token(token)
        except ValueError as exc:
            return MCPDecision(
                allowed=False,
                reason=f"Token verification failed: {exc}",
                risk_score=1.0,
                violations=["invalid_capability_token"],
                tool_name=tool_name,
                subject="unknown",
            )

        if "*" not in claims.allowed_tools and tool_name not in claims.allowed_tools:
            return MCPDecision(
                allowed=False,
                reason=f"Tool '{tool_name}' is not authorized by capability token",
                risk_score=0.95,
                violations=["tool_not_in_capability_scope"],
                tool_name=tool_name,
                subject=claims.subject,
            )

        policy = self.policies.get(tool_name)
        if policy is None:
            return MCPDecision(
                allowed=False,
                reason=f"No security policy registered for tool '{tool_name}'",
                risk_score=0.90,
                violations=["unknown_tool_policy"],
                tool_name=tool_name,
                subject=claims.subject,
            )

        if not isinstance(arguments, dict):
            return MCPDecision(
                allowed=False,
                reason="Tool arguments must be a JSON object",
                risk_score=0.85,
                violations=["invalid_arguments_type"],
                tool_name=tool_name,
                subject=claims.subject,
            )

        for req in policy.required_args:
            if req not in arguments:
                violations.append(f"missing_required_arg:{req}")

        for key, value in arguments.items():
            if policy.allowed_args and key not in policy.allowed_args:
                violations.append(f"unexpected_arg:{key}")
                continue
            expected_type = policy.arg_types.get(key)
            if expected_type is not None and not isinstance(value, expected_type):
                violations.append(f"invalid_arg_type:{key}")
            if isinstance(value, str) and len(value) > policy.max_arg_length:
                violations.append(f"arg_exceeds_max_length:{key}")

        for key, value in arguments.items():
            if not isinstance(value, str):
                continue
            if policy.check_path_traversal and _PATH_TRAVERSAL_RE.search(value):
                violations.append(f"path_traversal_detected:{key}")
            if (
                policy.check_path_traversal
                and policy.allowed_path_prefixes
                and key == "path"
                and not value.startswith(policy.allowed_path_prefixes)
            ):
                violations.append(f"path_outside_allowed_prefix:{key}")
            if policy.check_sql_injection and _SQL_INJECTION_RE.search(value):
                violations.append(f"sql_injection_detected:{key}")
            if policy.check_command_injection and _CMD_INJECTION_RE.search(value):
                violations.append(f"command_injection_detected:{key}")
            if policy.check_ssrf and _SSRF_RE.search(value):
                violations.append(f"ssrf_target_blocked:{key}")

        if violations:
            return MCPDecision(
                allowed=False,
                reason=f"Tool call blocked due to policy violations: {', '.join(violations)}",
                risk_score=min(1.0, 0.70 + 0.10 * len(violations)),
                violations=violations,
                tool_name=tool_name,
                subject=claims.subject,
            )

        now = time.monotonic()
        cutoff = now - self.window_seconds

        rate_key = (claims.subject, tool_name)
        ts_queue = self._call_timestamps[rate_key]
        while ts_queue and ts_queue[0] < cutoff:
            ts_queue.popleft()
        if len(ts_queue) >= claims.max_calls_per_minute:
            return MCPDecision(
                allowed=False,
                reason=(
                    f"Rate limit exceeded for subject '{claims.subject}' on tool '{tool_name}' "
                    f"({claims.max_calls_per_minute}/min)"
                ),
                risk_score=0.80,
                violations=["rate_limit_exceeded"],
                tool_name=tool_name,
                subject=claims.subject,
            )

        arg_digest = hashlib.sha256(
            json.dumps(arguments, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:16]
        fp_key = (claims.subject, tool_name, arg_digest)
        fp_queue = self._call_fingerprints[fp_key]
        while fp_queue and fp_queue[0] < cutoff:
            fp_queue.popleft()
        if len(fp_queue) >= self.max_identical_repeats:
            return MCPDecision(
                allowed=False,
                reason=(
                    f"Runaway loop detected: identical '{tool_name}' invocation repeated "
                    f"{self.max_identical_repeats} times in {self.window_seconds}s"
                ),
                risk_score=0.85,
                violations=["runaway_loop_detected"],
                tool_name=tool_name,
                subject=claims.subject,
            )

        ts_queue.append(now)
        fp_queue.append(now)

        return MCPDecision(
            allowed=True,
            reason="Authorized",
            risk_score=0.0,
            violations=[],
            tool_name=tool_name,
            subject=claims.subject,
        )


GENESIS_HASH = "0" * 64


@dataclass(frozen=True)
class ChainVerificationResult:
    valid: bool
    checked_entries: int
    broken_at_id: int | None = None
    error: str | None = None


def _compute_entry_hash(
    prev_hash: str,
    timestamp: str,
    event_type: str,
    trace_id: str,
    decision: str,
    risk_score: float,
    subject: str,
    summary: str,
    payload_json: str,
) -> str:
    canonical = "|".join(
        [
            prev_hash,
            timestamp,
            event_type,
            trace_id,
            decision,
            f"{risk_score:.6f}",
            subject,
            summary,
            payload_json,
        ]
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class FirewallAuditLog:
    """Thread-safe SHA-256 hash-chained SQLite audit log for firewall decisions."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._shared_conn: sqlite3.Connection | None = (
            sqlite3.connect(":memory:", check_same_thread=False)
            if self.db_path == ":memory:"
            else None
        )
        if self._shared_conn is not None:
            self._shared_conn.row_factory = sqlite3.Row
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        if self._shared_conn is not None:
            return self._shared_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    trace_id TEXT NOT NULL,
                    span_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    subject TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            if self._shared_conn is None:
                conn.close()

    def close(self) -> None:
        if self._shared_conn is not None:
            self._shared_conn.close()
            self._shared_conn = None

    def log_event(
        self,
        *,
        event_type: str,
        trace_id: str,
        span_id: str,
        decision: str,
        risk_score: float,
        subject: str,
        summary: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)

        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT entry_hash FROM audit_events ORDER BY id DESC LIMIT 1"
                ).fetchone()
                prev_hash = str(row["entry_hash"]) if row else GENESIS_HASH
                entry_hash = _compute_entry_hash(
                    prev_hash=prev_hash,
                    timestamp=timestamp,
                    event_type=event_type,
                    trace_id=trace_id,
                    decision=decision,
                    risk_score=risk_score,
                    subject=subject,
                    summary=summary,
                    payload_json=payload_json,
                )
                cursor = conn.execute(
                    """
                    INSERT INTO audit_events (
                        timestamp, event_type, trace_id, span_id, decision,
                        risk_score, subject, summary, payload_json, prev_hash, entry_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        timestamp,
                        event_type,
                        trace_id,
                        span_id,
                        decision,
                        float(risk_score),
                        subject,
                        summary,
                        payload_json,
                        prev_hash,
                        entry_hash,
                    ),
                )
                event_id = cursor.lastrowid
                conn.commit()
            finally:
                if self._shared_conn is None:
                    conn.close()

        return {
            "id": event_id,
            "timestamp": timestamp,
            "event_type": event_type,
            "trace_id": trace_id,
            "span_id": span_id,
            "decision": decision,
            "risk_score": risk_score,
            "subject": subject,
            "summary": summary,
            "prev_hash": prev_hash,
            "entry_hash": entry_hash,
        }

    def verify_chain(self) -> ChainVerificationResult:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM audit_events ORDER BY id ASC").fetchall()
            finally:
                if self._shared_conn is None:
                    conn.close()

        expected_prev = GENESIS_HASH
        for row in rows:
            if row["prev_hash"] != expected_prev:
                return ChainVerificationResult(
                    valid=False,
                    checked_entries=int(row["id"]),
                    broken_at_id=int(row["id"]),
                    error="Hash link mismatch",
                )
            recomputed = _compute_entry_hash(
                prev_hash=str(row["prev_hash"]),
                timestamp=str(row["timestamp"]),
                event_type=str(row["event_type"]),
                trace_id=str(row["trace_id"]),
                decision=str(row["decision"]),
                risk_score=float(row["risk_score"]),
                subject=str(row["subject"]),
                summary=str(row["summary"]),
                payload_json=str(row["payload_json"]),
            )
            if recomputed != row["entry_hash"]:
                return ChainVerificationResult(
                    valid=False,
                    checked_entries=len(rows),
                    broken_at_id=int(row["id"]),
                    error=f"Payload digest tampered at id={row['id']}",
                )
            expected_prev = str(row["entry_hash"])

        return ChainVerificationResult(valid=True, checked_entries=len(rows))
