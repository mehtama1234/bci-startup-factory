"""Offline-Verifiable Tamper-Evident .zip Regulatory Dossier Receipts (SDL-OS inspired).

Produces a self-contained .zip archive containing:
  - dossier.json (physics checks, signal QC, PCCP verdict, DHF readiness)
  - manifest.json (SHA-256 digest of every payload file + HMAC-SHA256 signature)
Any 1-byte tamper inside the archive is immediately caught by verify_signed_receipt_zip().
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple


def _get_secret(secret: str | None = None) -> bytes:
    return (secret or os.environ.get("SF_LEDGER_HMAC_SECRET") or "neuroforge-dev-receipt-secret").encode("utf-8")


def create_signed_receipt_zip(
    startup_slug: str,
    dossier_payload: Dict[str, Any],
    output_path: Path | None = None,
    hmac_secret: str | None = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """Build a tamper-evident .zip receipt and optionally write it to output_path."""
    dossier_bytes = json.dumps(dossier_payload, indent=2, sort_keys=True).encode("utf-8")
    dossier_sha256 = hashlib.sha256(dossier_bytes).hexdigest()

    manifest_core = {
        "schema": "neuroforge-bci-receipt.v1",
        "startup_slug": startup_slug,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": {
            "dossier.json": {
                "sha256": dossier_sha256,
                "bytes": len(dossier_bytes),
            }
        },
        "truth_notice": "Cryptographic fingerprint proves this file was not edited after generation; it does not prove clinical efficacy or FDA clearance.",
    }
    canonical = json.dumps(manifest_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(_get_secret(hmac_secret), canonical, hashlib.sha256).hexdigest()
    manifest = dict(manifest_core)
    manifest["hmac_sha256"] = sig

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("dossier.json", dossier_bytes)
        zf.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8"))

    raw_zip = buf.getvalue()
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(raw_zip)
    return raw_zip, manifest


def verify_signed_receipt_zip(
    zip_bytes_or_path: bytes | Path,
    hmac_secret: str | None = None,
) -> Dict[str, Any]:
    """Verify SHA-256 file integrity and HMAC signature of a signed receipt .zip."""
    raw = zip_bytes_or_path.read_bytes() if isinstance(zip_bytes_or_path, Path) else zip_bytes_or_path
    try:
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            dossier_bytes = zf.read("dossier.json")
    except Exception as exc:
        return {"valid": False, "error": f"Archive unreadable: {exc}"}

    recorded_sig = manifest.get("hmac_sha256", "")
    manifest_core = {k: v for k, v in manifest.items() if k != "hmac_sha256"}
    canonical = json.dumps(manifest_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected_sig = hmac.new(_get_secret(hmac_secret), canonical, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(recorded_sig, expected_sig):
        return {"valid": False, "error": "HMAC signature mismatch (manifest tampered or wrong key)."}

    expected_sha = manifest_core.get("files", {}).get("dossier.json", {}).get("sha256", "")
    actual_sha = hashlib.sha256(dossier_bytes).hexdigest()
    if not hmac.compare_digest(expected_sha, actual_sha):
        return {"valid": False, "error": "SHA-256 digest mismatch: dossier.json was modified after signing."}

    return {
        "valid": True,
        "startup_slug": manifest_core.get("startup_slug"),
        "dossier_sha256": actual_sha,
        "created_at": manifest_core.get("created_at"),
    }


def create_signed_dataroom_zip(
    startup_slug: str,
    documents: Dict[str, Any],
    hmac_secret: str | None = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """Bundle multiple named JSON documents into a single HMAC-signed Data Room .zip."""
    files_manifest: Dict[str, Dict[str, Any]] = {}
    encoded_docs: Dict[str, bytes] = {}
    for fname, payload in sorted(documents.items()):
        key = fname if fname.endswith(".json") else f"{fname}.json"
        raw = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        encoded_docs[key] = raw
        files_manifest[key] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}

    manifest_core = {
        "schema": "neuroforge-bci-dataroom.v1",
        "startup_slug": startup_slug,
        "document_count": len(encoded_docs),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": files_manifest,
        "truth_notice": "Cryptographic manifest proves archive integrity across all Data Room documents; it does not prove clinical efficacy or FDA clearance.",
    }
    canonical = json.dumps(manifest_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(_get_secret(hmac_secret), canonical, hashlib.sha256).hexdigest()
    manifest = dict(manifest_core)
    manifest["hmac_sha256"] = sig

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname, raw in encoded_docs.items():
            zf.writestr(fname, raw)
        zf.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8"))
    return buf.getvalue(), manifest


def verify_signed_dataroom_zip(
    zip_bytes_or_path: bytes | Path,
    hmac_secret: str | None = None,
) -> Dict[str, Any]:
    """Verify HMAC signature and SHA-256 hash of every document in a Data Room .zip."""
    raw = zip_bytes_or_path.read_bytes() if isinstance(zip_bytes_or_path, Path) else zip_bytes_or_path
    try:
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            recorded_sig = manifest.get("hmac_sha256", "")
            manifest_core = {k: v for k, v in manifest.items() if k != "hmac_sha256"}
            canonical = json.dumps(manifest_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
            expected_sig = hmac.new(_get_secret(hmac_secret), canonical, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(recorded_sig, expected_sig):
                return {"valid": False, "error": "Data Room HMAC signature mismatch."}
            verified_files = 0
            for fname, meta in manifest_core.get("files", {}).items():
                actual = hashlib.sha256(zf.read(fname)).hexdigest()
                if not hmac.compare_digest(meta["sha256"], actual):
                    return {"valid": False, "error": f"Tamper detected in {fname}."}
                verified_files += 1
    except Exception as exc:
        return {"valid": False, "error": f"Data Room unreadable: {exc}"}
    return {
        "valid": True,
        "startup_slug": manifest_core.get("startup_slug"),
        "verified_documents": verified_files,
        "created_at": manifest_core.get("created_at"),
    }
