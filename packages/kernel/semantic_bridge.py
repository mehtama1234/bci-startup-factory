"""Semantic Trust Plane bridge for bci-startup-factory Layer 1 Kernel.

Synced with ``startup-factory/packages/kernel/semantic_bridge.py`` (zero PyPI
runtime dependencies; pure Python stdlib + dynamic sibling resolver for
``semantic-trust-plane/src``).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .ledger import AuditLedger

_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def canonical_sha256(path: Path) -> str:
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_simple_frontmatter(raw: str) -> Dict[str, str]:
    """Zero-dependency YAML frontmatter scalar parser for OKF Markdown headers."""
    text = raw.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise ValueError("OKF document missing opening YAML frontmatter '---'")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("OKF document missing closing YAML frontmatter '---'")
    meta: Dict[str, str] = {}
    for line in text[4:end].splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("-"):
            continue
        if ":" in stripped:
            k, _, v = stripped.partition(":")
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


@dataclass(frozen=True)
class SemanticAttestationResult:
    concept_id: str
    domain: str
    ossie_model: str
    expected_sha256: str
    actual_sha256: str
    epistemic_class: str
    execution_boundary: str
    verified: bool
    reason: str
    ledger_entry_hash: Optional[str] = None


class KernelSemanticBridge:
    """Fail-closed OKF <-> Ossie verifier bound to the factory AuditLedger."""

    def __init__(self, repo_root: Path, ledger: Optional[AuditLedger] = None) -> None:
        self.repo_root = repo_root.resolve()
        self.ledger = ledger or AuditLedger(":memory:")

    def verify_okf_file(
        self,
        okf_path: Path,
        *,
        tenant_id: str = "bci-factory-kernel",
        actor: str = "semantic-bridge",
        requested_epistemic_label: Optional[str] = None,
    ) -> SemanticAttestationResult:
        raw = okf_path.read_text(encoding="utf-8")
        meta = _parse_simple_frontmatter(raw)
        concept_id = meta["id"]
        domain = meta.get("domain", "bci")
        ossie_rel = meta["ossie_model"]
        expected = meta["attestation_sha256"].lower()
        epistemic_class = meta.get("epistemic_class", "simulated").lower()
        execution_boundary = meta.get("execution_boundary", meta.get("action_boundary", "read_only"))

        ossie_path = (self.repo_root / ossie_rel).resolve()
        if not ossie_path.exists():
            return self._record(
                SemanticAttestationResult(
                    concept_id=concept_id,
                    domain=domain,
                    ossie_model=ossie_rel,
                    expected_sha256=expected,
                    actual_sha256="",
                    epistemic_class=epistemic_class,
                    execution_boundary=execution_boundary,
                    verified=False,
                    reason=f"Attested Ossie model not found: {ossie_rel}",
                ),
                tenant_id=tenant_id,
                actor=actor,
            )

        actual = canonical_sha256(ossie_path)
        if actual != expected:
            return self._record(
                SemanticAttestationResult(
                    concept_id=concept_id,
                    domain=domain,
                    ossie_model=ossie_rel,
                    expected_sha256=expected,
                    actual_sha256=actual,
                    epistemic_class=epistemic_class,
                    execution_boundary=execution_boundary,
                    verified=False,
                    reason="DRIFT_BLOCKED: Ossie YAML SHA-256 does not match OKF attestation_sha256.",
                ),
                tenant_id=tenant_id,
                actor=actor,
            )

        if requested_epistemic_label and requested_epistemic_label.lower() == "measured" and epistemic_class != "measured":
            return self._record(
                SemanticAttestationResult(
                    concept_id=concept_id,
                    domain=domain,
                    ossie_model=ossie_rel,
                    expected_sha256=expected,
                    actual_sha256=actual,
                    epistemic_class=epistemic_class,
                    execution_boundary=execution_boundary,
                    verified=False,
                    reason=f"EPISTEMIC_DENIED: concept is '{epistemic_class}' and cannot be promoted as 'measured'.",
                ),
                tenant_id=tenant_id,
                actor=actor,
            )

        return self._record(
            SemanticAttestationResult(
                concept_id=concept_id,
                domain=domain,
                ossie_model=ossie_rel,
                expected_sha256=expected,
                actual_sha256=actual,
                epistemic_class=epistemic_class,
                execution_boundary=execution_boundary,
                verified=True,
                reason="SHA-256 attestation and epistemic boundary verified.",
            ),
            tenant_id=tenant_id,
            actor=actor,
        )

    def verify_directory(self, okf_dir: Path, tenant_id: str = "bci-factory-kernel") -> Tuple[bool, List[SemanticAttestationResult]]:
        results = [self.verify_okf_file(p, tenant_id=tenant_id) for p in sorted(okf_dir.rglob("*.md"))]
        return all(r.verified for r in results), results

    def _record(
        self,
        res: SemanticAttestationResult,
        *,
        tenant_id: str,
        actor: str,
    ) -> SemanticAttestationResult:
        entry = self.ledger.append(
            tenant_id=tenant_id,
            domain=res.domain,
            actor=actor,
            action="semantic_attestation_verified" if res.verified else "semantic_attestation_blocked",
            resource_id=res.concept_id,
            payload={
                "ossie_model": res.ossie_model,
                "expected_sha256": res.expected_sha256,
                "actual_sha256": res.actual_sha256,
                "epistemic_class": res.epistemic_class,
                "execution_boundary": res.execution_boundary,
                "verified": res.verified,
                "reason": res.reason,
                "autonomous_action_executed": False,
            },
        )
        return SemanticAttestationResult(
            concept_id=res.concept_id,
            domain=res.domain,
            ossie_model=res.ossie_model,
            expected_sha256=res.expected_sha256,
            actual_sha256=res.actual_sha256,
            epistemic_class=res.epistemic_class,
            execution_boundary=res.execution_boundary,
            verified=res.verified,
            reason=res.reason,
            ledger_entry_hash=entry.entry_hash,
        )


def _resolve_stp_src(stp_src_dir: Optional[Path] = None) -> Path:
    candidates: List[Path] = []
    if stp_src_dir is not None:
        candidates.append(Path(stp_src_dir))
    env_override = os.environ.get("STP_SRC_DIR", "").strip()
    if env_override:
        candidates.append(Path(env_override))

    here = Path(__file__).resolve()
    for parent in here.parents:
        candidates.append(parent / "semantic-trust-plane" / "src")
        candidates.append(parent / "src")

    for cand in candidates:
        resolved = cand.resolve()
        if (resolved / "semantic_trust_plane").is_dir():
            return resolved
    raise FileNotFoundError(
        "Could not locate semantic-trust-plane/src. Set STP_SRC_DIR or place semantic-trust-plane as a sibling repo."
    )


def stp_resolver(stp_src_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Resolve sibling ``semantic-trust-plane/src`` onto ``sys.path`` and load STP primitives."""
    src_path = _resolve_stp_src(stp_src_dir)
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

    action_contracts = importlib.import_module("semantic_trust_plane.action_contracts")
    authority = importlib.import_module("semantic_trust_plane.authority")
    crypto_provenance = importlib.import_module("semantic_trust_plane.crypto_provenance")
    engine = importlib.import_module("semantic_trust_plane.engine")
    ledger_mod = importlib.import_module("semantic_trust_plane.ledger")
    models = importlib.import_module("semantic_trust_plane.models")
    okf_loader = importlib.import_module("semantic_trust_plane.okf_loader")
    ossie_compiler = importlib.import_module("semantic_trust_plane.ossie_compiler")

    return {
        "src_path": src_path,
        "ActionContract": action_contracts.ActionContract,
        "ActionContractManager": action_contracts.ActionContractManager,
        "ActionContractStatus": action_contracts.ActionContractStatus,
        "ActionPrecondition": action_contracts.ActionPrecondition,
        "InMemoryActionTargetConnector": action_contracts.InMemoryActionTargetConnector,
        "check_authority_and_boundaries": authority.check_authority_and_boundaries,
        "CosignAttestor": crypto_provenance.CosignAttestor,
        "Ed25519KeyPair": crypto_provenance.Ed25519KeyPair,
        "TEEAttestor": crypto_provenance.TEEAttestor,
        "canonical_json_bytes": crypto_provenance.canonical_json_bytes,
        "sha256_hex": crypto_provenance.sha256_hex,
        "SemanticTrustEngine": engine.SemanticTrustEngine,
        "ReceiptLedger": ledger_mod.ReceiptLedger,
        "verify_audit_bundle": ledger_mod.verify_audit_bundle,
        "Principal": models.Principal,
        "QueryRequest": models.QueryRequest,
        "load_okf_catalog": okf_loader.load_okf_catalog,
        "verify_attestation": ossie_compiler.verify_attestation,
    }


