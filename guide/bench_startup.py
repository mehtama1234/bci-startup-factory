"""One startup's workbench: /guide/bench/startups/<slug>.html, one page per startup in site.load().

Its journey, step by step, through that startup's own app routes under /<slug>/api/... (apps/<slug>/server.py; every
app serves the same routes). The HTML holds no figures: the physics form is filled from GET /<slug>/api/meta in the
browser, and every result arrives through a fetch. Each result is worked out on a computer; none is a lab test.
"""

from __future__ import annotations

import json
from typing import Any

from . import guide_core as core
from .bench_console import NORAW_JS, noraw
from .site import REPO, _clean

REG = "In-silico draft, not an FDA review."
CALC = "Worked out on a computer by this startup's server; writes nothing."
EMPTY_HINT = "Leave empty for the server's default."
# The shared physics gate (run_modality_physics in each apps/<slug>/server.py) names its list of problems
# `violations` for the vessel approach and `reasons` for every other one.
WHY = {"endovascular": "result.violations"}
STEPS = ["Safety", "Signals and decoder", "Regulatory", "Business", "Proof"]


def _label(key: str) -> str:
    words = key.replace("_", " ").strip()
    return words[:1].upper() + words[1:]


def _physics_fields(slug: str) -> tuple[list[dict[str, Any]], dict[str, str], list[str]]:
    """Form inputs named after the startup's own default physics keys. No value goes in the page: prefill loads them."""
    p = REPO / "visions" / f"{slug}.json"
    params = json.loads(p.read_text(encoding="utf-8")).get("default_physics_params", {}) if p.is_file() else {}
    fields, pre, kept = [], {}, []
    for k, v in params.items():
        if isinstance(v, bool):
            kept.append(_label(k).lower())
            continue
        kind = "number" if isinstance(v, (int, float)) else "text"
        fd = {"name": k, "label": _label(k), "type": kind}
        if kind == "number":
            fd["step"] = "any"
        fields.append(fd)
        pre[k] = f"default_physics_params.{k}"
    return fields, pre, kept


def _num(name: str, label: str, step: Any = "any") -> dict[str, Any]:
    return {"name": name, "label": label, "type": "number", "step": step, "hint": EMPTY_HINT}


