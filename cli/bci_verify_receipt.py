"""NeuroForge OS — Offline Tamper-Evident .zip Receipt Verifier CLI (zero dependencies).

Usage:
  python cli/bci_verify_receipt.py path/to/spikelink-os-receipt.zip [--secret <hmac-secret>]

Verifies SHA-256 file digests and HMAC-SHA256 signature completely offline.
Exits 0 if authentic, 1 if tampered or invalid.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_regulatory import verify_signed_dataroom_zip, verify_signed_receipt_zip


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bci_verify_receipt")
    parser.add_argument("zip_path", type=Path, help="Path to a NeuroForge signed receipt or Data Room .zip")
    parser.add_argument("--secret", type=str, default=None, help="Optional HMAC verification secret")
    args = parser.parse_args(argv)

    if not args.zip_path.is_file():
        print(json.dumps({"valid": False, "error": f"File not found: {args.zip_path}"}))
        return 1

    schema = ""
    try:
        with zipfile.ZipFile(args.zip_path, "r") as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            schema = str(manifest.get("schema", ""))
    except Exception:
        schema = ""

    if "dataroom" in schema:
        result = verify_signed_dataroom_zip(args.zip_path, hmac_secret=args.secret)
    else:
        result = verify_signed_receipt_zip(args.zip_path, hmac_secret=args.secret)
    print(json.dumps(result, indent=2))
    return 0 if result.get("valid") else 1


if __name__ == "__main__":
    raise SystemExit(main())
