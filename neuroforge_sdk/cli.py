"""NeuroForge CLI entry point (zero RuntimeWarning when invoked via python -m neuroforge_sdk.cli)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .client import CLUSTER8_SLUGS, SAMPLE_PAYLOADS, WAVE5_SLUGS, WAVE12_SLUGS, NeuroForgeClient


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neuroforge", description="Run NeuroForge 24-product safety, equity & billing verifiers.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List all 24 available local verifiers")
    p_list.set_defaults(cmd="list")

    p_chk = sub.add_parser("check", help="Run a local or remote verifier with sample or custom JSON payload")
    p_chk.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_chk.add_argument("--json", dest="json_file", default="", help="Optional path to input JSON file")
    p_chk.add_argument("--url", default="", help="Optional hosted NeuroForge gateway URL")
    p_chk.add_argument("--api-key", default="", help="Optional nf_live_ API key for hosted verification")

    p_suite = sub.add_parser("suite", help="Run a multi-verifier pre-submission audit suite locally")
    p_suite.add_argument("--group", choices=["cluster8", "wave12", "wave5", "all"], default="all")

    p_search = sub.add_parser("search", help="Search all 170 companies, verifiers, and portals offline")
    p_search.add_argument("query", help="Search keyword (e.g. MRI, Inspire, graphene, CPT)")

    p_use = sub.add_parser("usage", help="Query hosted NeuroForge organization usage via X-API-Key")
    p_use.add_argument("--url", default="http://127.0.0.1:8200")
    p_use.add_argument("--api-key", required=True)

    args = parser.parse_args(argv)
    client = NeuroForgeClient()
    if args.cmd == "list":
        print(json.dumps({"count": len(SAMPLE_PAYLOADS), "cluster8": CLUSTER8_SLUGS, "wave12": WAVE12_SLUGS, "wave5": WAVE5_SLUGS}, indent=2))
        return 0
    if args.cmd == "check":
        payload = json.loads(Path(args.json_file).read_text(encoding="utf-8")) if args.json_file else None
        if args.url:
            remote = NeuroForgeClient(base_url=args.url, api_key=args.api_key)
            out = remote.check_remote(args.product, payload)
        else:
            out = client.check_local(args.product, payload)
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "suite":
        out = client.run_suite(args.group)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "search":
        idx_path = Path(__file__).resolve().parents[1] / "docs" / "atlas_data" / "universal_search_index.json"
        items = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.is_file() else []
        term = args.query.strip().lower()
        hits = [x for x in items if term in f"{x.get('title','')} {x.get('category','')} {x.get('summary','')} {x.get('slug','')}".lower()]
        print(json.dumps({"query": args.query, "count": len(hits), "results": hits[:25]}, indent=2))
        return 0
    if args.cmd == "usage":
        remote = NeuroForgeClient(base_url=args.url, api_key=args.api_key)
        print(json.dumps(remote.usage_summary(), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
