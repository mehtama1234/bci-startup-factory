"""10th Master Release Certification Gate: 12-Mutant Adversarial Mutation & Tamper-Kill Suite.

Proves 100% mutant kill rate across:
  - 4 Cluster-8 safety & billing verifiers (boundary mutation flips PASS -> HOLD)
  - 1 single-character receipt hash mutation (verify_receipt_local detects tampered=True)
  - 6 individual sub-document seal mutations inside a Master Evidence Bundle (all 6 caught)
  - 1 Go-Live policy gate fault override (flips GO -> NO-GO)
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from neuroforge_sdk import SAMPLE_PAYLOADS, NeuroForgeClient  # noqa: E402


def main() -> None:
    client = NeuroForgeClient()
    killed = 0
    total = 0
    details: list[dict[str, object]] = []

    # 1-4. Boundary mutations on 4 Cluster-8 verifiers
    for slug in ("aged-lead-mri-guard", "pccp-drift-verifier", "cpt-bridge-simulator", "orphan-escrow-vault"):
        total += 1
        spec = json.loads((ROOT / "products" / slug / "startup.json").read_text(encoding="utf-8"))
        mutated = dict(SAMPLE_PAYLOADS[slug])
        first_gate = spec["gates"][0]
        mutated[first_gate["key"]] = first_gate["fail_val"]
        res = client.check_local(slug, mutated)
        is_killed = res.get("passed") is False and len(res.get("failed_gates", [])) >= 1
        assert is_killed, f"Mutant survived on {slug}: {res}"
        killed += 1
        details.append({"mutant": f"verifier:{slug}:{first_gate['key']}", "killed": True})

    # 5. Single-character receipt hash mutation
    total += 1
    mri_safe = dict(SAMPLE_PAYLOADS["aged-lead-mri-guard"])
    valid_sha = client.check_local("aged-lead-mri-guard", mri_safe)["receipt_sha256"]
    flipped_char = "0" if valid_sha[0] != "0" else "1"
    mutated_sha = flipped_char + valid_sha[1:]
    rcpt_res = client.verify_receipt_local("aged-lead-mri-guard", mri_safe, mutated_sha)
    assert rcpt_res["verified"] is False and rcpt_res["tampered"] is True, f"Receipt mutant survived: {rcpt_res}"
    killed += 1
    details.append({"mutant": "receipt:1char_flip", "killed": True})

    # 6-11. Individual 1-character mutations across all 6 embedded seals of a Master Evidence Bundle
    base_bundle = client.export_evidence_bundle_local("Neuralink", "Mutation Audit Hospital")
    assert client.verify_evidence_bundle_local(base_bundle)["verified"] is True
    seal_targets = [
        ("manifest", "manifest_sha256", "manifest_sha256"),
        ("compliance_matrix", "matrix_sha256", "matrix_sha256"),
        ("executive_board_memo", "board_memo_sha256", "board_memo_sha256"),
        ("procurement_packet", "packet_sha256", "procurement_sha256"),
        ("irb_consent_sheet", "consent_sheet_sha256", "irb_sheet_sha256"),
        ("iq_oq_benchmark", "iq_oq_sha256", "iq_oq_sha256"),
    ]
    for section_key, field_key, seal_key in seal_targets:
        total += 1
        mb = copy.deepcopy(base_bundle)
        orig = mb[section_key][field_key]
        mb[section_key][field_key] = ("a" if orig[0] != "a" else "b") + orig[1:]
        vr = client.verify_evidence_bundle_local(mb)
        assert vr["verified"] is False and vr["tampered"] is True and seal_key in vr["mismatched_seals"], f"Bundle mutant {seal_key} survived: {vr}"
        killed += 1
        details.append({"mutant": f"bundle:{seal_key}", "killed": True})

    # 12. Go-Live Policy Gate override mutation
    total += 1
    spec_mri = json.loads((ROOT / "products" / "aged-lead-mri-guard" / "startup.json").read_text(encoding="utf-8"))
    bad_mri = dict(SAMPLE_PAYLOADS["aged-lead-mri-guard"])
    bad_mri[spec_mri["gates"][0]["key"]] = spec_mri["gates"][0]["fail_val"]
    pol = client.evaluate_policy_pack_local("hospital_golive", overrides={"aged-lead-mri-guard": bad_mri})
    assert pol["decision"] == "NO-GO" and pol["approved"] is False, f"Policy mutant survived: {pol}"
    killed += 1
    details.append({"mutant": "policy:hospital_golive_fault", "killed": True})

    kill_rate_pct = round(100.0 * killed / total, 1)
    assert killed == total == 12
    print(json.dumps({
        "status": "PASS",
        "mutants_killed": killed,
        "mutants_total": total,
        "kill_rate_pct": kill_rate_pct,
        "details": details,
    }, indent=2))


if __name__ == "__main__":
    main()
