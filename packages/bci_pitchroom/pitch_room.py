"""Autonomous Investor Pitch-Room & Diligence Q&A Pack Generator (MCP #66).

Synthesizes a complete investor diligence room by chaining the live Master 10-Gate
Foundry Audit (#50), Strategic M&A Exit Fit (#64), Supply-Chain Resilience (#65),
and tough VC/FDA diligence Q&A into a signed JSON + printable HTML Pitch-Room
(pure Python stdlib, zero PyPI deps).

TRUTH-IN-EVIDENCE: In-silico venture diligence synthesis; not investment advice,
securities offering, or FDA clearance.
"""
from __future__ import annotations

import hashlib
import html
import json
from typing import Any, Dict, List

from packages.bci_orchestrator import run_master_foundry_audit
from packages.bci_exits import model_strategic_exit_fit
from packages.bci_supply_resilience import audit_supply_chain_resilience


def generate_investor_pitch_room(
    goal_description: str = "Restore high-bandwidth speech and cursor control in ALS patients",
    proposed_name: str = "VoxForge BCI",
    optimizer_rounds: int = 20,
) -> Dict[str, Any]:
    """Generate a full investor pitch-room & diligence Q&A pack from a plain-English BCI goal."""
    master = run_master_foundry_audit(
        goal_description=goal_description,
        proposed_name=proposed_name,
        optimizer_rounds=optimizer_rounds,
    )
    mod = master["recommended_modality"]
    name = master["startup_name"]
    exits = model_strategic_exit_fit(startup_name=name, modality=mod, current_stage="efs_complete")
    supply = audit_supply_chain_resilience(device_name=name, modality=mod)

    diligence_qa: List[Dict[str, str]] = [
        {
            "question": "How do you avoid burning 18 months on FDA IDE/Q-Sub physics & safety re-work?",
            "answer": (
                f"{name} passed {master['gates_passed']}/{master['gates_total']} NeuroForge OS fail-closed gates "
                f"(Pareto hardware co-design, Edge-ASIC NFM, RF/SAR, HIL bench, 21 CFR 820.184 DHR, GLP histopathology, and SIV) "
                "before committing wet-lab capital."
            ),
        },
        {
            "question": "Who are the realistic strategic acquirers and what drives the valuation step-up?",
            "answer": (
                f"Top strategic acquirers for {mod}: {', '.join(exits['top_strategic_acquirers'])}. "
                f"Illustrative EFS-complete adjusted exit model: ${exits['adjusted_exit_valuation_usd_m']}M "
                f"(Pivotal/PMA base: ${exits['milestone_valuation_curve_usd_m']['pivotal_pma']}M)."
            ),
        },
        {
            "question": "What is your hardware supply-chain and cleanroom single-source risk?",
            "answer": (
                f"Supply-chain resilience audit verdict: {supply['verdict']} (score {supply['resilience_score_0_100']}/100) "
                "with dual-sourced neural ASIC/feedthrough controls and ISO 13485 supplier qualification."
            ),
        },
        {
            "question": "What is proven in-silico vs. what still requires physical/clinical validation?",
            "answer": (
                "All 10 NeuroForge gates are deterministic in-silico engineering verifications. Physical ISO 17025 bench tests, "
                "USP <85> LAL wet-lab assays, 21 CFR Part 58 GLP animal studies, and IRB/FDA IDE human trials remain mandatory."
            ),
        },
    ]

    ready = master["all_gates_passed"] and supply["passed"]
    payload: Dict[str, Any] = {
        "schema": "neuroforge-investor-pitchroom.v1",
        "startup_name": name,
        "recommended_modality": mod,
        "pitch_room_ready": ready,
        "verdict": "INVESTOR_PITCH_ROOM_READY" if ready else "HOLD_DILIGENCE_GAPS_OPEN",
        "master_foundry_summary": {
            "master_verdict": master["master_verdict"],
            "gates_passed": master["gates_passed"],
            "gates_total": master["gates_total"],
            "master_certificate_sha256": master["master_certificate_sha256"],
            "gates": master["gates"],
        },
        "strategic_exit_summary": {
            "top_strategic_acquirers": exits["top_strategic_acquirers"],
            "adjusted_exit_valuation_usd_m": exits["adjusted_exit_valuation_usd_m"],
            "milestone_valuation_curve_usd_m": exits["milestone_valuation_curve_usd_m"],
        },
        "supply_chain_summary": {
            "verdict": supply["verdict"],
            "resilience_score_0_100": supply["resilience_score_0_100"],
        },
        "diligence_qa": diligence_qa,
        "truth_in_evidence": (
            "In-silico BCI investor pitch-room and diligence Q&A synthesis. "
            "Not investment advice, an offer of securities, clinical proof, or FDA clearance."
        ),
    }
    payload["pitchroom_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def render_pitch_room_html(room: Dict[str, Any]) -> str:
    gate_rows = "\n".join(
        f"<tr><td><strong>Gate {g['gate']}/10</strong></td><td>{html.escape(g['name'])}</td>"
        f"<td style='color:{'#059669' if g['passed'] else '#dc2626'};font-weight:700;'>{'PASS' if g['passed'] else 'BLOCK'}</td>"
        f"<td>{html.escape(g['summary'])}</td></tr>"
        for g in room["master_foundry_summary"]["gates"]
    )
    qa_blocks = "\n".join(
        f"<div style='margin:10px 0;padding:10px 12px;background:#f8fafc;border-left:4px solid #0284c7;border-radius:6px;'>"
        f"<strong>Q: {html.escape(q['question'])}</strong><div style='margin-top:4px;color:#334155;'>A: {html.escape(q['answer'])}</div></div>"
        for q in room["diligence_qa"]
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>NeuroForge OS — Investor Pitch-Room ({html.escape(room['startup_name'])})</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 980px; margin: 28px auto; padding: 0 20px; color: #0f172a; line-height: 1.45; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 3px solid #0f172a; padding-bottom: 12px; }}
  .pill {{ background: #059669; color: #fff; padding: 6px 12px; border-radius: 999px; font-weight: 700; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 13px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 7px 9px; text-align: left; }}
  th {{ background: #0f172a; color: #fff; }}
  .notice {{ margin-top: 16px; font-size: 12px; color: #475569; border-left: 4px solid #f59e0b; padding: 8px 12px; background: #fffbeb; }}
  @media (max-width: 640px) {{ .hdr {{ flex-wrap: wrap; gap: 8px; }} table {{ display: block; max-width: 100%; overflow-x: auto; }} code, .sha {{ overflow-wrap: anywhere; }} }}
  @media print {{ .no-print {{ display: none; }} }}
</style></head><body>
  <div class="hdr">
    <div>
      <h1 style="margin:0;font-size:26px;">{html.escape(room['startup_name'])} · Investor Pitch-Room</h1>
      <div>Modality: <code>{html.escape(room['recommended_modality'])}</code> · Supply Resilience: <strong>{room['supply_chain_summary']['resilience_score_0_100']}/100</strong> · EFS Adjusted Exit Model: <strong>${room['strategic_exit_summary']['adjusted_exit_valuation_usd_m']}M</strong></div>
    </div>
    <div>
      <span class="pill">{html.escape(room['verdict'])}</span>
      <button class="no-print" onclick="window.print()" style="margin-left:8px;padding:6px 10px;cursor:pointer;">Print PDF</button>
    </div>
  </div>
  <h2>1. Master 10-Gate Foundry Verification ({room['master_foundry_summary']['gates_passed']}/10)</h2>
  <table><thead><tr><th>Gate</th><th>Stage</th><th>Status</th><th>Summary</th></tr></thead><tbody>{gate_rows}</tbody></table>
  <h2>2. Investor &amp; FDA Diligence Q&amp;A</h2>
  {qa_blocks}
  <div class="notice"><strong>Truth-in-Evidence Charter:</strong> {html.escape(room['truth_in_evidence'])} · SHA-256: <code>{html.escape(room['pitchroom_sha256'])}</code></div>
</body></html>"""
