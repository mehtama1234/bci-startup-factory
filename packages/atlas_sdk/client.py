"""Typed, zero-dependency Python SDK & JSON-RPC 2.0 MCP handler for the 7-Layer BCI Intelligence Atlas.

Layers covered:
  1. Startups (15 NeuroForge + 23 real-world BCI peers)
  2. Patents (6 technology layers, 27 verified families)
  3. Literature (14 journals/conferences, 30 verified entries)
  4. Clinical Trials (22 verified ClinicalTrials.gov NCTs)
  5. FDA Regulatory Pathways & CMS Medicare Billing Codes
  6. Capital Comps, Strategic Acquirers & 60-Month Portfolio Simulation
  7. Physical Supply-Chain Nodes & Academic Clinical Trial Sites
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_ATLAS_DIR = Path(__file__).resolve().parents[2] / "atlas_data"

ATLAS_MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "atlas_search",
        "description": "Search across all 38 BCI startups, 22 verified NCT trials, 27 patent families, and 30 literature entries.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Free-text search term (e.g. 'Synchron', 'K242618', 'ultrasound')."},
                "cohort": {"type": "string", "enum": ["all", "ours", "peer"], "default": "all"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "atlas_get_dossier",
        "description": "Retrieve the complete 7-layer strategic dossier for any of the 38 BCI startups or real-world peers.",
        "inputSchema": {
            "type": "object",
            "properties": {"startup_id": {"type": "string"}},
            "required": ["startup_id"],
        },
    },
    {
        "name": "atlas_compare_startups",
        "description": "Compare 2 or 3 BCI startups side by side across all 7 diligence layers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "startup_ids": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 3}
            },
            "required": ["startup_ids"],
        },
    },
    {
        "name": "atlas_check_patent_layer",
        "description": "Inspect crowded claim zones, white space, verified patent families, and design-around notes for a BCI layer.",
        "inputSchema": {
            "type": "object",
            "properties": {"layer_id": {"type": "string"}},
            "required": ["layer_id"],
        },
    },
    {
        "name": "atlas_simulate_portfolio",
        "description": "Simulate which of our 15 BCI startups fit inside a given studio capital budget ($M) and funding waves.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "budget_usd_m": {"type": "number", "default": 120.0},
                "waves": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["wave_1_fast_cash", "wave_2_de_novo_hde", "wave_3_class_iii_pma"],
                },
            },
        },
    },
    {
        "name": "atlas_supply_chain_bottlenecks",
        "description": "Inspect physical BCI foundry, hermetic packaging, GLP CRO, and academic trial-site bottlenecks and pooling savings.",
        "inputSchema": {
            "type": "object",
            "properties": {"startup_id": {"type": "string", "description": "Optional startup slug to filter bottlenecks."}},
        },
    },
    {
        "name": "atlas_score_new_venture",
        "description": "Score a proposed new BCI startup concept across all 7 layers (peer overlap, patent risk, science readiness, clinical NCT bar, FDA/CMS path, capital fit, supply chain).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "venture_name": {"type": "string", "default": "Custom BCI Concept"},
                "modality": {"type": "string", "default": "ecog"},
                "fda_pathway_id": {"type": "string", "default": "510k"},
                "budget_usd_m": {"type": "number", "default": 20.0},
            },
            "required": ["modality", "fda_pathway_id"],
        },
    },
    {
        "name": "atlas_verify_integrity",
        "description": "Verify SHA-256 cryptographic checksums across all canonical Atlas datasets and docs/atlas_data/ parity.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "atlas_query_knowledge_graph",
        "description": "Traverse the plain-English BCI Knowledge Graph (Problem Clusters <-> Solution Clusters <-> Research SOTA <-> Patent Layers <-> 38 Startups).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "node_id": {"type": "string", "description": "Optional node ID (e.g. 'prob_paralysis_speech', 'sol_surface_vascular', 'res_speech_drift', 'pat_electrodes_biomaterials')."}
            },
        },
    },
]


class BCIAtlasClient:
    """Deterministic local reader & query engine for atlas_data/*.json."""

    def __init__(self, atlas_dir: Optional[Path] = None) -> None:
        self.atlas_dir = Path(atlas_dir) if atlas_dir else DEFAULT_ATLAS_DIR

    def _load(self, name: str) -> Dict[str, Any]:
        return json.loads((self.atlas_dir / name).read_text(encoding="utf-8"))

    def search(self, query: str, cohort: str = "all", limit: int = 10) -> Dict[str, Any]:
        q = (query or "").strip().lower()
        startups = self._load("startups.json")["startups"]
        trials = self._load("clinical_trials.json")["trials"]
        patents = self._load("patents.json")["layers"]
        lit = self._load("literature.json")["entries"]

        s_hits = [
            {"id": s["id"], "name": s["name"], "cohort": s["cohort"], "modality": s["modality"]}
            for s in startups
            if (cohort == "all" or s["cohort"] == cohort)
            and (not q or q in json.dumps(s).lower())
        ][:limit]
        t_hits = [
            {"nct_id": t["nct_id"], "short_name": t["short_name"], "stage": t["stage"], "sponsor": t["sponsor"]}
            for t in trials
            if not q or q in json.dumps(t).lower()
        ][:limit]
        p_hits = [
            {"layer_id": l["id"], "publication_number": f["publication_number"], "assignee": f["assignee"], "title": f["title"]}
            for l in patents
            for f in l.get("verified_families", [])
            if not q or q in json.dumps(f).lower()
        ][:limit]
        l_hits = [
            {"id": e["id"], "title": e["title"], "venue_id": e["venue_id"], "year": e["year"], "readiness": e["translation_readiness"]}
            for e in lit
            if not q or q in json.dumps(e).lower()
        ][:limit]
        return {
            "query": query,
            "counts": {"startups": len(s_hits), "trials": len(t_hits), "patents": len(p_hits), "literature": len(l_hits)},
            "startups": s_hits,
            "trials": t_hits,
            "patents": p_hits,
            "literature": l_hits,
        }

    def get_dossier(self, startup_id: str) -> Optional[Dict[str, Any]]:
        matrix = self._load("strategy_matrix.json")
        startups = self._load("startups.json")
        d = next((x for x in matrix["dossiers"] if x["startup_id"] == startup_id), None)
        s = next((x for x in startups["startups"] if x["id"] == startup_id), None)
        if not d or not s:
            return None
        return {"startup": s, "dossier": d, "truth_in_evidence_notice": matrix["truth_in_evidence_notice"]}

    def compare_startups(self, startup_ids: List[str]) -> Dict[str, Any]:
        items = []
        for sid in startup_ids[:3]:
            res = self.get_dossier(sid)
            if res:
                items.append(res)
        return {"requested": startup_ids, "found": len(items), "comparisons": items}

    def check_patent_layer(self, layer_id: str) -> Optional[Dict[str, Any]]:
        patents = self._load("patents.json")
        layer = next((l for l in patents["layers"] if l["id"] == layer_id), None)
        if not layer:
            return None
        return {"not_legal_advice_notice": patents["not_legal_advice_notice"], "layer": layer}

    def simulate_portfolio(self, budget_usd_m: float = 120.0, waves: Optional[List[str]] = None) -> Dict[str, Any]:
        cap = self._load("capital_ma.json")
        allowed = set(waves or ["wave_1_fast_cash", "wave_2_de_novo_hde", "wave_3_class_iii_pma"])
        eligible = sorted(
            [p for p in cap["startup_capital_profiles"] if p["funding_wave"] in allowed],
            key=lambda p: p["estimated_months_to_first_dollar"],
        )
        funded, waiting = [], []
        spent = 0.0
        total_arr = 0.0
        for p in eligible:
            cost = float(p["seed_to_first_revenue_usd_m"])
            if spent + cost <= float(budget_usd_m):
                funded.append(p)
                spent += cost
                total_arr += float(p["peak_5yr_arr_illustrative_usd_m"])
            else:
                waiting.append(p)
        return {
            "budget_usd_m": float(budget_usd_m),
            "deployed_usd_m": round(spent, 2),
            "remaining_usd_m": round(float(budget_usd_m) - spent, 2),
            "funded_count": len(funded),
            "waiting_count": len(waiting),
            "combined_5yr_arr_illustrative_usd_m": round(total_arr, 2),
            "funded_startups": [p["startup_id"] for p in funded],
            "waiting_startups": [p["startup_id"] for p in waiting],
            "evidence_tier": "illustrative_commercial_model",
        }

    def supply_chain_bottlenecks(self, startup_id: Optional[str] = None) -> Dict[str, Any]:
        sc = self._load("supply_chain_sites.json")
        nodes = sc["supply_chain_nodes"]
        sites = sc["clinical_trial_sites"]
        if startup_id:
            nodes = [n for n in nodes if startup_id in n.get("affected_our_startups", [])]
            sites = [s for s in sites if startup_id in s.get("target_our_startups", [])]
        return {
            "startup_filter": startup_id,
            "supply_chain_nodes": nodes,
            "clinical_trial_sites": sites,
            "truth_in_evidence_notice": sc["truth_in_evidence_notice"],
        }

    def score_new_venture(
        self,
        modality: str,
        fda_pathway_id: str = "510k",
        budget_usd_m: float = 20.0,
        venture_name: str = "Custom BCI Concept",
    ) -> Dict[str, Any]:
        startups = self._load("startups.json")["startups"]
        patents = self._load("patents.json")["layers"]
        lit = self._load("literature.json")["entries"]
        trials = self._load("clinical_trials.json")["trials"]
        reg = self._load("regulatory_reimbursement.json")
        sc = self._load("supply_chain_sites.json")

        same_mod_ours = [s for s in startups if s["cohort"] == "ours" and s["modality"] == modality]
        same_mod_peers = [s for s in startups if s["cohort"] == "peer" and s["modality"] == modality]
        mod_trials = [t for t in trials if t["modality"] == modality]
        mod_lit = [e for e in lit if e.get("modality") == modality]
        clinic_ready_lit = sum(1 for e in mod_lit if e.get("translation_readiness") == "clinic_ready")

        pw = next((p for p in reg["pathways"] if p["id"] == fda_pathway_id), reg["pathways"][0])
        req_cost = float(pw["typical_evidence_cost_usd_m"])
        capital_fit_ratio = round(min(2.0, float(budget_usd_m) / max(1.0, req_cost)), 2)

        # Pick highest-crowdedness relevant patent layer
        pat_layer = patents[0]
        if modality in ("tfus", "bbb_fus"):
            pat_layer = next((l for l in patents if l["id"] == "focused_ultrasound_bbb"), pat_layer)
        elif modality in ("closed_loop_rns", "bioelectronic_vns", "directional_dbs", "spinal_bci"):
            pat_layer = next((l for l in patents if l["id"] == "closed_loop_stimulation"), pat_layer)
        elif modality in ("cmos_afe", "rapid_icu_eeg", "noninvasive_eeg", "td-fnirs"):
            pat_layer = next((l for l in patents if l["id"] == "cmos_afe_decoders"), pat_layer)

        # Deterministic composite feasibility score (0-100)
        crowd_penalty = int(pat_layer["crowdedness_score_0_to_100"]) * 0.25
        trial_penalty = int(pw["clinical_trial_burden_0_to_100"]) * 0.30
        cap_bonus = min(30.0, capital_fit_ratio * 22.0)
        sci_bonus = min(20.0, clinic_ready_lit * 6.0 + len(mod_lit) * 2.0)
        ws_bonus = int(pat_layer["white_space_score_0_to_100"]) * 0.20
        score = max(12, min(96, round(45.0 - crowd_penalty - trial_penalty + cap_bonus + sci_bonus + ws_bonus)))

        verdict = (
            "STRONG_WEDGE_READY"
            if score >= 70 and capital_fit_ratio >= 0.85
            else "VIABLE_WITH_PARTNER_OR_GRANT"
            if score >= 50
            else "HIGH_CAPITAL_AND_CLINICAL_BARRIER"
        )
        return {
            "venture_name": venture_name,
            "modality": modality,
            "fda_pathway_id": pw["id"],
            "fda_pathway_name": pw["name"],
            "budget_usd_m": float(budget_usd_m),
            "typical_evidence_cost_usd_m": req_cost,
            "capital_fit_ratio": capital_fit_ratio,
            "feasibility_score_0_to_100": score,
            "verdict": verdict,
            "peer_overlap": [s["name"] for s in same_mod_peers],
            "our_fleet_overlap": [s["name"] for s in same_mod_ours],
            "patent_layer": pat_layer["name"],
            "patent_crowdedness": pat_layer["crowdedness_score_0_to_100"],
            "patent_white_space": pat_layer["white_space_score_0_to_100"],
            "top_design_around_note": (pat_layer.get("design_around_notes") or [""])[0],
            "science_papers_matched": len(mod_lit),
            "clinic_ready_papers": clinic_ready_lit,
            "benchmark_ncts": [t["nct_id"] for t in mod_trials[:5]],
            "estimated_months_to_reimbursement": pw["time_to_reimbursement_months"],
            "top_supply_chain_lead_weeks": max(n["typical_lead_time_weeks"] for n in sc["supply_chain_nodes"]),
            "evidence_tier": "illustrative_commercial_model",
        }

    def verify_integrity(self) -> Dict[str, Any]:
        import hashlib
        manifest_path = self.atlas_dir / "atlas_manifest.json"
        if not manifest_path.is_file():
            return {"ok": False, "error": "atlas_manifest.json not generated yet"}
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        mismatches = []
        for fname, expected_sha in (manifest.get("atlas_data_sha256") or {}).items():
            p = self.atlas_dir / fname
            if not p.is_file():
                mismatches.append(f"missing:{fname}")
                continue
            actual = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()  # line-ending neutral (Windows autocrlf vs Linux)
            if actual != expected_sha:
                mismatches.append(f"drift:{fname}")
        return {
            "ok": len(mismatches) == 0,
            "verified_files": len(manifest.get("atlas_data_sha256") or {}),
            "verified_static_memos": manifest.get("static_memo_count", 0),
            "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "mismatches": mismatches,
        }

    def query_knowledge_graph(self, node_id: Optional[str] = None) -> Dict[str, Any]:
        kg = self._load("knowledge_graph.json")
        nodes_by_id = {n["id"]: n for n in kg["nodes"]}
        if not node_id:
            return {
                "counts": kg["counts"],
                "problem_clusters": [n for n in kg["nodes"] if n["layer"] == "problem_cluster"],
                "solution_clusters": [n for n in kg["nodes"] if n["layer"] == "solution_cluster"],
                "research_sota": [n for n in kg["nodes"] if n["layer"] == "research_sota"],
                "patent_clusters": [n for n in kg["nodes"] if n["layer"] == "patent_cluster"],
            }
        root = nodes_by_id.get(node_id)
        if not root:
            return {"error": f"Unknown node_id: {node_id}", "counts": kg["counts"]}
        fwd = {node_id}
        bwd = {node_id}
        for _ in range(3):
            for e in kg["edges"]:
                sn = nodes_by_id.get(e["source"])
                tn = nodes_by_id.get(e["target"])
                if not sn or not tn or sn["layer"] == "startup" or tn["layer"] == "startup":
                    continue
                if e["source"] in fwd:
                    fwd.add(e["target"])
                if e["target"] in bwd:
                    bwd.add(e["source"])
        visited = fwd | bwd
        connected_startups = [
            n for n in kg["nodes"]
            if n["layer"] == "startup" and any(
                e["source"] == n["id"] and (
                    e["target"] == node_id if root["layer"] in ("problem_cluster", "solution_cluster")
                    else (e["target"] in visited and nodes_by_id[e["target"]]["layer"] == "solution_cluster")
                )
                for e in kg["edges"]
            )
        ]
        return {
            "selected": root,
            "connected_nodes": [nodes_by_id[nid] for nid in visited if nid != node_id],
            "connected_startups": connected_startups,
            "truth_in_evidence_notice": kg["truth_in_evidence_notice"],
        }


def handle_atlas_mcp_request(payload: Dict[str, Any], atlas_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Handle JSON-RPC 2.0 MCP requests (tools/list and tools/call) for the 7-layer BCI Atlas."""
    req_id = payload.get("id", 1)
    method = payload.get("method", "")
    params = payload.get("params") or {}
    client = BCIAtlasClient(atlas_dir=atlas_dir)

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "bci-intelligence-atlas-mcp", "version": "4.0.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": ATLAS_MCP_TOOLS}}

    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        if name == "atlas_search":
            res = client.search(args.get("query", ""), cohort=args.get("cohort", "all"), limit=int(args.get("limit", 10)))
        elif name == "atlas_get_dossier":
            res = client.get_dossier(args.get("startup_id", ""))
            if res is None:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Unknown startup_id"}}
        elif name == "atlas_compare_startups":
            res = client.compare_startups(list(args.get("startup_ids") or []))
        elif name == "atlas_check_patent_layer":
            res = client.check_patent_layer(args.get("layer_id", ""))
            if res is None:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Unknown layer_id"}}
        elif name == "atlas_simulate_portfolio":
            res = client.simulate_portfolio(
                budget_usd_m=float(args.get("budget_usd_m", 120.0)),
                waves=args.get("waves"),
            )
        elif name == "atlas_supply_chain_bottlenecks":
            res = client.supply_chain_bottlenecks(startup_id=args.get("startup_id"))
        elif name == "atlas_score_new_venture":
            res = client.score_new_venture(
                modality=args.get("modality", "ecog"),
                fda_pathway_id=args.get("fda_pathway_id", "510k"),
                budget_usd_m=float(args.get("budget_usd_m", 20.0)),
                venture_name=args.get("venture_name", "Custom BCI Concept"),
            )
        elif name == "atlas_verify_integrity":
            res = client.verify_integrity()
        elif name == "atlas_query_knowledge_graph":
            res = client.query_knowledge_graph(node_id=args.get("node_id"))
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "structuredContent": res},
        }

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}
