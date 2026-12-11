"""5-Agent Specialist BCI Venture Swarm Orchestrator over the 77 NeuroForge MCP Tools.

Simulates five domain-specialist agents collaborating strictly via `NeuroForgeClient`
to incubate a BCI startup from a plain-English goal to a signed Investor Pitch-Room:
  1. Biophysicist Agent (Modality Advisor + Pareto Co-Design + Implant Materials CIC)
  2. Silicon & RF Architect Agent (Edge-ASIC NFM Compiler + Wireless RF/SAR + IEC 62304 Class C)
  3. Regulatory RA/QA Agent (HIL Bench + Cleanroom DHR + GLP Histopathology + 21 CFR 50.25 ICF)
  4. Clinical Neurologist Agent (Clinical Site SIV + Speech/Rehab + Post-Market 21 CFR 803 MDR)
  5. Venture & Exit Partner Agent (Hospital VAC ROI + Supply Resilience + Strategic M&A + Pitch-Room)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_sdk import NeuroForgeClient
from packages.bci_pitchroom import render_pitch_room_html


def run_5_agent_venture_swarm(goal: str, name: str, out_dir: str = "") -> Dict[str, Any]:
    """Execute the 5-agent specialist BCI incubation swarm using NeuroForgeClient MCP tools."""
    transcript: List[Dict[str, Any]] = []
    with NeuroForgeClient() as sdk:
        # Agent 1: Biophysicist
        adv = sdk.advise(goal, name=name)
        mod = adv["recommended_modality"]
        opt_mod = mod if mod in {"intracortical", "tfus", "td-fnirs", "ecog", "retinal"} else "intracortical"
        pareto = sdk.optimize_design(opt_mod, rounds=20)
        mat = sdk.verify_implant_materials(device_name=name)
        transcript.append({
            "agent": "Biophysicist",
            "verdict": "PASS" if (pareto["pareto_frontier_count"] >= 1 and mat["passed"]) else "BLOCK",
            "summary": f"Selected {mod} ({adv['recommended_nfm']}), {pareto['pareto_frontier_count']} safe Pareto designs, materials {mat['verdict']}.",
        })

        # Agent 2: Silicon & RF Architect
        is_noninv = mod in {"tfus", "td-fnirs"}
        edge = sdk.compile_edge_nfm(
            nfm_backbone=adv["recommended_nfm"],
            target_silicon="WEARABLE_NPU_5NM" if is_noninv else "IMPLANT_22NM_FDSOI",
            distilled_params_millions=12.0 if is_noninv else 3.2,
            quantization="INT8" if is_noninv else "INT4",
        )
        rf = sdk.verify_wireless_rf_power(
            modality=mod,
            rf_band="WIFI_WEARABLE_5GHZ" if is_noninv else "BLE_2_4GHZ",
            tissue_depth_cm=0.0 if is_noninv else 1.2,
        )
        fw = sdk.verify_iec62304_firmware()
        transcript.append({
            "agent": "Silicon & RF Architect",
            "verdict": "PASS" if (edge["passed"] and rf["passed"] and fw["passed"]) else "BLOCK",
            "summary": f"Edge NFM {edge['verdict']}, RF margin {rf['rf_link_gate']['link_margin_db']} dB, Firmware {fw['verdict']}.",
        })

        # Agent 3: Regulatory RA/QA
        hil = sdk.run_hil_bench(
            modality=mod,
            rs_kohm=0.15 if is_noninv else 12.0,
            rct_kohm=0.80 if is_noninv else 420.0,
            daily_failure_rate_at_37c=0.00001 if is_noninv else 0.00004,
        )
        dhr = sdk.verify_cleanroom_dhr(device_name=name, modality=mod, sterilization_method="VHP" if is_noninv else "EO", hil_bench_passed=hil["passed"])
        icf = sdk.generate_informed_consent(device_name=name, modality=mod)
        transcript.append({
            "agent": "Regulatory RA/QA",
            "verdict": "PASS" if (hil["passed"] and dhr["released"] and icf["passed"]) else "BLOCK",
            "summary": f"HIL {hil['verdict']}, DHR {dhr['verdict']}, 21 CFR 50.25 ICF FK grade {icf['flesch_kincaid_grade']}.",
        })

        # Agent 4: Clinical Neurologist
        siv = sdk.verify_clinical_site(site_name=f"{name} Lead Academic Neuro-Center", modality=mod)
        pm = sdk.run_postmarket_vigilance(device_name=name, modality=mod, malfunction_without_injury_events=0)
        transcript.append({
            "agent": "Clinical Neurologist",
            "verdict": "PASS" if (siv["siv_greenlight"] and pm["fleet_healthy"]) else "BLOCK",
            "summary": f"Site SIV {siv['verdict']} (FPI ~{siv['estimated_weeks_to_fpi']} wks), Post-Market {pm['fleet_status']}.",
        })

        # Agent 5: Venture & Exit Partner
        vac = sdk.model_hospital_vac_roi(device_name=name, modality=mod)
        patent = sdk.generate_provisional_patent(startup_name=name, modality=mod)
        pitch = sdk.generate_pitch_room(goal_description=goal, name=name, optimizer_rounds=16)
        transcript.append({
            "agent": "Venture & Exit Partner",
            "verdict": "PASS" if (vac["vac_approved"] and patent["filing_eligible"] and pitch["pitch_room_ready"]) else "BLOCK",
            "summary": f"Hospital VAC margin ${vac['per_case_economics_usd']['net_hospital_contribution_margin']:,.0f}/case, Patent {patent['verdict']}, Pitch-Room {pitch['verdict']}.",
        })

    all_pass = all(t["verdict"] == "PASS" for t in transcript)
    result = {
        "schema": "neuroforge-5agent-swarm.v1",
        "startup_name": name,
        "recommended_modality": mod,
        "all_agents_passed": all_pass,
        "swarm_verdict": "SWARM_5_OF_5_GO_FOR_INCUBATION" if all_pass else "SWARM_HOLD",
        "agent_transcript": transcript,
        "pitch_room_sha256": pitch["pitchroom_sha256"],
    }
    result["swarm_sha256"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode("utf-8")).hexdigest()

    if out_dir:
        out_p = Path(out_dir)
        out_p.mkdir(parents=True, exist_ok=True)
        (out_p / "swarm_transcript.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        (out_p / "pitch_room.html").write_text(render_pitch_room_html(pitch), encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 5-Agent Specialist BCI Venture Swarm over NeuroForge MCP.")
    parser.add_argument("--goal", default="Restore high-bandwidth speech and cursor control in ALS patients")
    parser.add_argument("--name", default="AetherSpeech BCI")
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args()
    res = run_5_agent_venture_swarm(args.goal, args.name, args.out_dir)
    print(json.dumps(res, indent=2))
    return 0 if res["all_agents_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
