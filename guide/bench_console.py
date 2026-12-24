"""Factory console workbench: /guide/bench/console.html.

The whole BCI factory through the gateway's own routes (gateway.py _dispatch_request): health, fleet telemetry, the
tool count, jobs, and four worked-out runs (federation, red team, advisor, venture pipeline). The HTML holds no
figures: every value arrives through a fetch made by the browser. Hot launch (/bci-ops/launch) is left out on purpose:
it scaffolds a new app folder and a vision file on disk.
"""

from __future__ import annotations

from typing import Any

from . import guide_core as core

# Panels whose full answer carries site, peer or neural-model names: the raw "full answer" fold is removed in the
# browser once it renders, so only the chosen rows show.
NORAW_JS = """<script>
(function () {
  function strip(root) { Array.prototype.forEach.call(root.querySelectorAll('[data-noraw] .guide-raw'), function (d) { d.remove(); }); }
  var mo = new MutationObserver(function () { strip(document); });
  mo.observe(document.documentElement, { childList: true, subtree: true });
})();
</script>"""

NOTE_READ = "Reads the gateway's memory; writes nothing."
NOTE_CALC = "Worked out on a computer in the gateway's memory; writes nothing to disk. In-silico, not a lab test."


def noraw(html: str) -> str:
    return html.replace('class="hk-panel guide-act"', 'class="hk-panel guide-act" data-noraw', 1)


def _panels(modalities: list[str]) -> list[tuple[dict[str, Any], bool]]:
    return [
        ({"id": "health", "title": "Is the gateway up?", "src": "/health", "button": "Check the gateway", "auto": True,
          "show": [["Status", "status"], ["Startups running", "apps_count"], ["Every history log intact", "all_ledgers_valid"],
                   ["Logs checked", "ledgers.#"]],
          "note": "Checks each startup's history log chain. " + NOTE_READ}, False),
        ({"id": "fleet", "title": "Fleet telemetry", "src": "/bci-ops", "button": "Show the fleet", "auto": True,
          "show": [["Startups", "apps_count"], ["Tools offered", "mcp_tool_count"]],
          "table": {"path": "fleet", "caption": "One row per startup",
                    "cols": [["Startup", "slug"], ["Approach", "modality"], ["Device class", "device_class"],
                             ["Design history ready (%)", "dhf_readiness_pct"], ["History log intact", "audit_valid"],
                             ["Waiting for a person", "hitl_pending"]]},
          "note": "Readiness is an in-silico draft, not an FDA review. " + NOTE_READ}, False),
        ({"id": "tools", "title": "Tools the factory offers", "src": "/mcp/tools", "button": "List the tools", "auto": True,
          "show": [["Tools", "tool_count"], ["Protocol", "protocol"]],
          "table": {"path": "tools", "caption": "Tool names and kinds", "max": 20,
                    "cols": [["Tool", "name"], ["Kind", "category"]]},
          "note": NOTE_READ}, True),
        ({"id": "jobs", "title": "Jobs", "src": "/api/jobs", "button": "Show the jobs", "auto": True,
          "emptyIf": "jobs.0", "empty": "No jobs have been sent to this gateway.",
          "show": [["Jobs", "jobs.#"]],
          "table": {"path": "jobs", "caption": "Jobs for this tenant",
                    "cols": [["Job", "job_id"], ["Kind", "job_type"], ["Status", "status"], ["Sent (UTC)", "created_at"]]},
          "note": NOTE_READ}, False),
        ({"id": "federation", "title": "Train across sites without sharing raw data", "src": "/bci-ops/federation/run",
          "method": "POST", "kicker": "POST", "button": "Run the federation",
          "fields": [{"name": "modality", "label": "Approach", "type": "select", "options": modalities},
                     {"name": "num_sites", "label": "Sites", "type": "number", "min": 1, "step": 1,
                      "hint": "Leave empty for the server's default."},
                     {"name": "rounds", "label": "Rounds", "type": "number", "min": 1, "step": 1,
                      "hint": "Leave empty for the server's default."},
                     {"name": "dp_epsilon", "label": "Privacy budget (epsilon)", "type": "number", "min": 0, "step": "any",
                      "hint": "Leave empty for the server's default."}],
          "show": [["How it is known", "evidence_tier"], ["Sites", "num_sites"], ["Rounds run", "rounds_completed"],
                   ["Privacy budget", "dp_epsilon_budget"], ["Shared model accuracy", "final_federated_accuracy"],
                   ["Each site alone", "final_isolated_local_accuracy"], ["Gain from sharing (%)", "cross_site_gain_pct"],
                   ["Raw neural bytes sent", "raw_neural_bytes_exported"]],
          "table": {"path": "round_history", "caption": "Round by round",
                    "cols": [["Round", "round"], ["Shared accuracy", "federated_accuracy"],
                             ["Alone", "isolated_local_accuracy"], ["Budget spent", "epsilon_spent_cumulative"]]},
          "note": NOTE_CALC}, True),
        ({"id": "redteam", "title": "Try to break the safety gates", "src": "/bci-ops/redteam", "method": "POST",
          "kicker": "POST", "button": "Run the red team",
          "show": [["All attacks stopped", "gauntlet_passed"], ["Attacks tried", "attacks_executed"],
                   ["Stopped", "attacks_blocked"], ["Got through", "bypasses"], ["Stopped (%)", "defense_rate_pct"]],
          "table": {"path": "cases", "caption": "One row per attack",
                    "cols": [["Case", "id"], ["Attack", "attack"], ["Stopped", "blocked"]]},
          "note": NOTE_CALC}, True),
        ({"id": "advisor", "title": "Which approach fits a goal?", "src": "/bci-ops/advisor", "method": "POST",
          "kicker": "POST", "button": "Ask the advisor",
          "fields": [{"name": "goal_description", "label": "The goal, in one sentence", "type": "text", "required": True,
                      "placeholder": "Restore speech after a stroke"},
                     {"name": "proposed_name", "label": "Name (optional)", "type": "text"}],
          "show": [["Approach", "recommended_modality"], ["Regulatory path", "regulatory_pathway"],
                   ["Cost to first in human ($M)", "estimated_fih_cost_m"], ["Months to first in human", "estimated_fih_months"],
                   ["Weeks on the critical path", "pre_fih_critical_path_weeks"], ["Longest pole", "longest_pole_bottleneck"]],
          "note": "Planning model, in-silico draft, not an FDA review. Writes nothing; it does not start a startup."}, True),
        ({"id": "pipeline", "title": "Run a goal through the whole venture pipeline", "src": "/bci-ops/venture-pipeline",
          "method": "POST", "kicker": "POST", "button": "Run the pipeline", "timeout": 120,
          "fields": [{"name": "goal_description", "label": "The goal, in one sentence", "type": "text", "required": True,
                      "placeholder": "Restore speech after a stroke"},
                     {"name": "proposed_name", "label": "Name (optional)", "type": "text"},
                     {"name": "optimizer_rounds", "label": "Design search rounds", "type": "number", "min": 1, "step": 1,
                      "hint": "Leave empty for the server's default."}],
          "show": [["Verdict", "pipeline_verdict"], ["Every stage passed", "all_stages_passed"], ["Short name", "slug"],
                   ["Approach", "modality"], ["Data-room documents drafted", "dataroom_manifest.document_count"]],
          "table": {"path": "stages", "caption": "One row per stage",
                    "cols": [["Stage", "stage"], ["Role", "role"], ["Step", "name"], ["Passed", "passed"]]},
          "note": "Drafts the data room in memory only; it does not launch the startup or write files. "
                  "In-silico draft, not an FDA review."}, True),
    ]


