"""Pure-Python RFC 8032 Ed25519 + RFC 8410 PKCS#8/SPKI PEM signing & verification."""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

ALGORITHM_ID = "Ed25519-RFC8785-JCS-V2"
DEMO_KEY_ID = "sdl-demo-key-v94"
DEMO_ALGORITHM_ID = "SHA-256-MANIFEST"
SIGNED_DOCUMENT_SCHEMA_VERSION = "sdl.ed25519_signed_document.v1"

# RFC 8410 ASN.1 DER prefixes for Ed25519 (OID 1.3.101.112)
_PKCS8_ED25519_PREFIX = bytes.fromhex("302e020100300506032b657004220420")
_SPKI_ED25519_PREFIX = bytes.fromhex("302a300506032b6570032100")

# RFC 8032 Curve25519 twisted Edwards constants
_P = (1 << 255) - 19
_L = (1 << 252) + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_SQRT_M1 = pow(2, (_P - 1) // 4, _P)
_BY = (4 * pow(5, _P - 2, _P)) % _P
_BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
_IDENTITY: tuple[int, int, int, int] = (0, 1, 1, 0)
_BASE_POINT: tuple[int, int, int, int] = (_BX, _BY, 1, (_BX * _BY) % _P)


def _canonical_jcs_bytes(obj: Any) -> bytes:
    """RFC 8785 JCS v2 deterministic canonical UTF-8 JSON bytes."""
    return json.dumps(
        obj,
        separators=(",", ":"),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _point_add(
    p1: tuple[int, int, int, int],
    p2: tuple[int, int, int, int],
) -> tuple[int, int, int, int]:
    x1, y1, z1, t1 = p1
    x2, y2, z2, t2 = p2
    a = ((y1 - x1) * (y2 - x2)) % _P
    b = ((y1 + x1) * (y2 + x2)) % _P
    c = (t1 * 2 * _D * t2) % _P
    d = (z1 * 2 * z2) % _P
    e = (b - a) % _P
    f = (d - c) % _P
    g = (d + c) % _P
    h = (b + a) % _P
    return ((e * f) % _P, (g * h) % _P, (f * g) % _P, (e * h) % _P)


def _point_mul(scalar: int, point: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    acc = _IDENTITY
    addend = point
    k = scalar
    while k > 0:
        if k & 1:
            acc = _point_add(acc, addend)
        addend = _point_add(addend, addend)
        k >>= 1
    return acc


def _point_equal(
    p1: tuple[int, int, int, int],
    p2: tuple[int, int, int, int],
) -> bool:
    x1, y1, z1, _ = p1
    x2, y2, z2, _ = p2
    return (x1 * z2 - x2 * z1) % _P == 0 and (y1 * z2 - y2 * z1) % _P == 0


def _point_compress(point: tuple[int, int, int, int]) -> bytes:
    x, y, z, _ = point
    zinv = pow(z, _P - 2, _P)
    x_aff = (x * zinv) % _P
    y_aff = (y * zinv) % _P
    encoded = y_aff | ((x_aff & 1) << 255)
    return encoded.to_bytes(32, "little")


def _point_decompress(data: bytes) -> Optional[tuple[int, int, int, int]]:
    if len(data) != 32:
        return None
    y_int = int.from_bytes(data, "little")
    sign = y_int >> 255
    y = y_int & ((1 << 255) - 1)
    if y >= _P:
        return None
    x2 = ((y * y - 1) * pow((_D * y * y + 1) % _P, _P - 2, _P)) % _P
    if x2 == 0:
        if sign == 1:
            return None
        return (0, y, 1, 0)
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = (x * _SQRT_M1) % _P
    if (x * x - x2) % _P != 0:
        return None
    if (x & 1) != sign:
        x = _P - x
    return (x, y, 1, (x * y) % _P)


def _clamp_scalar(digest_prefix: bytes) -> int:
    a = int.from_bytes(digest_prefix, "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a


def _ed25519_public_key_from_seed(seed: bytes) -> bytes:
    if len(seed) != 32:
        raise ValueError("Ed25519 private seed must be exactly 32 bytes")
    digest = hashlib.sha512(seed).digest()
    scalar = _clamp_scalar(digest[:32])
    return _point_compress(_point_mul(scalar, _BASE_POINT))


def _ed25519_sign(seed: bytes, message: bytes) -> bytes:
    if len(seed) != 32:
        raise ValueError("Ed25519 private seed must be exactly 32 bytes")
    digest = hashlib.sha512(seed).digest()
    scalar = _clamp_scalar(digest[:32])
    prefix = digest[32:]
    public_key = _point_compress(_point_mul(scalar, _BASE_POINT))

    r_hash = hashlib.sha512(prefix + message).digest()
    r = int.from_bytes(r_hash, "little") % _L
    r_bytes = _point_compress(_point_mul(r, _BASE_POINT))

    k_hash = hashlib.sha512(r_bytes + public_key + message).digest()
    k = int.from_bytes(k_hash, "little") % _L
    s = (r + k * scalar) % _L
    return r_bytes + s.to_bytes(32, "little")


def _ed25519_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    if len(public_key) != 32 or len(signature) != 64:
        return False
    a_point = _point_decompress(public_key)
    if a_point is None:
        return False
    r_bytes = signature[:32]
    r_point = _point_decompress(r_bytes)
    if r_point is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    k_hash = hashlib.sha512(r_bytes + public_key + message).digest()
    k = int.from_bytes(k_hash, "little") % _L
    lhs = _point_mul(s, _BASE_POINT)
    rhs = _point_add(r_point, _point_mul(k, a_point))
    return _point_equal(lhs, rhs)


def _wrap_pem(label: str, der_bytes: bytes) -> str:
    b64 = base64.b64encode(der_bytes).decode("ascii")
    lines = [b64[i : i + 64] for i in range(0, len(b64), 64)]
    return f"-----BEGIN {label}-----\n" + "\n".join(lines) + f"\n-----END {label}-----\n"


def _unwrap_pem(pem_text: str, expected_label: str) -> bytes:
    if not isinstance(pem_text, str):
        raise ValueError("PEM input must be a string")
    lines = [line.strip() for line in pem_text.strip().splitlines() if line.strip()]
    header = f"-----BEGIN {expected_label}-----"
    footer = f"-----END {expected_label}-----"
    if len(lines) < 3 or lines[0] != header or lines[-1] != footer:
        raise ValueError(f"Invalid PEM block for {expected_label}")
    body = "".join(lines[1:-1])
    try:
        return base64.b64decode(body, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"Malformed base64 body in {expected_label} PEM") from exc


def _encode_private_key_pem(seed: bytes) -> str:
    if len(seed) != 32:
        raise ValueError("Ed25519 private seed must be 32 bytes")
    return _wrap_pem("PRIVATE KEY", _PKCS8_ED25519_PREFIX + seed)


def _decode_private_key_pem(private_key_pem: str) -> bytes:
    der = _unwrap_pem(private_key_pem, "PRIVATE KEY")
    if len(der) != len(_PKCS8_ED25519_PREFIX) + 32 or not der.startswith(_PKCS8_ED25519_PREFIX):
        raise ValueError("Private key PEM is not a valid RFC 8410 Ed25519 PKCS#8 key")
    return der[len(_PKCS8_ED25519_PREFIX) :]


def _encode_public_key_pem(public_key: bytes) -> str:
    if len(public_key) != 32:
        raise ValueError("Ed25519 public key must be 32 bytes")
    return _wrap_pem("PUBLIC KEY", _SPKI_ED25519_PREFIX + public_key)


def _decode_public_key_pem(public_key_pem: str) -> bytes:
    der = _unwrap_pem(public_key_pem, "PUBLIC KEY")
    if len(der) != len(_SPKI_ED25519_PREFIX) + 32 or not der.startswith(_SPKI_ED25519_PREFIX):
        raise ValueError("Public key PEM is not a valid RFC 8410 Ed25519 SPKI key")
    return der[len(_SPKI_ED25519_PREFIX) :]


@dataclass(frozen=True)
class SigningKeyConfig:
    key_id: str
    is_demo_key: bool
    signing_mode: str  # "configured_ed25519_pem" | "demo_key_fallback"
    algorithm: str
    private_key_pem: Optional[str]
    public_key_pem: Optional[str]
    public_key_sha256: Optional[str]
    honest_disclosure: str

    def public_summary(self) -> Dict[str, Any]:
        return {
            "key_id": self.key_id,
            "is_demo_key": self.is_demo_key,
            "signing_mode": self.signing_mode,
            "algorithm": self.algorithm,
            "public_key_pem": self.public_key_pem,
            "public_key_sha256": self.public_key_sha256,
            "honest_disclosure": self.honest_disclosure,
        }


def generate_ed25519_keypair(key_id: Optional[str] = None) -> Dict[str, str]:
    """Generate a new RFC 8032 Ed25519 keypair in standard RFC 8410 PEM format."""
    seed = secrets.token_bytes(32)
    public_key_bytes = _ed25519_public_key_from_seed(seed)
    public_key_sha256 = hashlib.sha256(public_key_bytes).hexdigest()
    resolved_key_id = (
        key_id.strip()
        if isinstance(key_id, str) and key_id.strip()
        else f"sdl-ed25519-{public_key_sha256[:16]}"
    )
    return {
        "key_id": resolved_key_id,
        "algorithm": ALGORITHM_ID,
        "private_key_pem": _encode_private_key_pem(seed),
        "public_key_pem": _encode_public_key_pem(public_key_bytes),
        "public_key_sha256": public_key_sha256,
    }


def load_signing_key(
    pem_or_path: Optional[str] = None,
    *,
    key_id: Optional[str] = None,
) -> SigningKeyConfig:
    """Load Ed25519 signing key from SDL_SIGNING_KEY_PEM (inline PEM or file path) or return honest demo fallback."""
    raw = (
        pem_or_path
        if pem_or_path is not None
        else os.environ.get("SDL_SIGNING_KEY_PEM", "")
    ).strip()
    key_id_override = (
        key_id
        if key_id is not None
        else os.environ.get("SDL_SIGNING_KEY_ID", "")
    ).strip()

    if not raw:
        return SigningKeyConfig(
            key_id=DEMO_KEY_ID,
            is_demo_key=True,
            signing_mode="demo_key_fallback",
            algorithm=DEMO_ALGORITHM_ID,
            private_key_pem=None,
            public_key_pem=None,
            public_key_sha256=None,
            honest_disclosure=(
                "Signed with demo key (sdl-demo-key-v94); "
                "set SDL_SIGNING_KEY_PEM for production Ed25519 keys."
            ),
        )

    pem_text = raw.replace("\\n", "\n")
    if "-----BEGIN" not in pem_text:
        candidate = Path(raw)
        if candidate.is_file():
            pem_text = candidate.read_text(encoding="utf-8").strip()
        else:
            raise ValueError(
                "SDL_SIGNING_KEY_PEM is neither a valid PKCS#8 PEM block nor an existing .pem file"
            )

    seed = _decode_private_key_pem(pem_text)
    pub_bytes = _ed25519_public_key_from_seed(seed)
    pub_sha256 = hashlib.sha256(pub_bytes).hexdigest()
    resolved_key_id = key_id_override or f"sdl-ed25519-{pub_sha256[:16]}"
    normalized_priv_pem = _encode_private_key_pem(seed)
    normalized_pub_pem = _encode_public_key_pem(pub_bytes)

    return SigningKeyConfig(
        key_id=resolved_key_id,
        is_demo_key=False,
        signing_mode="configured_ed25519_pem",
        algorithm=ALGORITHM_ID,
        private_key_pem=normalized_priv_pem,
        public_key_pem=normalized_pub_pem,
        public_key_sha256=pub_sha256,
        honest_disclosure=f"Signed with configured Ed25519 key ({resolved_key_id}).",
    )


def sign_manifest_payload(
    payload: Dict[str, Any],
    *,
    key_config: Optional[SigningKeyConfig] = None,
) -> Dict[str, Any]:
    """Sign a JSON manifest payload with configured Ed25519 PEM or honest demo SHA-256 manifest."""
    if not isinstance(payload, dict):
        raise TypeError("payload must be a dict")
    cfg = key_config if key_config is not None else load_signing_key()
    canonical_bytes = _canonical_jcs_bytes(payload)
    payload_sha256 = hashlib.sha256(canonical_bytes).hexdigest()

    extra_top: Dict[str, Any] = {}
    if isinstance(payload.get("file_hashes"), dict):
        extra_top["file_hashes"] = dict(payload["file_hashes"])

    if cfg.is_demo_key or cfg.private_key_pem is None:
        return {
            "algorithm": DEMO_ALGORITHM_ID,
            "key_id": cfg.key_id,
            "signing_mode": cfg.signing_mode,
            "is_demo_key": True,
            "payload_jcs_v2_sha256": payload_sha256,
            "payload": payload,
            **extra_top,
        }

    seed = _decode_private_key_pem(cfg.private_key_pem)
    sig_bytes = _ed25519_sign(seed, canonical_bytes)
    return {
        "schema_version": SIGNED_DOCUMENT_SCHEMA_VERSION,
        "algorithm": ALGORITHM_ID,
        "key_id": cfg.key_id,
        "signing_mode": cfg.signing_mode,
        "is_demo_key": False,
        "signed_at": datetime.now(timezone.utc).isoformat(),
        "payload_jcs_v2_sha256": payload_sha256,
        "signature_b64": base64.b64encode(sig_bytes).decode("ascii"),
        "public_key_pem": cfg.public_key_pem,
        "payload": payload,
        **extra_top,
    }


def verify_manifest_signature(
    sig_doc: Dict[str, Any],
    public_key_pem: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify an Ed25519-signed or demo-manifest signature document without raising on invalid input."""
    if not isinstance(sig_doc, dict):
        return {
            "valid": False,
            "reason": "signature document must be a JSON object",
            "key_id": None,
            "algorithm": None,
        }

    key_id = sig_doc.get("key_id")
    alg = sig_doc.get("algorithm")
    has_ed25519 = bool(sig_doc.get("signature_b64")) or alg == ALGORITHM_ID

    if not has_ed25519:
        if public_key_pem is not None:
            return {
                "valid": False,
                "reason": "manifest lacks Ed25519 signature required by configured key",
                "key_id": key_id,
                "algorithm": alg,
            }
        return {
            "valid": True,
            "reason": "demo SHA-256 manifest (no asymmetric Ed25519 signature)",
            "key_id": key_id,
            "algorithm": alg or DEMO_ALGORITHM_ID,
            "is_demo_key": True,
        }

    if alg != ALGORITHM_ID:
        return {
            "valid": False,
            "reason": f"unexpected algorithm: {alg!r}",
            "key_id": key_id,
            "algorithm": alg,
        }

    payload = sig_doc.get("payload")
    if not isinstance(payload, dict):
        return {
            "valid": False,
            "reason": "signed manifest missing dict payload",
            "key_id": key_id,
            "algorithm": alg,
        }

    if "file_hashes" in sig_doc and "file_hashes" in payload:
        if sig_doc.get("file_hashes") != payload.get("file_hashes"):
            return {
                "valid": False,
                "reason": "top-level file_hashes diverges from signed payload.file_hashes",
                "key_id": key_id,
                "algorithm": alg,
            }

    try:
        canonical_bytes = _canonical_jcs_bytes(payload)
    except (TypeError, ValueError) as exc:
        return {
            "valid": False,
            "reason": f"failed to canonicalize payload: {exc}",
            "key_id": key_id,
            "algorithm": alg,
        }

    computed_sha256 = hashlib.sha256(canonical_bytes).hexdigest()
    claimed_sha256 = sig_doc.get("payload_jcs_v2_sha256")
    if isinstance(claimed_sha256, str) and not hmac.compare_digest(computed_sha256, claimed_sha256):
        return {
            "valid": False,
            "reason": "payload_jcs_v2_sha256 mismatch (payload tampered)",
            "key_id": key_id,
            "algorithm": alg,
        }

    sig_b64 = sig_doc.get("signature_b64")
    if not isinstance(sig_b64, str) or not sig_b64.strip():
        return {
            "valid": False,
            "reason": "missing or invalid signature_b64",
            "key_id": key_id,
            "algorithm": alg,
        }

    pem_to_verify = public_key_pem if public_key_pem is not None else sig_doc.get("public_key_pem")
    if not isinstance(pem_to_verify, str) or not pem_to_verify.strip():
        return {
            "valid": False,
            "reason": "missing public_key_pem for Ed25519 verification",
            "key_id": key_id,
            "algorithm": alg,
        }

    try:
        pub_bytes = _decode_public_key_pem(pem_to_verify)
    except ValueError as exc:
        return {
            "valid": False,
            "reason": f"invalid public_key_pem: {exc}",
            "key_id": key_id,
            "algorithm": alg,
        }

    try:
        sig_bytes = base64.b64decode(sig_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        return {
            "valid": False,
            "reason": f"invalid base64 signature: {exc}",
            "key_id": key_id,
            "algorithm": alg,
        }

    if not _ed25519_verify(pub_bytes, canonical_bytes, sig_bytes):
        return {
            "valid": False,
            "reason": "Ed25519 signature verification failed",
            "key_id": key_id,
            "algorithm": alg,
        }

    return {
        "valid": True,
        "reason": "valid Ed25519-RFC8785-JCS-V2 signature",
        "key_id": key_id,
        "algorithm": alg,
        "payload_jcs_v2_sha256": computed_sha256,
        "is_demo_key": False,
    }