def _panels(slug: str, modality: str = "") -> list[tuple[str, dict[str, Any], bool]]:
    api = f"/{slug}/api"
    pf, pre, kept = _physics_fields(slug)
    keep = f" Charge balance ({', '.join(kept)}) stays at the startup's own setting." if kept else ""
    return [
        ("Safety", {"id": "physics", "title": "Is the device safe for tissue?", "src": f"{api}/physics/evaluate", "method": "POST",
                    "button": "Run the safety check", "prefill": {"src": f"{api}/meta", "fields": pre}, "fields": pf,
                    "show": [["Safe", "result.safe"], ["Why not", WHY.get(modality, "result.reasons")],
                             ["Policy allows it", "policy_decision.allowed"]],
                    "note": "The form fills from this startup's own defaults." + keep + " Adds an entry to the startup's "
                            "history log in the server's data folder; an unsafe result also joins the waiting list."}, True),
        ("Safety", {"id": "optimizer", "title": "Search for a safer, better design", "src": f"{api}/optimizer/run",
                    "method": "POST", "button": "Run the design search", "fields": [_num("rounds", "Rounds", 1)],
                    "show": [["Designs tried", "rounds_evaluated"], ["Safe", "safe_candidates_count"],
                             ["Rejected as unsafe", "rejected_unsafe_count"], ["Best trade-offs found", "pareto_frontier_count"],
                             ["Best balanced: performance", "best_balanced_design.performance_score"],
                             ["Best balanced: safety margin", "best_balanced_design.safety_margin_score"]],
                    "table": {"path": "pareto_frontier", "caption": "Best trade-offs",
                              "cols": [["Try", "round"], ["Performance", "performance_score"],
                                       ["Safety margin", "safety_margin_score"], ["Safe", "safe"]]},
                    "note": CALC}, False),
        ("Safety", {"id": "neurorights", "title": "Neural privacy and rights", "src": f"{api}/ethics/neurorights",
                    "button": "Check neural rights",
                    "show": [["Meets the checklist", "neurorights_compliant"], ["Implanted", "implantable"],
                             ["Raw neural data stays on the device", "controls.edge_only_raw_neural_data"],
                             ["Consent can be withdrawn", "controls.revocable_consent_ledger"],
                             ["Frameworks mapped", "frameworks_mapped.#"], ["Blocking problems", "blocking_violations"]],
                    "note": "A checklist worked out on a computer, not legal advice. Writes nothing."}, False),
        ("Signals and decoder", {"id": "qc", "title": "Is the signal good enough?", "src": f"{api}/signals/qc", "method": "POST",
                                 "button": "Check signal quality",
                                 "fields": [_num("total_channels", "Channels", 1), _num("bad_channels", "Bad channels", 1),
                                            _num("median_impedance_kohm", "Median impedance (kOhm)"),
                                            _num("cardiac_snr_db", "Heartbeat signal-to-noise (dB)"),
                                            _num("line_noise_ratio", "Mains hum share"),
                                            _num("motion_burst_pct", "Motion bursts (%)")],
                                 "show": [["Passed", "qc.passed"], ["Good channels (share)", "qc.good_channel_ratio"],
                                          ["Impedance fine", "qc.impedance_ok"], ["Why not", "qc.reasons"],
                                          ["File layout valid", "manifest.valid"], ["File format", "manifest.format"],
                                          ["Latency in budget", "latency.within_budget"], ["Slow-case latency (ms)", "latency.p95_ms"],
                                          ["Budget (ms)", "latency.budget_p95_ms"]],
                                 "note": CALC}, False),
        ("Signals and decoder", {"id": "simulate", "title": "Simulate a signal", "src": f"{api}/signals/simulate",
                                 "method": "POST", "button": "Simulate a signal",
                                 "fields": [_num("n_samples", "Samples", 1),
                                            {"name": "inject_artifact", "label": "Add a motion artifact", "type": "select",
                                             "options": ["", "yes"], "hint": "Blank keeps the signal clean."}],
                                 "show": [["Artifact added", "artifact_injected"], ["Samples", "n_samples"],
                                          ["Spikes found", "spike_count"], ["Signal-to-noise (dB)", "estimated_snr_db"],
                                          ["Quality passed", "qc.passed"], ["Slow-case latency (ms)", "edge_latency.p95_ms"],
                                          ["How it is known", "evidence_tier"]],
                                 "note": "A synthetic signal, not a recording. Writes nothing."}, False),
        ("Signals and decoder", {"id": "pccp", "title": "May the decoder change go live?", "src": f"{api}/decoders/pccp",
                                 "method": "POST", "button": "Ask for approval",
                                 "fields": [{"name": "candidate_version", "label": "New version", "type": "text", "hint": EMPTY_HINT},
                                            _num("drift_zscore", "Drift (z-score)"),
                                            _num("baseline_bitrate_bps", "Old bit rate (bits/s)"),
                                            _num("candidate_bitrate_bps", "New bit rate (bits/s)"),
                                            _num("latency_p95_ms", "Slow-case latency (ms)"),
                                            _num("safety_regressions", "Safety regressions", 1)],
                                 "show": [["Verdict", "verdict"], ["Held back from live use", "abstain_live_actuation"],
                                          ["New version", "candidate_version"], ["Drift (z-score)", "drift_zscore"],
                                          ["Bit-rate change (bits/s)", "bitrate_delta_bps"], ["Why", "reasons"],
                                          ["Signed digest", "digest_sha256"]],
                                 "note": "Adds an entry to the startup's history log; any verdict other than promote also "
                                         "joins the waiting list. " + REG}, True),
        ("Signals and decoder", {"id": "benchmarks", "title": "Benchmarks", "src": f"{api}/benchmarks/run",
                                 "button": "Run the benchmarks",
                                 "show": [["Information rate (bits/min)", "wolpaw_itr.itr_bits_per_min"],
                                          ["Accuracy", "wolpaw_itr.accuracy"], ["Pointing throughput (bits/s)", "fitts_law.throughput_bps"],
                                          ["Repeatability (ICC)", "longitudinal_icc.icc_2_1"],
                                          ["Repeatability grade", "longitudinal_icc.reliability_grade"],
                                          ["How it is known", "evidence_tier"]],
                                 "note": "Calibrated to public reference figures; worked out on a computer, not measured."}, True),
        ("Regulatory", {"id": "dhf", "title": "Design-history readiness", "src": f"{api}/regulatory/dhf",
                        "button": "Check readiness", "auto": True, "emptyIf": "required_artifacts_count",
                        "empty": "None of this startup's standards match the readiness table, so nothing is scored.",
                        "show": [["Readiness (%)", "overall_readiness_pct"], ["Items done", "completed_artifacts_count"],
                                 ["Items needed", "required_artifacts_count"], ["Ready to file", "ide_submission_ready"]],
                        "table": {"path": "standards_breakdown", "caption": "By standard",
                                  "cols": [["Standard", "standard"], ["Done", "completed_count"], ["Needed", "required_count"]]},
                        "note": REG}, False),
        ("Regulatory", {"id": "qsub", "title": "Pre-submission draft", "src": f"{api}/regulatory/qsub",
                        "button": "Draft the pre-submission",
                        "show": [["Study design", "study_design"], ["Main safety goal", "endpoints.primary_safety"],
                                 ["Main benefit goal", "endpoints.primary_efficacy"],
                                 ["People to enrol", "statistical_power.recommended_sample_size_n"],
                                 ["Stopping rule", "dsmb_stopping_rule"], ["Questions for the agency", "fda_qsub_questions.#"]],
                        "note": REG}, False),
        ("Regulatory", {"id": "cyber", "title": "Cybersecurity file", "src": f"{api}/security/524b",
                        "button": "Check cybersecurity",
                        "show": [["Ready for the agency's first check", "fda_524b_rta_ready"],
                                 ["Hardware kill switch", "hardware_kill_switch"],
                                 ["Signed updates with rollback guard", "signed_ota_rollback_protection"],
                                 ["Encryption", "encryption_cipher"], ["Top threats listed", "stride_top_threats.#"],
                                 ["Blocking findings", "blocking_findings"]],
                        "note": REG}, False),
        ("Regulatory", {"id": "efs", "title": "Early clinical trial, simulated", "src": f"{api}/clinical/simulate-efs",
                        "method": "POST", "button": "Simulate the trial",
                        "fields": [_num("n_subjects", "People", 1), _num("months", "Months", 1),
                                   {"name": "inject_sae_cluster", "label": "Add a cluster of serious events", "type": "select",
                                    "options": ["", "yes"], "hint": "Blank runs the trial without one."}],
                        "show": [["People", "cohort_size_n"], ["Months run", "completed_months"],
                                 ["Main measure", "primary_efficacy_metric"], ["Average result", "final_mean_efficacy"],
                                 ["Serious device events", "cumulative_device_saes"], ["Stopped by the safety board", "dsmb_halted"],
                                 ["Why stopped", "halt_reason"], ["Go on to a larger trial", "pivotal_go_decision"]],
                        "table": {"path": "monthly_trajectory", "caption": "Month by month",
                                  "cols": [["Month", "month"], ["People", "active_subjects"], ["Result", "mean_primary_efficacy"],
                                           ["Serious events", "device_saes_this_month"], ["Board", "dsmb_status"]]},
                        "note": "A simulated trial, no real people. A stopped trial joins the waiting list. " + REG}, False),
        ("Business", {"id": "economics", "title": "Unit economics", "src": f"{api}/economics/model",
                      "button": "Show the economics",
                      "show": [["Payment path", "payer_pathway"], ["Hardware cost ($)", "unit_economics.hardware_cogs_usd"],
                               ["Paid per device ($)", "unit_economics.reimbursement_asp_usd"],
                               ["Gross margin (%)", "unit_economics.gross_margin_pct"],
                               ["Devices a year to break even", "unit_economics.annual_breakeven_units"],
                               ["Year-3 revenue ($M)", "unit_economics.projected_yr3_revenue_m"]],
                      "note": "Planning model, not financial advice. Writes nothing."}, False),
        ("Business", {"id": "fto", "title": "Patent check", "src": f"{api}/ip/fto", "button": "Check patents",
                      "show": [["Risk", "fto_risk_level"], ["Crowded areas", "crowded_patent_clusters.#"],
                               ["Open areas", "design_around_whitespace.#"]],
                      "note": "A research draft, not legal advice. Writes nothing."}, True),
        ("Business", {"id": "supply", "title": "Supply chain", "src": f"{api}/ops/supply-chain", "button": "Show the supply chain",
                      "show": [["Build lead time (weeks)", "foundry_manufacturing.lead_time_weeks"],
                               ["Expected yield (%)", "foundry_manufacturing.estimated_yield_pct"],
                               ["Animal safety study (weeks)", "glp_preclinical.duration_weeks"],
                               ["Weeks to first in human", "estimated_pre_fih_critical_path_weeks"],
                               ["Longest pole", "longest_pole_bottleneck"], ["Site needs listed", "clinical_site_readiness.#"]],
                      "note": "Planning model. Writes nothing."}, False),
        ("Business", {"id": "hiring", "title": "Hiring plan", "src": f"{api}/org/hiring-plan", "button": "Show the hiring plan",
                      "show": [["Payroll saved a year ($)", "estimated_annual_payroll_saved_usd"],
                               ["First hires listed", "priority_hires.#"],
                               ["Roles helped by the factory", "roles_augmented_by_neuroforge.#"]],
                      "note": "Planning model. Writes nothing."}, True),
        ("Proof", {"id": "waiting", "title": "Waiting for a person", "src": f"{api}/hitl", "button": "Show the waiting list",
                   "auto": True, "emptyIf": "items.0",
                   "empty": "Nothing is waiting. An unsafe safety check, a held decoder change or a stopped trial adds an item.",
                   "show": [["Items", "items.#"]],
                   "table": {"path": "items", "caption": "Waiting for a person",
                             "cols": [["Area", "domain"], ["Severity", "severity"], ["Status", "status"], ["What", "summary"]]},
                   "note": "Held in the server's memory; a restart empties it."}, True),
        ("Proof", {"id": "export", "title": "Hardware hand-off file", "src": f"{api}/hardware/export", "button": "Build the file",
                   "show": [["File name", "export_filename"], ["Settings in the file", "config.#"], ["Approach", "modality"]],
                   "note": "A configuration file, built on request; nothing is written to disk."}, True),
    ]


