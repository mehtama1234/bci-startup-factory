"""Shared Bring-Your-Own-File (BYOF) extraction, validation, and pure-Python CI fallbacks."""
from __future__ import annotations

import base64
import binascii
import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

MAX_BYOF_FILE_BYTES = 2 * 1024 * 1024  # 2,097,152 bytes

IUPAC_PROTEIN_AA = frozenset("ACDEFGHIKLMNPQRSTVWY")
IUPAC_RNA_BASES = frozenset("ACGU")

_GENERIC_TRANSPORT_MIMES = frozenset(
    {
        "",
        "application/json",
        "multipart/form-data",
        "application/octet-stream",
        "text/plain",
    }
)

_MIME_TO_EXT = {
    "text/csv": ".csv",
    "application/csv": ".csv",
    "chemical/x-fasta": ".fasta",
    "application/fasta": ".fasta",
    "text/x-fasta": ".fasta",
    "application/json": ".json",
}

_EXT_TO_ALLOWED_MIMES = {
    ".csv": {"text/csv", "application/csv", "text/plain", "application/octet-stream"},
    ".fasta": {"chemical/x-fasta", "application/fasta", "text/x-fasta", "text/plain", "application/octet-stream"},
    ".fa": {"chemical/x-fasta", "application/fasta", "text/x-fasta", "text/plain", "application/octet-stream"},
    ".rna": {"chemical/x-fasta", "application/fasta", "text/x-fasta", "text/plain", "application/octet-stream"},
    ".txt": {"text/plain", "chemical/x-fasta", "application/fasta", "application/octet-stream"},
    ".json": {"application/json", "text/json", "text/plain", "application/octet-stream"},
}


class ByofValidationError(ValueError):
    """Structured HTTP 400 validation error with plain-English detail and guidance."""

    def __init__(
        self,
        error: str,
        detail: str,
        guidance: str,
        *,
        status_code: int = 400,
    ) -> None:
        super().__init__(detail)
        self.status_code = int(status_code)
        self.error = str(error)
        self.detail = str(detail)
        self.guidance = str(guidance)

    def to_response(self) -> Tuple[int, Dict[str, Any]]:
        return self.status_code, {
            "error": self.error,
            "detail": self.detail,
            "guidance": self.guidance,
        }


def parse_finite_float(
    raw: Any,
    field_name: str,
    *,
    default: Optional[float] = None,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
    strictly_positive: bool = False,
) -> float:
    """Parse a finite float, rejecting booleans, NaN, Inf, and out-of-range values."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if default is not None:
            return float(default)
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' is required and must be a finite number.",
            f"Provide a valid finite number for '{field_name}'.",
        )
    if isinstance(raw, bool):
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be numeric, not a boolean.",
            f"Replace true/false in '{field_name}' with a finite number.",
        )
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be numeric (got {raw!r}).",
            f"Provide a valid finite number for '{field_name}'.",
        ) from exc
    if not math.isfinite(val):
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be a finite number (NaN and Inf are rejected).",
            f"Replace NaN/Inf in '{field_name}' with a finite numeric value.",
        )
    if strictly_positive and val <= 0.0:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be strictly greater than 0 (got {val}).",
            f"Use a positive value (> 0) for '{field_name}'.",
        )
    if min_value is not None and val < min_value:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be >= {min_value} (got {val}).",
            f"Increase '{field_name}' to at least {min_value}.",
        )
    if max_value is not None and val > max_value:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be <= {max_value} (got {val}).",
            f"Reduce '{field_name}' to at most {max_value}.",
        )
    return val


def parse_finite_int(
    raw: Any,
    field_name: str,
    *,
    default: Optional[int] = None,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
) -> int:
    """Parse a finite integer, rejecting booleans, NaN, Inf, and non-integer floats."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if default is not None:
            return int(default)
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' is required and must be a whole integer.",
            f"Provide a finite integer for '{field_name}'.",
        )
    if isinstance(raw, bool):
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be an integer, not a boolean.",
            f"Replace true/false in '{field_name}' with an integer.",
        )
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ByofValidationError(
                "invalid_numeric_input",
                f"Field '{field_name}' must be a whole integer (got {raw!r}).",
                f"Provide a finite whole integer for '{field_name}'.",
            )
        val = int(raw)
    else:
        txt = str(raw).strip()
        try:
            fval = float(txt)
        except ValueError as exc:
            raise ByofValidationError(
                "invalid_numeric_input",
                f"Field '{field_name}' must be a finite integer (got {raw!r}).",
                f"Provide a whole integer for '{field_name}'.",
            ) from exc
        if not math.isfinite(fval) or not fval.is_integer():
            raise ByofValidationError(
                "invalid_numeric_input",
                f"Field '{field_name}' must be a whole integer (got {raw!r}).",
                f"Provide a whole integer without decimals for '{field_name}'.",
            )
        val = int(fval)

    if min_value is not None and val < min_value:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be >= {min_value} (got {val}).",
            f"Set '{field_name}' to at least {min_value}.",
        )
    if max_value is not None and val > max_value:
        raise ByofValidationError(
            "invalid_numeric_input",
            f"Field '{field_name}' must be <= {max_value} (got {val}).",
            f"Set '{field_name}' to at most {max_value}.",
        )
    return val


