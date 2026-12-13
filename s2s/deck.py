"""S2S slide decks for the BCI startup factory: one deck per startup at startups/<slug>/deck.html.

Ported from the silicon factory's s2s_deck.py. This repo has one edition (no internal deck, no staff key). Every slide
is real HTML (<section class="slide" id="s-n">) with real prev/next links, so the deck reads without scripts;
s2s-deck.js only adds keys and the "n / N" plate. Device figures come from the startup's own code, run in-process
(its server's run_modality_physics, and the shared signal, benchmark, economics, trial and design-history functions),
and every one is labelled a planning estimate: worked out on a computer, not a lab or clinical result. A call that
fails or a value that is not returned is drawn as a hatched ghost, never as a zero.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
import re
import sys
import threading
from typing import Any, Callable

from . import s2s_charts as ch
from . import s2s_core as core
from . import site

esc = core.esc
REPO = site.REPO
_ROUTE = re.compile(r"^startups/([a-z0-9][a-z0-9-]*)/deck\.html$")
_CACHE: dict[str, dict[str, Any]] = {}
_LOCK = threading.Lock()
SIM = "Worked out on a computer, not a lab or clinical result."

# What each modality's safety check returns, as (plain name, value path, limit path in the result or default-parameter
# name or "fn:param" signature default, kind). "max": the value must stay under the limit; "min": it must stay over.
# A limit the code does not return is None and drawn as a ghost.
CHECKS: dict[str, list[tuple[str, str, str | None, str]]] = {
    "intracortical": [("Charge per pulse (Shannon k)", "stimulation.shannon_k", "stimulation.shannon_limit_k", "max"),
                      ("Charge density", "stimulation.charge_density_uc_cm2", "stimulation.cic_limit_uc_cm2", "max"),
                      ("Electrode voltage", "stimulation.estimated_voltage_v", "stimulation.water_window_v", "max"),
                      ("Tissue warming", "bioheat.steady_state_delta_t_c", "bioheat.iso_14708_3_limit_c", "max")],
    "tfus": [("Mechanical index", "mechanical_index", "evaluate_tfus_protocol:mi_limit", "max"),
             ("Average sound intensity", "ispta_mw_cm2", "evaluate_tfus_protocol:ispta_limit_mw_cm2", "max")],
    "cmos_afe": [("Input noise", "input_referred_noise_uv_rms", "evaluate_neural_afe:max_noise_uv_rms", "max")],
    "biohybrid": [("Ultrasound drive", "gv_activation_pressure_kpa", "gv_collapse_threshold_kpa", "max")],
    "retinal": [("Average light on the retina", "avg_retinal_irradiance_mw_mm2", "ansi_ocular_mpe_mw_mm2", "max"),
                ("Charge per pulse (Shannon k)", "shannon_k", None, "max")],
    "endovascular": [("Vessel blocked by the stent", "hemodynamics_gate.stent_strut_obstruction_pct",
                      "hemodynamics_gate.max_obstruction_pct", "max"),
                     ("Stent grip", "hemodynamics_gate.radial_force_safety_factor", "hemodynamics_gate.min_safety_factor", "min"),
                     ("X-ray skin dose", "procedural_and_dapt_gate.fluoroscopy_skin_dose_gy", "procedural_and_dapt_gate.max_dose_gy", "max"),
                     ("Blood-thinner course", "procedural_and_dapt_gate.dapt_protocol_days", "procedural_and_dapt_gate.min_dapt_days", "min")],
    "ecog": [("Film thickness", "film_thickness_um", None, "max")],
    "td-fnirs": [("Light power on the scalp", "laser_power_mw_cm2", None, "max")],
}


_UNITS = (("_uc_cm2", "µC/cm²"), ("_mw_cm2", "mW/cm²"), ("_mw_mm2", "mW/mm²"), ("_uv_rms", "µV rms"), ("_kpa", "kPa"),
          ("_pct", "%"), ("_gy", "Gy"), ("_days", "days"), ("_um", "µm"), ("_c", "°C"), ("_v", "V"))


def _unit(path: str) -> str:
    return next((u for suf, u in _UNITS if path.endswith(suf)), "")


def _clean(t: Any) -> str:
    return site._clean(str(t if t is not None else ""))


def _try(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception:  # noqa: BLE001 - a failed call is drawn as a ghost, never as a number
        return None


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _get(d: Any, path: str) -> Any:
    for k in path.split("."):
        d = d.get(k) if isinstance(d, dict) else None
    return d


def _repo_path() -> None:
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))


# --------------------------------------------------------------------------------------------- data, once per process
def _app(slug: str) -> Any:
    path = REPO / "apps" / slug / "server.py"
    spec = importlib.util.spec_from_file_location(f"s2s_deck_srv_{slug.replace('-', '_')}", path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _limit(src: str | None, res: dict[str, Any], params: dict[str, Any]) -> float | None:
    if not src:
        return None
    if ":" in src:
        fn, p = src.split(":", 1)
        import packages.bci_physics as phys

        d = inspect.signature(getattr(phys, fn)).parameters[p].default
        return _num(d)
    return _num(_get(res, src)) if "." in src or src in res else _num(params.get(src))


def data(slug: str) -> dict[str, Any]:
    """Every figure the deck draws for one startup, computed once per process. Missing pieces are None."""
    with _LOCK:
        if slug in _CACHE:
            return _CACHE[slug]
    _repo_path()
    v = _try(lambda: json.loads((REPO / "visions" / f"{slug}.json").read_text(encoding="utf-8"))) or {}
    mod_ = v.get("modality", "")
    out: dict[str, Any] = {"vision": v}
    app = _try(lambda: _app(slug))
    params = (getattr(app, "STARTUP_META", {}) or {}).get("default_physics_params") or v.get("default_physics_params") or {}
    out["physics"] = _try(lambda: app.run_modality_physics(mod_, params)) if app else None
    res = out["physics"] or {}
    checks = []
    for name, vp, lp, kind in CHECKS.get(mod_, []):
        val, lim = _num(_get(res, vp)), _try(lambda lp=lp: _limit(lp, res, params))
        use = None
        if val is not None and lim:
            use = (val / lim if kind == "max" else (lim / val if val else None))
        checks.append((name, val, lim, kind, None if use is None else round(use * 100, 1), _unit(vp)))
    out["checks"] = checks
    from packages.bci_benchmarks import run_modality_benchmark
    from packages.bci_clinical import simulate_efs_clinical_trial
    from packages.bci_economics import model_bci_unit_economics
    from packages.bci_signals import simulate_neural_epoch

    out["epoch"] = _try(lambda: simulate_neural_epoch(mod_, n_samples=120, inject_artifact=False))
    out["bench"] = _try(lambda: run_modality_benchmark(mod_))
    out["econ"] = _try(lambda: model_bci_unit_economics(mod_))
    out["efs"] = _try(lambda: simulate_efs_clinical_trial(v.get("name", slug), mod_))
    out["dhf"] = _try(lambda: site._dhf(v))
    t = REPO / "apps" / slug / "test_app.py"
    out["asserts"] = t.read_text(encoding="utf-8").count("assert ") if t.is_file() else None
    with _LOCK:
        _CACHE[slug] = out
    return out


# --------------------------------------------------------------------------------------------- slide frame
class Deck:
    def __init__(self, f: dict[str, Any]):
        self.f, self.slides, self.fig = f, [], 1  # FIG. 1 is the scale model on the cover

    def n(self) -> int:
        self.fig += 1
        return self.fig

    def add(self, kicker: str, head: str, body: str, cls: str = "") -> None:
        self.slides.append((kicker, head, body, cls))

    def html(self) -> str:
        N = len(self.slides)
        out = [f'<p class="s2d-prog" hidden aria-live="polite"><span class="hk-mono"><b>1</b> / {N}</span></p>']
        for i, (kicker, head, body, cls) in enumerate(self.slides, 1):
            tag = "h1" if i == 1 else "h2"
            prev = (f'<a href="#s-{i - 1}" rel="prev">&larr; <span>Back</span></a>' if i > 1
                    else '<span class="s2d-off" aria-hidden="true">&larr; Back</span>')
            nxt = (f'<a href="#s-{i + 1}" rel="next"><span>Next</span> &rarr;</a>' if i < N
                   else '<a href="#s-1"><span>Back to the start</span> &uarr;</a>')
            out.append(
                f'<section class="slide {cls}" id="s-{i}" aria-label="Slide {i} of {N}" tabindex="-1">'
                f'<header class="s2d-top"><p class="hk-kicker"><span>{esc(kicker)}</span></p>'
                f'<{tag} class="s2d-h">{head}</{tag}></header><div class="s2d-body">{body}</div>'
                f'<footer class="s2d-foot"><span class="s2d-plate hk-mono">SLIDE {i:02d} / {N:02d}</span>'
                f'<span class="s2d-dwg hk-mono">{esc(self.f["dwg"])} · REV {esc(self.f["rev"])}</span>'
                f'<nav class="s2d-go" aria-label="Slide {i} of {N}">{prev}{nxt}</nav></footer></section>')
        return "".join(out)


def _p(text: str, cls: str = "s2d-lede") -> str:
    return f'<p class="{cls}">{esc(text)}</p>'


def _ol(items: list[str], focus_first: bool = True) -> str:
    lis = "".join(f'<li{" class=s2d-on" if focus_first and i == 0 else ""}>{esc(x)}</li>' for i, x in enumerate(items))
    return f'<ol class="s2d-list">{lis}</ol>'


def _two(left: str, right: str, cls: str = "") -> str:
    return f'<div class="s2d-two {cls}"><div>{left}</div><div>{right}</div></div>'


def _ghost(d: Deck, title: str, why: str) -> str:
    return ch.hbar([(title, None)], focus=None, title=title, caption=f"{why} Drawn as a gap, not a zero.", n=d.n(),
                   label="Planning estimate")


def _est(rows: list[tuple[str, Any, str]], label: str) -> str:
    """Ruled rows of planning estimates; a missing value shows as a gap."""
    return core._rows([(lbl, (ch.fmt(v, u) if v is not None else None), "Planning estimate" if v is not None else "unknown",
                        "" if v is not None else "not returned") for lbl, v, u in rows], label, show_src=False)


def _focus(rows: list[tuple[str, float | None]]) -> int | None:
    idx = [i for i, (_n, v) in enumerate(rows) if v is not None]
    return max(idx, key=lambda i: rows[i][1]) if idx else None


# --------------------------------------------------------------------------------------------- slides
def _deck(f: dict[str, Any], s: dict[str, Any]) -> str:
    slug = s["slug"]
    D = data(slug)
    v, dhf = D["vision"], D["dhf"] or {}
    name = s["name"]
    tagline = _clean(v.get("tagline", "")).rstrip(".")
    indication = _clean(v.get("indication", "")).rstrip(".")
    moat = _clean(v.get("moat", "")).rstrip(".")
    d = Deck(f)
    # 1 cover
    cover = _two(f'<p class="s2d-lede">{esc(tagline)}.</p>' + core._titleblock(f, "PUBLIC · DECK")
                 + _p(f"{s['group_name']} · {s.get('stage', '')}", "s2d-note"),
                 core.draw_floor(f, s["group"], f"Where {name} sits in the factory."), "s2d-fig s2d-cov")
    d.add(f"{s['group_name']} · Slide deck", f"{esc(name)}, <em>in slides</em>", cover, "s2d-cover")
    # 2 problem
    side = [("Who it is for", indication or None, "sourced", ""), ("Approach", s["group_name"], "sourced", ""),
            ("Device class", _clean(v.get("device_class", "")) or None, "sourced", "")]
    d.add("The problem", "What it <em>takes on</em>",
          _two(f'<p class="s2d-big">{esc(indication)}.</p>' + _p("That is the job, in the words of its own vision file.", "s2d-note"),
               core._rows(side, "The job in three lines", show_src=False)))
    # 3 builds
    d.add("What it builds", "What it <em>builds</em>",
          _two(f'<p class="s2d-big">{esc(tagline)}.</p>', _p(s.get("builds", ""))
               + _p("Read from its vision file. No device has been built or tested.", "s2d-note")))
    # 4 moat
    d.add("What sets it apart", "What sets it <em>apart</em>",
          _two(f'<p class="s2d-big">{esc(moat)}.</p>', _p("A claim from its vision file. Nothing here has been compared "
                                                           "against a real device.", "s2d-note")))
    # 5 how it is checked
    known = dhf.get("known") or []
    rows = [("Standards it names", len(v.get("standards", [])) or None), ("Standards the table scores", len(known) or None),
            ("Design-history items done", dhf.get("completed_artifacts_count") or None),
            ("Items the standards need", (dhf.get("required_artifacts_count") or None) if known else None),
            ("Checks in its test file", D["asserts"] or None), ("Lab tests", None)]
    fig = ch.iso_columns(rows, focus=_focus(rows), title="What checks it", n=d.n(),
                         caption="Counts read from its files and the design-history table. Lab tests: Not run.")
    d.add("How it is checked", "From a file <em>to a check</em>",
          _two(_p("Each startup is a vision file and an app folder. Its server runs a safety check on a computer model of "
                  "the device; the design-history table scores what its standards ask for. Nothing has been measured."),
               fig, "s2d-fig"))
    # 6 safety check
    phys = D["physics"]
    if phys and D["checks"]:
        rows = [(nm, use) for nm, _v, _l, _k, use, _u in D["checks"]]
        fig = ch.hbar(rows, focus=_focus(rows), title="Share of each safety limit used", n=d.n(), unit="%",
                      note_missing="limit not returned", label="Planning estimate",
                      caption=f"Its own safety check at default settings. Under 100 passes. {SIM}")
        verdict = ("The simulated safety check passes." if phys.get("safe") is True else
                   "The simulated safety check does not pass." if phys.get("safe") is False else "The check gave no verdict.")
        detail = _est([(nm, val, u) for nm, val, _l, _k, _p, u in D["checks"]], "Values its check returns")
        left = _p(verdict + " It runs the startup's own code at its default settings.") + detail
    else:
        fig, left = _ghost(d, "Safety limits", "Its safety check did not return limits."), _p("No safety check answered.")
    d.add("Its safety check", "How close it runs <em>to its limits</em>", _two(left, fig, "s2d-fig"))
    # 7 signals and decoder
    ep, bm = D["epoch"] or {}, D["bench"] or {}
    samples = [x for x in ep.get("samples", []) if _num(x) is not None]
    if samples:
        spikes = [i for i in ep.get("spike_indices", []) if isinstance(i, int) and i < len(samples)]
        fig = ch.line([(float(i), float(y)) for i, y in enumerate(samples)], focus=spikes[0] if spikes else None,
                      title="One simulated stretch of signal", n=d.n(), xlab="Sample", ylab="Signal",
                      caption=f"A synthetic recording from its signal simulator. {SIM}")
    else:
        fig = _ghost(d, "Simulated signal", "The signal simulator returned nothing.")
    wo, icc = bm.get("wolpaw_itr") or {}, bm.get("longitudinal_icc") or {}
    side = _est([("Signal over noise", _num(ep.get("estimated_snr_db")), "dB"),
                 ("Signal check", (ep.get("qc") or {}).get("passed"), ""),
                 ("Decoding rate", _num(wo.get("itr_bits_per_min")), "bits/min"),
                 ("Decoder accuracy", _num(wo.get("accuracy")), ""),
                 ("Day-to-day steadiness", _num(icc.get("icc_2_1")), "")], "Signal and decoder")
    d.add("Signals and decoder", "What it reads, <em>and how well it decodes</em>", _two(side, fig, "s2d-fig"))
    # 8 design history
    stds = v.get("standards", [])
    by = {b.get("standard"): b for b in dhf.get("standards_breakdown", []) if isinstance(b, dict)}
    rows = [(st.replace("_", " "), _num(by[st].get("readiness_pct")) if st in by else None) for st in stds]
    if rows:
        fig = ch.hbar(rows, focus=_focus(rows), title="Design-history readiness by standard", n=d.n(), unit="%",
                      note_missing="not scored", label="Counted from files",
                      caption="Share of the items each standard asks for that its files mark done. A draft, not an FDA review.")
    else:
        fig = _ghost(d, "Design-history readiness", "It names no standard.")
    pct = _num(dhf.get("overall_readiness_pct"))
    note = (f"{ch.fmt(pct, '%')} ready overall: {dhf.get('completed_artifacts_count')} of {dhf.get('required_artifacts_count')} items."
            if known and pct is not None else "None of its standards match the readiness table, so nothing is scored.")
    d.add("Design history", "How ready <em>its paperwork is</em>", _two(_p(note), fig, "s2d-fig"))
    # 9 ladder
    req, done = dhf.get("required_artifacts_count") or 0, dhf.get("completed_artifacts_count") or 0
    steps = [("Vision written", True), ("Safety check passes in simulation", bool(phys and phys.get("safe") is True)),
             ("Design history scored", bool(known)), ("Design history complete", bool(req) and done >= req),
             ("Ready to file for a first trial", dhf.get("ide_submission_ready") is True), ("Lab test", False),
             ("First patient", False)]
    lad, now = [], False
    for nm, ok in steps:
        st_ = "done" if ok else ("open" if now else "now")
        now = now or not ok
        lad.append((nm, st_))
    d.add("Where it stands", "Where it is, <em>step by step</em>",
          ch.ladder(lad, title="Stage ladder", n=d.n(), caption="Each step from its files and its own checks. Lab test: Not run.")
          + _p(s.get("stage", ""), "s2d-note"), "s2d-wide")
    # 10 economics
    ue = (D["econ"] or {}).get("unit_economics") or {}
    rows = [("Price paid per implant", _num(ue.get("reimbursement_asp_usd"))),
            ("Monitoring fee per year", _num(ue.get("annual_saas_monitoring_usd"))),
            ("Year-one revenue per unit", _num(ue.get("year1_revenue_per_unit_usd"))),
            ("Parts and build cost per unit", _num(ue.get("hardware_cogs_usd"))),
            ("Gross profit per unit", _num(ue.get("gross_profit_per_unit_usd")))]
    fig = ch.hbar(rows, focus=4 if rows[4][1] is not None else None, title="Money per unit", n=d.n(), unit="USD",
                  label="Planning estimate", caption=f"From the shared economics model for its approach. {SIM}")
    side = _est([("Gross margin", _num(ue.get("gross_margin_pct")), "%"),
                 ("Units a year to break even", _num(ue.get("annual_breakeven_units")), ""),
                 ("Revenue in year three", _num(ue.get("projected_yr3_revenue_m")), "m USD")], "Economics")
    d.add("Economics", "What one unit <em>could earn</em>",
          _two(side + _p("A model, not financial advice and not a price anyone has paid.", "s2d-note"), fig, "s2d-fig"))
    # 11 early trial
    efs = D["efs"] or {}
    traj = [m for m in efs.get("monthly_trajectory", []) if isinstance(m, dict) and _num(m.get("month")) is not None]
    metric = _clean(efs.get("primary_efficacy_metric", "")) or "Main result"
    if traj:
        pts = [(float(m["month"]), _num(m.get("mean_primary_efficacy"))) for m in traj]
        hm = efs.get("halt_month")
        foc = next((i for i, m in enumerate(traj) if m["month"] == hm), len(traj) - 1)
        fig = ch.line(pts, focus=foc, title="A simulated first trial, month by month", n=d.n(), xlab="Month",
                      ylab=metric, caption=f"Simulated patients, not real trial data. {SIM}")
    else:
        fig = _ghost(d, "Simulated first trial", "The trial simulator returned nothing.")
    go = efs.get("pivotal_go_decision")
    side = _est([("Simulated patients", _num(efs.get("cohort_size_n")), ""),
                 ("Months simulated", _num(efs.get("completed_months")), ""),
                 ("Serious device problems", _num(efs.get("cumulative_device_saes")), ""),
                 ("Stopped by the safety board", efs.get("dsmb_halted"), ""),
                 ("Go to a larger trial", go, "")], "Simulated trial")
    d.add("Early clinical trial", "A first trial, <em>simulated</em>", _two(side, fig, "s2d-fig"))
    # 12 open
    qs = [_clean(q) for q in s.get("questions", [])]
    d.add("What is still open", "The questions <em>it has not answered</em>",
          _ol(qs) if qs else _p("No open question is recorded."))
    # 13 how to check it
    links = [("Its startup sheet", f"../../startups/{slug}.html", "every fact with the file it comes from"),
             ("Its landing page", f"../{slug}/", "the short version"),
             ("The white paper", "paper.html", "the long form of this deck"),
             ("Its workbench", f"../../bench/startups/{slug}.html", "run its checks against the real code")]
    lk = "".join(f'<li><a href="{esc(h)}">{esc(t)}</a><span>{esc(w)}</span></li>' for t, h, w in links)
    srcs = "".join(f"<li><code>{esc(x)}</code></li>" for x in s.get("sources", [])[:5])
    d.add("How to check it", "Do not take our word: <em>check it</em>",
          _two(f'<ul class="s2d-links">{lk}</ul>', f'<p class="hk-kicker"><span>Read from</span></p><ul class="s2s-srcs">{srcs}</ul>'))
    # 14 close
    d.add("Close", f"{esc(name)}, <em>in one line.</em>",
          f'<p class="s2d-big">{esc(tagline)}.</p>' + _p("Every device figure here is a planning estimate, worked out on a computer, not a lab or "
                                   "clinical result. Lab test: Not run.", "s2d-note")
          + '<p><a class="s2d-again" href="#s-1">Back to the first slide</a></p>', "s2d-dark")
    up = "../../"
    where = core._where(name, "Slide deck", ("Its sheet", f"{up}startups/{slug}.html"), ("White paper", "paper.html"))
    body = (f'<link rel="stylesheet" href="{up}assets/s2s-deck.css">'
            f'<main id="main" class="s2d" data-deck>{d.html()}</main>'
            f'<script src="{up}assets/s2s-deck.js" defer></script>')
    return core._shell(f, title=f"{name} · Slide deck · {f['name']}", depth=2, active="index", body=body,
                       internal=False, where=where)


def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    m = _ROUTE.match((rel or "").lstrip("/"))
    if not m:
        return None
    s = next((x for x in startups if x["slug"] == m.group(1)), None)
    return None if s is None else _deck(factory, s)