def _coerce_receipt_dict(evidence_receipt: Any) -> Dict[str, Any]:
    if evidence_receipt is None:
        return {}
    if isinstance(evidence_receipt, dict):
        return dict(evidence_receipt)
    if is_dataclass(evidence_receipt):
        return asdict(evidence_receipt)
    if hasattr(evidence_receipt, "to_dict") and callable(evidence_receipt.to_dict):
        return dict(evidence_receipt.to_dict())
    raise TypeError(f"Unsupported evidence_receipt type: {type(evidence_receipt).__name__}")


def _extract_proof_sha256(receipt_dict: Dict[str, Any], evidence_receipt: Any) -> str:
    for key in (
        "raw_waveform_sha256",
        "raw_csv_sha256",
        "hardware_proof_sha256",
        "proof_sha256",
        "artifact_sha256",
        "receipt_sha256",
    ):
        val = receipt_dict.get(key)
        if isinstance(val, str) and _HEX64_RE.fullmatch(val.strip()):
            return val.strip().lower()
    if hasattr(evidence_receipt, "canonical_digest") and callable(evidence_receipt.canonical_digest):
        digest = str(evidence_receipt.canonical_digest()).strip()
        if _HEX64_RE.fullmatch(digest):
            return digest.lower()
    return ""


def _infer_repo_root_from_okf(okf_path: Path) -> Path:
    resolved = okf_path.resolve()
    for parent in resolved.parents:
        if parent.name == "okf":
            return parent.parent
    return resolved.parent