def _extract_boundary(content_type_header: str) -> Optional[bytes]:
    match = re.search(r'boundary\s*=\s*(?:"([^"]+)"|([^;\s]+))', content_type_header, flags=re.IGNORECASE)
    if not match:
        return None
    boundary_str = (match.group(1) or match.group(2) or "").strip()
    if not boundary_str:
        return None
    return boundary_str.encode("latin-1", errors="ignore")


def _parse_content_disposition(header_val: str) -> Tuple[Optional[str], Optional[str]]:
    name_m = re.search(r'\bname\s*=\s*"([^"]*)"', header_val, flags=re.IGNORECASE)
    if not name_m:
        name_m = re.search(r'\bname\s*=\s*([^;\s]+)', header_val, flags=re.IGNORECASE)
    fname_m = re.search(r'\bfilename\s*=\s*"([^"]*)"', header_val, flags=re.IGNORECASE)
    if not fname_m:
        fname_m = re.search(r'\bfilename\s*=\s*([^;\s]+)', header_val, flags=re.IGNORECASE)
    field_name = name_m.group(1).strip() if name_m else None
    filename = Path(fname_m.group(1).strip()).name if fname_m and fname_m.group(1).strip() else None
    return field_name, filename


def _parse_multipart_form_data(
    raw_body: bytes,
    content_type_header: str,
) -> Tuple[bytes, str, str, Dict[str, Any]]:
    boundary = _extract_boundary(content_type_header)
    if not boundary:
        raise ByofValidationError(
            "malformed_multipart",
            "Multipart form upload is missing a boundary parameter.",
            "Upload using standard multipart/form-data with a 'file' field or JSON {\"filename\", \"content\"}.",
        )
    delimiter = b"--" + boundary
    if delimiter not in raw_body:
        raise ByofValidationError(
            "malformed_multipart",
            "Multipart form upload does not contain the declared boundary.",
            "Send a valid multipart/form-data payload or use application/json.",
        )

    chunks = raw_body.split(delimiter)
    file_bytes: Optional[bytes] = None
    file_name: str = ""
    file_ctype: str = ""
    extra_params: Dict[str, Any] = {}

    for chunk in chunks[1:]:
        if chunk.startswith(b"--"):
            break
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        elif chunk.startswith(b"\n"):
            chunk = chunk[1:]
        if chunk.endswith(b"\r\n"):
            chunk = chunk[:-2]
        elif chunk.endswith(b"\n"):
            chunk = chunk[:-1]
        if not chunk:
            continue

        sep_idx = chunk.find(b"\r\n\r\n")
        sep_len = 4
        if sep_idx == -1:
            sep_idx = chunk.find(b"\n\n")
            sep_len = 2
        if sep_idx == -1:
            continue

        hdr_bytes = chunk[:sep_idx]
        part_body = chunk[sep_idx + sep_len :]
        part_headers: Dict[str, str] = {}
        for line in hdr_bytes.decode("latin-1", errors="replace").splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                part_headers[k.strip().lower()] = v.strip()

        disp = part_headers.get("content-disposition", "")
        field_name, filename = _parse_content_disposition(disp)
        part_ctype = part_headers.get("content-type", "").split(";", 1)[0].strip().lower()

        is_file_field = (field_name == "file") or (filename is not None and file_bytes is None)
        if is_file_field and (file_bytes is None or field_name == "file"):
            file_bytes = part_body
            file_name = filename or file_name
            file_ctype = part_ctype
        elif field_name:
            try:
                extra_params[field_name] = part_body.decode("utf-8").strip()
            except UnicodeDecodeError:
                pass

    if file_bytes is None:
        raise ByofValidationError(
            "empty_file",
            "No 'file' field was found in the multipart upload.",
            "Attach a non-empty file under the 'file' form field.",
        )
    return file_bytes, file_name, file_ctype, extra_params


