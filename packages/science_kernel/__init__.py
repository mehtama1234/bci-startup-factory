"""Shared Science Kernel Bridge wrapping SDL-OS v96.0, RDKit, SciPy, AgentGate & RO-Crate reports."""

from .bridge import ScienceKernelBridge, resolve_ai_for_sciences_root
from .calculators import (
    analyze_smiles_rdkit,
    evaluate_plate_csv,
    evaluate_plate_zprime,
    fit_ic50_curve,
)
from .jobs import AsyncScienceJobRunner, GpuRunnerClient
from .reports import (
    build_rocrate_zip,
    create_session_packet,
    render_archival_report_html,
    run_one_byte_tamper_check,
    verify_rocrate_bytes_offline,
)
from .signing import (
    SigningKeyConfig,
    generate_ed25519_keypair,
    load_signing_key,
    sign_manifest_payload,
    verify_manifest_signature,
)

__all__ = [
    "ScienceKernelBridge",
    "resolve_ai_for_sciences_root",
    "analyze_smiles_rdkit",
    "fit_ic50_curve",
    "evaluate_plate_zprime",
    "evaluate_plate_csv",
    "create_session_packet",
    "render_archival_report_html",
    "build_rocrate_zip",
    "verify_rocrate_bytes_offline",
    "run_one_byte_tamper_check",
    "GpuRunnerClient",
    "AsyncScienceJobRunner",
    "SigningKeyConfig",
    "generate_ed25519_keypair",
    "load_signing_key",
    "sign_manifest_payload",
    "verify_manifest_signature",
]