def promote_simulated_to_measured(
    *,
    concept_id: str,
    okf_path: Path,
    evidence_receipt: Any,
    physical_proof_verified: bool,
    principal: Any = None,
    repo_root: Optional[Path] = None,
    audit_ledger: Optional[AuditLedger] = None,
    stp_src_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Fail-closed epistemic promotion gate (``simulated`` -> ``measured``)."""
    stp = stp_resolver(stp_src_dir)
    okf_resolved = Path(okf_path).resolve()
    if not okf_resolved.exists():
        raise FileNotFoundError(f"OKF policy not found: {okf_resolved}")

    effective_root = Path(repo_root).resolve() if repo_root is not None else _infer_repo_root_from_okf(okf_resolved)
    catalog = stp["load_okf_catalog"](effective_root)
    if concept_id not in catalog:
        raise KeyError(f"Unknown OKF concept '{concept_id}' under {effective_root / 'okf'}.")
    concept = catalog[concept_id]

    att_check, _ = stp["verify_attestation"](concept, effective_root)
    if not att_check.verified:
        if audit_ledger is not None:
            audit_ledger.append(
                tenant_id="epistemic-gate",
                domain=concept.domain,
                actor="epistemic-promoter",
                action="epistemic_promotion_blocked",
                resource_id=concept_id,
                payload={"reason": att_check.reason, "autonomous_action_executed": False},
            )
        raise PermissionError(f"DRIFT_BLOCKED: {att_check.reason}")

    if physical_proof_verified is not True:
        reason = "EPISTEMIC_DENIED: physical_proof_verified must be literal True to promote to 'measured'."
        if audit_ledger is not None:
            audit_ledger.append(
                tenant_id="epistemic-gate",
                domain=concept.domain,
                actor="epistemic-promoter",
                action="epistemic_promotion_blocked",
                resource_id=concept_id,
                payload={"reason": reason, "autonomous_action_executed": False},
            )
        raise PermissionError(reason)

    receipt_dict = _coerce_receipt_dict(evidence_receipt)
    if receipt_dict.get("is_synthetic") is not False:
        reason = "EPISTEMIC_DENIED: evidence_receipt must explicitly set is_synthetic=False."
        if audit_ledger is not None:
            audit_ledger.append(
                tenant_id="epistemic-gate",
                domain=concept.domain,
                actor="epistemic-promoter",
                action="epistemic_promotion_blocked",
                resource_id=concept_id,
                payload={"reason": reason, "autonomous_action_executed": False},
            )
        raise PermissionError(reason)

    proof_sha256 = _extract_proof_sha256(receipt_dict, evidence_receipt)
    if not proof_sha256:
        reason = "EPISTEMIC_DENIED: evidence_receipt missing valid 64-hex SHA-256 hardware/lab proof."
        if audit_ledger is not None:
            audit_ledger.append(
                tenant_id="epistemic-gate",
                domain=concept.domain,
                actor="epistemic-promoter",
                action="epistemic_promotion_blocked",
                resource_id=concept_id,
                payload={"reason": reason, "autonomous_action_executed": False},
            )
        raise ValueError(reason)

    PrincipalCls = stp["Principal"]
    QueryRequestCls = stp["QueryRequest"]
    if principal is None:
        default_role = concept.allowed_roles[0] if concept.allowed_roles else "executive"
        eff_principal = PrincipalCls(user_id="epistemic-gate", role=default_role, org_id="bci-factory-kernel")
    elif isinstance(principal, dict):
        eff_principal = PrincipalCls(**principal)
    else:
        eff_principal = principal

    qreq = QueryRequestCls(
        principal=eff_principal,
        concept_id=concept_id,
        requested_epistemic_label="measured",
    )
    allowed, checks, deny_reason = stp["check_authority_and_boundaries"](concept, qreq)
    if not allowed:
        if audit_ledger is not None:
            audit_ledger.append(
                tenant_id=eff_principal.org_id,
                domain=concept.domain,
                actor=eff_principal.user_id,
                action="epistemic_promotion_blocked",
                resource_id=concept_id,
                payload={
                    "reason": deny_reason,
                    "checks": checks,
                    "epistemic_class": concept.epistemic_class,
                    "proof_sha256": proof_sha256,
                    "autonomous_action_executed": False,
                },
            )
        raise PermissionError(deny_reason or "Epistemic boundary violation.")

    receipt_digest = stp["sha256_hex"](stp["canonical_json_bytes"](receipt_dict))
    ledger_hash: Optional[str] = None
    if audit_ledger is not None:
        entry = audit_ledger.append(
            tenant_id=eff_principal.org_id,
            domain=concept.domain,
            actor=eff_principal.user_id,
            action="epistemic_promotion_verified",
            resource_id=concept_id,
            payload={
                "epistemic_class": concept.epistemic_class,
                "promoted_label": "measured",
                "physical_proof_verified": True,
                "proof_sha256": proof_sha256,
                "receipt_sha256": receipt_digest,
                "checks": checks,
                "autonomous_action_executed": False,
            },
        )
        ledger_hash = entry.entry_hash

    return {
        "promoted": True,
        "concept_id": concept_id,
        "epistemic_class": concept.epistemic_class,
        "evidence_label": "Measured",
        "eligible_for_measured": True,
        "physical_proof_verified": True,
        "proof_sha256": proof_sha256,
        "receipt_sha256": receipt_digest,
        "checks": checks,
        "ledger_entry_hash": ledger_hash,
    }


class GovernedActionBridge:
    """Wraps STP ``ActionContractManager`` + ``ReceiptLedger`` + ``InMemoryActionTargetConnector``."""

    def __init__(
        self,
        repo_root: Path,
        *,
        audit_ledger: Optional[AuditLedger] = None,
        receipt_ledger: Any = None,
        connector: Any = None,
        sqlite_path: Optional[Path] = None,
        signing_secret: str = "dev-local-hmac-key",
        signer_keys: Optional[Dict[str, Any]] = None,
        stp_src_dir: Optional[Path] = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.stp = stp_resolver(stp_src_dir)
        self.audit_ledger = audit_ledger if audit_ledger is not None else AuditLedger(":memory:")
        self.receipt_ledger = receipt_ledger if receipt_ledger is not None else self.stp["ReceiptLedger"]()
        self.connector = (
            connector if connector is not None else self.stp["InMemoryActionTargetConnector"]()
        )
        self.action_manager = self.stp["ActionContractManager"](
            self.repo_root,
            self.receipt_ledger,
            connector=self.connector,
            sqlite_path=sqlite_path,
            signing_secret=signing_secret,
            signer_keys=signer_keys,
        )

    def _coerce_principal(self, principal: Any) -> Any:
        if isinstance(principal, dict):
            return self.stp["Principal"](**principal)
        return principal

    def seed_target_state(self, target_system: str, resource_id: str, state: Dict[str, Any]) -> None:
        if hasattr(self.connector, "seed_state"):
            self.connector.seed_state(target_system, resource_id, state)

    def get_target_state(self, target_system: str, resource_id: str) -> Dict[str, Any]:
        return dict(self.connector.get_state(target_system, resource_id))

    def draft_action(
        self,
        *,
        principal: Any,
        concept_id: str,
        action_type: str,
        target_system: str,
        target_resource_id: str,
        read_receipt_hash: str,
        proposed_changes: Optional[Dict[str, Any]] = None,
        action_params: Optional[Dict[str, Any]] = None,
        preconditions: Optional[Sequence[Any]] = None,
        required_quorum: int = 2,
        required_roles: Sequence[str] = (),
        rationale: str = "",
        read_context: Optional[Dict[str, Any]] = None,
    ) -> Any:
        p_obj = self._coerce_principal(principal)
        contract = self.action_manager.draft(
            principal=p_obj,
            concept_id=concept_id,
            action_type=action_type,
            target_system=target_system,
            target_resource_id=target_resource_id,
            read_receipt_hash=read_receipt_hash,
            proposed_changes=proposed_changes,
            action_params=action_params,
            preconditions=list(preconditions) if preconditions is not None else None,
            required_quorum=required_quorum,
            required_roles=tuple(required_roles),
            rationale=rationale,
            read_context=read_context,
        )
        self.audit_ledger.append(
            tenant_id=contract.org_id,
            domain="action-governance",
            actor=contract.proposed_by,
            action="action_contract_drafted",
            resource_id=contract.contract_id,
            payload={
                "concept_id": contract.concept_id,
                "action_type": contract.action_type,
                "status": contract.status.value,
                "diff_sha256": contract.shadow_diff.diff_sha256,
                "autonomous_action_executed": False,
            },
        )
        return contract

    def sign_action(
        self,
        contract_id: str,
        *,
        signer_id: str,
        signer_role: str,
        org_id: str,
        approve: bool,
        meaning: str,
        allow_cross_org: bool = False,
        key_pair: Any = None,
    ) -> Any:
        contract = self.action_manager.sign(
            contract_id,
            signer_id=signer_id,
            signer_role=signer_role,
            org_id=org_id,
            approve=approve,
            meaning=meaning,
            allow_cross_org=allow_cross_org,
            key_pair=key_pair,
        )
        last_sig = contract.signatures[-1]
        self.audit_ledger.append(
            tenant_id=org_id,
            domain="action-governance",
            actor=signer_id,
            action="action_contract_signed",
            resource_id=contract.contract_id,
            payload={
                "concept_id": contract.concept_id,
                "signer_role": signer_role,
                "approve": bool(approve),
                "status": contract.status.value,
                "hmac_sha256": last_sig.hmac_sha256,
                "autonomous_action_executed": False,
            },
        )
        return contract

    def execute_action(self, contract_id: str, *, executed_by: str = "system") -> Any:
        contract = self.action_manager.execute(contract_id, executed_by=executed_by)
        self.audit_ledger.append(
            tenant_id=contract.org_id,
            domain="action-governance",
            actor=executed_by,
            action="action_contract_executed",
            resource_id=contract.contract_id,
            payload={
                "concept_id": contract.concept_id,
                "status": contract.status.value,
                "execution_receipt_hash": contract.execution_receipt_hash,
                "autonomous_action_executed": False,
                "governed_action_executed": True,
            },
        )
        return contract

    def rollback_action(
        self,
        contract_id: str,
        *,
        rollback_token: str,
        actor_id: str,
        actor_role: str = "executive",
        reason: str = "",
    ) -> Any:
        contract = self.action_manager.rollback(
            contract_id,
            rollback_token=rollback_token,
            actor_id=actor_id,
            actor_role=actor_role,
            reason=reason,
        )
        self.audit_ledger.append(
            tenant_id=contract.org_id,
            domain="action-governance",
            actor=actor_id,
            action="action_contract_rolled_back",
            resource_id=contract.contract_id,
            payload={
                "concept_id": contract.concept_id,
                "status": contract.status.value,
                "rollback_receipt_hash": contract.rollback_receipt_hash,
                "rollback_verified": contract.rollback_verified,
                "autonomous_action_executed": False,
            },
        )
        return contract


class DealRoomProvenancePackager:
    """Builds and offline-verifies deal-room provenance bundles using Ed25519 + Cosign + optional TEE."""

    def __init__(self, repo_root: Optional[Path] = None, *, stp_src_dir: Optional[Path] = None) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root is not None else None
        self.stp = stp_resolver(stp_src_dir)

    def _hash_artifacts(self, artifacts: Any) -> Dict[str, str]:
        sha_fn = self.stp["sha256_hex"]
        cjson = self.stp["canonical_json_bytes"]
        digests: Dict[str, str] = {}
        if isinstance(artifacts, dict):
            for key in sorted(artifacts.keys()):
                val = artifacts[key]
                if isinstance(val, bytes):
                    digests[str(key)] = sha_fn(val)
                elif isinstance(val, str):
                    digests[str(key)] = sha_fn(val.encode("utf-8"))
                else:
                    digests[str(key)] = sha_fn(cjson(val))
        elif isinstance(artifacts, Iterable):
            for idx, item in enumerate(artifacts):
                if isinstance(item, bytes):
                    digests[f"artifact_{idx}"] = sha_fn(item)
                elif isinstance(item, str):
                    digests[f"artifact_{idx}"] = sha_fn(item.encode("utf-8"))
                else:
                    digests[f"artifact_{idx}"] = sha_fn(cjson(item))
        else:
            raise TypeError("artifacts must be a mapping or iterable")
        return digests

    def build_deal_room_provenance_bundle(
        self,
        *,
        venture_slug: str,
        artifacts: Dict[str, Any] | List[Any],
        okf_paths: Optional[Sequence[Path]] = None,
        signer_key: Any = None,
        cosign_attestor: Any = None,
        tee_attestor: Any = None,
        include_tee: bool = False,
        receipt_ledger: Any = None,
        dest_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        ledger = receipt_ledger if receipt_ledger is not None else self.stp["ReceiptLedger"]()
        okf_attestations: List[Dict[str, str]] = []

        for raw_okf in okf_paths or ():
            okf_p = Path(raw_okf).resolve()
            eff_root = self.repo_root if self.repo_root is not None else _infer_repo_root_from_okf(okf_p)
            catalog = self.stp["load_okf_catalog"](eff_root)
            matched = [c for c in catalog.values() if Path(c.source_path).resolve() == okf_p]
            if not matched:
                meta = _parse_simple_frontmatter(okf_p.read_text(encoding="utf-8"))
                cid = meta.get("id", "")
                if cid in catalog:
                    matched = [catalog[cid]]
            if not matched:
                raise KeyError(f"OKF file '{okf_p}' not found in catalog under '{eff_root}'.")
            concept = matched[0]
            att_check, ossie_model = self.stp["verify_attestation"](concept, eff_root)
            if not att_check.verified or ossie_model is None:
                raise PermissionError(f"DRIFT_BLOCKED: {att_check.reason}")
            att_record = {
                "concept_id": concept.concept_id,
                "okf_sha256": concept.doc_sha256,
                "ossie_sha256": ossie_model.actual_sha256,
            }
            okf_attestations.append(att_record)
            ledger.append(
                {
                    "event": "okf_attestation_verified",
                    "status": "VERIFIED",
                    "attestation_verified": True,
                    "venture_slug": venture_slug,
                    **att_record,
                    "epistemic_class": concept.epistemic_class,
                    "execution_boundary": concept.execution_boundary,
                    "autonomous_action_executed": False,
                }
            )

        artifact_digests = self._hash_artifacts(artifacts)
        ledger.append(
            {
                "event": "deal_room_bundle_manifest",
                "status": "VERIFIED",
                "venture_slug": venture_slug,
                "artifact_count": len(artifact_digests),
                "artifact_digests": artifact_digests,
                "okf_attestations": okf_attestations,
                "autonomous_action_executed": False,
            }
        )

        signer = signer_key or self.stp["Ed25519KeyPair"].generate(key_id=f"bci-dealroom-{venture_slug}")
        cosign = cosign_attestor or self.stp["CosignAttestor"](mode="simulator")
        effective_tee = tee_attestor
        if effective_tee is None and include_tee:
            effective_tee = self.stp["TEEAttestor"](mode="simulator")

        bundle = ledger.export_audit_bundle(
            dest_path=dest_path,
            signer=signer,
            cosign_attestor=cosign,
            tee_attestor=effective_tee,
            okf_attestations=okf_attestations,
        )
        bundle["venture_slug"] = venture_slug
        bundle["artifact_digests"] = artifact_digests
        if dest_path is not None:
            dest = Path(dest_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(bundle, indent=2, sort_keys=True), encoding="utf-8")
        return bundle

    def verify_deal_room_provenance_bundle(
        self,
        bundle: Dict[str, Any],
        *,
        require_provenance: bool = True,
    ) -> Tuple[bool, str]:
        ok, msg = self.stp["verify_audit_bundle"](
            bundle,
            verify_provenance=True,
            require_provenance=require_provenance,
        )
        if not ok:
            return False, msg
        if require_provenance:
            prov = bundle.get("provenance") or {}
            if "ed25519" not in prov or "cosign" not in prov:
                return False, "Deal-room provenance bundle requires both 'ed25519' and 'cosign' proofs."
        return True, msg


__all__ = [
    "canonical_sha256",
    "SemanticAttestationResult",
    "KernelSemanticBridge",
    "stp_resolver",
    "promote_simulated_to_measured",
    "GovernedActionBridge",
    "DealRoomProvenancePackager",
]