def _downloads(slug: str) -> str:
    links = [("Data room (zip)", f"/{slug}/api/dataroom.zip"), ("Signed regulatory receipt (zip)", f"/{slug}/api/regulatory/receipt.zip"),
             ("Dossier (web page)", f"/{slug}/dossier")]
    items = "".join(f'<li><a href="{core.esc(h)}">{core.esc(t)}</a> <code>{core.esc(h)}</code></li>' for t, h in links)
    return ('<section class="hk-panel" id="act-downloads" aria-labelledby="dl-h"><div class="hk-panel__head">'
            '<p class="hk-kicker">Proof · GET</p></div><h2 id="dl-h" class="hk-panel__sub">Downloads</h2>'
            f"<ul>{items}</ul><p class=\"guide-note\">Built by this startup's server when you click. {REG}</p></section>")


def _side(s: dict[str, Any], steps: list[tuple[str, dict[str, Any]]]) -> str:
    groups = ""
    for step in STEPS:
        li = "".join(f'<li><a href="#act-{core.esc(p["id"])}">{core.esc(p["title"])}</a></li>' for st, p in steps if st == step)
        if step == "Proof":
            li += '<li><a href="#act-downloads">Downloads</a></li>'
        groups += f'<h3 class="hk-kicker">{core.esc(step)}</h3><ul>{li}</ul>'
    return (
        '<section class="hk-panel" aria-labelledby="steps-h"><h2 id="steps-h" class="hk-panel__sub">Steps</h2>'
        f"{groups}<p class=\"guide-note\">Every result is worked out on a computer. Bench measurements: Not run.</p></section>"
        '<section class="hk-panel" aria-labelledby="go-h"><h2 id="go-h" class="hk-panel__sub">Go to</h2><ul>'
        f'<li><a href="../../startups/{core.esc(s["slug"])}.html">This startup\'s sheet</a></li>'
        '<li><a href="../console.html">Factory console</a></li><li><a href="../../index.html">Factory index</a></li></ul></section>'
    )


