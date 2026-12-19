"""On-demand 6-Layer Investor & Regulatory Diligence Memo exporter (HTML, Markdown, JSON).

Can be invoked via CLI:
  python scripts/export_diligence_memo.py --startup spikelink-os --format html
or imported by gateway.py to serve live memos at /atlas/memo/<startup_id>.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

FACTORY_ROOT = Path(__file__).resolve().parents[1]
ATLAS_DIR = FACTORY_ROOT / "atlas_data"


def _load_json(name: str) -> Dict[str, Any]:
    return json.loads((ATLAS_DIR / name).read_text(encoding="utf-8"))


def build_memo_payload(startup_id: str) -> Optional[Dict[str, Any]]:
    startups_doc = _load_json("startups.json")
    matrix_doc = _load_json("strategy_matrix.json")

    startup = next((s for s in startups_doc.get("startups", []) if s.get("id") == startup_id), None)
    dossier = next((d for d in matrix_doc.get("dossiers", []) if d.get("startup_id") == startup_id), None)
    if not startup or not dossier:
        return None
    return {
        "schema_version": "1.0.0",
        "generated_at": matrix_doc.get("generated_at", "2026-12-18"),
        "truth_in_evidence_notice": startups_doc.get("truth_in_evidence_notice", ""),
        "startup": startup,
        "dossier": dossier,
    }


def render_memo_markdown(startup_id: str) -> Optional[str]:
    payload = build_memo_payload(startup_id)
    if not payload:
        return None
    s = payload["startup"]
    d = payload["dossier"]
    pb = s.get("playbook", {})
    pat = d.get("patent_summary", {})
    lit = d.get("literature_summary", {})
    ct = d.get("clinical_trials_summary", {})
    reg = d.get("regulatory_summary", {})
    cap = d.get("capital_summary", {})

    lines = [
        f"# 6-Layer BCI Diligence Memo: {s['name']}",
        f"- **Cohort:** {'Our 15 (NeuroForge OS)' if s['cohort'] == 'ours' else 'Real-World BCI Peer'}",
        f"- **Modality:** {s['modality_label']} (`{s['modality']}`)",
        f"- **Regulatory Path:** {s.get('regulatory_pathway', '')}",
        f"- **Stage Summary:** {s.get('stage_summary', '')}",
        "",
        "## 1. Plain-English Business Playbook",
        f"- **Problem Solved:** {pb.get('problem_solved', '')}",
        f"- **Why It Is Hard:** {pb.get('why_hard', '')}",
        f"- **Unique Value:** {pb.get('unique_value', '')}",
        f"- **Target Buyer:** {pb.get('target_buyer', '')} — {pb.get('why_care_and_buyer', '')}",
        f"- **Monetization:** {pb.get('monetization', '')}",
        f"- **Distribution Channels:** {', '.join(pb.get('distribution_channels', []))}",
        "",
        "## 2. Patent Exposure & Design-Around Alert",
        f"- **Max Crowdedness:** {pat.get('max_crowdedness_0_to_100')}/100 | **Max White Space:** {pat.get('max_white_space_0_to_100')}/100",
    ]
    for note in pat.get("design_around_alerts", []):
        lines.append(f"- Design-around note: {note}")
    lines += [
        "",
        "## 3. Science Tailwinds vs. Threats",
        f"- **Accelerating Papers:** {lit.get('accelerating_count', 0)} ({lit.get('clinic_ready_count', 0)} clinic-ready) | **Threats:** {lit.get('threatening_count', 0)}",
        "",
        "## 4. Benchmark Clinical Trials (ClinicalTrials.gov)",
    ]
    if ct.get("trials"):
        for t in ct["trials"]:
            lines.append(f"- **{t['nct_id']}** ({t['stage_label']}): {t['short_name']} — {t['enrollment_summary']} ({t['clinicaltrials_url']})")
    else:
        lines.append("- No direct NCT trial linked yet for this modality.")
    lines += [
        "",
        "## 5. FDA Pathway, CMS Billing & Hospital ROI",
        f"- **Nearest Precedent:** {reg.get('nearest_fda_precedent', '')}",
        f"- **Target Billing Codes:** {', '.join(reg.get('target_billing_codes', [])) or 'N/A (see peer filings)'}",
        f"- **Hospital ROI Driver:** {reg.get('hospital_roi_driver_plain', '')}",
        "",
        "## 6. Capital Efficiency & Strategic Acquirers",
        f"- **Capital Note:** {cap.get('capital_note_plain', '')}",
        "",
        "---",
        f"**Truth-in-Evidence Notice:** {payload['truth_in_evidence_notice']}",
    ]
    return "\n".join(lines) + "\n"


def render_memo_html(startup_id: str) -> Optional[str]:
    payload = build_memo_payload(startup_id)
    if not payload:
        return None
    e = html.escape
    s = payload["startup"]
    d = payload["dossier"]
    pb = s.get("playbook", {})
    pat = d.get("patent_summary", {})
    lit = d.get("literature_summary", {})
    ct = d.get("clinical_trials_summary", {})
    reg = d.get("regulatory_summary", {})
    cap = d.get("capital_summary", {})

    trials_html = "".join(
        f'<li><a href="{e(t["clinicaltrials_url"])}" target="_blank" rel="noopener noreferrer">'
        f'<strong>{e(t["nct_id"])}</strong></a> &middot; {e(t["short_name"])} '
        f'({e(t["stage_label"])} &middot; {e(t["enrollment_summary"])})</li>'
        for t in ct.get("trials", [])
    ) or "<li>No direct NCT trial linked yet for this modality.</li>"

    codes_html = " ".join(
        f'<span class="memo-badge">{e(c)}</span>' for c in reg.get("target_billing_codes", [])
    ) or '<span class="memo-badge">Observed peer commercial track</span>'

    cap_metrics = (
        f'<p><strong>Seed-to-1st-Revenue Budget (Illustrative):</strong> ${e(str(cap.get("seed_to_first_revenue_usd_m")))}M '
        f'&middot; <strong>Clinical Risk:</strong> {e(str(cap.get("clinical_risk_0_to_100")))}/100 '
        f'&middot; <strong>Est. 5-Yr ARR Target:</strong> ${e(str(cap.get("peak_5yr_arr_illustrative_usd_m")))}M</p>'
        if cap.get("seed_to_first_revenue_usd_m") is not None
        else f'<p><strong>Market Status:</strong> {e(str(cap.get("market_status", "")))} &middot; <strong>Headline Capital:</strong> {e(str(cap.get("headline_capital", "")))}</p>'
    )

    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>6-Layer Diligence Memo · {e(s['name'])} · NeuroForge OS</title>
  <link rel="stylesheet" href="/sd-kit/tokens.css" />
  <link rel="stylesheet" href="/sd-kit/fonts.css" />
  <link rel="stylesheet" href="/sd-kit/signal-desk-ui.css" />
  <link rel="stylesheet" href="/sd-kit/bci-sense-board.css" />
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem("sd_theme");
        document.documentElement.setAttribute("data-theme", saved === "research-dark" ? "research-dark" : "research-light");
      }} catch (_) {{}}
    }})();
  </script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--page); color: var(--ink); font-family: var(--font-body); line-height: 1.55; }}
    .memo-top {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 18px; background: var(--espresso); color: var(--on-espresso); font-family: var(--font-label); }}
    .memo-top a {{ color: var(--peach); text-decoration: none; font-weight: 600; }}
    .memo-btn {{ min-height: 36px; padding: 6px 12px; border-radius: 4px; border: 1px solid var(--band-accent); background: transparent; color: var(--peach); font-family: var(--font-mono); font-size: 12.5px; cursor: pointer; }}
    .memo-shell {{ max-width: 980px; margin: 0 auto; padding: 22px 18px 48px; display: flex; flex-direction: column; gap: 16px; }}
    .memo-card {{ background: var(--paper); border: 1.5px solid var(--line); border-radius: var(--radius); padding: 18px 20px; }}
    .memo-h1 {{ margin: 4px 0 6px; font-family: var(--font-display); font-size: 32px; line-height: 1.15; }}
    .memo-h2 {{ margin: 0 0 8px; font-family: var(--font-display); font-size: 20px; border-bottom: 1px solid var(--line); padding-bottom: 6px; }}
    .memo-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }}
    .memo-badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--line-strong); background: var(--sand); font-family: var(--font-mono); font-size: 12px; margin-right: 6px; }}
    .memo-badge--rust {{ background: var(--rust); color: var(--on-rust); border-color: var(--rust); }}
    .memo-notice {{ padding: 12px 14px; border: 1.5px dashed var(--control-border); background: var(--sand); border-radius: var(--radius-inner); font-size: 13.5px; }}
    @media (max-width: 720px) {{ .memo-grid {{ grid-template-columns: 1fr; }} }}
    @media print {{ .no-print {{ display: none !important; }} html, body {{ background: #ffffff !important; color: #14100d !important; }} .memo-card {{ break-inside: avoid; border-color: #3a2e26 !important; }} }}
  </style>
</head>
<body>
  <header class="memo-top sd-espresso-bar no-print">
    <div><a href="/atlas"><span class="sd-ico sm" style="-webkit-mask-image:url('/sd-kit/icons/compass.svg');mask-image:url('/sd-kit/icons/compass.svg');" aria-hidden="true"></span> Back to 7-Layer BCI Intelligence Atlas</a></div>
    <div style="display:flex;gap:8px;">
      <button type="button" class="memo-btn" onclick="window.print()"><span class="sd-ico sm" style="-webkit-mask-image:url('/sd-kit/icons/print.svg');mask-image:url('/sd-kit/icons/print.svg');" aria-hidden="true"></span> Print / Save PDF</button>
    </div>
  </header>
  <main class="memo-shell">
    <section class="memo-card sd-espresso-band" style="border-top:4px solid var(--rust);">
      <div style="margin-bottom:8px;">
        <span class="memo-badge memo-badge--rust">{'OUR 15 · NEUROFORGE' if s['cohort'] == 'ours' else 'REAL-WORLD PEER'}</span>
        <span class="memo-badge" style="background:rgba(251,247,240,0.12);color:var(--on-espresso);border-color:rgba(227,185,143,0.4);">{e(s['modality_label'])}</span>
        <span class="memo-badge" style="background:rgba(251,247,240,0.12);color:var(--peach);border-color:rgba(227,185,143,0.4);">{e(s.get('regulatory_pathway', ''))}</span>
      </div>
      <h1 class="memo-h1" style="color:var(--on-espresso);">{e(s['name'])} &mdash; 6-Layer Diligence Memo</h1>
      <p style="margin:0;color:var(--on-espresso-muted);">{e(s.get('stage_summary', ''))}</p>
      <div class="sd-kf-grid" style="margin-bottom:0;">
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{e(str(pat.get('max_crowdedness_0_to_100')))}/100</div><span class="sd-kf-tag reading">Patent risk</span></div><div class="sd-kf-title">Max Patent Crowdedness</div></div>
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{e(str(pat.get('max_white_space_0_to_100')))}/100</div><span class="sd-kf-tag reading">Open room</span></div><div class="sd-kf-title">Design-Around White Space</div></div>
        <div class="sd-kf-card"><div class="sd-kf-top"><div class="sd-kf-val">{e(str(lit.get('accelerating_count', 0)))}</div><span class="sd-kf-tag public">Public evidence</span></div><div class="sd-kf-title">Linked Science Tailwinds</div></div>
      </div>
    </section>

    <section class="memo-card" style="border-top:3px solid var(--espresso);">
      <h2 class="memo-h2"><span class="sd-ico" style="-webkit-mask-image:url('/sd-kit/icons/document.svg');mask-image:url('/sd-kit/icons/document.svg');color:var(--rust);" aria-hidden="true"></span> 1. Plain-English Business Playbook</h2>
      <div class="memo-grid">
        <div><strong>Problem Solved:</strong><p>{e(pb.get('problem_solved', ''))}</p></div>
        <div><strong>Why It Is Hard:</strong><p>{e(pb.get('why_hard', ''))}</p></div>
        <div><strong>Unique Value:</strong><p>{e(pb.get('unique_value', ''))}</p></div>
        <div><strong>Target Buyer &amp; Impact:</strong><p>{e(pb.get('target_buyer', ''))} &mdash; {e(pb.get('why_care_and_buyer', ''))}</p></div>
        <div><strong>Monetization:</strong><p>{e(pb.get('monetization', ''))}</p></div>
        <div><strong>Distribution:</strong><ul>{''.join(f'<li>{e(c)}</li>' for c in pb.get('distribution_channels', []))}</ul></div>
      </div>
    </section>

    <section class="memo-grid">
      <div class="memo-card">
        <h2 class="memo-h2">2. Patent Exposure &amp; Design-Around</h2>
        <p><strong>Crowdedness:</strong> {e(str(pat.get('max_crowdedness_0_to_100')))}/100 &middot; <strong>White Space:</strong> {e(str(pat.get('max_white_space_0_to_100')))}/100</p>
        <ul>{''.join(f'<li>{e(n)}</li>' for n in pat.get('design_around_alerts', []))}</ul>
      </div>
      <div class="memo-card">
        <h2 class="memo-h2">3. Science Tailwinds vs. Threats</h2>
        <p><strong>{e(str(lit.get('accelerating_count', 0)))}</strong> linked tailwinds (<strong>{e(str(lit.get('clinic_ready_count', 0)))}</strong> clinic-ready) &middot; <strong>{e(str(lit.get('threatening_count', 0)))}</strong> threats.</p>
        <ul>{''.join(f'<li>{e(p["title"])} ({e(str(p["year"]))}, {e(p["readiness"])})</li>' for p in lit.get('accelerating_papers', [])[:4])}</ul>
      </div>
    </section>

    <section class="memo-grid">
      <div class="memo-card">
        <h2 class="memo-h2">4. Benchmark Clinical Trials</h2>
        <ul>{trials_html}</ul>
      </div>
      <div class="memo-card">
        <h2 class="memo-h2">5. FDA Pathway &amp; CMS Billing</h2>
        <p><strong>Precedent:</strong> {e(str(reg.get('nearest_fda_precedent', '')))}</p>
        <p>{codes_html}</p>
        <p>{e(str(reg.get('hospital_roi_driver_plain', '')))}</p>
      </div>
    </section>

    <section class="memo-card">
      <h2 class="memo-h2">6. Capital Efficiency &amp; Strategic Acquirers</h2>
      {cap_metrics}
      <p>{e(str(cap.get('capital_note_plain', '')))}</p>
    </section>

    <div class="memo-notice">
      <strong>Truth-in-Evidence Notice:</strong> {e(payload['truth_in_evidence_notice'])}
    </div>
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Export a 6-Layer BCI Diligence Memo.")
    parser.add_argument("--startup", required=True, help="Startup ID from atlas_data/startups.json")
    parser.add_argument("--format", choices=("html", "md", "json"), default="md")
    parser.add_argument("--out", help="Optional output file path")
    args = parser.parse_args()

    if args.format == "html":
        out = render_memo_html(args.startup)
    elif args.format == "md":
        out = render_memo_markdown(args.startup)
    else:
        payload = build_memo_payload(args.startup)
        out = json.dumps(payload, indent=2, ensure_ascii=False) + "\n" if payload else None

    if out is None:
        print(f"[ERR] Unknown startup_id: {args.startup}", file=sys.stderr)
        return 1

    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"[OK] Wrote {args.out}")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
