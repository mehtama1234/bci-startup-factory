"""Export Complete Real-World Clinical & Regulatory Handoff Packs for Flagship Startups.

Generates handoff-ready folders in `exports/<slug>/` containing:
  - 14-doc cryptographically signed Data Room (`dataroom.zip`)
  - Printable 10-Gate Master Foundry Certificate (`master_foundry_certificate.html` + `.json`)
  - Printable Investor Pitch-Room (`pitch_room.html` + `.json`)
  - 90-Day Founder Execution Playbook (`onboarding_90d.json`)
  - USPTO Provisional Patent Claim Outline (`provisional_patent_outline.json`)
  - FDA 21 CFR 50.25 Plain-English Informed Consent Form (`informed_consent_21cfr50.json`)
  - Hospital VAC Contribution Margin Dossier (`hospital_vac_roi.json`)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from gateway import load_fleet_apps
from packages.kernel import TenantContext
from packages.bci_sdk import NeuroForgeClient
from packages.bci_pitchroom import render_pitch_room_html
from cli.bci_master_audit import render_certificate_html

FLAGSHIP_TARGETS = [
    ("optineuro-icu", "Continuous non-invasive ICU bedside cerebral oxygenation and intracranial pressure monitoring", "OptiNeuro ICU"),
    ("spikelink-os", "Restore high-bandwidth speech and cursor control in ALS patients", "SpikeLink OS"),
    ("venolink-stent", "No-craniotomy endovascular stent-electrode BCI for severe motor paralysis", "VenoLink Stent-16"),
]


def export_handoff_packs() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SF_DATA_DIR"] = tmp
        fleet = load_fleet_apps()
        ctx = TenantContext(tenant_id="handoff", actor="founder", role="admin")
        try:
            with NeuroForgeClient() as sdk:
                for slug, goal, name in FLAGSHIP_TARGETS:
                    out_dir = FACTORY_ROOT / "exports" / slug
                    out_dir.mkdir(parents=True, exist_ok=True)
                    app = fleet[slug]["app"]
                    dr_resp = app._routes[("GET", "/api/dataroom.zip")]({}, ctx, {})
                    (out_dir / f"{slug}-dataroom.zip").write_bytes(dr_resp.body)

                    master = sdk.run_master_foundry(goal, name=name, optimizer_rounds=20)
                    (out_dir / "master_foundry_certificate.json").write_text(json.dumps(master, indent=2), encoding="utf-8")
                    (out_dir / "master_foundry_certificate.html").write_text(render_certificate_html(master), encoding="utf-8")

                    pitch = sdk.generate_pitch_room(goal, name=name, optimizer_rounds=16)
                    (out_dir / "pitch_room.json").write_text(json.dumps(pitch, indent=2), encoding="utf-8")
                    (out_dir / "pitch_room.html").write_text(render_pitch_room_html(pitch), encoding="utf-8")

                    mod = master["recommended_modality"]
                    (out_dir / "onboarding_90d.json").write_text(json.dumps(sdk.generate_onboarding_plan(goal, name=name), indent=2), encoding="utf-8")
                    (out_dir / "provisional_patent_outline.json").write_text(json.dumps(sdk.generate_provisional_patent(name, mod), indent=2), encoding="utf-8")
                    (out_dir / "informed_consent_21cfr50.json").write_text(json.dumps(sdk.generate_informed_consent(name, mod), indent=2), encoding="utf-8")
                    (out_dir / "hospital_vac_roi.json").write_text(json.dumps(sdk.model_hospital_vac_roi(name, modality=mod), indent=2), encoding="utf-8")
                    print(f"[EXPORTED] {out_dir}")
        finally:
            for entry in fleet.values():
                entry["app"].ledger.close()


if __name__ == "__main__":
    export_handoff_packs()