def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    r = rel.strip("/")
    if not (r.startswith("startups/") and r.endswith(".html")):
        return None
    slug = r[len("startups/"):-len(".html")]
    s = next((x for x in startups if x["slug"] == slug), None)
    if s is None:
        return None
    steps = _panels(slug, s["group"])
    panels = []
    for step, p, hide in steps:
        p = {**p, "kicker": f'{step} · {p.get("method", "GET")}'}
        html = core.action_panel(p)
        panels.append(noraw(html) if hide else html)
    panels.append(_downloads(slug))
    from . import guide_hero as hero

    i = next(k for k, x in enumerate(startups) if x["slug"] == slug)
    vp = REPO / "visions" / f"{slug}.json"
    v = json.loads(vp.read_text(encoding="utf-8")) if vp.is_file() else {"name": s["name"], "modality": s["group"]}
    fig = hero.hero(factory, s, v, n=1, idx=i + 1, status="WORKBENCH · ILLUSTRATIVE", block=False)
    nxt = startups[(i + 1) % len(startups)]
    html = core.bench_page(
        factory,
        title=f"{s['name']} workbench",
        depth=2,
        kicker=["Workbench", s.get("group_name", s["group"])],
        h1=f"{core.esc(s['name'])} workbench",
        flags=["In-silico", "Live from the server"],
        lead=core.esc(_clean(
            f"{s['name']} from safety to proof, in five steps: {', '.join(STEPS).lower()}. Each panel asks this startup's "
            "own server; press its button to run it.")),
        panels=panels,
        side=_side(s, [(st, p) for st, p, _h in steps]),
        where=core._where("Workbench", s["name"], ("Factory console", "../console.html"),
                          (nxt["name"], f'{nxt["slug"]}.html') if nxt["slug"] != slug else None),
        fig=fig,
    )
    return html.replace("</body>", NORAW_JS + "</body>", 1)