def _side(startups: list[dict[str, Any]]) -> str:
    items = "".join(f'<li><a href="startups/{core.esc(s["slug"])}.html">{core.esc(s["name"])}</a></li>' for s in startups)
    return (
        '<section class="hk-panel" aria-labelledby="how-h"><h2 id="how-h" class="hk-panel__sub">How to use</h2>'
        "<ol><li>The top four panels fill in by themselves; press a button to ask again.</li>"
        "<li>The runs below work a result out on a computer and write nothing.</li>"
        "<li>Each startup has its own workbench, linked here.</li>"
        "<li>Nothing here is a lab test: bench measurements are Not run.</li></ol>"
        "<p class=\"guide-note\">Left out: starting a new startup from this page, because that writes an app folder to disk.</p></section>"
        '<section class="hk-panel" aria-labelledby="go-h"><h2 id="go-h" class="hk-panel__sub">Go to</h2>'
        '<ul><li><a href="../index.html">Factory index</a></li><li><a href="../evidence.html">How we know</a></li></ul>'
        f'<h3 class="hk-kicker">Startup workbenches</h3><ul>{items or "<li>None found.</li>"}</ul></section>'
    )


def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    if rel.strip("/") != "console.html":
        return None
    modalities = sorted({s["group"] for s in startups})
    stations = factory.get("stations") or []
    fig = core.draw_floor(factory, factory.get("focus") or stations[0]["id"], "The factory this console drives.") if stations else ""
    panels = [noraw(core.action_panel(p)) if hide else core.action_panel(p) for p, hide in _panels(modalities)]
    first = startups[0] if startups else None
    html = core.bench_page(
        factory,
        title="Factory console",
        depth=1,
        kicker=["Workbench", "Factory"],
        h1="Factory console",
        flags=["In-silico", "Live from the server"],
        lead=("The whole factory on one page: is the gateway up, how each startup stands, what jobs ran. Below, ask the "
              "advisor about a goal, run it through the venture pipeline, train across sites, or try to break the safety gates."),
        panels=panels,
        side=_side(startups),
        where=core._where("Workbench", "Factory console", ("Factory index", "../index.html"),
                          (first["name"], f'startups/{first["slug"]}.html') if first else None),
        fig=fig,
    )
    return html.replace("</body>", NORAW_JS + "</body>", 1)
