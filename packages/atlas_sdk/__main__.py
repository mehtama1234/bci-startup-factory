"""Zero-dependency CLI for the 7-Layer BCI Intelligence Atlas SDK.

Examples:
  python -m packages.atlas_sdk verify
  python -m packages.atlas_sdk search neuralink
  python -m packages.atlas_sdk compare spikelink-os neuralink paradromics
  python -m packages.atlas_sdk score --modality ecog --pathway 510k --budget 20
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .client import BCIAtlasClient


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m packages.atlas_sdk", description="Sense.Silicon BCI Atlas CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("verify", help="Verify SHA-256 integrity across all 9 canonical Atlas datasets")

    p_search = sub.add_parser("search", help="Search startups across all 38 ventures")
    p_search.add_argument("query", help="Search keyword (e.g. neuralink, ultrasound, 510k)")
    p_search.add_argument("--cohort", default="all", choices=["all", "ours", "peer"])
    p_search.add_argument("--limit", type=int, default=10)

    p_cmp = sub.add_parser("compare", help="Compare 2 or more startups head-to-head")
    p_cmp.add_argument("startup_ids", nargs="+", help="Startup slugs (e.g. spikelink-os neuralink)")

    p_score = sub.add_parser("score", help="Score a proposed BCI startup across all 7 layers")
    p_score.add_argument("--name", default="Custom BCI Concept")
    p_score.add_argument("--modality", default="ecog")
    p_score.add_argument("--pathway", default="510k")
    p_score.add_argument("--budget", type=float, default=20.0)

    p_kg = sub.add_parser("graph", help="Query the 4-column plain-English BCI Knowledge Graph")
    p_kg.add_argument("--node", default=None, help="Optional node ID (e.g. prob_paralysis_speech)")

    args = parser.parse_args(argv)
    client = BCIAtlasClient()

    if args.cmd == "verify":
        out = client.verify_integrity()
    elif args.cmd == "search":
        out = client.search(args.query, cohort=args.cohort, limit=args.limit)
    elif args.cmd == "compare":
        out = client.compare_startups(args.startup_ids)
    elif args.cmd == "score":
        out = client.score_new_venture(
            modality=args.modality,
            fda_pathway_id=args.pathway,
            budget_usd_m=args.budget,
            venture_name=args.name,
        )
    elif args.cmd == "graph":
        out = client.query_knowledge_graph(node_id=args.node)
    else:
        parser.error(f"Unknown command: {args.cmd}")
        return 2

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
