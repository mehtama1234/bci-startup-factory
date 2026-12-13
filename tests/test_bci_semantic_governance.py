from __future__ import annotations

import copy
import hashlib
import shutil
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from packages.bci_certifier.semantic_governance import (  # noqa: E402
    BCISemanticGovernance,
    build_bci_deal_room_bundle,
    promote_bci_simulated_to_measured,
    query_bci_fnirs_qc,
    verify_bci_deal_room_bundle,
    verify_bci_okf_pack,
)


def _copy_bci_okf_ossie(tmp_path: Path) -> Path:
    dest = tmp_path / "bci_copy"
    shutil.copytree(REPO_ROOT / "okf", dest / "okf")
    shutil.copytree(REPO_ROOT / "ossie", dest / "ossie")
    return dest


def test_bci_okf_ossie_zero_drift_and_tamper_detection(tmp_path: Path) -> None:
    res = verify_bci_okf_pack(repo_root=REPO_ROOT)
    assert res.verified is True
    assert res.concept_id == "concept.bci_fnirs_icc_reliability"
    assert res.expected_sha256 == res.actual_sha256

    drifted = _copy_bci_okf_ossie(tmp_path)
    ossie_file = drifted / "ossie" / "bci_fnirs_qc.yaml"
    ossie_file.write_text(ossie_file.read_text(encoding="utf-8") + "\n# drift\n", encoding="utf-8")
    drifted_res = verify_bci_okf_pack(repo_root=drifted)
    assert drifted_res.verified is False


def test_bci_query_and_fail_closed_simulated_to_measured_gate() -> None:
    sim_q = query_bci_fnirs_qc(repo_root=REPO_ROOT)
    assert sim_q.status == "VERIFIED"
    assert sim_q.attestation_verified is True

    # Requesting "measured" epistemic label on simulated fNIRS QC concept must fail closed
    meas_q = query_bci_fnirs_qc(repo_root=REPO_ROOT, requested_epistemic_label="measured")
    assert meas_q.status != "VERIFIED"
    assert meas_q.rows == []

    # Promotion from simulated -> measured must fail closed
    valid_receipt = {
        "receipt_sha256": hashlib.sha256(b"fnirs-phantom-icc").hexdigest(),
        "is_synthetic": False,
        "icc_2_1": 0.91,
    }
    with pytest.raises((PermissionError, ValueError)):
        promote_bci_simulated_to_measured(
            evidence_receipt=valid_receipt,
            physical_proof_verified=True,
            repo_root=REPO_ROOT,
        )

    with pytest.raises((PermissionError, ValueError)):
        promote_bci_simulated_to_measured(
            evidence_receipt={"receipt_sha256": "a" * 64, "is_synthetic": True},
            physical_proof_verified=True,
            repo_root=REPO_ROOT,
        )

    with pytest.raises((PermissionError, ValueError)):
        promote_bci_simulated_to_measured(
            evidence_receipt=valid_receipt,
            physical_proof_verified=False,
            repo_root=REPO_ROOT,
        )


def test_bci_deal_room_provenance_bundle_verifies_offline(tmp_path: Path) -> None:
    bundle = build_bci_deal_room_bundle(
        venture_slug="optineuro-icu",
        artifacts={"icc_2_1": 0.89, "snirf_qc_pass": True},
        repo_root=REPO_ROOT,
        dest_path=tmp_path / "bci_bundle.json",
    )
    assert (tmp_path / "bci_bundle.json").is_file()
    prov = bundle.get("provenance")
    assert isinstance(prov, dict)
    assert "ed25519" in prov
    assert "cosign" in prov
    assert prov["cosign"].get("mode", "simulator") == "simulator"

    ok, reason = verify_bci_deal_room_bundle(bundle, require_provenance=True, repo_root=REPO_ROOT)
    assert ok is True, reason

    tampered = copy.deepcopy(bundle)
    tampered["merkle_root"] = "1" * 64
    ok_bad, _ = verify_bci_deal_room_bundle(tampered, require_provenance=True, repo_root=REPO_ROOT)
    assert ok_bad is False

    gov = BCISemanticGovernance(repo_root=REPO_ROOT)
    assert gov.verify_okf_pack().verified is True
