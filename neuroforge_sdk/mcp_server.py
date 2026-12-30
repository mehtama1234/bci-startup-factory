"""Zero-dependency JSON-RPC 2.0 MCP server for all 24 NeuroForge verifiers (stdio + HTTP)."""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, List

from .client import ALL_24_SLUGS, CLUSTER8_SLUGS, WAVE5_SLUGS, WAVE12_SLUGS, NeuroForgeClient

PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "neuroforge_list_verifiers",
        "description": "List all 24 deterministic NeuroForge brain-device safety, equity, MRI, FDA PCCP, and hospital billing verifiers grouped by wave.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "neuroforge_verify_device",
        "description": "Run any of the 24 NeuroForge verifiers on a device or hospital payload and return a pass-or-hold decision with a 64-character SHA-256 receipt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "payload": {"type": "object", "description": "Optional custom input parameters; defaults to sample passing payload."},
            },
            "required": ["product_slug"],
        },
    },
    {
        "name": "neuroforge_verify_batch",
        "description": "Verify up to 500 device or hospital rows in one batch and return per-row verdicts plus a deterministic batch SHA-256 digest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "rows": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["product_slug", "rows"],
        },
    },
    {
        "name": "neuroforge_verify_receipt",
        "description": "Re-verify a saved payload against its expected 64-character SHA-256 receipt to confirm it has not been changed.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "payload": {"type": "object"},
                "expected_sha256": {"type": "string"},
            },
            "required": ["product_slug", "payload", "expected_sha256"],
        },
    },
    {
        "name": "neuroforge_generate_dossier",
        "description": "Run a verifier group (cluster8, wave5, wave12, or all) and seal all verdicts and receipts into one signed FDA Pre-Sub / Hospital dossier.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "group": {"type": "string", "enum": ["cluster8", "wave5", "wave12", "all"], "default": "cluster8"},
                "org_name": {"type": "string", "default": "Hospital Neuromodulation Team"},
                "program_name": {"type": "string", "default": "2026 Implant Safety Review"},
            },
        },
    },
    {
        "name": "neuroforge_sensitivity_sweep",
        "description": "Sweep one numeric parameter across evenly spaced points on any of the 24 verifiers to find the exact PASS-to-HOLD safety margin cliff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "field": {"type": "string"},
                "start": {"type": "number"},
                "stop": {"type": "number"},
                "steps": {"type": "integer", "default": 11},
            },
            "required": ["product_slug", "field", "start", "stop"],
        },
    },
    {
        "name": "neuroforge_compare_revisions",
        "description": "Compare a Baseline (Rev A) payload against a Candidate (Rev B) payload on any of the 24 verifiers to detect safety regressions or improvements with a signed diff SHA-256.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "baseline": {"type": "object"},
                "candidate": {"type": "object"},
            },
            "required": ["product_slug", "baseline", "candidate"],
        },
    },
    {
        "name": "neuroforge_compliance_matrix",
        "description": "Run all 24 verifiers and map pass/hold readiness across 6 FDA, ISO, IEC, and CMS regulatory and reimbursement standards with a sealed matrix SHA-256.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "neuroforge_company_diligence",
        "description": "Look up any of the 170 mapped BCI & medtech companies, run its relevant safety and hospital-billing verifiers, and return a sealed diligence scorecard.",
        "inputSchema": {
            "type": "object",
            "properties": {"company_query": {"type": "string", "description": "Company or program name (e.g. Neuralink, Synchron, Inspire, Medtronic)"}},
            "required": ["company_query"],
        },
    },
    {
        "name": "neuroforge_trial_readiness_plan",
        "description": "Generate a sealed multi-site clinical trial and hospital rollout readiness plan with cohort size, escrow reserve estimate, and live modality verifiers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sites_count": {"type": "integer", "default": 12},
                "patients_per_site": {"type": "integer", "default": 10},
                "modality": {"type": "string", "enum": ["implanted_brain", "peripheral_nerve", "non_invasive"], "default": "implanted_brain"},
                "program_name": {"type": "string", "default": "2026 Multi-Site Pivotal Rollout"},
            },
        },
    },
    {
        "name": "neuroforge_platform_benchmark",
        "description": "Run all 24 verifiers twice back-to-back to prove bitwise SHA-256 reproducibility (IQ/OQ/PQ) and report p50/p95 latency.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "neuroforge_release_manifest",
        "description": "Return the sealed platform release manifest indexing all 25 flagship commercial portals, 24 verifiers, 13 MCP tools, and 170 mapped companies.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "neuroforge_evaluate_policy",
        "description": "Evaluate an enterprise Go-Live release policy pack (hospital_golive, fda_presub, peripheral_launch, or all24) with optional payload overrides and return a sealed GO or NO-GO decision.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pack": {"type": "string", "enum": ["hospital_golive", "fda_presub", "peripheral_launch", "all24"], "default": "hospital_golive"},
                "overrides": {"type": "object", "description": "Optional map of verifier_slug -> custom payload dict"},
                "allow_holds": {"type": "integer", "default": 0},
            },
        },
    },
    {
        "name": "neuroforge_triage_adverse_event",
        "description": "Triage a post-market field safety incident, run its mapped verifier, classify FDA MDR reporting urgency (5-day, 30-day, or internal CAPA), and seal a triage SHA-256.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "event_type": {"type": "string", "enum": ["mri_heating", "ai_decoder_drift", "caregiver_setup_failure", "explant_hardware_fault", "vendor_insolvency_escrow", "peripheral_nerve_fault"], "default": "mri_heating"},
                "payload": {"type": "object", "description": "Optional incident measurement inputs"},
                "patient_harm": {"type": "boolean", "default": False},
                "site_name": {"type": "string", "default": "Hospital Neuromodulation Unit"},
            },
        },
    },
    {
        "name": "neuroforge_reimbursement_brief",
        "description": "Build a sealed Hospital CFO & Payer Coverage Brief calculating per-case margin, annual net service-line contribution, break-even cases, and live billing/safety verifier receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pathway": {"type": "string", "enum": ["inpatient_implant", "outpatient_peripheral", "home_monitoring"], "default": "inpatient_implant"},
                "annual_cases": {"type": "integer", "default": 30},
                "device_cost_usd": {"type": "number", "default": 32000},
                "hospital_payment_usd": {"type": "number", "default": 48500},
                "org_name": {"type": "string", "default": "Regional Brain & Spine Center"},
            },
        },
    },
    {
        "name": "neuroforge_procurement_packet",
        "description": "Generate a sealed Hospital IT, HIPAA, and FDA 524B vendor security & purchasing packet with an 8-point questionnaire, license sizing, and live verifier receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "hospital_name": {"type": "string", "default": "Mass General Brigham"},
                "deployment_mode": {"type": "string", "enum": ["local_airgapped", "hospital_vpc_docker", "managed_cloud"], "default": "hospital_vpc_docker"},
                "seats": {"type": "integer", "default": 25},
            },
        },
    },
    {
        "name": "neuroforge_irb_consent_sheet",
        "description": "Generate a plain-language IRB patient consent safety fact sheet (6 everyday-word Q&A sections + live modality safety verifier receipts) sealed with a SHA-256 hash.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "modality": {"type": "string", "enum": ["implanted_brain", "peripheral_nerve", "non_invasive"], "default": "implanted_brain"},
                "study_title": {"type": "string", "default": "Home Speech & Cursor Control Study"},
                "institution_name": {"type": "string", "default": "Stanford Clinical Neuroscience IRB"},
                "pi_name": {"type": "string", "default": "Dr. Elena Vance"},
            },
        },
    },
    {
        "name": "neuroforge_board_memo",
        "description": "Compose a sealed 1-page Executive Board & Investment Committee Memo combining 170-company diligence, CFO hospital margins, and Go-Live policy gate results.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "company_query": {"type": "string", "default": "Neuralink"},
                "pathway": {"type": "string", "enum": ["inpatient_implant", "outpatient_peripheral", "home_monitoring"], "default": "inpatient_implant"},
                "annual_cases": {"type": "integer", "default": 30},
                "policy_pack": {"type": "string", "enum": ["hospital_golive", "fda_presub", "peripheral_launch", "all24"], "default": "hospital_golive"},
                "committee_name": {"type": "string", "default": "Hospital Capital & Venture Board"},
            },
        },
    },
    {
        "name": "neuroforge_export_evidence_bundle",
        "description": "Export one self-contained, cryptographically sealed Hospital/FDA/VC JSON evidence bundle combining manifest, 6-standard matrix, board memo, procurement packet, IRB sheet, and IQ/OQ/PQ benchmark.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "company_query": {"type": "string", "default": "Neuralink"},
                "hospital_name": {"type": "string", "default": "Mass General Brigham"},
                "pathway": {"type": "string", "enum": ["inpatient_implant", "outpatient_peripheral", "home_monitoring"], "default": "inpatient_implant"},
                "modality": {"type": "string", "enum": ["implanted_brain", "peripheral_nerve", "non_invasive"], "default": "implanted_brain"},
            },
        },
    },
    {
        "name": "neuroforge_verify_evidence_bundle",
        "description": "Independently verify a saved Master Evidence Bundle JSON against its top-level bundle_sha256 and all 6 embedded sub-document SHA-256 seals.",
        "inputSchema": {
            "type": "object",
            "properties": {"bundle": {"type": "object", "description": "Exported Master Evidence Bundle JSON object"}},
            "required": ["bundle"],
        },
    },
    {
        "name": "neuroforge_validate_clinical_csv",
        "description": "Validate a real hospital or bench-lab CSV string against a verifier's exact column schema and bounds, compute dataset_sha256, and score all valid rows.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_slug": {"type": "string", "enum": ALL_24_SLUGS},
                "csv_text": {"type": "string", "description": "Raw CSV text with header row"},
            },
            "required": ["product_slug", "csv_text"],
        },
    },
    {
        "name": "neuroforge_generate_pilot_kit",
        "description": "Generate a sealed 14-day design-partner pilot Statement of Work, milestones, live verifier receipts, and executive outreach email.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "partner_name": {"type": "string", "default": "Mayo Clinic Neuromodulation"},
                "partner_type": {"type": "string", "enum": ["hospital_system", "medtech_oem", "venture_fund"], "default": "hospital_system"},
                "target_modality": {"type": "string", "enum": ["implanted_brain", "peripheral_nerve", "non_invasive"], "default": "implanted_brain"},
            },
        },
    },
]


