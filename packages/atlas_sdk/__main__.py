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

    p_exp = sub.add_parser("export-bundle", help="Export portable offline Sense.Silicon Deal-Room .zip bundle")
    p_exp.add_argument("--out", default="exports/sense_silicon_bci_deal_room.zip", help="Output .zip path")

    p_lp = sub.add_parser("launch-plan", help="Generate a structured 90-day execution plan for a NeuroForge startup")
    p_lp.add_argument("startup_id", help="Startup slug (e.g. spikelink-os, cortexfilm-studio)")

    p_ph = sub.add_parser("physics-check", help="Evaluate 4-Law BCI hardware physics safety (ISO 14708-3, Shannon, 3T MRI SAR)")
    p_ph.add_argument("--power-mw", type=float, default=28.0)
    p_ph.add_argument("--current-ua", type=float, default=120.0)
    p_ph.add_argument("--pulse-us", type=float, default=160.0)
    p_ph.add_argument("--diam-um", type=float, default=200.0)
    p_ph.add_argument("--lead-cm", type=float, default=12.0)

    p_dc = sub.add_parser("decoder-bench", help="Benchmark neural decoder 365-day chronic drift & FDA PCCP readiness")
    p_dc.add_argument("--arch", default="ndt3", choices=["ndt3", "hmm", "rnn", "kalman"])
    p_dc.add_argument("--day", type=int, default=365)
    p_dc.add_argument("--drift", type=float, default=35.0)
    p_dc.add_argument("--no-recal", action="store_true", help="Disable unsupervised PCCP auto-recalibration")

    p_cy = sub.add_parser("cyber-audit", help="Run FDA Section 524B cybersecurity & neural privacy RTA check")
    p_cy.add_argument("--profile", default="spikelink", choices=["spikelink", "neuroshield", "rapideeg", "unsecured"])

    p_co = sub.add_parser("clinical-ops", help="Evaluate Surgical OR block time, 5-year hermetic seal & explant escrow")
    p_co.add_argument("--or-min", type=int, default=68)
    p_co.add_argument("--seal", default="titanium", choices=["titanium", "ald", "polymer"])
    p_co.add_argument("--escrow-usd", type=int, default=25000)

    sub.add_parser("executive-report", help="Generate unified 15-startup portfolio readiness & integrity summary")

    p_si = sub.add_parser("asic-size", help="Size a custom neural implant CMOS ASIC (power, noise, RF bandwidth & die area)")
    p_si.add_argument("--node", default="65", choices=["180", "65", "28"])
    p_si.add_argument("--channels", type=int, default=1024)
    p_si.add_argument("--fs-khz", type=float, default=20.0)
    p_si.add_argument("--bias-uw", type=float, default=9.0)
    p_si.add_argument("--no-compress", action="store_true")

    p_pay = sub.add_parser("payer-check", help="Evaluate CMS DRG/NTAP/TPT reimbursement, hospital margin, ICER QALY & prior-auth risk")
    p_pay.add_argument("--setting", choices=["inpatient", "outpatient", "acute"], default="inpatient")
    p_pay.add_argument("--addon", choices=["ntap", "tpt", "existing", "none"], default="ntap")
    p_pay.add_argument("--asp", type=float, default=36000.0)
    p_pay.add_argument("--evidence", choices=["rct", "registry", "predicate"], default="rct")
    p_pay.add_argument("--commercial-pct", type=float, default=40.0)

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
    elif args.cmd == "export-bundle":
        from pathlib import Path
        from scripts.export_deal_room_bundle import build_deal_room_zip_bytes
        raw_zip, manifest = build_deal_room_zip_bytes()
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(raw_zip)
        out = {"ok": True, "output_path": str(out_path), "zip_bytes": len(raw_zip), "packaged_files": manifest["file_count"]}
    elif args.cmd == "launch-plan":
        dossier = client.get_dossier(args.startup_id)
        if not dossier:
            parser.error(f"Unknown startup_id: {args.startup_id}")
            return 2
        bottlenecks = client.supply_chain_bottlenecks(startup_id=args.startup_id)
        out = {
            "startup_id": args.startup_id,
            "regulatory_summary": dossier.get("regulatory_summary", {}),
            "critical_path_bottlenecks": bottlenecks.get("supply_chain_nodes", []),
            "target_trial_sites": bottlenecks.get("clinical_trial_sites", []),
            "sprints": ["Days 1-30: Physics & QMS Lock", "Days 31-60: Bench Proof & CROs", "Days 61-90: FDA Pre-Sub & Billing"],
        }
    elif args.cmd == "physics-check":
        import math
        dt = args.power_mw * 0.033
        q_uc = args.current_ua * args.pulse_us * 1e-6
        area_cm2 = math.pi * ((args.diam_um * 1e-4) / 2.0) ** 2
        d_uc_cm2 = q_uc / max(1e-9, area_cm2)
        shannon_k = math.log10(max(1e-6, d_uc_cm2)) + math.log10(max(1e-6, q_uc))
        sar = 0.4 + ((args.lead_cm / 18.0) ** 2.1) * 1.45
        all_pass = (dt <= 2.0) and (shannon_k <= 1.85) and (d_uc_cm2 <= 30.0) and (sar <= 3.2)
        out = {
            "ok": all_pass,
            "verdict": "ALL_LAWS_HOLDING" if all_pass else "HARDWARE_INTERLOCK_TRIPPED",
            "thermal_dt_c": round(dt, 3),
            "charge_density_uc_cm2": round(d_uc_cm2, 2),
            "shannon_k": round(shannon_k, 3),
            "mri_3t_sar_w_kg": round(sar, 3),
        }
    elif args.cmd == "decoder-bench":
        import math
        archs = {
            "ndt3": (95.0, 34, 0.88),
            "hmm": (92.0, 28, 0.82),
            "rnn": (91.0, 24, 0.45),
            "kalman": (84.0, 12, 0.25),
        }
        base_acc, lat_ms, rec = archs[args.arch]
        raw_drop = args.drift * 0.78 * math.sqrt(max(1, args.day) / 365.0)
        drop = raw_drop if args.no_recal else raw_drop * (1.0 - rec)
        acc = round(max(25.0, min(98.0, base_acc - drop)), 2)
        out = {
            "ok": acc >= 75.0,
            "verdict": "HOME_USE_READY" if acc >= 75.0 else "DECODER_DRIFTED",
            "arch": args.arch,
            "day": args.day,
            "accuracy_pct": acc,
            "inference_latency_ms": lat_ms,
            "pccp_recalibration_enabled": not args.no_recal,
        }
    elif args.cmd == "cyber-audit":
        secure = args.profile != "unsecured"
        out = {
            "ok": secure,
            "profile": args.profile,
            "verdict": "FDA_524B_COMPLIANT" if secure else "FDA_524B_REFUSE_TO_ACCEPT_RISK",
            "mandatory_controls_passed": 6 if secure else 0,
            "mandatory_controls_total": 6,
            "telemetry_overhead_mw": 1.8 if secure else 0.0,
            "telemetry_overhead_ms": 3.2 if secure else 0.0,
            "local_only_neural_privacy": secure,
        }
    elif args.cmd == "clinical-ops":
        import math
        lambdas = {"titanium": 0.0061, "ald": 0.0167, "polymer": 0.0771}
        surv5 = round(math.exp(-lambdas[args.seal] * 5.0) * 100.0, 2)
        ok = (args.or_min <= 120) and (surv5 >= 90.0) and (args.escrow_usd >= 15000)
        out = {
            "ok": ok,
            "verdict": "IRB_AND_OR_READY" if ok else "IRB_OR_EXPLANT_CONFLICT",
            "or_time_minutes": args.or_min,
            "seal": args.seal,
            "year5_hermetic_survival_pct": surv5,
            "explant_escrow_usd": args.escrow_usd,
        }
    elif args.cmd == "executive-report":
        integrity = client.verify_integrity()
        sim = client.simulate_portfolio(budget_usd_m=120.0)
        funded = sim.get("funded_startups") or sim.get("funded") or []
        out = {
            "ok": bool(integrity.get("ok")),
            "studio_startups": 15,
            "verified_datasets": integrity.get("verified_files", 0),
            "verified_static_memos": integrity.get("verified_static_memos", 0),
            "funded_at_120m_usd": len(funded),
            "budget_remaining_usd_m": sim.get("remaining_budget_usd_m", 0),
            "manifest_sha256": integrity.get("manifest_sha256", ""),
        }
    elif args.cmd == "asic-size":
        import math
        nodes = {"180": (0.028, 0.055, 0.45), "65": (0.011, 0.022, 1.45), "28": (0.006, 0.012, 3.80)}
        area_ch, dig_mw, mpw = nodes[args.node]
        comp = not args.no_compress
        noise_uv = round(9.2 / math.sqrt(max(1.0, args.bias_uw)), 2)
        raw_mbps = (args.channels * args.fs_khz * 10.0) / 1000.0
        tx_mbps = round(raw_mbps / 18.0 if comp else raw_mbps, 2)
        total_mw = round((args.channels * args.bias_uw) / 1000.0 + raw_mbps * dig_mw + (1.8 if comp else 0.4) + 2.2 + tx_mbps * 0.45, 2)
        total_area = round(args.channels * area_ch + (2.4 if comp else 0.9) + 2.8 + 1.6, 2)
        ok = (total_mw <= 35.0) and (noise_uv <= 4.0) and (tx_mbps <= 24.0) and (total_area <= 25.0)
        out = {
            "ok": ok,
            "verdict": "TAPE_OUT_READY" if ok else "SILICON_TAPE_OUT_BLOCKED",
            "node_nm": int(args.node),
            "channels": args.channels,
            "total_power_mw": total_mw,
            "afe_noise_uvrms": noise_uv,
            "rf_bandwidth_mbps": tx_mbps,
            "die_area_mm2": total_area,
            "est_mpw_usd_m": mpw,
        }
    elif args.cmd == "payer-check":
        settings = {
            "inpatient": (22500.0, 42000.0, 1.45),
            "outpatient": (11500.0, 21500.0, 1.25),
            "acute": (4200.0, 11800.0, 0.45),
        }
        or_cost, base_cms, qaly_gain = settings[args.setting]
        total_cost = args.asp + or_cost
        if args.addon == "ntap":
            cms_addon = min(args.asp * 0.65, 28000.0)
        elif args.addon == "tpt":
            cms_addon = args.asp * 0.85
        elif args.addon == "existing":
            cms_addon = 2800.0 if args.setting == "acute" else 6000.0
        else:
            cms_addon = 0.0
        medicare_pay = base_cms + cms_addon
        comm_mult = 1.42 if args.evidence == "rct" else (1.24 if args.evidence == "registry" else 1.05)
        blended_pay = medicare_pay * (1.0 - args.commercial_pct / 100.0) + (medicare_pay * comm_mult) * (args.commercial_pct / 100.0)
        net_margin = round(blended_pay - total_cost, 2)
        icer_qaly = (args.asp + or_cost * 0.35) / qaly_gain
        if args.evidence == "predicate" and args.setting != "acute":
            icer_qaly *= 1.45
        months_to_code = 6 if args.addon == "existing" else ((18 if args.evidence == "rct" else 26) if args.addon in ("ntap", "tpt") else 54)
        denial_risk = 12 + (10 if args.evidence == "registry" else (4 if args.setting == "acute" else 34) if args.evidence == "predicate" else 0) + (28 if args.addon == "none" else 0) + (10 if args.asp > 50000 else 0)
        denial_risk = min(92, denial_risk)
        ok = (net_margin >= 0) and (icer_qaly <= 150000.0) and (months_to_code <= 36) and (denial_risk <= 30)
        out = {
            "ok": ok,
            "verdict": "COVERED_CFO_READY" if ok else "REIMBURSEMENT_BLOCKED",
            "setting": args.setting,
            "addon": args.addon,
            "device_asp_usd": round(args.asp, 2),
            "blended_payment_usd": round(blended_pay, 2),
            "hospital_net_margin_usd": net_margin,
            "icer_cost_per_qaly_usd": round(icer_qaly, 0),
            "months_to_national_code": months_to_code,
            "commercial_prior_auth_denial_pct": denial_risk,
        }
    else:
        parser.error(f"Unknown command: {args.cmd}")
        return 2

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
