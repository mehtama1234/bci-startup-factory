"""Semantic Trust Plane governance bridge for bci-startup-factory (NeuroForge OS).

Provides:
- ``init_domain_warehouse()`` seeding ``fact_fnirs_sessions`` for verified
  ``SemanticTrustEngine`` cohort queries against ``ossie/bci_fnirs_qc.yaml``.
- Zero-drift verification of ``okf/bci/fnirs_icc_qc.md`` <-> ``ossie/bci_fnirs_qc.yaml``.
- Fail-closed ``simulated -> measured`` epistemic promotion gate.
- Offline-verifiable deal-room provenance bundles using ``Ed25519KeyPair`` and
  ``CosignAttestor(mode="simulator")`` (plus optional ``TEEAttestor(mode="simulator")``).
- Zero PyPI runtime dependencies (pure Python stdlib + local ``semantic-trust-plane/src``).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from packages.kernel.ledger import AuditLedger
from packages.kernel.semantic_bridge import (
    DealRoomProvenancePackager,
    KernelSemanticBridge,
    SemanticAttestationResult,
    promote_simulated_to_measured,
    stp_resolver,
)

BCI_REPO_ROOT = Path(__file__).resolve().parents[2]
BCI_CONCEPT_ID = "concept.bci_fnirs_icc_reliability"
BCI_OKF_REL_PATH = Path("okf/bci/fnirs_icc_qc.md")
BCI_OSSIE_REL_PATH = Path("ossie/bci_fnirs_qc.yaml")


def init_domain_warehouse(
    db_path: str | Path = ":memory:",
    *,
    org_id: str = "neuroforge-bci",
) -> sqlite3.Connection:
    """Create and seed ``fact_fnirs_sessions`` matching ``ossie/bci_fnirs_qc.yaml``."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_fnirs_sessions (
            session_id TEXT PRIMARY KEY,
            org_id TEXT NOT NULL,
            headset_rev TEXT NOT NULL,
            snirf_qc_pass INTEGER NOT NULL,
            icc_2_1 REAL NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    seed_rows = [
        ("fnirs-sess-001", org_id, "neuroforge-td-v2", 1, 0.9420, now_iso),
        ("fnirs-sess-002", org_id, "neuroforge-td-v2", 1, 0.9580, now_iso),
        ("fnirs-sess-003", org_id, "neuroforge-td-v1", 1, 0.9160, now_iso),
        ("fnirs-sess-004", org_id, "neuroforge-td-v1", 0, 0.4100, now_iso),
        ("fnirs-sess-other-001", "partner-clinical-org", "neuroforge-td-v2", 1, 0.9310, now_iso),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO fact_fnirs_sessions
            (session_id, org_id, headset_rev, snirf_qc_pass, icc_2_1, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        seed_rows,
    )
    conn.commit()
    return conn


def verify_bci_okf_pack(
    repo_root: Optional[Path] = None,
    *,
    audit_ledger: Optional[AuditLedger] = None,
    stp_src_dir: Optional[Path] = None,
) -> SemanticAttestationResult:
    """Verify ``okf/bci/fnirs_icc_qc.md`` <-> ``ossie/bci_fnirs_qc.yaml`` zero drift."""
    root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
    stp = stp_resolver(stp_src_dir)
    bridge = KernelSemanticBridge(root, ledger=audit_ledger)
    local_res = bridge.verify_okf_file(root / BCI_OKF_REL_PATH, tenant_id="bci-factory", actor="bci-semantic-governance")

    catalog = stp["load_okf_catalog"](root)
    if BCI_CONCEPT_ID not in catalog:
        raise KeyError(f"Missing OKF concept '{BCI_CONCEPT_ID}' in {root / 'okf'}.")
    att_check, _ = stp["verify_attestation"](catalog[BCI_CONCEPT_ID], root)
    if local_res.verified and not att_check.verified:
        return SemanticAttestationResult(
            concept_id=local_res.concept_id,
            domain=local_res.domain,
            ossie_model=local_res.ossie_model,
            expected_sha256=local_res.expected_sha256,
            actual_sha256=att_check.actual_sha256,
            epistemic_class=local_res.epistemic_class,
            execution_boundary=local_res.execution_boundary,
            verified=False,
            reason=att_check.reason,
            ledger_entry_hash=local_res.ledger_entry_hash,
        )
    return local_res


def query_bci_fnirs_qc(
    *,
    org_id: str = "neuroforge-bci",
    role: str = "bci_scientist",
    user_id: str = "bci-lead",
    group_by: Tuple[str, ...] = (),
    filters: Optional[Dict[str, str]] = None,
    requested_fields: Tuple[str, ...] = (),
    requested_epistemic_label: Optional[str] = None,
    allow_cross_org: bool = False,
    repo_root: Optional[Path] = None,
    warehouse_conn: Optional[sqlite3.Connection] = None,
    receipt_ledger: Any = None,
    stp_src_dir: Optional[Path] = None,
) -> Any:
    """Execute an attested ``SemanticTrustEngine`` query against seeded ``fact_fnirs_sessions``."""
    root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
    stp = stp_resolver(stp_src_dir)
    owned_conn = warehouse_conn is None
    conn = warehouse_conn if warehouse_conn is not None else init_domain_warehouse(org_id=org_id)
    try:
        ledger = receipt_ledger if receipt_ledger is not None else stp["ReceiptLedger"]()
        engine = stp["SemanticTrustEngine"](root, conn, ledger=ledger)
        principal = stp["Principal"](
            user_id=user_id,
            role=role,
            org_id=org_id,
            allow_cross_org=allow_cross_org,
        )
        request = stp["QueryRequest"](
            principal=principal,
            concept_id=BCI_CONCEPT_ID,
            group_by=tuple(group_by),
            filters=dict(filters or {}),
            requested_fields=tuple(requested_fields),
            requested_epistemic_label=requested_epistemic_label,
        )
        return engine.execute(request)
    finally:
        if owned_conn:
            conn.close()


def promote_bci_simulated_to_measured(
    *,
    evidence_receipt: Any,
    physical_proof_verified: bool,
    principal: Any = None,
    repo_root: Optional[Path] = None,
    audit_ledger: Optional[AuditLedger] = None,
    stp_src_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Fail-closed ``simulated -> measured`` epistemic promotion gate for NeuroForge BCI."""
    root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
    return promote_simulated_to_measured(
        concept_id=BCI_CONCEPT_ID,
        okf_path=root / BCI_OKF_REL_PATH,
        evidence_receipt=evidence_receipt,
        physical_proof_verified=physical_proof_verified,
        principal=principal,
        repo_root=root,
        audit_ledger=audit_ledger,
        stp_src_dir=stp_src_dir,
    )


def build_bci_deal_room_bundle(
    *,
    venture_slug: str = "neuroforge-fnirs",
    artifacts: Optional[Dict[str, Any]] = None,
    org_id: str = "neuroforge-bci",
    role: str = "bci_scientist",
    user_id: str = "bci-lead",
    include_tee: bool = False,
    signer_key: Any = None,
    cosign_attestor: Any = None,
    tee_attestor: Any = None,
    repo_root: Optional[Path] = None,
    dest_path: Optional[Path] = None,
    stp_src_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Emit an offline-verifiable deal-room provenance bundle for BCI ventures."""
    root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
    stp = stp_resolver(stp_src_dir)
    receipt_ledger = stp["ReceiptLedger"]()
    conn = init_domain_warehouse(org_id=org_id)
    try:
        decision = query_bci_fnirs_qc(
            org_id=org_id,
            role=role,
            user_id=user_id,
            group_by=("headset_rev",),
            repo_root=root,
            warehouse_conn=conn,
            receipt_ledger=receipt_ledger,
            stp_src_dir=stp_src_dir,
        )
    finally:
        conn.close()

    if decision.status != "VERIFIED" or not decision.attestation_verified:
        raise PermissionError(
            f"Cannot build BCI deal-room bundle: query status={decision.status} ({decision.abstention_or_denial_reason})"
        )

    bundle_artifacts = dict(artifacts or {})
    bundle_artifacts.setdefault(
        "fnirs_qc_summary",
        {
            "concept_id": BCI_CONCEPT_ID,
            "epistemic_class": "simulated",
            "eligible_for_measured": False,
            "rows": decision.rows,
            "read_receipt_hash": decision.receipt_hash,
        },
    )

    packager = DealRoomProvenancePackager(root, stp_src_dir=stp_src_dir)
    bundle = packager.build_deal_room_provenance_bundle(
        venture_slug=venture_slug,
        artifacts=bundle_artifacts,
        okf_paths=[root / BCI_OKF_REL_PATH],
        signer_key=signer_key,
        cosign_attestor=cosign_attestor,
        tee_attestor=tee_attestor,
        include_tee=include_tee,
        receipt_ledger=receipt_ledger,
        dest_path=dest_path,
    )
    bundle["read_receipt_hash"] = decision.receipt_hash
    bundle["epistemic_class"] = "simulated"
    bundle["eligible_for_measured"] = False
    return bundle


def verify_bci_deal_room_bundle(
    bundle: Dict[str, Any],
    *,
    require_provenance: bool = True,
    repo_root: Optional[Path] = None,
    stp_src_dir: Optional[Path] = None,
) -> Tuple[bool, str]:
    """Verify a BCI deal-room provenance bundle 100% offline."""
    root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
    packager = DealRoomProvenancePackager(root, stp_src_dir=stp_src_dir)
    return packager.verify_deal_room_provenance_bundle(bundle, require_provenance=require_provenance)


class BCISemanticGovernance:
    """Object-oriented facade for BCI OKF verification, warehouse queries, epistemic gates, and deal-room bundles."""

    def __init__(
        self,
        repo_root: Optional[Path] = None,
        *,
        audit_ledger: Optional[AuditLedger] = None,
        stp_src_dir: Optional[Path] = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else BCI_REPO_ROOT
        self.audit_ledger = audit_ledger if audit_ledger is not None else AuditLedger(":memory:")
        self.stp_src_dir = stp_src_dir

    def verify_okf_pack(self) -> SemanticAttestationResult:
        return verify_bci_okf_pack(
            self.repo_root,
            audit_ledger=self.audit_ledger,
            stp_src_dir=self.stp_src_dir,
        )

    def init_domain_warehouse(self, *, org_id: str = "neuroforge-bci") -> sqlite3.Connection:
        return init_domain_warehouse(org_id=org_id)

    def query_fnirs_qc(self, **kwargs: Any) -> Any:
        return query_bci_fnirs_qc(repo_root=self.repo_root, stp_src_dir=self.stp_src_dir, **kwargs)

    def promote_simulated_to_measured(
        self,
        *,
        evidence_receipt: Any,
        physical_proof_verified: bool,
        principal: Any = None,
    ) -> Dict[str, Any]:
        return promote_bci_simulated_to_measured(
            evidence_receipt=evidence_receipt,
            physical_proof_verified=physical_proof_verified,
            principal=principal,
            repo_root=self.repo_root,
            audit_ledger=self.audit_ledger,
            stp_src_dir=self.stp_src_dir,
        )

    def build_deal_room_bundle(self, **kwargs: Any) -> Dict[str, Any]:
        return build_bci_deal_room_bundle(repo_root=self.repo_root, stp_src_dir=self.stp_src_dir, **kwargs)

    def verify_deal_room_bundle(self, bundle: Dict[str, Any], *, require_provenance: bool = True) -> Tuple[bool, str]:
        return verify_bci_deal_room_bundle(
            bundle,
            require_provenance=require_provenance,
            repo_root=self.repo_root,
            stp_src_dir=self.stp_src_dir,
        )


__all__ = [
    "BCI_REPO_ROOT",
    "BCI_CONCEPT_ID",
    "BCI_OKF_REL_PATH",
    "BCI_OSSIE_REL_PATH",
    "init_domain_warehouse",
    "verify_bci_okf_pack",
    "query_bci_fnirs_qc",
    "promote_bci_simulated_to_measured",
    "build_bci_deal_room_bundle",
    "verify_bci_deal_room_bundle",
    "BCISemanticGovernance",
]
