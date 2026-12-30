"""NeuroForge CLI entry point (zero RuntimeWarning when invoked via python -m neuroforge_sdk.cli)."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .client import CLUSTER8_SLUGS, SAMPLE_PAYLOADS, WAVE5_SLUGS, WAVE12_SLUGS, NeuroForgeClient


def _coerce_csv_row(raw: dict[str, str]) -> dict[str, object]:
    out: dict[str, object] = {}
    for k, v in raw.items():
        if k is None:
            continue
        key = k.strip()
        val = (v or "").strip()
        if key == "device_name" or val == "":
            out[key] = val
            continue
        try:
            num = float(val)
            out[key] = int(num) if num.is_integer() and "." not in val else num
        except ValueError:
            out[key] = val
    return out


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

    p_batch = sub.add_parser("batch", help="Verify a CSV file of up to 500 device or hospital rows locally")
    p_batch.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_batch.add_argument("csv_file", help="Path to input CSV file")
    p_batch.add_argument("--out", default="", help="Optional path to write signed results CSV")
    p_batch.add_argument("--fail-on-hold", action="store_true", help="Exit with code 1 if any row returns HOLD")

    p_rcpt = sub.add_parser("verify-receipt", help="Check whether a saved payload still matches its SHA-256 receipt")
    p_rcpt.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_rcpt.add_argument("--json", dest="json_file", required=True, help="Path to saved input payload JSON file")
    p_rcpt.add_argument("--sha256", required=True, help="Expected 64-character SHA-256 receipt hash")

    p_suite = sub.add_parser("suite", help="Run a multi-verifier pre-submission audit suite locally")
    p_suite.add_argument("--group", choices=["cluster8", "wave12", "wave5", "all"], default="all")

    p_dos = sub.add_parser("dossier", help="Build a signed FDA Pre-Sub / Hospital sign-off dossier JSON")
    p_dos.add_argument("--group", choices=["cluster8", "wave12", "wave5", "all"], default="cluster8")
    p_dos.add_argument("--org", default="Hospital Neuromodulation Team", help="Organization or hospital name")
    p_dos.add_argument("--program", default="2026 Implant Safety Review", help="Device or clinical program name")
    p_dos.add_argument("--out", default="", help="Optional path to write signed dossier JSON file")

    p_swp = sub.add_parser("sweep", help="Sweep one numeric input across a range to find the exact PASS-to-HOLD cliff")
    p_swp.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_swp.add_argument("field", help="Numeric input field name to sweep (e.g. lead_tip_temp_rise_c)")
    p_swp.add_argument("--start", type=float, required=True, help="Start value")
    p_swp.add_argument("--stop", type=float, required=True, help="Stop value")
    p_swp.add_argument("--steps", type=int, default=11, help="Number of evenly spaced points (3-51)")

    p_diff = sub.add_parser("diff", help="Compare Baseline (Rev A) vs Candidate (Rev B) JSON files for safety regressions")
    p_diff.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_diff.add_argument("--baseline", required=True, help="Path to Baseline (Rev A) JSON file")
    p_diff.add_argument("--candidate", required=True, help="Path to Candidate (Rev B) JSON file")
    p_diff.add_argument("--fail-on-regression", action="store_true", help="Exit with code 1 if PASS regresses to HOLD")

    p_mat = sub.add_parser("matrix", help="Run all 24 verifiers and map readiness across 6 FDA, ISO, IEC, and CMS standards")
    p_mat.set_defaults(cmd="matrix")

    p_dil = sub.add_parser("diligence", help="Generate a sealed diligence scorecard for any of the 170 mapped companies")
    p_dil.add_argument("company", help="Company or program name (e.g. Neuralink, Synchron, Inspire, Medtronic)")

    p_tr = sub.add_parser("trial-plan", help="Generate a sealed multi-site clinical trial & hospital rollout readiness plan")
    p_tr.add_argument("--sites", type=int, default=12, help="Number of hospital or trial sites (1-200)")
    p_tr.add_argument("--patients-per-site", type=int, default=10, help="Patients per site (1-500)")
    p_tr.add_argument("--modality", choices=["implanted_brain", "peripheral_nerve", "non_invasive"], default="implanted_brain")
    p_tr.add_argument("--program", default="2026 Multi-Site Pivotal Rollout", help="Clinical program name")

    p_bm = sub.add_parser("benchmark", help="Run all 24 verifiers twice to prove IQ/OQ/PQ SHA-256 reproducibility and measure latency")
    p_bm.set_defaults(cmd="benchmark")

    p_man = sub.add_parser("manifest", help="Print the sealed release manifest of all 25 flagship portals, 24 verifiers, and 13 MCP tools")
    p_man.set_defaults(cmd="manifest")

    p_pol = sub.add_parser("policy", help="Evaluate an enterprise Go-Live release gate policy pack (exits 0 on GO, 1 on NO-GO)")
    p_pol.add_argument("--pack", choices=["hospital_golive", "fda_presub", "peripheral_launch", "all24"], default="hospital_golive")
    p_pol.add_argument("--allow-holds", type=int, default=0, help="Maximum allowed HOLD verifiers before returning NO-GO")

    p_trg = sub.add_parser("triage", help="Triage a post-market field safety incident and classify FDA MDR reporting urgency")
    p_trg.add_argument("event_type", choices=["mri_heating", "ai_decoder_drift", "caregiver_setup_failure", "explant_hardware_fault", "vendor_insolvency_escrow", "peripheral_nerve_fault"])
    p_trg.add_argument("--json", dest="json_file", default="", help="Optional path to incident measurement JSON file")
    p_trg.add_argument("--patient-harm", action="store_true", help="Flag that patient harm or injury was reported")
    p_trg.add_argument("--site", default="Hospital Neuromodulation Unit", help="Reporting hospital or clinic name")

    p_reimb = sub.add_parser("reimburse", help="Build a sealed Hospital CFO & Payer Coverage Brief with per-case margin and break-even")
    p_reimb.add_argument("--pathway", choices=["inpatient_implant", "outpatient_peripheral", "home_monitoring"], default="inpatient_implant")
    p_reimb.add_argument("--cases", type=int, default=30, help="Annual hospital case volume")
    p_reimb.add_argument("--device-cost", type=float, default=32000.0, help="Device acquisition cost per case (USD)")
    p_reimb.add_argument("--payment", type=float, default=48500.0, help="Hospital reimbursement payment per case (USD)")
    p_reimb.add_argument("--org", default="Regional Brain & Spine Center", help="Hospital or health system name")

    p_proc = sub.add_parser("procure", help="Generate a sealed Hospital IT, HIPAA, and FDA 524B vendor procurement packet")
    p_proc.add_argument("--hospital", default="Mass General Brigham", help="Hospital or health system name")
    p_proc.add_argument("--mode", choices=["local_airgapped", "hospital_vpc_docker", "managed_cloud"], default="hospital_vpc_docker")
    p_proc.add_argument("--seats", type=int, default=25, help="Number of clinical and quality team seats")

    p_irb = sub.add_parser("irb-sheet", help="Generate a plain-language IRB patient consent safety fact sheet with live verifier receipts")
    p_irb.add_argument("--modality", choices=["implanted_brain", "peripheral_nerve", "non_invasive"], default="implanted_brain")
    p_irb.add_argument("--study", default="Home Speech & Cursor Control Study", help="Clinical study title")
    p_irb.add_argument("--institution", default="Stanford Clinical Neuroscience IRB", help="Hospital or IRB name")
    p_irb.add_argument("--pi", default="Dr. Elena Vance", help="Principal investigator name")

    p_bmemo = sub.add_parser("board-memo", help="Compose a sealed 1-page Executive Board & Investment Committee Memo")
    p_bmemo.add_argument("company", help="Company or program name (e.g. Neuralink, Synchron, Inspire)")
    p_bmemo.add_argument("--pathway", choices=["inpatient_implant", "outpatient_peripheral", "home_monitoring"], default="inpatient_implant")
    p_bmemo.add_argument("--cases", type=int, default=30, help="Annual hospital case volume")
    p_bmemo.add_argument("--pack", choices=["hospital_golive", "fda_presub", "peripheral_launch", "all24"], default="hospital_golive")
    p_bmemo.add_argument("--committee", default="Hospital Capital & Venture Board", help="Board or committee name")

    p_bnd = sub.add_parser("bundle", help="Export one complete sealed Hospital/FDA/VC JSON evidence bundle (6 linked SHA-256 seals)")
    p_bnd.add_argument("company", nargs="?", default="Neuralink", help="Company or program name")
    p_bnd.add_argument("--hospital", default="Mass General Brigham", help="Hospital or health system name")
    p_bnd.add_argument("--out", default="", help="Optional path to write the sealed JSON bundle")

    p_vbnd = sub.add_parser("verify-bundle", help="Verify a saved Master Evidence Bundle JSON file against all 6 linked SHA-256 seals")
    p_vbnd.add_argument("bundle_file", help="Path to exported Master Evidence Bundle JSON file")

    p_prod = sub.add_parser("prod-check", help="Inspect production cloud infrastructure, Docker/TLS assets, and live env readiness")
    p_prod.set_defaults(cmd="prod-check")

    p_vcsv = sub.add_parser("validate-data", help="Validate a real hospital or lab CSV against a verifier schema and score all valid rows")
    p_vcsv.add_argument("product", choices=sorted(SAMPLE_PAYLOADS.keys()))
    p_vcsv.add_argument("csv_file", help="Path to hospital or bench CSV file")

    p_pkit = sub.add_parser("pilot-kit", help="Generate a sealed 14-day design-partner pilot SOW, milestones, and outreach email")
    p_pkit.add_argument("--partner", default="Mayo Clinic Neuromodulation", help="Partner hospital, device maker, or fund name")
    p_pkit.add_argument("--type", dest="partner_type", choices=["hospital_system", "medtech_oem", "venture_fund"], default="hospital_system")
    p_pkit.add_argument("--modality", choices=["implanted_brain", "peripheral_nerve", "non_invasive"], default="implanted_brain")

    p_bak = sub.add_parser("db-backup", help="Perform a live online hot backup of the NeuroForge SQLite database")
    p_bak.add_argument("--out", required=True, help="Destination path for backup .db file")

    p_rst = sub.add_parser("db-restore", help="Verify SQLite integrity and restore from a backup .db file")
    p_rst.add_argument("--in", dest="in_file", required=True, help="Source backup .db file")

    p_search = sub.add_parser("search", help="Search all 170 companies, verifiers, and portals offline")
    p_search.add_argument("query", help="Search keyword (e.g. MRI, Inspire, graphene, CPT)")

    p_use = sub.add_parser("usage", help="Query hosted NeuroForge organization usage via X-API-Key")
    p_use.add_argument("--url", default="http://127.0.0.1:8200")
    p_use.add_argument("--api-key", required=True)

    p_mcp = sub.add_parser("mcp", help="Start the local JSON-RPC 2.0 stdio MCP server for AI assistants")
    p_mcp.set_defaults(cmd="mcp")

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
    if args.cmd == "batch":
        with Path(args.csv_file).open("r", encoding="utf-8-sig", newline="") as fh:
            rows = [_coerce_csv_row(r) for r in csv.DictReader(fh)]
        out = client.verify_batch_local(args.product, rows)
        if args.out:
            with Path(args.out).open("w", encoding="utf-8", newline="") as out_fh:
                writer = csv.writer(out_fh)
                writer.writerow(["row_index", "device_name", "verdict", "failed_gates", "receipt_sha256", "batch_sha256"])
                for r in out["rows"]:
                    writer.writerow([r["row_index"] + 1, r["device_name"], r["verdict"], ";".join(r["failed_gates"]), r["receipt_sha256"], out["batch_sha256"]])
        print(json.dumps(out, indent=2))
        return 1 if (args.fail_on_hold and out["held"] > 0) else 0
    if args.cmd == "verify-receipt":
        payload = json.loads(Path(args.json_file).read_text(encoding="utf-8"))
        out = client.verify_receipt_local(args.product, payload, args.sha256)
        print(json.dumps(out, indent=2))
        return 0 if out["verified"] else 1
    if args.cmd == "suite":
        out = client.run_suite(args.group)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "dossier":
        out = client.build_presub_dossier(group=args.group, org_name=args.org, program_name=args.program)
        if args.out:
            Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "sweep":
        out = client.sensitivity_sweep_local(args.product, args.field, args.start, args.stop, args.steps)
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "diff":
        base_p = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        cand_p = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
        out = client.compare_revisions_local(args.product, base_p, cand_p)
        print(json.dumps(out, indent=2))
        return 1 if (args.fail_on_regression and out["change_status"] == "REGRESSION") else 0
    if args.cmd == "matrix":
        out = client.compliance_matrix_local()
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "diligence":
        out = client.company_diligence_scorecard_local(args.company)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "trial-plan":
        out = client.trial_readiness_plan_local(args.sites, args.patients_per_site, args.modality, args.program)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "benchmark":
        out = client.platform_benchmark_local()
        print(json.dumps(out, indent=2))
        return 0 if out["all_reproducible"] else 1
    if args.cmd == "manifest":
        print(json.dumps(client.release_manifest_local(), indent=2))
        return 0
    if args.cmd == "policy":
        out = client.evaluate_policy_pack_local(pack=args.pack, allow_holds=args.allow_holds)
        print(json.dumps(out, indent=2))
        return 0 if out["approved"] else 1
    if args.cmd == "triage":
        payload = json.loads(Path(args.json_file).read_text(encoding="utf-8")) if args.json_file else None
        out = client.triage_adverse_event_local(args.event_type, payload, args.patient_harm, args.site)
        print(json.dumps(out, indent=2))
        return 0 if out["reporting_tier"] == "INTERNAL_CAPA_MONITOR" else 1
    if args.cmd == "reimburse":
        out = client.reimbursement_brief_local(args.pathway, args.cases, args.device_cost, args.payment, args.org)
        print(json.dumps(out, indent=2))
        return 0 if out["financial_viability"] == "VIABLE_POSITIVE_MARGIN" else 1
    if args.cmd == "procure":
        out = client.vendor_procurement_packet_local(args.hospital, args.mode, args.seats)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "irb-sheet":
        out = client.irb_consent_sheet_local(args.modality, args.study, args.institution, args.pi)
        print(json.dumps(out, indent=2))
        return 0 if out["all_passed"] else 1
    if args.cmd == "board-memo":
        out = client.executive_board_memo_local(args.company, args.pathway, args.cases, args.pack, args.committee)
        print(json.dumps(out, indent=2))
        return 0 if out["recommended_action"] == "APPROVE_PILOT_AND_CONTRACTING" else 1
    if args.cmd == "bundle":
        out = client.export_evidence_bundle_local(company_query=args.company, hospital_name=args.hospital)
        if args.out:
            Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(json.dumps({"ok": out["ok"], "all_gates_passed": out["all_gates_passed"], "bundle_sha256": out["bundle_sha256"], "seals": out["seals"]}, indent=2))
        return 0 if out["all_gates_passed"] else 1
    if args.cmd == "verify-bundle":
        bundle_obj = json.loads(Path(args.bundle_file).read_text(encoding="utf-8"))
        out = client.verify_evidence_bundle_local(bundle_obj)
        print(json.dumps(out, indent=2))
        return 0 if out["verified"] else 1
    if args.cmd == "prod-check":
        out = client.production_readiness_local()
        print(json.dumps(out, indent=2))
        return 0 if out["infrastructure_files_ready"] else 1
    if args.cmd == "validate-data":
        csv_text = Path(args.csv_file).read_text(encoding="utf-8-sig")
        out = client.validate_clinical_csv_local(args.product, csv_text)
        print(json.dumps(out, indent=2))
        return 0 if out["schema_valid"] else 1
    if args.cmd == "pilot-kit":
        out = client.generate_pilot_kit_local(args.partner, args.partner_type, args.modality)
        print(json.dumps(out, indent=2))
        return 0
    if args.cmd == "db-backup":
        from packages import bci_platform_store as _ps
        out = _ps.backup_database(args.out)
        print(json.dumps(out, indent=2))
        return 0 if out.get("ok") else 1
    if args.cmd == "db-restore":
        from packages import bci_platform_store as _ps
        out = _ps.restore_database(args.in_file)
        print(json.dumps(out, indent=2))
        return 0 if out.get("ok") else 1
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
    if args.cmd == "mcp":
        from .mcp_server import serve_stdio
        return serve_stdio()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
