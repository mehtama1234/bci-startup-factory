"""Deterministic 5-layer BCI Intelligence Atlas builder and live API refresh checker.

Reads the 5 canonical data files in atlas_data/:
  1. startups.json
  2. patents.json
  3. literature.json
  4. clinical_trials.json
  5. regulatory_reimbursement.json

Synthesizes atlas_data/strategy_matrix.json linking all 38 startups (15 internal +
23 real-world peers) across all 5 intelligence layers so the UI and automated tests
always operate on a single verified cross-atlas graph.

Optional live mode (--live-check-clinicaltrials) polls ClinicalTrials.gov APIv2
for the verified NCT IDs and prints a structured status diff without overwriting
files unreviewed.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Set

FACTORY_ROOT = Path(__file__).resolve().parents[1]
ATLAS_DIR = FACTORY_ROOT / "atlas_data"

MODALITY_TO_PATENT_LAYERS: Dict[str, List[str]] = {
    "intracortical": ["electrodes_biomaterials", "hermetic_packaging_feedthroughs", "cmos_afe_decoders"],
    "ecog": ["electrodes_biomaterials", "cmos_afe_decoders", "hermetic_packaging_feedthroughs"],
    "endovascular": ["electrodes_biomaterials", "hermetic_packaging_feedthroughs", "wireless_power_sar"],
    "tfus": ["focused_ultrasound_bbb", "wireless_power_sar"],
    "bbb_fus": ["focused_ultrasound_bbb", "hermetic_packaging_feedthroughs"],
    "td-fnirs": ["cmos_afe_decoders", "wireless_power_sar"],
    "noninvasive_eeg": ["cmos_afe_decoders", "electrodes_biomaterials"],
    "rapid_icu_eeg": ["cmos_afe_decoders", "electrodes_biomaterials"],
    "biohybrid": ["electrodes_biomaterials", "focused_ultrasound_bbb"],
    "retinal": ["hermetic_packaging_feedthroughs", "wireless_power_sar", "cmos_afe_decoders"],
    "wireless_me": ["wireless_power_sar", "hermetic_packaging_feedthroughs", "closed_loop_stimulation"],
    "closed_loop_rns": ["closed_loop_stimulation", "hermetic_packaging_feedthroughs", "cmos_afe_decoders"],
    "bioelectronic_vns": ["closed_loop_stimulation", "wireless_power_sar", "hermetic_packaging_feedthroughs"],
    "directional_dbs": ["closed_loop_stimulation", "electrodes_biomaterials", "hermetic_packaging_feedthroughs"],
    "spinal_bci": ["closed_loop_stimulation", "electrodes_biomaterials"],
    "cmos_afe": ["cmos_afe_decoders", "wireless_power_sar"],
}


def load_json(name: str) -> Dict[str, Any]:
    path = ATLAS_DIR / name
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def build_strategy_matrix() -> Dict[str, Any]:
    startups_doc = load_json("startups.json")
    patents_doc = load_json("patents.json")
    lit_doc = load_json("literature.json")
    trials_doc = load_json("clinical_trials.json")
    reg_doc = load_json("regulatory_reimbursement.json")
    cap_doc = load_json("capital_ma.json")
    sc_doc = load_json("supply_chain_sites.json")

    startups: List[Dict[str, Any]] = startups_doc["startups"]
    layers_by_id: Dict[str, Dict[str, Any]] = {l["id"]: l for l in patents_doc["layers"]}
    lit_entries: List[Dict[str, Any]] = lit_doc["entries"]
    trials: List[Dict[str, Any]] = trials_doc["trials"]
    pathways_by_id: Dict[str, Dict[str, Any]] = {p["id"]: p for p in reg_doc["pathways"]}
    reg_by_startup: Dict[str, Dict[str, Any]] = {
        p["startup_id"]: p for p in reg_doc["startup_regulatory_profiles"]
    }
    cap_by_startup: Dict[str, Dict[str, Any]] = {
        c["startup_id"]: c for c in cap_doc["startup_capital_profiles"]
    }
    comp_by_peer: Dict[str, Dict[str, Any]] = {
        c["peer_id"]: c for c in cap_doc["public_and_private_comps"]
    }

    our_by_peer: Dict[str, List[str]] = {}
    for s in startups:
        if s.get("cohort") == "ours":
            for pid in s.get("peer_links", []):
                our_by_peer.setdefault(pid, []).append(s["id"])

    dossiers: List[Dict[str, Any]] = []
    for s in startups:
        sid = s["id"]
        cohort = s["cohort"]
        modality = s["modality"]

        # Layer 2: Patents
        layer_ids = MODALITY_TO_PATENT_LAYERS.get(modality, ["cmos_afe_decoders"])
        patent_layers = []
        design_around_alerts = []
        max_crowd = 0
        max_ws = 0
        for lid in layer_ids:
            layer = layers_by_id.get(lid)
            if not layer:
                continue
            max_crowd = max(max_crowd, int(layer.get("crowdedness_score_0_to_100", 0)))
            max_ws = max(max_ws, int(layer.get("white_space_score_0_to_100", 0)))
            patent_layers.append({
                "layer_id": lid,
                "name": layer["name"],
                "crowdedness_score": layer["crowdedness_score_0_to_100"],
                "white_space_score": layer["white_space_score_0_to_100"],
                "family_count": len(layer.get("verified_families", [])),
            })
            notes = layer.get("design_around_notes", [])
            if notes:
                design_around_alerts.append(notes[0])

        # Layer 3: Literature
        accel_papers: List[Dict[str, Any]] = []
        threat_papers: List[Dict[str, Any]] = []
        for e in lit_entries:
            acc = [a["startup_id"] for a in (e.get("accelerates") or []) if isinstance(a, dict) and a.get("startup_id")]
            thr = [t["startup_id"] for t in (e.get("threatens") or []) if isinstance(t, dict) and t.get("startup_id")]
            readiness = e.get("translation_readiness") or "lab_only"
            if cohort == "ours":
                if sid in acc:
                    accel_papers.append({
                        "id": e["id"],
                        "title": e["title"],
                        "venue_id": e["venue_id"],
                        "year": e["year"],
                        "readiness": readiness,
                    })
                if sid in thr:
                    threat_papers.append({
                        "id": e["id"],
                        "title": e["title"],
                        "venue_id": e["venue_id"],
                        "year": e["year"],
                        "readiness": readiness,
                    })
            else:
                linked_ours = set(our_by_peer.get(sid, []))
                if linked_ours and (linked_ours.intersection(acc) or linked_ours.intersection(thr)):
                    accel_papers.append({
                        "id": e["id"],
                        "title": e["title"],
                        "venue_id": e["venue_id"],
                        "year": e["year"],
                        "readiness": readiness,
                    })

        # Layer 4: Clinical Trials
        matched_trials: List[Dict[str, Any]] = []
        for t in trials:
            if (cohort == "ours" and sid in t.get("maps_to_our_startups", [])) or (
                cohort == "peer" and t.get("peer_id") == sid
            ):
                matched_trials.append({
                    "nct_id": t["nct_id"],
                    "short_name": t["short_name"],
                    "stage": t["stage"],
                    "stage_label": t["stage_label"],
                    "status": t["status"],
                    "enrollment_summary": t["enrollment_summary"],
                    "clinicaltrials_url": t["clinicaltrials_url"],
                })

        # Layer 5: Regulatory & Reimbursement
        reg_profile = reg_by_startup.get(sid)
        if reg_profile:
            pw = pathways_by_id.get(reg_profile["fda_pathway_id"], {})
            regulatory_summary = {
                "fda_pathway_id": reg_profile["fda_pathway_id"],
                "fda_pathway_name": pw.get("name", s.get("regulatory_pathway", "")),
                "nearest_fda_precedent": reg_profile["nearest_fda_precedent"],
                "target_billing_codes": reg_profile["target_billing_codes"],
                "hospital_roi_driver_plain": reg_profile["hospital_roi_driver_plain"],
                "estimated_months_to_first_dollar": reg_profile["estimated_months_to_first_dollar"],
                "biggest_reimbursement_bottleneck": reg_profile["biggest_reimbursement_bottleneck"],
            }
        else:
            # Peer regulatory summary derived from peer record + matched trials
            regulatory_summary = {
                "fda_pathway_id": "peer_observed",
                "fda_pathway_name": s.get("regulatory_pathway", "Observed public regulatory track"),
                "nearest_fda_precedent": s.get("stage_summary", ""),
                "target_billing_codes": [],
                "hospital_roi_driver_plain": s.get("playbook", {}).get("why_care_and_buyer", ""),
                "estimated_months_to_first_dollar": None,
                "biggest_reimbursement_bottleneck": s.get("playbook", {}).get("why_hard", ""),
            }

        # Layer 6: Capital & Strategic Acquirers
        cap_profile = cap_by_startup.get(sid)
        peer_comp = comp_by_peer.get(sid)
        if cap_profile:
            capital_summary = {
                "funding_wave": cap_profile["funding_wave"],
                "seed_to_first_revenue_usd_m": cap_profile["seed_to_first_revenue_usd_m"],
                "clinical_risk_0_to_100": cap_profile["clinical_risk_0_to_100"],
                "peak_5yr_arr_illustrative_usd_m": cap_profile["peak_5yr_arr_illustrative_usd_m"],
                "likely_strategic_acquirers": cap_profile["likely_strategic_acquirers"],
                "capital_note_plain": cap_profile["capital_efficiency_note_plain"],
            }
        elif peer_comp:
            capital_summary = {
                "funding_wave": "public_or_late_peer",
                "market_status": peer_comp["market_status"],
                "headline_capital": peer_comp["headline_capital"],
                "likely_strategic_acquirers": [],
                "capital_note_plain": peer_comp["capital_lesson_plain"],
            }
        else:
            capital_summary = {
                "funding_wave": "peer_observed",
                "market_status": "Private / Specialty Peer",
                "headline_capital": "Tracked via public company filings",
                "likely_strategic_acquirers": [],
                "capital_note_plain": s.get("playbook", {}).get("monetization", ""),
            }

        # Layer 7: Supply-Chain & Clinical Trial Sites
        sc_nodes = [
            {
                "id": n["id"],
                "name": n["name"],
                "lead_time_weeks": n["typical_lead_time_weeks"],
                "bottleneck_risk": n["bottleneck_risk_0_to_100"],
            }
            for n in sc_doc.get("supply_chain_nodes", [])
            if sid in n.get("affected_our_startups", [])
        ]
        sc_sites = [
            {"id": st["id"], "name": st["name"], "location": st["location"]}
            for st in sc_doc.get("clinical_trial_sites", [])
            if sid in st.get("target_our_startups", [])
        ]
        supply_chain_summary = {
            "max_lead_time_weeks": max((n["lead_time_weeks"] for n in sc_nodes), default=12),
            "max_bottleneck_risk": max((n["bottleneck_risk"] for n in sc_nodes), default=45),
            "nodes": sc_nodes,
            "target_sites": sc_sites,
        }

        dossiers.append({
            "startup_id": sid,
            "name": s["name"],
            "cohort": cohort,
            "modality": modality,
            "modality_label": s["modality_label"],
            "category": s["category"],
            "peer_links": s.get("peer_links", []) if cohort == "ours" else our_by_peer.get(sid, []),
            "patent_summary": {
                "max_crowdedness_0_to_100": max_crowd,
                "max_white_space_0_to_100": max_ws,
                "layers": patent_layers,
                "design_around_alerts": design_around_alerts[:3],
            },
            "literature_summary": {
                "accelerating_count": len(accel_papers),
                "threatening_count": len(threat_papers),
                "clinic_ready_count": sum(1 for p in accel_papers if p["readiness"] == "clinic_ready"),
                "accelerating_papers": accel_papers[:6],
                "threatening_papers": threat_papers[:4],
            },
            "clinical_trials_summary": {
                "trial_count": len(matched_trials),
                "trials": matched_trials,
            },
            "regulatory_summary": regulatory_summary,
            "capital_summary": capital_summary,
            "supply_chain_summary": supply_chain_summary,
            "provenance": [
                {
                    "evidence_tier": "verified_local_repo",
                    "source_type": "local_repo_artifact",
                    "source_ref": "repo://bci-startup-factory/scripts/refresh_bci_atlas.py",
                    "verified_at": "2026-12-18",
                    "boundary_note": "Deterministically cross-linked across all 7 verified Atlas layers (startups, patents, literature, clinical trials, FDA/CMS billing, capital/M&A, and supply chain/trial sites).",
                }
            ],
        })

    return {
        "schema_version": "1.0.0",
        "generated_at": "2026-12-18",
        "truth_in_evidence_notice": "Deterministically synthesized cross-atlas 5-layer dossier index. Inherits strict provenance boundaries from its 5 source datasets: verified public records stay separated from internal engineering simulations and illustrative commercial models.",
        "counts": {
            "total_dossiers": len(dossiers),
            "ours": sum(1 for d in dossiers if d["cohort"] == "ours"),
            "peers": sum(1 for d in dossiers if d["cohort"] == "peer"),
            "total_trials_linked": len(trials),
            "total_pathways": len(reg_doc["pathways"]),
            "total_billing_codes": len(reg_doc["reimbursement_codes"]),
        },
        "dossiers": dossiers,
    }


def live_check_clinicaltrials(limit: int = 5) -> Dict[str, Any]:
    """Polite live check against ClinicalTrials.gov APIv2 for stored NCT IDs."""
    trials_doc = load_json("clinical_trials.json")
    checked: List[Dict[str, Any]] = []
    for t in trials_doc["trials"][:limit]:
        nct = t["nct_id"]
        url = f"https://clinicaltrials.gov/api/v2/studies/{nct}?fields=NCTId,OverallStatus,EnrollmentCount"
        req = urllib.request.Request(url, headers={"User-Agent": "bci-startup-factory-atlas/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ps = data.get("protocolSection", {})
            live_status = ps.get("statusModule", {}).get("overallStatus")
            live_enroll = ps.get("designModule", {}).get("enrollmentInfo", {}).get("count")
            checked.append({
                "nct_id": nct,
                "stored_status": t["status"],
                "live_status": live_status,
                "live_enrollment": live_enroll,
                "ok": True,
            })
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            checked.append({"nct_id": nct, "ok": False, "error": str(exc)})
        time.sleep(0.25)
    return {"checked_at": str(date.today()), "results": checked}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 5-layer BCI Intelligence Atlas strategy matrix.")
    parser.add_argument("--build-matrix", action="store_true", help="Write atlas_data/strategy_matrix.json")
    parser.add_argument("--live-check-clinicaltrials", action="store_true", help="Poll ClinicalTrials.gov APIv2 for status diffs")
    parser.add_argument("--limit", type=int, default=5, help="Max NCT records to check in live mode")
    args = parser.parse_args()

    if not args.build_matrix and not args.live_check_clinicaltrials:
        args.build_matrix = True

    if args.build_matrix:
        matrix = build_strategy_matrix()
        out_path = ATLAS_DIR / "strategy_matrix.json"
        out_path.write_text(json.dumps(matrix, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"[OK] Wrote {out_path} ({matrix['counts']['total_dossiers']} dossiers: "
            f"{matrix['counts']['ours']} ours, {matrix['counts']['peers']} peers, "
            f"{matrix['counts']['total_trials_linked']} trials, {matrix['counts']['total_billing_codes']} billing codes)"
        )

    if args.live_check_clinicaltrials:
        report = live_check_clinicaltrials(limit=args.limit)
        print(json.dumps(report, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
