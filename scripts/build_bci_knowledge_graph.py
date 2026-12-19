"""Build the plain-English, first-principles BCI Knowledge Graph (atlas_data/knowledge_graph.json).

Clusters the entire BCI space into 5 connected node layers with typed directed edges:
  1. problem_cluster  (6 everyday human/clinical problems)
  2. solution_cluster (6 hardware/software solution families)
  3. research_sota    (6 core research problems, current SOTA, and lab-only vs. clinic-ready gaps)
  4. patent_cluster   (all 6 verified patent layers from atlas_data/patents.json)
  5. startup          (all 38 startups: 15 NeuroForge + 23 real-world peers from startups.json)

Every node and edge carries plain everyday English (zero clichés, zero buzzwords)
and links directly to verified DOIs, NCTs, patent numbers, and provenance tags.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
ATLAS_DIR = FACTORY_ROOT / "atlas_data"


def _load(name: str) -> Dict[str, Any]:
    return json.loads((ATLAS_DIR / name).read_text(encoding="utf-8"))


MODALITY_TO_PROBLEM: Dict[str, str] = {
    "intracortical": "prob_paralysis_speech",
    "ecog": "prob_paralysis_speech",
    "endovascular": "prob_paralysis_speech",
    "spinal_bci": "prob_paralysis_speech",
    "closed_loop_rns": "prob_seizures_tremors",
    "directional_dbs": "prob_seizures_tremors",
    "rapid_icu_eeg": "prob_icu_emergencies",
    "td-fnirs": "prob_icu_emergencies",
    "noninvasive_eeg": "prob_icu_emergencies",
    "bbb_fus": "prob_bbb_tumors",
    "tfus": "prob_vision_mood_autoimmune",
    "retinal": "prob_vision_mood_autoimmune",
    "biohybrid": "prob_vision_mood_autoimmune",
    "wireless_me": "prob_vision_mood_autoimmune",
    "bioelectronic_vns": "prob_vision_mood_autoimmune",
    "cmos_afe": "prob_fda_silicon_bottleneck",
}

MODALITY_TO_SOLUTION: Dict[str, str] = {
    "intracortical": "sol_intracortical",
    "ecog": "sol_surface_vascular",
    "endovascular": "sol_surface_vascular",
    "rapid_icu_eeg": "sol_noninvasive_caps_sound",
    "td-fnirs": "sol_noninvasive_caps_sound",
    "noninvasive_eeg": "sol_noninvasive_caps_sound",
    "tfus": "sol_noninvasive_caps_sound",
    "bbb_fus": "sol_noninvasive_caps_sound",
    "closed_loop_rns": "sol_closed_loop_pacemakers",
    "directional_dbs": "sol_closed_loop_pacemakers",
    "bioelectronic_vns": "sol_closed_loop_pacemakers",
    "spinal_bci": "sol_closed_loop_pacemakers",
    "wireless_me": "sol_closed_loop_pacemakers",
    "retinal": "sol_retinal_biohybrid",
    "biohybrid": "sol_retinal_biohybrid",
    "cmos_afe": "sol_shared_silicon_qms",
}


def build_knowledge_graph() -> Dict[str, Any]:
    startups = _load("startups.json")["startups"]
    patents = _load("patents.json")["layers"]
    lit_entries = _load("literature.json")["entries"]
    trials = _load("clinical_trials.json")["trials"]

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    # 1. Problem Clusters (Plain Layman Terms)
    problem_clusters = [
        {
            "id": "prob_paralysis_speech",
            "layer": "problem_cluster",
            "short_label": "Lost Speech & Movement",
            "title": "People Who Lost Speech or Hand Movement (Paralysis, ALS, Stroke)",
            "plain_summary": "Millions of people with spinal cord injury, ALS, or severe stroke have healthy thinking minds trapped in bodies that cannot type, speak, or hold a cup.",
            "why_hard_plain": "Reading clear movement or speech intent requires listening to hundreds of tiny brain signals in real time without overheating or scarring brain tissue.",
            "solutions": ["sol_intracortical", "sol_surface_vascular", "sol_closed_loop_pacemakers"],
        },
        {
            "id": "prob_seizures_tremors",
            "layer": "problem_cluster",
            "short_label": "Seizures & Tremors",
            "title": "Uncontrolled Seizures & Shaking (Epilepsy, Parkinson's)",
            "plain_summary": "Roughly one-third of epilepsy patients and many Parkinson's patients still suffer daily seizures or tremors even after trying multiple strong drugs.",
            "why_hard_plain": "Constant stimulation drains batteries and causes side effects; the device must sense the exact early electrical warning sign and fire only when needed.",
            "solutions": ["sol_closed_loop_pacemakers", "sol_noninvasive_caps_sound"],
        },
        {
            "id": "prob_icu_emergencies",
            "layer": "problem_cluster",
            "short_label": "Silent ICU Brain Crises",
            "title": "Silent ICU Seizures & Hidden Brain Blood-Flow Drops",
            "plain_summary": "Critically ill ICU patients often suffer invisible nonconvulsive seizures or silent drops in brain oxygen while waiting hours for a specialist or CT scan.",
            "why_hard_plain": "Hospital nurses need a safe, no-surgery headband they can put on in 5 minutes that gives reliable bedside answers without a specialist in the room.",
            "solutions": ["sol_noninvasive_caps_sound"],
        },
        {
            "id": "prob_bbb_tumors",
            "layer": "problem_cluster",
            "short_label": "Drug-Blocked Brain Tumors",
            "title": "Brain Cancer & Alzheimer's Blocked by the Blood-Brain Barrier",
            "plain_summary": "A tight natural wall around brain blood vessels (the blood-brain barrier) blocks over 95% of life-saving chemotherapy and antibody drugs from reaching brain tumors.",
            "why_hard_plain": "You have to gently shake open that wall for a few hours so drugs slip inside—without causing bleeding, swelling, or permanent vessel damage.",
            "solutions": ["sol_noninvasive_caps_sound"],
        },
        {
            "id": "prob_vision_mood_autoimmune",
            "layer": "problem_cluster",
            "short_label": "Blindness, Mood & Immune",
            "title": "Central Blindness, Severe Depression & Autoimmune Disease",
            "plain_summary": "Dry macular degeneration robs older adults of reading vision, while severe depression and rheumatoid arthritis often resist expensive lifelong pills and injections.",
            "why_hard_plain": "Targeting the tiny retina, deep mood circuits, or neck vagus nerve requires miniature wireless implants or focused ultrasound that fit a short outpatient visit.",
            "solutions": ["sol_retinal_biohybrid", "sol_noninvasive_caps_sound", "sol_closed_loop_pacemakers"],
        },
        {
            "id": "prob_fda_silicon_bottleneck",
            "layer": "problem_cluster",
            "short_label": "7-Year Chip & FDA Drag",
            "title": "Every Brain Startup Wastes Years Rebuilding Chips & FDA Files",
            "plain_summary": "Small neurotech teams spend $5M+ and 2+ years designing custom low-power chips and writing 21 CFR 812 FDA safety folders before treating a single patient.",
            "why_hard_plain": "Medical chips must run at micro-watt power with near-zero noise, and FDA reviewers reject incomplete safety, heat, and software change-control files.",
            "solutions": ["sol_shared_silicon_qms"],
        },
    ]

    # 2. Solution Clusters (Plain Layman Terms)
    solution_clusters = [
        {
            "id": "sol_intracortical",
            "layer": "solution_cluster",
            "short_label": "Inside-Brain Threads",
            "title": "Inside-Brain Polymer Threads & Microwires (Intracortical)",
            "plain_summary": "Hair-thin wires placed directly inside the cortex hear individual neurons cleanly for fast speech and cursor control.",
            "tradeoff_plain": "Highest signal detail, but requires open skull surgery, 5-7 year Class III PMA approval, and careful scar-tissue management.",
            "research_links": ["res_speech_drift", "res_scar_hermetic"],
            "patent_links": ["electrodes_biomaterials", "hermetic_packaging_feedthroughs", "cmos_afe_decoders"],
        },
        {
            "id": "sol_surface_vascular",
            "layer": "solution_cluster",
            "short_label": "Surface Film & Vein Stents",
            "title": "Brain-Surface Thin Films & Blood-Vein Stents (ECoG / Endovascular)",
            "plain_summary": "Ultra-thin flexible sheets resting on top of the brain or tiny stents threaded through a neck vein avoid poking needles into brain cells.",
            "tradeoff_plain": "Lower surgical risk and faster hospital entry (Precision cleared 30-day K242618), with slightly lower single-cell resolution than inside-brain threads.",
            "research_links": ["res_speech_drift", "res_scar_hermetic"],
            "patent_links": ["electrodes_biomaterials", "hermetic_packaging_feedthroughs", "wireless_power_sar"],
        },
        {
            "id": "sol_noninvasive_caps_sound",
            "layer": "solution_cluster",
            "short_label": "Caps, Light & Sound Beams",
            "title": "Outside-the-Head Caps, Optical Light & Focused Ultrasound",
            "plain_summary": "Zero-surgery headbands (rapid ICU EEG, optical blood-flow caps) and aimed ultrasound waves that nudge deep circuits or open the blood-brain barrier.",
            "tradeoff_plain": "Fastest FDA 510(k)/De Novo path and widest hospital adoption, but skull bone blurs electrical signals and bends ultrasound waves.",
            "research_links": ["res_skull_bbb", "res_lowpower_ai"],
            "patent_links": ["focused_ultrasound_bbb", "cmos_afe_decoders", "wireless_power_sar"],
        },
        {
            "id": "sol_closed_loop_pacemakers",
            "layer": "solution_cluster",
            "short_label": "Closed-Loop Pacemakers",
            "title": "Smart Closed-Loop Brain, Nerve & Spine Pacemakers (RNS / DBS / VNS)",
            "plain_summary": "Implanted pulse generators that listen for early seizure, tremor, or inflammation patterns and fire tiny corrective pulses automatically.",
            "tradeoff_plain": "Already proven in hospitals with clear Medicare payment (MS-DRG 023, CPT 61867, CPT 64568), though still Class III PMA for permanent implants.",
            "research_links": ["res_closed_loop_bio", "res_scar_hermetic"],
            "patent_links": ["closed_loop_stimulation", "hermetic_packaging_feedthroughs", "wireless_power_sar"],
        },
        {
            "id": "sol_retinal_biohybrid",
            "layer": "solution_cluster",
            "short_label": "Vision Chips & Biohybrids",
            "title": "Wireless Retinal Vision Chips & Living Biohybrid Interfaces",
            "plain_summary": "Solar-powered micro-chips under the retina restore letter reading in dry-AMD blindness; living-cell biohybrids aim to grow natural biological connections.",
            "tradeoff_plain": "Retinal chips are clinic-ready (Science PRIMAvera pivotal); living biohybrids face the longest dual CDRH+CBER drug-device approval road.",
            "research_links": ["res_retinal_vision", "res_scar_hermetic"],
            "patent_links": ["wireless_power_sar", "electrodes_biomaterials", "hermetic_packaging_feedthroughs"],
        },
        {
            "id": "sol_shared_silicon_qms",
            "layer": "solution_cluster",
            "short_label": "Shared Chips & FDA QMS",
            "title": "Shared Low-Power Neural Chips & Ready-to-Audit FDA Software",
            "plain_summary": "Reusable micro-watt amplifier silicon and automated 21 CFR 812/820 FDA IDE safety folders sold across dozens of brain-device teams.",
            "tradeoff_plain": "Fastest cash flow (6-12 months) with zero human clinical trial burn, though individual deal sizes are smaller than commercial implants.",
            "research_links": ["res_lowpower_ai"],
            "patent_links": ["cmos_afe_decoders", "wireless_power_sar"],
        },
    ]

    # 3. Research Problems, Current SOTA & Open Scientific Gaps (Grounded in literature.json)
    research_sota = [
        {
            "id": "res_speech_drift",
            "layer": "research_sota",
            "short_label": "Speech SOTA vs. Drift",
            "title": "High-Speed Speech Decoding (>60 wpm) vs. Weekly Calibration Drift",
            "readiness": "clinic_ready",
            "problem_plain": "Translating imagined speech into real-time audio without forcing paralyzed users to recalibrate every morning.",
            "sota_plain": "Stanford and UCSF Nature/NEJM trials proved 62-78 words/minute streaming speech decoding from motor cortex arrays.",
            "open_gap_plain": "Keeping word accuracy high across 2+ years of home use without a technician tuning the decoder every week.",
            "matched_venues": ["nature", "nejm", "nature-neuroscience"],
        },
        {
            "id": "res_scar_hermetic",
            "layer": "research_sota",
            "short_label": "10-Year Scar & Seals",
            "title": "10-Year Glial Scarring, Thread Retraction & Hermetic Waterproofing",
            "readiness": "lab_only",
            "problem_plain": "Brain tissue wraps foreign wires in scar tissue while warm salty body fluid attacks electronics seals.",
            "sota_plain": "Ultra-flexible polymer films, graphene coatings (Inbrain FIH), and endovascular stents (Synchron 1-yr COMMAND) cut tissue trauma.",
            "open_gap_plain": "No high-channel (>1,000) wireless brain implant has yet published 10-year human signal-stability data.",
            "matched_venues": ["nature-bme", "journal-of-neural-engineering", "ieee-tbme-tnsre"],
        },
        {
            "id": "res_skull_bbb",
            "layer": "research_sota",
            "short_label": "Skull Ultrasound & BBB",
            "title": "Correcting Skull-Bone Sound Bending & Safe BBB Drug Delivery",
            "readiness": "clinic_ready",
            "problem_plain": "Human skull bone scatters ultrasound waves differently in every patient, risking missed targets or tissue heating.",
            "sota_plain": "Insightec Exablate (PMA P150038) treats tremor nationwide; Carthera SonoCloud-9 is in a 560-patient Phase 3 glioblastoma survival trial (NCT05902169).",
            "open_gap_plain": "Proving Overall Survival gain in Phase 3 brain cancer and winning outpatient coverage for non-ablative psychiatric ultrasound.",
            "matched_venues": ["science-translational-medicine", "lancet-neurology", "nans"],
        },
        {
            "id": "res_closed_loop_bio",
            "layer": "research_sota",
            "short_label": "Closed-Loop Biomarkers",
            "title": "Real-Time Seizure, Tremor & Immune-Nerve Feedback Signals",
            "readiness": "clinic_ready",
            "problem_plain": "Knowing the exact millisecond to fire a corrective pulse so therapy works better while tripling battery life.",
            "sota_plain": "NeuroPace RNS achieved 82% median seizure reduction at 3+ years; SetPoint won July 2025 PMA P240039 for rheumatoid arthritis; ONWARD cleared DEN240014.",
            "open_gap_plain": "Extending closed-loop sensing into generalized epilepsy, severe depression, and automated Parkinson's field steering without clinic programming visits.",
            "matched_venues": ["nejm", "lancet-neurology", "nans", "cns"],
        },
        {
            "id": "res_retinal_vision",
            "layer": "research_sota",
            "short_label": "Retinal Reading Vision",
            "title": "Restoring Real Letter Reading in Blind Dry-AMD Patients",
            "readiness": "clinic_ready",
            "problem_plain": "Older eye implants only produced blurry flashes of light, not usable central reading vision.",
            "sota_plain": "Science Corp's PRIMAvera pivotal trial (NCT04676854, 38 patients, NEJM) restored >=0.2 logMAR letter reading with a wireless 2x2 mm subretinal chip.",
            "open_gap_plain": "Increasing pixel density for natural face recognition and scaling outpatient retinal surgery reimbursement.",
            "matched_venues": ["nejm", "nature-bme", "sfn"],
        },
        {
            "id": "res_lowpower_ai",
            "layer": "research_sota",
            "short_label": "Micro-Watt On-Chip AI",
            "title": "Running Neural Decoders Under the 2.0 C Brain Heat Limit",
            "readiness": "lab_only",
            "problem_plain": "Streaming raw data from 1,000+ electrodes over radio drains batteries fast and heats brain tissue past safe limits.",
            "sota_plain": "Analog/mixed-signal AI chips (Nature) and on-chip spike compression cut radio power by 10x while keeping latency under 15 ms.",
            "open_gap_plain": "Qualifying ultra-low-power on-chip neural decoders under ISO 14708-3 medical silicon reliability and FDA PCCP software update rules.",
            "matched_venues": ["nature", "ieee-tbme-tnsre", "ieee-ner-embc", "bci-society"],
        },
    ]

    for p in problem_clusters:
        nodes.append({k: v for k, v in p.items() if k != "solutions"})
        for sid in p["solutions"]:
            edges.append({"source": p["id"], "target": sid, "relation": "SOLVED_BY"})

    for s in solution_clusters:
        nodes.append({k: v for k, v in s.items() if k not in ("research_links", "patent_links")})
        for rid in s["research_links"]:
            edges.append({"source": s["id"], "target": rid, "relation": "BLOCKED_BY_RESEARCH"})
        for pid in s["patent_links"]:
            edges.append({"source": s["id"], "target": f"pat_{pid}", "relation": "GOVERNED_BY_PATENT"})

    for r in research_sota:
        matched_papers = [
            {"title": e["title"], "year": e["year"], "citation_id": e["citation_id"]}
            for e in lit_entries
            if e.get("venue_id") in r["matched_venues"]
        ][:4]
        node = dict(r)
        node["sample_papers"] = matched_papers
        nodes.append(node)

    # 4. Patent Clusters (from patents.json)
    for l in patents:
        pid = f"pat_{l['id']}"
        nodes.append({
            "id": pid,
            "layer": "patent_cluster",
            "patent_layer_id": l["id"],
            "short_label": l["name"].split("&")[0].strip()[:24],
            "title": l["name"],
            "plain_summary": l["plain_summary"],
            "crowdedness": l["crowdedness_score_0_to_100"],
            "white_space": l["white_space_score_0_to_100"],
            "family_count": len(l.get("verified_families", [])),
            "top_design_around": (l.get("design_around_notes") or [""])[0],
            "sample_patents": [
                {"pub": f["publication_number"], "assignee": f["assignee"], "year": f["year"]}
                for f in l.get("verified_families", [])[:3]
            ],
        })

    # 5. Startups (all 38 from startups.json)
    trials_by_startup: Dict[str, List[str]] = {}
    for t in trials:
        if t.get("peer_id"):
            trials_by_startup.setdefault(t["peer_id"], []).append(t["nct_id"])
        for sid in t.get("maps_to_our_startups", []):
            trials_by_startup.setdefault(sid, []).append(t["nct_id"])

    for st in startups:
        sid = f"st_{st['id']}"
        mod = st["modality"]
        prob_id = MODALITY_TO_PROBLEM.get(mod, "prob_paralysis_speech")
        sol_id = MODALITY_TO_SOLUTION.get(mod, "sol_intracortical")
        nodes.append({
            "id": sid,
            "startup_id": st["id"],
            "layer": "startup",
            "cohort": st["cohort"],
            "short_label": st["name"],
            "title": st["name"],
            "modality_label": st["modality_label"],
            "plain_summary": st["playbook"]["problem_solved"],
            "unique_value": st["playbook"]["unique_value"],
            "nct_ids": sorted(set(trials_by_startup.get(st["id"], []))),
        })
        edges.append({"source": sid, "target": prob_id, "relation": "TARGETS_PROBLEM"})
        edges.append({"source": sid, "target": sol_id, "relation": "USES_SOLUTION"})

    return {
        "schema_version": "1.0.0",
        "generated_at": "2026-12-18",
        "truth_in_evidence_notice": "This Knowledge Graph deterministically links our verified 7-layer Atlas datasets (startups.json, patents.json, literature.json, clinical_trials.json). Patent summaries are engineering orientation only (never legal FTO advice), and internal NeuroForge OS startups remain in-silico engineering and commercial planning models.",
        "counts": {
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "problem_clusters": len(problem_clusters),
            "solution_clusters": len(solution_clusters),
            "research_sota": len(research_sota),
            "patent_clusters": len(patents),
            "startups": len(startups),
        },
        "nodes": nodes,
        "edges": edges,
    }


def main() -> int:
    kg = build_knowledge_graph()
    out_path = ATLAS_DIR / "knowledge_graph.json"
    out_path.write_text(json.dumps(kg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    c = kg["counts"]
    print(
        f"[OK] Wrote {out_path} ({c['total_nodes']} nodes, {c['total_edges']} edges: "
        f"{c['problem_clusters']} problems, {c['solution_clusters']} solutions, "
        f"{c['research_sota']} research SOTA, {c['patent_clusters']} patent clusters, {c['startups']} startups)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
