"""Zero-dependency HS256, OIDC JWKS (RS256 & EdDSA), and constant-time API key authentication."""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.request
from typing import Any, Dict, List, Mapping, Optional

from .auth import TenantContext

_ORIG_URLOPEN = urllib.request.urlopen

# ASN.1 DER DigestInfo prefix for SHA-256 (RFC 8017 Section 9.2)
_SHA256_DIGEST_INFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")

# Pure-Python RFC 8032 Ed25519 constants for OKP/Ed25519 JWKS verification
_ED_P = (1 << 255) - 19
_ED_L = (1 << 252) + 27742317777372353535851937790883648493
_ED_D = (-121665 * pow(121666, _ED_P - 2, _ED_P)) % _ED_P
_ED_SQRT_M1 = pow(2, (_ED_P - 1) // 4, _ED_P)
_ED_BY = (4 * pow(5, _ED_P - 2, _ED_P)) % _ED_P
_ED_BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
_ED_IDENTITY = (0, 1, 1, 0)
_ED_BASE_POINT = (_ED_BX, _ED_BY, 1, (_ED_BX * _ED_BY) % _ED_P)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    if not isinstance(segment, str) or not segment:
        raise ValueError("empty base64url segment")
    pad_len = (-len(segment)) % 4
    padded = segment + ("=" * pad_len)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except (binascii.Error, UnicodeEncodeError, ValueError) as exc:
        raise ValueError("malformed base64url segment") from exc


def _secret_bytes(secret: str | bytes) -> bytes:
    raw = secret.encode("utf-8") if isinstance(secret, str) else bytes(secret)
    if not raw:
        raise ValueError("JWT secret must be non-empty")
    return raw


def _ed_point_add(
    p1: tuple[int, int, int, int],
    p2: tuple[int, int, int, int],
) -> tuple[int, int, int, int]:
    x1, y1, z1, t1 = p1
    x2, y2, z2, t2 = p2
    a = ((y1 - x1) * (y2 - x2)) % _ED_P
    b = ((y1 + x1) * (y2 + x2)) % _ED_P
    c = (t1 * 2 * _ED_D * t2) % _ED_P
    d = (z1 * 2 * z2) % _ED_P
    e = (b - a) % _ED_P
    f = (d - c) % _ED_P
    g = (d + c) % _ED_P
    h = (b + a) % _ED_P
    return ((e * f) % _ED_P, (g * h) % _ED_P, (f * g) % _ED_P, (e * h) % _ED_P)


def _ed_point_mul(scalar: int, point: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    acc = _ED_IDENTITY
    addend = point
    k = scalar
    while k > 0:
        if k & 1:
            acc = _ed_point_add(acc, addend)
        addend = _ed_point_add(addend, addend)
        k >>= 1
    return acc


def _ed_point_equal(
    p1: tuple[int, int, int, int],
    p2: tuple[int, int, int, int],
) -> bool:
    x1, y1, z1, _ = p1
    x2, y2, z2, _ = p2
    return (x1 * z2 - x2 * z1) % _ED_P == 0 and (y1 * z2 - y2 * z1) % _ED_P == 0


def _ed_point_decompress(data: bytes) -> Optional[tuple[int, int, int, int]]:
    if len(data) != 32:
        return None
    y_int = int.from_bytes(data, "little")
    sign = y_int >> 255
    y = y_int & ((1 << 255) - 1)
    if y >= _ED_P:
        return None
    x2 = ((y * y - 1) * pow((_ED_D * y * y + 1) % _ED_P, _ED_P - 2, _ED_P)) % _ED_P
    if x2 == 0:
        if sign == 1:
            return None
        return (0, y, 1, 0)
    x = pow(x2, (_ED_P + 3) // 8, _ED_P)
    if (x * x - x2) % _ED_P != 0:
        x = (x * _ED_SQRT_M1) % _ED_P
    if (x * x - x2) % _ED_P != 0:
        return None
    if (x & 1) != sign:
        x = _ED_P - x
    return (x, y, 1, (x * y) % _ED_P)


def _verify_ed25519(public_key: bytes, message: bytes, signature: bytes) -> bool:
    if len(public_key) != 32 or len(signature) != 64:
        return False
    a_point = _ed_point_decompress(public_key)
    if a_point is None:
        return False
    r_bytes = signature[:32]
    r_point = _ed_point_decompress(r_bytes)
    if r_point is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _ED_L:
        return False
    k_hash = hashlib.sha512(r_bytes + public_key + message).digest()
    k = int.from_bytes(k_hash, "little") % _ED_L
    lhs = _ed_point_mul(s, _ED_BASE_POINT)
    rhs = _ed_point_add(r_point, _ed_point_mul(k, a_point))
    return _ed_point_equal(lhs, rhs)


def _verify_rs256_jwk(jwk: Mapping[str, Any], signing_input: bytes, signature: bytes) -> bool:
    """Verify RSASSA-PKCS1-v1_5 SHA-256 signature using JWK modulus 'n' and exponent 'e'."""
    if jwk.get("kty") != "RSA":
        return False
    n_b64 = jwk.get("n")
    e_b64 = jwk.get("e")
    if not isinstance(n_b64, str) or not isinstance(e_b64, str):
        return False
    try:
        n_bytes = _b64url_decode(n_b64)
        e_bytes = _b64url_decode(e_b64)
    except ValueError:
        return False
    n = int.from_bytes(n_bytes, "big")
    e = int.from_bytes(e_bytes, "big")
    if n <= 0 or e < 3 or (e % 2) == 0:
        return False
    k = (n.bit_length() + 7) // 8
    if len(signature) != k:
        return False
    sig_int = int.from_bytes(signature, "big")
    if sig_int >= n:
        return False
    em_int = pow(sig_int, e, n)
    em = em_int.to_bytes(k, "big")

    digest = hashlib.sha256(signing_input).digest()
    t = _SHA256_DIGEST_INFO_PREFIX + digest
    ps_len = k - len(t) - 3
    if ps_len < 8:
        return False
    expected = b"\x00\x01" + (b"\xff" * ps_len) + b"\x00" + t
    return hmac.compare_digest(em, expected)


def parse_jwt_header(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT's JOSE header without trusting unverified claims."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("malformed token: expected non-empty string")
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("malformed token: expected 3 dot-separated segments")
    try:
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("malformed token header") from exc
    if not isinstance(header, dict) or not header.get("alg"):
        raise ValueError("malformed token header: missing alg")
    return header


def issue_token(
    tenant_id: str,
    actor: str,
    role: str,
    secret: str | bytes,
    ttl_s: float = 3600,
) -> str:
    """Issue a compact HS256 JWT containing tenant_id, actor, and role claims."""
    if not tenant_id or not str(tenant_id).strip():
        raise ValueError("tenant_id must be non-empty")
    if not actor or not str(actor).strip():
        raise ValueError("actor must be non-empty")
    if not role or not str(role).strip():
        raise ValueError("role must be non-empty")

    key = _secret_bytes(secret)
    now = time.time()
    header = {"alg": "HS256", "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": str(actor).strip(),
        "tenant_id": str(tenant_id).strip(),
        "actor": str(actor).strip(),
        "role": str(role).strip().lower(),
        "iat": round(now, 6),
        "exp": round(now + float(ttl_s), 6),
    }

    header_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(key, signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def verify_token(token: str, secret: str | bytes) -> Dict[str, Any]:
    """Verify an HS256 JWT and return its decoded claims dict, or raise ValueError."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("malformed token: expected non-empty string")

    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("malformed token: expected 3 dot-separated segments")

    header_b64, payload_b64, sig_b64 = parts
    key = _secret_bytes(secret)

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("malformed token header") from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise ValueError("unsupported or invalid token algorithm")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(key, signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(actual_sig, expected_sig):
        raise ValueError("invalid token signature")

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("malformed token payload") from exc

    if not isinstance(payload, dict):
        raise ValueError("malformed token payload: expected JSON object")

    exp = payload.get("exp")
    if isinstance(exp, bool) or not isinstance(exp, (int, float)):
        raise ValueError("token missing numeric exp claim")

    now = time.time()
    if now >= float(exp):
        raise ValueError("token expired")

    nbf = payload.get("nbf")
    if nbf is not None:
        if isinstance(nbf, bool) or not isinstance(nbf, (int, float)):
            raise ValueError("token has invalid nbf claim")
        if now < float(nbf):
            raise ValueError("token not yet valid")

    return payload


class JWKSVerifier:
    """OIDC JWKS verifier supporting RS256, EdDSA (OKP/Ed25519), and explicit HS256."""

    def __init__(
        self,
        jwks_url: Optional[str] = None,
        *,
        jwks_json: Optional[str | Mapping[str, Any]] = None,
        issuer: Optional[str] = None,
        audience: Optional[str] = None,
        timeout_s: float = 4.0,
        cache_ttl_s: float = 300.0,
        hs256_secret: Optional[str] = None,
    ) -> None:
        resolved_url = (
            jwks_url
            if jwks_url is not None
            else (os.environ.get("SDL_OIDC_JWKS_URL") or os.environ.get("OIDC_JWKS_URL") or "")
        ).strip()
        resolved_json = (
            jwks_json
            if jwks_json is not None
            else os.environ.get("SDL_OIDC_JWKS_JSON", "").strip()
        )
        resolved_issuer = (
            issuer
            if issuer is not None
            else (os.environ.get("SDL_OIDC_ISSUER") or os.environ.get("OIDC_ISSUER") or "")
        ).strip()
        resolved_audience = (
            audience
            if audience is not None
            else (os.environ.get("SDL_OIDC_AUDIENCE") or os.environ.get("OIDC_AUDIENCE") or "")
        ).strip()

        self.jwks_url: Optional[str] = resolved_url or None
        self.jwks_json: Optional[str | Mapping[str, Any]] = resolved_json or None
        self.issuer: Optional[str] = resolved_issuer or None
        self.audience: Optional[str] = resolved_audience or None
        self.timeout_s: float = max(0.5, min(10.0, float(timeout_s)))
        self.cache_ttl_s: float = max(1.0, float(cache_ttl_s))
        self.hs256_secret: Optional[str] = hs256_secret if hs256_secret else None

        self._lock = threading.Lock()
        self._keys_by_kid: Dict[str, Dict[str, Any]] = {}
        self._keys_list: List[Dict[str, Any]] = []
        self._fetched_at: float = 0.0

    def _parse_jwks_doc(self, raw_doc: str | Mapping[str, Any]) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
        if isinstance(raw_doc, Mapping):
            doc = dict(raw_doc)
        else:
            doc = json.loads(str(raw_doc))
        keys = doc.get("keys")
        if not isinstance(keys, list):
            raise ValueError("JWKS document missing 'keys' list")
        by_kid: Dict[str, Dict[str, Any]] = {}
        valid_keys: List[Dict[str, Any]] = []
        for entry in keys:
            if not isinstance(entry, dict):
                continue
            valid_keys.append(entry)
            kid = entry.get("kid")
            if isinstance(kid, str) and kid.strip():
                by_kid[kid.strip()] = entry
        return by_kid, valid_keys

    def _fetch_remote_jwks(self) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
        if not self.jwks_url:
            raise ValueError("OIDC JWKS URL is not configured")
        req = urllib.request.Request(
            self.jwks_url,
            headers={"Accept": "application/json", "User-Agent": "startup-factory-oidc/1.0"},
            method="GET",
        )
        if urllib.request.urlopen is not _ORIG_URLOPEN:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode("utf-8")
        else:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode("utf-8")
        return self._parse_jwks_doc(raw)

    def _get_keys(self, *, force_refresh: bool = False) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
        with self._lock:
            now = time.monotonic()
            cache_valid = (
                not force_refresh
                and self._keys_list
                and (now - self._fetched_at) < self.cache_ttl_s
            )
            if cache_valid:
                return dict(self._keys_by_kid), list(self._keys_list)

            if self.jwks_json is not None:
                by_kid, key_list = self._parse_jwks_doc(self.jwks_json)
            elif self.jwks_url:
                by_kid, key_list = self._fetch_remote_jwks()
            else:
                raise ValueError("Neither SDL_OIDC_JWKS_URL nor SDL_OIDC_JWKS_JSON is configured")

            self._keys_by_kid = by_kid
            self._keys_list = key_list
            self._fetched_at = now
            return dict(by_kid), list(key_list)

    def _select_jwk(self, alg: str, kid: Optional[str]) -> Dict[str, Any]:
        by_kid, key_list = self._get_keys(force_refresh=False)
        if kid:
            matched = by_kid.get(kid)
            if matched is None and self.jwks_url and self.jwks_json is None:
                by_kid, key_list = self._get_keys(force_refresh=True)
                matched = by_kid.get(kid)
            if matched is None:
                raise ValueError(f"unknown JWKS kid: {kid}")
            return matched

        target_kty = "RSA" if alg == "RS256" else ("OKP" if alg == "EdDSA" else "oct")
        candidates = [k for k in key_list if k.get("kty") == target_kty]
        if len(candidates) == 1:
            return candidates[0]
        if not candidates:
            raise ValueError(f"no matching JWKS key found for alg={alg}")
        raise ValueError(f"ambiguous JWKS keys for alg={alg}: token missing kid")

    def verify(self, token: str) -> Dict[str, Any]:
        """Verify an OIDC JWT using JWKS (RS256, EdDSA) or explicit HS256, returning claims."""
        if not isinstance(token, str) or not token.strip():
            raise ValueError("malformed token: expected non-empty string")
        parts = token.strip().split(".")
        if len(parts) != 3:
            raise ValueError("malformed token: expected 3 dot-separated segments")
        header_b64, payload_b64, sig_b64 = parts

        try:
            header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("malformed token header") from exc
        if not isinstance(header, dict):
            raise ValueError("malformed token header")

        alg = str(header.get("alg") or "").strip()
        kid_raw = header.get("kid")
        kid = str(kid_raw).strip() if isinstance(kid_raw, str) and kid_raw.strip() else None

        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        sig_bytes = _b64url_decode(sig_b64)

        if alg == "RS256":
            jwk = self._select_jwk(alg, kid)
            if jwk.get("alg") and jwk.get("alg") != "RS256":
                raise ValueError("JWK alg mismatch for RS256")
            if not _verify_rs256_jwk(jwk, signing_input, sig_bytes):
                raise ValueError("invalid RS256 token signature")
        elif alg == "EdDSA":
            jwk = self._select_jwk(alg, kid)
            if jwk.get("kty") != "OKP" or jwk.get("crv") != "Ed25519":
                raise ValueError("JWK must be OKP Ed25519 for EdDSA")
            if jwk.get("alg") and jwk.get("alg") != "EdDSA":
                raise ValueError("JWK alg mismatch for EdDSA")
            x_b64 = jwk.get("x")
            if not isinstance(x_b64, str):
                raise ValueError("Ed25519 JWK missing 'x' public key")
            pub_bytes = _b64url_decode(x_b64)
            if not _verify_ed25519(pub_bytes, signing_input, sig_bytes):
                raise ValueError("invalid EdDSA token signature")
        elif alg == "HS256":
            if self.hs256_secret:
                expected_sig = hmac.new(
                    _secret_bytes(self.hs256_secret), signing_input, hashlib.sha256
                ).digest()
                if not hmac.compare_digest(sig_bytes, expected_sig):
                    raise ValueError("invalid HS256 token signature")
            else:
                jwk = self._select_jwk(alg, kid)
                k_b64 = jwk.get("k")
                if not isinstance(k_b64, str):
                    raise ValueError("HS256 oct JWK missing 'k' secret")
                secret_raw = _b64url_decode(k_b64)
                expected_sig = hmac.new(secret_raw, signing_input, hashlib.sha256).digest()
                if not hmac.compare_digest(sig_bytes, expected_sig):
                    raise ValueError("invalid HS256 token signature")
        else:
            raise ValueError(f"unsupported or invalid token algorithm: {alg}")

        try:
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("malformed token payload") from exc
        if not isinstance(payload, dict):
            raise ValueError("malformed token payload: expected JSON object")

        exp = payload.get("exp")
        if isinstance(exp, bool) or not isinstance(exp, (int, float)):
            raise ValueError("token missing numeric exp claim")
        now = time.time()
        if now >= float(exp):
            raise ValueError("token expired")

        nbf = payload.get("nbf")
        if nbf is not None:
            if isinstance(nbf, bool) or not isinstance(nbf, (int, float)):
                raise ValueError("token has invalid nbf claim")
            if now < float(nbf):
                raise ValueError("token not yet valid")

        if self.issuer is not None and payload.get("iss") != self.issuer:
            raise ValueError("token issuer mismatch")

        if self.audience is not None:
            aud = payload.get("aud")
            if isinstance(aud, list):
                if self.audience not in aud:
                    raise ValueError("token audience mismatch")
            elif aud != self.audience:
                raise ValueError("token audience mismatch")

        return payload


def _coerce_tenant_context(entry: TenantContext | Mapping[str, Any]) -> TenantContext:
    if isinstance(entry, TenantContext):
        return entry
    tenant_id = str(entry["tenant_id"]).strip()
    actor = str(entry.get("actor", "api-key@factory.local")).strip()
    role = str(entry.get("role", "reviewer")).strip().lower()
    return TenantContext(tenant_id=tenant_id, actor=actor, role=role)


def verify_api_key(
    key: str,
    key_map: Mapping[str, TenantContext | Mapping[str, Any]],
) -> Optional[TenantContext]:
    """Constant-time API key lookup returning a TenantContext or None."""
    if not isinstance(key, str) or not key or not key_map:
        return None

    provided = key.encode("utf-8")
    matched: Optional[TenantContext] = None
    # Scan every entry without early exit to avoid timing leakage on key position.
    for candidate_key, ctx_spec in key_map.items():
        if not isinstance(candidate_key, str) or not candidate_key:
            continue
        if hmac.compare_digest(provided, candidate_key.encode("utf-8")):
            matched = _coerce_tenant_context(ctx_spec)
    return matched
