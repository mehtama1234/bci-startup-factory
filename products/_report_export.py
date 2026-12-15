"""Zero-Dependency Branded PDF 1.4 & SHA-256 Signed ZIP Regulatory/Clinical Report Exporter.

Builds standards-compliant PDF 1.4 binaries and tamper-evident ZIP dossiers using pure Python stdlib.
"""
from __future__ import annotations

import hashlib
import io
import json
import textwrap
import zipfile
from typing import Any, Dict, List, Tuple


def _pdf_escape(text: str) -> str:
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_branded_pdf(
    title: str,
    subtitle: str,
    verdict: str,
    receipt_sha256: str,
    kpi_rows: List[Tuple[str, str]],
    findings: List[str],
    charter_note: str,
) -> bytes:
    """Generate a valid single-page PDF 1.4 executive/regulatory report with Signal Desk typography."""
    ops: List[str] = []
    # Warm archival paper header band
    ops.append("0.953 0.929 0.886 rg 0 710 612 82 re f")
    # Terracotta accent rule
    ops.append("0.604 0.290 0.133 rg 44 708 524 2.5 re f")

    # Title & subtitle
    ops.append("0.169 0.149 0.133 rg")
    ops.append(f"BT /F2 17 Tf 44 756 Td ({_pdf_escape(title[:76])}) Tj ET")
    ops.append("0.353 0.294 0.255 rg")
    ops.append(f"BT /F1 9.5 Tf 44 736 Td ({_pdf_escape(subtitle[:102])}) Tj ET")
    ops.append("0.604 0.290 0.133 rg")
    ops.append(f"BT /F2 11 Tf 44 717 Td (VERDICT: {_pdf_escape(verdict[:64])}) Tj ET")

    # KPI Summary Table
    y = 682
    ops.append("0.169 0.149 0.133 rg")
    ops.append(f"BT /F2 11 Tf 44 {y} Td (1. Executive Telemetry & Verification Metrics) Tj ET")
    y -= 18
    for label, val in kpi_rows[:12]:
        ops.append("0.847 0.812 0.753 RG 0.5 w 44 " + str(y - 4) + " m 568 " + str(y - 4) + " l S")
        ops.append("0.353 0.294 0.255 rg")
        ops.append(f"BT /F1 9.5 Tf 48 {y} Td ({_pdf_escape(label[:48])}) Tj ET")
        ops.append("0.169 0.149 0.133 rg")
        ops.append(f"BT /F3 9.5 Tf 300 {y} Td ({_pdf_escape(val[:46])}) Tj ET")
        y -= 18

    # Detailed Findings
    y -= 12
    ops.append("0.169 0.149 0.133 rg")
    ops.append(f"BT /F2 11 Tf 44 {y} Td (2. Automated Findings & Gate Evidence) Tj ET")
    y -= 16
    for item in findings[:12]:
        for line in textwrap.wrap(f"- {item}", width=92)[:2]:
            if y < 120:
                break
            ops.append("0.200 0.176 0.157 rg")
            ops.append(f"BT /F1 9 Tf 48 {y} Td ({_pdf_escape(line)}) Tj ET")
            y -= 13

    # Footer: SHA-256 Receipt + Truth-in-Evidence Charter
    ops.append("0.949 0.894 0.878 rg 44 46 524 54 re f")
    ops.append("0.486 0.176 0.137 rg 44 46 4 54 re f")
    ops.append("0.169 0.149 0.133 rg")
    ops.append(f"BT /F3 8 Tf 54 84 Td (SHA-256 RECEIPT: {_pdf_escape(receipt_sha256)}) Tj ET")
    cy = 71
    for line in textwrap.wrap(f"Truth-in-Evidence Charter: {charter_note}", width=96)[:2]:
        ops.append("0.353 0.294 0.255 rg")
        ops.append(f"BT /F1 8 Tf 54 {cy} Td ({_pdf_escape(line)}) Tj ET")
        cy -= 11

    stream_bytes = ("\n".join(ops) + "\n").encode("latin-1")

    objects: List[bytes] = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >> >> /Contents 7 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n",
        b"6 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier >> endobj\n",
        f"7 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii") + stream_bytes + b"endstream endobj\n",
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: List[int] = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return buf.getvalue()


def build_signed_dossier_zip(
    product_slug: str,
    title: str,
    verdict: str,
    receipt_sha256: str,
    audit_payload: Dict[str, Any],
    pdf_bytes: bytes,
    charter_note: str,
) -> bytes:
    """Package report.pdf, audit_result.json, EXECUTIVE_SUMMARY.md, and MANIFEST_SHA256.json into a signed ZIP."""
    audit_bytes = json.dumps(audit_payload, indent=2, sort_keys=True).encode("utf-8")
    md_text = (
        f"# {title}\n\n"
        f"- **Product**: `{product_slug}`\n"
        f"- **Verdict**: `{verdict}`\n"
        f"- **Source Run Receipt SHA-256**: `{receipt_sha256}`\n\n"
        f"> **Truth-in-Evidence Charter**: {charter_note}\n"
    ).encode("utf-8")

    files = {
        "report.pdf": pdf_bytes,
        "audit_result.json": audit_bytes,
        "EXECUTIVE_SUMMARY.md": md_text,
    }
    manifest = {
        "schema": "neuroforge.signed_dossier_manifest.v1",
        "product": product_slug,
        "verdict": verdict,
        "source_receipt_sha256": receipt_sha256,
        "files_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }
    manifest["manifest_sha256"] = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
        zf.writestr("MANIFEST_SHA256.json", json.dumps(manifest, indent=2).encode("utf-8"))
    return out.getvalue()