def extract_byof_upload(
    body: Optional[Dict[str, Any]],
    query: Optional[Dict[str, List[str]]] = None,
    *,
    raw_body: Optional[bytes] = None,
    headers: Optional[Mapping[str, str]] = None,
    allowed_extensions: Iterable[str] = (".csv", ".json", ".fasta", ".fa", ".txt"),
    allowed_mime_types: Optional[Iterable[str]] = None,
    default_extension: Optional[str] = None,
) -> Dict[str, Any]:
    """Normalize JSON, multipart/form-data, or raw text uploads and enforce size/type/encoding checks."""
    norm_hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    q = query or {}
    raw_ctype_hdr = norm_hdrs.get("content-type", "")
    ctype_base = raw_ctype_hdr.split(";", 1)[0].strip().lower()
    x_filename = norm_hdrs.get("x-filename", "").strip()
    q_filename = (q.get("filename") or [""])[0].strip()

    allowed_exts = {
        (e.lower() if e.startswith(".") else f".{e.lower()}")
        for e in allowed_extensions
    }
    extra_allowed_mimes = {m.lower().strip() for m in (allowed_mime_types or ())}

    transport_mode = "json"
    filename = ""
    content_type = ""
    raw_bytes = b""
    extra_params: Dict[str, Any] = {}

    if ctype_base == "multipart/form-data":
        transport_mode = "multipart"
        if not raw_body:
            raise ByofValidationError(
                "empty_file",
                "Multipart upload body is empty.",
                "Select a non-empty file and upload again.",
            )
        raw_bytes, mp_filename, mp_ctype, extra_params = _parse_multipart_form_data(raw_body, raw_ctype_hdr)
        filename = mp_filename or x_filename or q_filename
        content_type = mp_ctype
    elif raw_body is not None and len(raw_body) > 0 and ctype_base not in ("application/json",) and not ctype_base.endswith("+json"):
        transport_mode = "raw"
        raw_bytes = raw_body
        filename = x_filename or q_filename
        content_type = ctype_base
    else:
        transport_mode = "json"
        body_dict = body if isinstance(body, dict) else {}
        if not body_dict and raw_body:
            # Direct JSON upload fallback when raw_body was provided without pre-parsed dict
            try:
                parsed = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ByofValidationError(
                    "malformed_json",
                    f"Could not parse JSON upload body: {exc}.",
                    "Send a valid JSON object with 'filename' and 'content' fields.",
                ) from exc
            if not isinstance(parsed, dict):
                raise ByofValidationError(
                    "invalid_json_body",
                    "JSON upload body must be a JSON object.",
                    "Wrap your payload in a JSON object {...}.",
                )
            body_dict = parsed

        filename = str(body_dict.get("filename") or body_dict.get("name") or x_filename or q_filename or "").strip()
        if filename:
            filename = Path(filename).name
        content_type = str(body_dict.get("content_type") or "").split(";", 1)[0].strip().lower()
        meta_keys = {"filename", "name", "content", "content_base64", "content_type"}
        extra_params = {k: v for k, v in body_dict.items() if k not in meta_keys}

        if body_dict.get("content_base64") is not None:
            b64_val = body_dict.get("content_base64")
            if not isinstance(b64_val, str):
                raise ByofValidationError(
                    "invalid_encoding",
                    "'content_base64' must be a base64-encoded string.",
                    "Encode the file bytes as a base64 string or pass UTF-8 text in 'content'.",
                )
            cleaned_b64 = re.sub(r"\s+", "", b64_val)
            if not cleaned_b64:
                raise ByofValidationError(
                    "empty_file",
                    "The uploaded file content (content_base64) is empty.",
                    "Provide non-empty file content and try again.",
                )
            try:
                raw_bytes = base64.b64decode(cleaned_b64, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ByofValidationError(
                    "invalid_encoding",
                    "The base64 payload in 'content_base64' is malformed.",
                    "Provide valid base64-encoded UTF-8 data or send plain text in 'content'.",
                ) from exc
        elif "content" in body_dict and body_dict["content"] is not None:
            raw_content = body_dict["content"]
            if isinstance(raw_content, (dict, list)):
                raw_bytes = json.dumps(raw_content).encode("utf-8")
                if not filename and ".json" in allowed_exts:
                    filename = "upload.json"
            elif isinstance(raw_content, str):
                raw_bytes = raw_content.encode("utf-8")
            else:
                raise ByofValidationError(
                    "invalid_encoding",
                    "'content' must be a UTF-8 string.",
                    "Pass the file contents as a string in 'content'.",
                )
        elif extra_params and ".json" in allowed_exts and (not filename or Path(filename).suffix.lower() == ".json"):
            # Direct domain JSON payload (e.g. {"unit_a": ..., "range_a": ...})
            raw_bytes = json.dumps(body_dict).encode("utf-8")
            if not filename:
                filename = "upload.json"

    # 1. Empty check (0 bytes)
    if not raw_bytes:
        raise ByofValidationError(
            "empty_file",
            "The uploaded file is empty (0 bytes).",
            f"Provide a non-empty file using one of: {', '.join(sorted(allowed_exts))}.",
        )

    # 2. Strict 2 MB cap
    if len(raw_bytes) > MAX_BYOF_FILE_BYTES:
        raise ByofValidationError(
            "file_too_large",
            f"Uploaded file is {len(raw_bytes):,} bytes, which exceeds the 2 MB ({MAX_BYOF_FILE_BYTES:,} bytes) limit.",
            "Reduce the file size to 2 MB (2,097,152 bytes) or smaller and upload again.",
        )

    # 3. Allow-list extension & MIME check
    ext = Path(filename).suffix.lower() if filename else ""
    allowed_label = ", ".join(sorted(allowed_exts))
    if ext:
        if ext not in allowed_exts:
            raise ByofValidationError(
                "unsupported_file_type",
                f"File extension '{ext}' is not supported by this workbench.",
                f"Upload a supported file type: {allowed_label}.",
            )
        if content_type and content_type not in _GENERIC_TRANSPORT_MIMES:
            ext_mimes = _EXT_TO_ALLOWED_MIMES.get(ext, set()) | extra_allowed_mimes
            if content_type not in ext_mimes:
                raise ByofValidationError(
                    "unsupported_file_type",
                    f"MIME type '{content_type}' does not match supported formats for this workbench.",
                    f"Upload a plain UTF-8 file with one of these extensions: {allowed_label}.",
                )
    else:
        inferred_ext = _MIME_TO_EXT.get(content_type, "")
        if content_type and content_type not in _GENERIC_TRANSPORT_MIMES and not inferred_ext:
            if content_type not in extra_allowed_mimes:
                raise ByofValidationError(
                    "unsupported_file_type",
                    f"Content type '{content_type}' is not supported by this workbench.",
                    f"Upload one of the supported file types: {allowed_label}.",
                )
        if inferred_ext:
            if inferred_ext not in allowed_exts:
                raise ByofValidationError(
                    "unsupported_file_type",
                    f"Uploaded content type '{content_type}' ({inferred_ext}) is not supported by this workbench.",
                    f"Upload one of the supported file types: {allowed_label}.",
                )
            ext = inferred_ext
        elif content_type == "text/plain":
            if default_extension and default_extension in allowed_exts:
                ext = default_extension
            elif ".txt" in allowed_exts:
                ext = ".txt"
            else:
                raise ByofValidationError(
                    "unsupported_file_type",
                    "Plain text upload without a filename is not supported unless a supported extension is named.",
                    f"Include X-Filename or ?filename= with one of: {allowed_label}.",
                )
        elif default_extension and default_extension in allowed_exts:
            ext = default_extension
        else:
            raise ByofValidationError(
                "unsupported_file_type",
                "Could not determine uploaded file type (missing filename extension).",
                f"Specify a filename ending in one of: {allowed_label}.",
            )

    if not filename:
        filename = f"upload{ext}"

    # 4. NUL byte & UTF-8 check
    if b"\x00" in raw_bytes:
        raise ByofValidationError(
            "invalid_encoding",
            "Uploaded file contains binary NUL (\\x00) bytes and is not valid plain text.",
            "Export or save the file as plain UTF-8 text without binary NUL bytes.",
        )
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ByofValidationError(
            "invalid_encoding",
            f"Uploaded file is not valid UTF-8 text ({exc.reason}).",
            "Save the file using UTF-8 character encoding and upload again.",
        ) from exc

    if text.startswith("\ufeff"):
        text = text.lstrip("\ufeff")

    # 5. Empty-after-strip check
    if not text.strip():
        raise ByofValidationError(
            "empty_file",
            "Uploaded file contains only whitespace and no data.",
            "Add data rows, sequence bases, or a valid JSON object and upload again.",
        )

    return {
        "filename": filename,
        "extension": ext,
        "content_type": content_type or "text/plain",
        "raw_bytes": raw_bytes,
        "text": text,
        "size_bytes": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "extra_params": extra_params,
        "transport_mode": transport_mode,
    }


def parse_json_object(text: str, *, context_label: str = "uploaded JSON file") -> Dict[str, Any]:
    """Strictly parse a UTF-8 JSON object, rejecting non-objects and NaN/Infinity literals."""

    def _reject_non_finite(const: str) -> Any:
        raise ValueError(f"Non-finite JSON constant '{const}' is not allowed.")

    try:
        parsed = json.loads(text, parse_constant=_reject_non_finite)
    except ValueError as exc:
        raise ByofValidationError(
            "malformed_json",
            f"Malformed JSON in {context_label}: {exc}.",
            "Fix JSON syntax errors, remove NaN/Infinity tokens, and ensure the root value is a JSON object {...}.",
        ) from exc
    if not isinstance(parsed, dict):
        raise ByofValidationError(
            "malformed_json",
            f"The {context_label} must contain a JSON object {{...}}, not a list or scalar.",
            "Wrap the uploaded payload in a JSON object {...}.",
        )
    return parsed


def parse_fasta_sequences(
    text: str,
    *,
    require_header: bool = False,
    alphabet: frozenset[str] = IUPAC_PROTEIN_AA,
    alphabet_name: str = "IUPAC 20 amino acids (ACDEFGHIKLMNPQRSTVWY)",
    min_len: int = 8,
    max_len: int = 10000,
    normalize_t_to_u: bool = False,
) -> List[Dict[str, str]]:
    """Parse FASTA or plain sequence text and validate alphabet and length strictly."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ByofValidationError(
            "empty_file",
            "Sequence file is empty.",
            "Provide at least one sequence.",
        )

    has_headers = any(ln.startswith(">") for ln in lines)
    if require_header and not has_headers:
        raise ByofValidationError(
            "malformed_fasta",
            "FASTA file is missing a '>' header line.",
            "Start the file with a header line such as '>target_1' followed by the sequence on the next line.",
        )

    records: List[Dict[str, str]] = []
    if has_headers:
        cur_header: Optional[str] = None
        cur_parts: List[str] = []
        for idx, ln in enumerate(lines, start=1):
            if ln.startswith(">"):
                if cur_header is not None:
                    seq_str = re.sub(r"\s+", "", "".join(cur_parts)).upper()
                    if not seq_str:
                        raise ByofValidationError(
                            "malformed_fasta",
                            f"FASTA record '>{cur_header}' has no sequence characters.",
                            "Provide a non-empty sequence below every '>' header line.",
                        )
                    records.append({"header": cur_header, "sequence": seq_str})
                cur_header = ln[1:].strip() or f"sequence_{len(records) + 1}"
                cur_parts = []
            else:
                if cur_header is None:
                    raise ByofValidationError(
                        "malformed_fasta",
                        f"Line {idx} appears before any '>' FASTA header.",
                        "Begin the FASTA file with a '>' header line before listing sequence residues.",
                    )
                cur_parts.append(ln)
        if cur_header is not None:
            seq_str = re.sub(r"\s+", "", "".join(cur_parts)).upper()
            if not seq_str:
                raise ByofValidationError(
                    "malformed_fasta",
                    f"FASTA record '>{cur_header}' has no sequence characters.",
                    "Provide a non-empty sequence below every '>' header line.",
                )
            records.append({"header": cur_header, "sequence": seq_str})
    else:
        joined = re.sub(r"\s+", "", "".join(lines)).upper()
        records.append({"header": "uploaded_sequence", "sequence": joined})

    validated: List[Dict[str, str]] = []
    for rec in records:
        seq = rec["sequence"]
        if normalize_t_to_u:
            seq = seq.replace("T", "U")
        bad = sorted(set(seq) - alphabet)
        if bad:
            raise ByofValidationError(
                "invalid_sequence",
                f"Sequence '{rec['header']}' contains unsupported character(s): {', '.join(bad)}.",
                f"Use only {alphabet_name}.",
            )
        if len(seq) < min_len or len(seq) > max_len:
            raise ByofValidationError(
                "invalid_sequence",
                f"Sequence '{rec['header']}' length {len(seq)} is outside the allowed range ({min_len}..{max_len}).",
                f"Provide a sequence between {min_len} and {max_len} characters long.",
            )
        validated.append({"header": rec["header"], "sequence": seq})

    return validated


def parse_csv_rows(text: str, *, min_rows: int = 1) -> Tuple[List[str], List[Dict[str, str]]]:
    """Parse CSV text with header normalization and strict column-count validation."""
    cleaned = text.strip()
    if not cleaned:
        raise ByofValidationError(
            "empty_file",
            "CSV file is empty.",
            "Upload a CSV file with a header row and at least one data row.",
        )
    try:
        rows = list(csv.reader(io.StringIO(cleaned)))
    except csv.Error as exc:
        raise ByofValidationError(
            "malformed_csv",
            f"Could not parse CSV syntax: {exc}.",
            "Check quotes and comma delimiters, then upload a standard UTF-8 CSV file.",
        ) from exc

    non_empty_rows = [r for r in rows if any(cell.strip() for cell in r)]
    if not non_empty_rows:
        raise ByofValidationError(
            "empty_file",
            "CSV file contains no non-empty rows.",
            "Add a header row and at least one data row.",
        )

    raw_header = [c.strip().lower() for c in non_empty_rows[0]]
    if len(raw_header) < 2 or any(not col for col in raw_header):
        raise ByofValidationError(
            "malformed_csv",
            "CSV header row is missing column names or has fewer than 2 columns.",
            "Include a comma-separated header row with non-empty column names.",
        )
    if len(set(raw_header)) != len(raw_header):
        raise ByofValidationError(
            "malformed_csv",
            f"CSV header contains duplicate column names: {raw_header}.",
            "Rename duplicate columns so each CSV column header is unique.",
        )

    data_rows: List[Dict[str, str]] = []
    for row_idx, cells in enumerate(non_empty_rows[1:], start=2):
        if len(cells) != len(raw_header):
            raise ByofValidationError(
                "malformed_csv",
                f"CSV row {row_idx} has {len(cells)} column(s), expected {len(raw_header)} ({', '.join(raw_header)}).",
                "Ensure every CSV row has the exact same number of comma-separated values as the header.",
            )
        data_rows.append({raw_header[i]: cells[i].strip() for i in range(len(raw_header))})

    if len(data_rows) < min_rows:
        raise ByofValidationError(
            "malformed_csv",
            f"CSV has {len(data_rows)} data row(s), but at least {min_rows} row(s) are required.",
            f"Add at least {min_rows} valid data row(s) below the CSV header.",
        )
    return raw_header, data_rows


def parse_spr_csv_rows(text: str) -> Tuple[List[float], List[float]]:
    """Parse an SPR sensorgram CSV (time_s, response_ru or 2 numeric columns with >= 6 finite rows)."""
    header, rows = parse_csv_rows(text, min_rows=6)
    time_col = next((c for c in ("time_s", "times_s", "time") if c in header), None)
    resp_col = next((c for c in ("response_ru", "responses_ru", "response") if c in header), None)
    if time_col is None or resp_col is None:
        if len(header) == 2:
            time_col, resp_col = header[0], header[1]
        else:
            raise ByofValidationError(
                "malformed_csv",
                f"SPR sensorgram CSV columns {header} do not include 'time_s' and 'response_ru'.",
                "Provide columns 'time_s,response_ru' (or 2 numeric columns) with at least 6 finite rows.",
            )

    times_s: List[float] = []
    responses_ru: List[float] = []
    for idx, row in enumerate(rows, start=2):
        t_val = parse_finite_float(row.get(time_col), f"row {idx} {time_col}", min_value=0.0)
        r_val = parse_finite_float(row.get(resp_col), f"row {idx} {resp_col}")
        times_s.append(t_val)
        responses_ru.append(r_val)
    return times_s, responses_ru


def validate_plate_csv_rows(text: str) -> List[Dict[str, Any]]:
    """Strictly validate every row of a 96-well plate CSV before calling Z'-factor QC."""
    header, rows = parse_csv_rows(text, min_rows=1)
    if "well_id" not in header or "measured_value" not in header:
        raise ByofValidationError(
            "malformed_csv",
            f"Plate CSV columns {header} must include 'well_id' and 'measured_value'.",
            "Include columns 'well_id,role,candidate_id,measured_value,unit' with finite numbers in 'measured_value'.",
        )
    parsed: List[Dict[str, Any]] = []
    for idx, row in enumerate(rows, start=2):
        wid = str(row.get("well_id") or "").strip().upper()
        if not wid:
            raise ByofValidationError(
                "malformed_csv",
                f"Plate CSV row {idx} has an empty 'well_id'.",
                "Fill in a non-empty well identifier (for example A1, B2) on every row.",
            )
        try:
            val = parse_finite_float(row.get("measured_value"), f"row {idx} measured_value")
        except ByofValidationError as exc:
            raise ByofValidationError("malformed_csv", exc.detail, exc.guidance) from exc
        parsed.append(
            {
                "well_id": wid,
                "role": str(row.get("role") or "sample").strip().lower(),
                "candidate_id": str(row.get("candidate_id") or "UNKNOWN").strip() or "UNKNOWN",
                "raw_value": val,
                "unit": str(row.get("unit") or "").strip(),
            }
        )
    return parsed


def _mean_std(vals: Sequence[float]) -> Tuple[float, float]:
    n = len(vals)
    if n == 0:
        return 0.0, 0.0
    mu = sum(vals) / float(n)
    if n < 2:
        return mu, 0.0
    var = sum((x - mu) ** 2 for x in vals) / float(n)
    return mu, math.sqrt(var)


def evaluate_plate_csv_fallback(csv_text: str) -> Dict[str, Any]:
    """Deterministic pure-Python Zhang et al. (1999) Z'-factor plate QC fallback when sdl_registry is absent."""
    wells = validate_plate_csv_rows(csv_text)
    pos_vals: List[float] = []
    neg_vals: List[float] = []
    by_cand: Dict[str, List[float]] = {}

    for w in wells:
        role = w["role"]
        val = float(w["raw_value"])
        if "pos" in role:
            pos_vals.append(val)
        elif "neg" in role or "dmso" in role or "blank" in role:
            neg_vals.append(val)
        else:
            by_cand.setdefault(w["candidate_id"], []).append(val)

    if len(pos_vals) < 2 or len(neg_vals) < 2:
        qc: Dict[str, Any] = {
            "qc_evaluated": False,
            "qc_status": "CONTROLS_MISSING_QC_NOT_COMPUTED",
            "z_prime": None,
            "ssmd": None,
            "signal_to_background": None,
            "plain_summary": (
                "Control QC not evaluated: at least 2 positive control wells and 2 negative control wells "
                "are needed to compute Z'-factor."
            ),
            "engine": "pure_python_fallback",
        }
    else:
        mu_p, sd_p = _mean_std(pos_vals)
        mu_n, sd_n = _mean_std(neg_vals)
        diff = abs(mu_p - mu_n)
        if diff == 0.0:
            qc = {
                "qc_evaluated": True,
                "qc_status": "FAILED_ASSAY",
                "z_prime": -999.0,
                "ssmd": 0.0,
                "signal_to_background": 1.0,
                "plain_summary": "Assay failed QC: positive and negative controls have the exact same mean.",
                "engine": "pure_python_fallback",
            }
        else:
            z_prime = 1.0 - (3.0 * (sd_p + sd_n)) / diff
            denom_ssmd = math.sqrt(sd_p ** 2 + sd_n ** 2)
            ssmd = (diff / denom_ssmd) if denom_ssmd > 0 else float("inf")
            min_abs = min(abs(mu_p), abs(mu_n))
            s_b = (max(abs(mu_p), abs(mu_n)) / min_abs) if min_abs > 0 else None
            if z_prime >= 0.5:
                status = "EXCELLENT_ASSAY"
                plain = f"Controls passed cleanly (Z' = {z_prime:.3f} >= 0.50). Positive and negative controls are well separated."
            elif z_prime >= 0.0:
                status = "MARGINAL_ASSAY"
                plain = f"Marginal assay separation (Z' = {z_prime:.3f}, between 0 and 0.50). Repeat controls before trusting borderline hits."
            else:
                status = "FAILED_ASSAY"
                plain = f"Assay failed QC (Z' = {z_prime:.3f} < 0). Positive and negative controls overlap."
            qc = {
                "qc_evaluated": True,
                "qc_status": status,
                "z_prime": round(z_prime, 4),
                "ssmd": round(ssmd, 3) if math.isfinite(ssmd) else None,
                "signal_to_background": round(s_b, 2) if s_b is not None else None,
                "positive_control": {"n": len(pos_vals), "mean": round(mu_p, 4), "sd": round(sd_p, 4)},
                "negative_control": {"n": len(neg_vals), "mean": round(mu_n, 4), "sd": round(sd_n, 4)},
                "plain_summary": plain,
                "engine": "pure_python_fallback",
            }

    candidates = []
    for cname, vals in by_cand.items():
        mu, sd = _mean_std(vals)
        candidates.append(
            {
                "candidate_id": cname,
                "well_count": len(vals),
                "mean_value": round(mu, 4),
                "sd_value": round(sd, 4),
            }
        )
    candidates.sort(key=lambda c: c["mean_value"])

    return {
        "schema_version": "sdl.plate_qc.v92",
        "engine": "pure_python_fallback",
        "well_count": len(wells),
        "candidate_count": len(candidates),
        "candidates": candidates,
        "wells": wells,
        "qc": qc,
        "cannot_establish": [
            "Plate QC checks control separation on the uploaded CSV only; it does not verify physical instrument calibration or biological specificity.",
        ],
    }


def evaluate_plate_csv_with_fallback(bridge: Any, csv_text: str) -> Dict[str, Any]:
    """Validate plate CSV strictly row-by-row, then run bridge.evaluate_plate_csv with pure-Python CI fallback."""
    validate_plate_csv_rows(csv_text)
    try:
        return bridge.evaluate_plate_csv(csv_text)
    except ImportError:
        return evaluate_plate_csv_fallback(csv_text)


def fit_ic50_curve_fallback(csv_text: str) -> Dict[str, Any]:
    """Deterministic pure-Python log-linear / 4PL Hill IC50 fallback when scipy/sdl_registry is absent."""
    pts: List[Tuple[float, float]] = []
    for line in csv_text.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            continue
        try:
            x = float(parts[0])
            y = float(parts[1])
        except ValueError:
            continue
        if math.isfinite(x) and math.isfinite(y) and x > 0.0:
            pts.append((x, y))
    if len(pts) < 4:
        return {
            "ok": False,
            "engine": "pure_python_fallback",
            "error": "At least 4 valid positive-dose (conc_nm, response_pct) rows are required.",
        }
    pts.sort(key=lambda p: p[0])
    top = max(y for _, y in pts)
    bottom = min(y for _, y in pts)
    mid = (top + bottom) * 0.5
    ic50 = pts[len(pts) // 2][0]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if (y1 >= mid >= y2) or (y1 <= mid <= y2):
            if y2 != y1:
                frac = (mid - y1) / (y2 - y1)
                lx = math.log10(x1) + frac * (math.log10(x2) - math.log10(x1))
                ic50 = 10.0 ** lx
            else:
                ic50 = math.sqrt(x1 * x2)
            break

    # Estimate Hill slope via logit transform around interior points
    slopes: List[float] = []
    span = max(1e-6, top - bottom)
    for x, y in pts:
        frac = (y - bottom) / span
        if 0.05 < frac < 0.95 and x != ic50:
            denom = math.log10(x / ic50)
            if abs(denom) > 1e-6:
                slopes.append(abs(math.log10((1.0 - frac) / frac) / denom))
    hill = sum(slopes) / len(slopes) if slopes else 1.0
    hill = max(0.3, min(4.0, hill))

    preds = [bottom + (top - bottom) / (1.0 + (x / max(ic50, 1e-12)) ** hill) for x, _ in pts]
    y_mean = sum(y for _, y in pts) / len(pts)
    ss_tot = sum((y - y_mean) ** 2 for _, y in pts)
    ss_res = sum((y - yh) ** 2 for (_, y), yh in zip(pts, preds))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    r2 = max(0.0, min(1.0, r2))

    min_x, max_x = pts[0][0], pts[-1][0]
    lx0, lx1 = math.log10(min_x), math.log10(max_x)
    curve_points = []
    for idx in range(25):
        cx = 10.0 ** (lx0 + (lx1 - lx0) * (idx / 24.0))
        cy = bottom + (top - bottom) / (1.0 + (cx / max(ic50, 1e-12)) ** hill)
        curve_points.append({"x": round(cx, 4), "y": round(cy, 3)})

    return {
        "ok": True,
        "engine": "pure_python_fallback",
        "ic50_nm": round(ic50, 3),
        "hill_slope": round(hill, 3),
        "top": round(top, 3),
        "bottom": round(bottom, 3),
        "r_squared": round(r2, 4),
        "points": [{"x": x, "y": y} for x, y in pts],
        "curve_points": curve_points,
        "plain_summary": f"Pure-Python 4PL fallback estimated IC50 = {ic50:.2f} nM (Hill={hill:.2f}, R^2={r2:.3f}).",
    }