def handle_rpc_request(req: Dict[str, Any]) -> Dict[str, Any]:
    """Handle one JSON-RPC 2.0 MCP request dict and return a JSON-RPC 2.0 response dict."""
    req_id = req.get("id")
    method = str(req.get("method", ""))
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "neuroforge-mcp", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}
    if method == "tools/call":
        name = str(params.get("name", ""))
        args = params.get("arguments") or {}
        client = NeuroForgeClient()
        try:
            if name == "neuroforge_list_verifiers":
                data: Any = {"count": len(ALL_24_SLUGS), "cluster8": CLUSTER8_SLUGS, "wave5": WAVE5_SLUGS, "wave12": WAVE12_SLUGS}
            elif name == "neuroforge_verify_device":
                data = client.check_local(str(args.get("product_slug", "")), args.get("payload") or None)
            elif name == "neuroforge_verify_batch":
                data = client.verify_batch_local(str(args.get("product_slug", "")), args.get("rows") or [])
            elif name == "neuroforge_verify_receipt":
                data = client.verify_receipt_local(
                    str(args.get("product_slug", "")),
                    args.get("payload") or {},
                    str(args.get("expected_sha256", "")),
                )
            elif name == "neuroforge_generate_dossier":
                data = client.build_presub_dossier(
                    group=str(args.get("group", "cluster8")),
                    org_name=str(args.get("org_name", "Hospital Neuromodulation Team")),
                    program_name=str(args.get("program_name", "2026 Implant Safety Review")),
                )
            elif name == "neuroforge_sensitivity_sweep":
                data = client.sensitivity_sweep_local(
                    str(args.get("product_slug", "")),
                    str(args.get("field", "")),
                    float(args.get("start", 0.0)),
                    float(args.get("stop", 1.0)),
                    int(args.get("steps", 11)),
                )
            elif name == "neuroforge_compare_revisions":
                data = client.compare_revisions_local(
                    str(args.get("product_slug", "")),
                    args.get("baseline") or {},
                    args.get("candidate") or {},
                )
            elif name == "neuroforge_compliance_matrix":
                data = client.compliance_matrix_local()
            elif name == "neuroforge_company_diligence":
                data = client.company_diligence_scorecard_local(str(args.get("company_query", "")))
            elif name == "neuroforge_trial_readiness_plan":
                data = client.trial_readiness_plan_local(
                    int(args.get("sites_count", 12)),
                    int(args.get("patients_per_site", 10)),
                    str(args.get("modality", "implanted_brain")),
                    str(args.get("program_name", "2026 Multi-Site Pivotal Rollout")),
                )
            elif name == "neuroforge_platform_benchmark":
                data = client.platform_benchmark_local()
            elif name == "neuroforge_release_manifest":
                data = client.release_manifest_local()
            elif name == "neuroforge_evaluate_policy":
                data = client.evaluate_policy_pack_local(
                    pack=str(args.get("pack", "hospital_golive")),
                    overrides=args.get("overrides") if isinstance(args.get("overrides"), dict) else None,
                    allow_holds=int(args.get("allow_holds", 0)),
                )
            elif name == "neuroforge_triage_adverse_event":
                data = client.triage_adverse_event_local(
                    event_type=str(args.get("event_type", "mri_heating")),
                    payload=args.get("payload") if isinstance(args.get("payload"), dict) else None,
                    patient_harm=bool(args.get("patient_harm", False)),
                    site_name=str(args.get("site_name", "Hospital Neuromodulation Unit")),
                )
            elif name == "neuroforge_reimbursement_brief":
                data = client.reimbursement_brief_local(
                    pathway=str(args.get("pathway", "inpatient_implant")),
                    annual_cases=int(args.get("annual_cases", 30)),
                    device_cost_usd=float(args.get("device_cost_usd", 32000.0)),
                    hospital_payment_usd=float(args.get("hospital_payment_usd", 48500.0)),
                    org_name=str(args.get("org_name", "Regional Brain & Spine Center")),
                )
            elif name == "neuroforge_procurement_packet":
                data = client.vendor_procurement_packet_local(
                    hospital_name=str(args.get("hospital_name", "Mass General Brigham")),
                    deployment_mode=str(args.get("deployment_mode", "hospital_vpc_docker")),
                    seats=int(args.get("seats", 25)),
                )
            elif name == "neuroforge_irb_consent_sheet":
                data = client.irb_consent_sheet_local(
                    modality=str(args.get("modality", "implanted_brain")),
                    study_title=str(args.get("study_title", "Home Speech & Cursor Control Study")),
                    institution_name=str(args.get("institution_name", "Stanford Clinical Neuroscience IRB")),
                    pi_name=str(args.get("pi_name", "Dr. Elena Vance")),
                )
            elif name == "neuroforge_board_memo":
                data = client.executive_board_memo_local(
                    company_query=str(args.get("company_query", "Neuralink")),
                    pathway=str(args.get("pathway", "inpatient_implant")),
                    annual_cases=int(args.get("annual_cases", 30)),
                    policy_pack=str(args.get("policy_pack", "hospital_golive")),
                    committee_name=str(args.get("committee_name", "Hospital Capital & Venture Board")),
                )
            elif name == "neuroforge_export_evidence_bundle":
                data = client.export_evidence_bundle_local(
                    company_query=str(args.get("company_query", "Neuralink")),
                    hospital_name=str(args.get("hospital_name", "Mass General Brigham")),
                    pathway=str(args.get("pathway", "inpatient_implant")),
                    modality=str(args.get("modality", "implanted_brain")),
                )
            elif name == "neuroforge_verify_evidence_bundle":
                data = client.verify_evidence_bundle_local(args.get("bundle") or {})
            elif name == "neuroforge_validate_clinical_csv":
                data = client.validate_clinical_csv_local(str(args.get("product_slug", "")), str(args.get("csv_text", "")))
            elif name == "neuroforge_generate_pilot_kit":
                data = client.generate_pilot_kit_local(
                    partner_name=str(args.get("partner_name", "Mayo Clinic Neuromodulation")),
                    partner_type=str(args.get("partner_type", "hospital_system")),
                    target_modality=str(args.get("target_modality", "implanted_brain")),
                )
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    "structuredContent": data,
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": str(exc)}],
                    "isError": True,
                },
            }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio() -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
        else:
            if req.get("id") is None and str(req.get("method", "")).startswith("notifications/"):
                continue
            resp = handle_rpc_request(req)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve_stdio())
