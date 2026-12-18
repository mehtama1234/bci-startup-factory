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
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "structuredContent": res},
        }

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}
