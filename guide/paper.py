"""White paper per startup: an editorial long-read at /guide/startups/<slug>/paper.html (one public edition).

Every number is the return value of a function the startup's own app calls (apps/<slug>/server.py), run once per
process and cached: run_modality_physics with its default parameters, simulate_neural_epoch, run_modality_benchmark,
build_dhf_readiness_report, generate_qsub_and_sap, model_bci_unit_economics and simulate_efs_clinical_trial. All of it
is worked out on a computer: no lab or clinical result exists in this repository, so a missing value is a hatched gap
("not run"), never a zero. Every line of text goes through site._clean, so model and platform names stay off the page.
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from typing import Any, Callable

from . import guide_charts as ch
from . import guide_core as core
from . import site

_ROUTE = re.compile(r"^startups/([a-z0-9][a-z0-9-]{0,63})/paper\.html$")
_RUNS: dict[str, dict[str, Any]] = {}
_SIM = "worked out on a computer, not a lab or clinical result"
_SIM_S = "Worked out on a computer, not a lab or clinical result."  # the same, as its own sentence

# (value key, limit key, plain name, value over limit = share used). For "needs at least" pairs the order is flipped.
_PAIRS = [
    ("shannon_k", "shannon_limit_k", "Charge per pulse"),
    ("charge_density_uc_cm2", "cic_limit_uc_cm2", "Charge density"),
    ("estimated_voltage_v", "water_window_v", "Electrode voltage"),
    ("steady_state_delta_t_c", "iso_14708_3_limit_c", "Tissue warming"),
    ("avg_retinal_irradiance_mw_mm2", "ansi_ocular_mpe_mw_mm2", "Light on the retina"),
    ("stent_strut_obstruction_pct", "max_obstruction_pct", "Vessel blocked by stent"),
    ("fluoroscopy_skin_dose_gy", "max_dose_gy", "X-ray skin dose"),
    ("min_safety_factor", "radial_force_safety_factor", "Stent grip needed"),
    ("min_dapt_days", "dapt_protocol_days", "Blood-thinner days needed"),
]
_ROUTES = {
    "/api/meta": "describes the startup", "/api/physics/evaluate": "checks a device setting against its safety model",
    "/api/signals/qc": "checks signal quality", "/api/signals/simulate": "makes a synthetic recording",
    "/api/signals/ingest": "reads an uploaded recording", "/api/decoders/pccp": "checks a decoder update against its change plan",
    "/api/regulatory/dhf": "scores the design history file", "/api/regulatory/qsub": "drafts the pre-submission and analysis plan",
    "/api/benchmarks/run": "runs the decoder benchmark", "/api/economics/model": "models unit economics",
    "/api/ip/fto": "drafts a freedom-to-operate review", "/api/ops/supply-chain": "plans the supply chain",
    "/api/security/524b": "audits medical-device cybersecurity", "/api/org/hiring-plan": "plans hiring",
    "/api/hardware/export": "exports a hardware configuration", "/api/clinical/simulate-efs": "simulates an early feasibility study",
    "/api/ethics/neurorights": "audits neural-data rights and ethics", "/api/optimizer/run": "searches design trade-offs",
    "/api/hitl": "lists decisions waiting for a person", "/api/hitl/decide": "records a person's decision",
}
_PKG_FILES = {
    "physics": "packages/bci_physics/stim_safety.py", "signals": "packages/bci_signals/simulator.py",
    "bench": "packages/bci_benchmarks/metrics.py", "dhf": "packages/bci_regulatory/dhf.py",
    "sap": "packages/bci_regulatory/clinical_sap.py", "eco": "packages/bci_economics/model.py",
    "efs": "packages/bci_clinical/efs_sim.py",
}


def esc(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def _c(text: Any) -> str:
    # A third-party simulation toolbox is named in one vision file; its job is kept, its name dropped.
    return re.sub(r"(?i)\bk-?wave\b", "acoustic simulation", site._clean(str(text or "")))


_UNITS = {"uc": "µC", "mw": "mW", "cm2": "cm²", "c": "°C", "mm": "mm", "pct": "%", "kpa": "kPa", "um": "µm",
          "ua": "µA", "uv": "µV", "ns": "ns", "ns2": "ns²", "hz": "Hz", "v": "V", "db": "dB", "mhz": "MHz", "mpa": "MPa",
          "kohm": "kΩ", "gy": "Gy", "uw": "µW", "um2": "µm²", "m3": "m³", "pa": "Pa", "kcal": "kcal", "mol": "mol",
          "inv": "⁻¹", "bp": "bases", "s": "s", "ms": "ms", "mm2": "mm²"}


def _words(key: str) -> str:
    parts = [p for p in re.sub(r"(?i)kwave", "simulation", key).split("_") if p]
    units: list[str] = []
    while len(parts) > 1 and parts[-1].lower() in _UNITS:  # trailing unit tokens, read right to left
        units.insert(0, _UNITS[parts.pop().lower()])
    if units:
        parts.append("(" + ("Pa·m³" if units == ["Pa", "m³"] else "/".join(units).replace("/⁻¹", "⁻¹")) + ")")
    t = " ".join(p for p in parts if p).strip()
    return _c(t[:1].upper() + t[1:])


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _try(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception:  # noqa: BLE001 - a call that fails is drawn as a gap
        return None


def _vision(slug: str) -> dict[str, Any]:
    p = site.REPO / "visions" / f"{slug}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _module(slug: str) -> Any:
    """The startup's own server module, loaded the way gateway.load_fleet_apps does (build_app is not called)."""
    if str(site.REPO) not in sys.path:
        sys.path.insert(0, str(site.REPO))
    spec = importlib.util.spec_from_file_location(f"guide_paper_srv_{slug.replace('-', '_')}",
                                                  site.REPO / "apps" / slug / "server.py")
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _runs(slug: str) -> dict[str, Any]:
    if slug in _RUNS:
        return _RUNS[slug]
    out: dict[str, Any] = {}
    mod = _try(lambda: _module(slug))
    meta = getattr(mod, "STARTUP_META", None) if mod else None
    if mod and isinstance(meta, dict):
        m = meta
        mo = m.get("modality", "")
        calls = {
            "physics": lambda: mod.run_modality_physics(mo, m.get("default_physics_params") or {}),
            "signals": lambda: mod.simulate_neural_epoch(modality=mo, n_samples=120, inject_artifact=False),
            "bench": lambda: mod.run_modality_benchmark(mo),
            "dhf": lambda: mod.build_dhf_readiness_report(device_name=m["name"], modality=mo, device_class=m["device_class"],
                                                          completed_artifacts=m["completed_dhf_artifacts"], standards=m["standards"]),
            "sap": lambda: mod.generate_qsub_and_sap(device_name=m["name"], modality=mo, device_class=m["device_class"],
                                                     indication=m["indication"]),
            "eco": lambda: mod.model_bci_unit_economics(mo),
            "efs": lambda: mod.simulate_efs_clinical_trial(device_name=m["name"], modality=mo, n_subjects=10, months=12,
                                                           inject_sae_cluster=False),
        }
        for k, fn in calls.items():
            r = _try(fn)
            out[k] = r if isinstance(r, dict) else None
    _RUNS[slug] = out
    return out


def _server_shape(slug: str) -> tuple[list[tuple[str, str]], list[str]]:
    src = (site.REPO / "apps" / slug / "server.py").read_text(encoding="utf-8")
    routes: list[tuple[str, str]] = []
    for meth, path in re.findall(r'server\.route\("([A-Z]+)",\s*"([^"]+)"', src):
        if (meth, path) not in routes:
            routes.append((meth, path))
    pkgs = []
    for p in re.findall(r"^from packages\.([a-z_]+) import", src, re.M):
        if p not in pkgs:
            pkgs.append(p)
    return routes, pkgs


def _flat(d: Any, out: dict[str, Any] | None = None) -> dict[str, Any]:
    out = {} if out is None else out
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, dict):
                _flat(v, out)
            elif k not in out:
                out[k] = v
    return out


# --------------------------------------------------------------------------------------------- page parts
class _Figs:
    def __init__(self) -> None:
        self.n = 1  # FIG. 1 is the hero drawing

    def next(self) -> int:
        self.n += 1
        return self.n


_SECTIONS = [("s1", "§1", "The clinical problem"), ("s2", "§2", "The approach"), ("s3", "§3", "How it is built"),
             ("s4", "§4", "Safety"), ("s5", "§5", "Signals and decoder"), ("s6", "§6", "Regulatory path"),
             ("s7", "§7", "Economics and trial"), ("s8", "§8", "What is open"), ("s9", "§9", "Method and evidence"),
             ("refs", "", "References")]


def _sec(i: int, body: str) -> str:
    sid, num, name = _SECTIONS[i]
    n = f'<span class="pp-n">{esc(num)}</span>' if num else ""
    return f'<section aria-labelledby="{sid}"><h2 id="{sid}">{n}{esc(name)}</h2>{body}</section>'


def _toc() -> str:
    li = "".join(f'<li><a href="#{sid}"><span>{esc(num or "—")}</span>{esc(name)}</a></li>' for sid, num, name in _SECTIONS)
    return f'<nav class="pp-toc" aria-labelledby="toc-h"><p id="toc-h" class="pp-k">Contents</p><ol>{li}</ol></nav>'


def _facts(rows: list[tuple[str, Any]]) -> str:
    items = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v) if v not in (None, '') else core.gap('not run')}</dd>" for k, v in rows)
    return f'<dl class="pp-facts">{items}</dl>'


def _p(text: str) -> str:
    return f"<p>{text}</p>"


def _sentence(t: str) -> str:
    t = t.strip()
    return (t[:1].upper() + t[1:] + ("" if t.endswith((".", "?", "!")) else ".")) if t else ""


def _std(code: str) -> str:
    t = code.replace("_", " ")
    t = re.sub(r"\bISO (\d+) (\d+)", r"ISO \1-\2", t)
    t = re.sub(r"\bFDA 21CFR(\d+)", r"21 CFR \1", t)
    return t.replace("CLASS C", "Class C")


def _note(text: str) -> str:
    return f'<p class="pp-note">{text}</p>'


CSS = """<style>
.pp{max-width:1040px;margin:0 auto;padding:clamp(20px,4vw,48px) var(--gutter,16px) 64px;font-family:var(--font-read);overflow-wrap:anywhere}
.pp p,.pp li,.pp blockquote{max-width:68ch;font-size:var(--t-read);line-height:1.65}
.pp a{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.pp h1{font:400 var(--t-num)/1.08 var(--font-display);letter-spacing:-.015em;max-width:22ch;margin:.4rem 0 1rem}
.pp h1 em{font-style:italic}
.pp h2{font:400 var(--t-panel)/1.2 var(--font-display);margin:3rem 0 1rem;padding-top:1rem;border-top:1.25px solid var(--ink);scroll-margin-top:72px}
.pp h2 .pp-n,.pp-k,.pp-ref,.pp-toc a span{font:500 var(--t-label)/1.4 var(--font-mono);letter-spacing:.08em;color:var(--mute)}
.pp h2 .pp-n{display:block;margin-bottom:.3rem}
.pp h3{font:600 var(--t-read)/1.4 var(--font-ui);margin:1.6rem 0 .5rem}
.pp-k{text-transform:uppercase;margin:0}
.pp-abs{font-size:var(--t-lede)!important;line-height:1.6;border-left:2px solid var(--ink);padding-left:1rem}
.pp-links{display:flex;flex-wrap:wrap;gap:0 1.25rem;margin:.5rem 0;padding:0;list-style:none;font:500 var(--t-body)/1.4 var(--font-ui)}
.pp-note{border:1px solid var(--line-strong);padding:.75rem 1rem;font-size:var(--t-body)!important;max-width:68ch}
.pp-toc{margin:1.5rem 0;padding:1rem 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.pp-toc ol{list-style:none;margin:.5rem 0 0;padding:0;columns:2 16rem;column-gap:2rem}
.pp-toc li{margin:0;break-inside:avoid;font-size:var(--t-body);line-height:1.3}
.pp-toc a span{margin-right:.5rem}
.pp dl.pp-facts{display:grid;grid-template-columns:minmax(0,14rem) minmax(0,1fr);gap:.35rem 1rem;max-width:68ch;margin:1rem 0}
.pp dl.pp-facts dt{font:500 var(--t-label)/1.5 var(--font-mono);color:var(--mute)}
.pp dl.pp-facts dd{margin:0;overflow-wrap:anywhere}
.pp code{font:400 var(--t-label)/1.4 var(--font-mono);overflow-wrap:anywhere}
.pp-refs{list-style:none;padding:0}
.pp-refs li{overflow-wrap:anywhere;margin:.3rem 0}
.pp .guide-table{font-size:var(--t-body)}
.pp .pp-routes{width:100%;table-layout:fixed}.pp .pp-routes th,.pp .pp-routes td{white-space:normal;overflow-wrap:anywhere;font-family:var(--font-ui)}
.pp .s2c-fig{max-width:100%}
.pp h1{max-width:16ch}
.pp header{padding-bottom:1.5rem}
.pp .s2h-wrap{margin:2rem 0 0}
.pp-kn{margin:2.5rem 0 .75rem!important}
.pp .pp-stats{margin-bottom:2rem}
.pp .s2x-stats dd>span{max-width:none;font-size:var(--t-label)!important;line-height:1.4}
.pp-cites{display:flex;flex-wrap:wrap;align-items:center;gap:0 .25rem;font:500 var(--t-label)/1.4 var(--font-mono);color:var(--mute)}
.pp-cites a.pp-ref{display:inline-flex;align-items:center;justify-content:center;min-height:var(--hit);min-width:var(--hit)}
@media (max-width:560px){.pp dl.pp-facts{grid-template-columns:1fr}.pp dl.pp-facts dd{margin-bottom:.5rem}}
@media print{
 @page{margin:16mm 15mm}
 .hk-appbar,.hk-where,.hk-skip,.guide-ft,.pp-links,.s2c-data{display:none!important}
 body{background:#fff}.pp{max-width:none;padding:0}
 .pp figure,.pp .s2c-fig,.pp table,.pp .s2x-stats{break-inside:avoid;page-break-inside:avoid}
 .pp h2,.pp h3{break-after:avoid;page-break-after:avoid}
 .s2c-w{display:block!important}.s2c-c{display:none!important}
 .pp a{text-decoration:none}
}
</style>"""


# --------------------------------------------------------------------------------------------- sections
def _safety(name: str, phys: dict[str, Any] | None, figs: _Figs) -> str:
    if not phys:
        return (_p("The startup's safety model did not return a result here: not run.")
                + ch.hbar([("Share of a safety limit used", None)], focus=None, n=figs.next(), unit="%", note_missing="not run",
                          label="Planning estimate", title="Safety margins", caption="The safety model did not run, so no margin is drawn."))
    fl = _flat(phys)
    rows: list[tuple[str, float | None]] = []
    used: list[tuple[str, Any, Any]] = []
    for vk, lk, label in _PAIRS:
        v, lim = _num(fl.get(vk)), _num(fl.get(lk))
        if vk in fl or lk in fl:
            rows.append((label, round(100 * v / lim, 1) if v is not None and lim else None))
            used.append((label, fl.get(vk), fl.get(lk)))
    safe = phys.get("safe")
    verdict = "passes" if safe is True else ("fails" if safe is False else "gives no verdict on")
    txt = _p(f"With its default settings from its vision file, {esc(name)} {verdict} its own safety model "
             f"(<code>run_modality_physics</code> in its app). This is {_SIM}.")
    reasons = [_c(r) for r in (phys.get("reasons") or []) if _c(r)]
    if reasons:
        txt += "<ul>" + "".join(f"<li>{esc(r)}</li>" for r in reasons) + "</ul>"
    if rows:
        fi = max((i for i, (_, v) in enumerate(rows) if v is not None), key=lambda i: rows[i][1] or 0, default=None)
        txt += ch.hbar(rows, focus=fi, n=figs.next(), unit="%", note_missing="no limit returned", label="Planning estimate",
                       title="Share of each safety limit used",
                       caption=f"How close {name} runs to each limit its safety model returns, as a share of that limit; "
                               "less is more room. The one closest to its limit is marked.")
        if _num(fl.get("thermal_margin_c")) is not None:
            txt += _p(f"The model also reports {ch.fmt(fl['thermal_margin_c'])} °C of warming headroom before the 2 °C limit.")
    else:
        txt += _p("Its safety model returns values but no limits to hold them against. So no margin can be drawn; "
                  "a limit for each would close the gap.")
        txt += ch.hbar([("Share of a safety limit used", None)], focus=None, n=figs.next(), unit="%",
                       note_missing="no limit returned", label="Planning estimate", title="Safety margins",
                       caption="The model returns no limits, so the margin is a gap, not a zero.")
    vals = [(_words(k), ch.fmt(v)) for k, v in fl.items()
            if _num(v) is not None and not any(k in (a, b) for a, b, _ in _PAIRS)][:8]
    if vals:
        txt += '<p class="pp-k">Other values the model returns</p>' + _facts(vals)
    return txt


def _signals(name: str, sig: dict[str, Any] | None, bench: dict[str, Any] | None, figs: _Figs) -> str:
    out = ""
    samples = [s for s in (sig or {}).get("samples", []) if _num(s) is not None]
    if samples:
        spikes = [i for i in (sig or {}).get("spike_indices", []) if isinstance(i, int) and i < len(samples)]
        fi = spikes[0] if spikes else max(range(len(samples)), key=lambda i: abs(samples[i]))
        what = "the first spike it finds" if spikes else "the largest swing"
        out += _p(f"The app makes a synthetic recording of {len(samples)} samples for its approach "
                  f"(<code>simulate_neural_epoch</code>). Its estimated signal-to-noise ratio is "
                  f"{esc(ch.fmt(sig.get('estimated_snr_db'), 'dB'))}, with {esc(sig.get('spike_count', 0))} spikes found; "
                  f"the quality check {'passed' if (sig.get('qc') or {}).get('passed') else 'did not pass'}. It is made up, not recorded.")
        out += ch.line([(float(i), float(v)) for i, v in enumerate(samples)], focus=fi, n=figs.next(), xlab="Sample",
                       ylab="Signal", label="Illustrative", title="A synthetic recording",
                       caption=f"A synthetic recording for {name}'s approach, made by the simulator. {_SIM_S} Marked: {what}.")
    else:
        out += _p("The simulator did not return a recording here: not run.")
    lat = (sig or {}).get("edge_latency") or {}
    rows = [("Median delay", _num(lat.get("p50_ms"))), ("95 in 100 under", _num(lat.get("p95_ms"))),
            ("99 in 100 under", _num(lat.get("p99_ms"))), ("Budget for 95 in 100", _num(lat.get("budget_p95_ms")))]
    out += ch.hbar(rows, focus=1, n=figs.next(), unit="ms", note_missing="not run", label="Planning estimate",
                   title="Decoder delay against its budget",
                   caption=f"Modelled delay from signal to decoded output for {name}, against its budget. {_SIM_S}")
    b = bench or {}
    itr, fitts, icc = b.get("wolpaw_itr") or {}, b.get("fitts_law") or {}, b.get("longitudinal_icc") or {}
    out += _p("The decoder benchmark (<code>run_modality_benchmark</code>) is set against public reference baselines; "
              "its scores are planning numbers, not results from people.")
    out += _facts([("Choices it tells apart", itr.get("num_classes")), ("Accuracy", ch.fmt(_num(itr.get("accuracy")) and itr["accuracy"] * 100, "%") if _num(itr.get("accuracy")) is not None else None),
                   ("Information rate", ch.fmt(itr.get("itr_bits_per_min"), "bits a minute") if _num(itr.get("itr_bits_per_min")) is not None else None),
                   ("Pointing throughput", ch.fmt(fitts.get("throughput_bps"), "bits a second") if _num(fitts.get("throughput_bps")) is not None else None),
                   ("Day-to-day agreement", ch.fmt(icc.get("icc_2_1")) if _num(icc.get("icc_2_1")) is not None else None),
                   ("Recorded in people", None)])
    return out


def _regulatory(name: str, v: dict[str, Any], dhf: dict[str, Any] | None, sap: dict[str, Any] | None,
                phys: dict[str, Any] | None, has_tests: bool, figs: _Figs) -> str:
    d = dhf or {}
    by = {str(x.get("standard")): x for x in d.get("standards_breakdown", []) if isinstance(x, dict)}
    stds = list(v.get("standards", []))
    rows = [(_std(s), _num(by[s].get("readiness_pct")) if s in by else None) for s in stds]
    unscored = [s for s in stds if s not in by]
    fi = max((i for i, (_, x) in enumerate(rows) if x is not None), key=lambda i: rows[i][1] or 0, default=None)
    done, req = d.get("completed_artifacts_count"), d.get("required_artifacts_count")
    out = _p(f"Its design history file is scored by <code>build_dhf_readiness_report</code>: "
             + (f"{esc(done)} of {esc(req)} items the scored standards need are marked done "
                f"({esc(ch.fmt(d.get('overall_readiness_pct'), '%'))})." if req else "no item could be scored.")
             + " This is an in-silico draft, not an FDA review.")
    out += ch.hbar(rows or [("Standards", None)], focus=fi, n=figs.next(), unit="%", note_missing="not scored",
                   label="Planning estimate", title="Design history readiness by standard",
                   caption=f"Share of each standard's design-history items {name} marks done"
                           + (f"; {len(unscored)} standard{'s are' if len(unscored) != 1 else ' is'} spelled differently from the "
                              "readiness table and not scored" if unscored else "") + ". Most ready is marked.")
    missing = [(_std(s), len(x.get("missing_artifacts") or [])) for s, x in by.items()]
    if missing:
        out += _p("Items still missing, by standard: " + esc("; ".join(f"{a}: {b}" for a, b in missing)) + ".")
    steps = [("Vision on file", True), ("App with its own tests", has_tests),
             ("Safety model passes (computer)", bool(phys and phys.get("safe") is True)),
             ("Design history ready to file", bool(d.get("ide_submission_ready"))),
             ("Bench measurements", False), ("Study in people", False)]
    last = max((i for i, (_, ok) in enumerate(steps) if ok), default=0)
    lad = [(nm, "now" if i == last else ("done" if ok else "open")) for i, (nm, ok) in enumerate(steps)]
    out += ch.ladder(lad, n=figs.next(), title=f"Where {name} stands",
                     caption=f"Where {name} stands, step by step, from its files and model runs. Hatched steps have not happened.")
    s = sap or {}
    if s:
        ends = s.get("endpoints") or {}
        pw = s.get("statistical_power") or {}
        out += "<h3>Draft pre-submission and analysis plan</h3>"
        out += _p("Drafted by <code>generate_qsub_and_sap</code>; an in-silico draft, not an FDA review.")
        out += _facts([("Study design", _c(s.get("study_design")) or None),
                       ("Safety goal", _c(ends.get("primary_safety")) or None),
                       ("Benefit goal", _c(ends.get("primary_efficacy")) or None),
                       ("People suggested", pw.get("recommended_sample_size_n")),
                       ("Stopping rule", _c(s.get("dsmb_stopping_rule")) or None),
                       ("Questions for the agency", len(s.get("fda_qsub_questions") or []) or None)])
    else:
        out += _p("The pre-submission draft did not run here: not run.")
    return out


def _economics(name: str, eco: dict[str, Any] | None, efs: dict[str, Any] | None, figs: _Figs) -> str:
    u = (eco or {}).get("unit_economics") or {}
    out = _p(f"Unit economics come from <code>model_bci_unit_economics</code>, a planning model, not financial advice.")
    rows = [("Payment per implant", _num(u.get("reimbursement_asp_usd"))),
            ("First-year monitoring", _num(u.get("annual_saas_monitoring_usd"))),
            ("Hardware cost", -u["hardware_cogs_usd"] if _num(u.get("hardware_cogs_usd")) is not None else None)]
    out += ch.waterfall(rows, focus=None, n=figs.next(), unit="USD", total="Gross profit per unit", label="Planning estimate",
                        title="What one implant earns in year one",
                        caption=f"Year-one money per {name} unit, each step stacked on the last. {_SIM_S}")
    if u:
        out += _facts([("Gross margin", ch.fmt(u.get("gross_margin_pct"), "%") if _num(u.get("gross_margin_pct")) is not None else None),
                       ("Units a year to break even", u.get("annual_breakeven_units")),
                       ("Revenue in year three", ch.fmt(u.get("projected_yr3_revenue_m"), "m USD") if _num(u.get("projected_yr3_revenue_m")) is not None else None)])
    acc = (eco or {}).get("neuroforge_acceleration") or {}
    if acc:
        out += ch.hbar([("From scratch", _num(acc.get("scratch_months_to_fih"))),
                        ("With the factory", _num(acc.get("neuroforge_months_to_fih")))],
                       focus=1, n=figs.next(), unit="months", label="Planning estimate", note_missing="not returned",
                       title="Time to a first study in people",
                       caption=f"The model's guess at months to a first study in people for {name}. {_SIM_S}")
    e = efs or {}
    traj = [m for m in e.get("monthly_trajectory", []) if isinstance(m, dict)]
    if traj:
        pts = [(float(m.get("month", i + 1)), _num(m.get("mean_primary_efficacy"))) for i, m in enumerate(traj)]
        metric = _c(e.get("primary_efficacy_metric")) or "Main benefit measure"
        out += _p(f"A simulated early feasibility study (<code>simulate_efs_clinical_trial</code>) of {esc(e.get('cohort_size_n'))} "
                  f"made-up people over {esc(e.get('planned_months'))} months: {esc(e.get('cumulative_device_saes'))} serious "
                  f"device problems, safety board {'stopped it' if e.get('dsmb_halted') else 'let it run'}. "
                  "No person took part; it is a simulation.")
        out += ch.line(pts, focus=len(pts) - 1, n=figs.next(), xlab="Month", ylab=metric, label="Illustrative",
                       title="Simulated early study, month by month",
                       caption=f"{metric} in a simulated early study of {name}. {_SIM_S} Marked: the last month.")
    else:
        out += _p("The trial simulator did not return a month-by-month result here: not run.")
    return out


# --------------------------------------------------------------------------------------------- page
def render(rel: str, factory: dict[str, Any], startups: list[dict[str, Any]]) -> str | None:
    m = _ROUTE.match(rel.lstrip("/"))
    if not m:
        return None
    s = next((x for x in startups if x["slug"] == m.group(1)), None)
    return _page(factory, s, startups) if s else None


def _page(f: dict[str, Any], s: dict[str, Any], startups: list[dict[str, Any]] | None = None) -> str:
    slug, name = s["slug"], s["name"]
    v = _vision(slug)
    r = _runs(slug)
    figs = _Figs()
    routes, pkgs = _server_shape(slug)
    has_tests = (site.REPO / "apps" / slug / "test_app.py").is_file()
    tagline, indication, moat = _c(v.get("tagline")), _c(v.get("indication")), _c(v.get("moat"))
    srcs = [f"visions/{slug}.json", f"apps/{slug}/server.py", f"apps/{slug}/dhf_manifest.json"]
    if has_tests:
        srcs.append(f"apps/{slug}/test_app.py")
    srcs += [p for p in _PKG_FILES.values() if (site.REPO / p).is_file()]
    srcs.append("guide/site.py")
    cite = lambda p: (f'<a href="#ref-{srcs.index(p) + 1}" class="pp-ref">[{srcs.index(p) + 1}]</a>'  # noqa: E731
                      if p in srcs else "")
    cites = lambda *ps: f'<p class="pp-cites">Sources {" ".join(cite(p) for p in ps)}</p>'  # noqa: E731

    abstract = (f"{esc(name)} is a startup in {esc(f['name'])} working with {esc(s['group_name'].lower())}. "
                f"{esc(_sentence(tagline))} This paper sets out the clinical problem, the approach and how the app is built. "
                "It then reads its safety, signal, regulatory and economic models, and says what is still open. "
                f"Every result is {_SIM}. Regulatory text is an in-silico draft, not an FDA review.")

    s1 = _p(f"{esc(_sentence(indication))} {cite(srcs[0])}") if indication else _p("Its vision file names no indication.")
    s1 += _facts([("Device class", _c(v.get("device_class")) or None), ("Approach", s["group_name"])])
    s2 = _p(esc(_sentence(tagline)) + " " + cite(srcs[0]))
    s2 += _p("<b>What it says sets it apart.</b> " + esc(_sentence(moat))) if moat else ""
    s3 = _p(f"The app is one server file, <code>apps/{esc(slug)}/server.py</code> {cite(srcs[1])}, with "
            f"{len(routes)} routes built on {len(pkgs)} shared packages from this repository"
            + (", and its own test file." if has_tests else ", and no test file of its own."))
    trs = "".join(f"<tr><td><code>{esc(meth)} {esc(path)}</code></td><td>{esc(_ROUTES.get(path, '—'))}</td></tr>"
                  for meth, path in routes)
    s3 += ('<div class="guide-tablewrap" tabindex="0"><table class="guide-table pp-routes"><caption>Its routes, as served under '
           f'/{esc(slug)}/</caption><thead><tr><th scope="col">Route</th><th scope="col">What it does</th></tr></thead>'
           f"<tbody>{trs}</tbody></table></div>")
    s3 += _p("Packages it uses: " + ", ".join(f"<code>{esc(p)}</code>" for p in pkgs) + ".")
    s4 = _safety(name, r.get("physics"), figs) + cites(_PKG_FILES["physics"])
    s5 = _signals(name, r.get("signals"), r.get("bench"), figs) + cites(_PKG_FILES["signals"], _PKG_FILES["bench"])
    s6 = _regulatory(name, v, r.get("dhf"), r.get("sap"), r.get("physics"), has_tests, figs) + cites(
        _PKG_FILES["dhf"], _PKG_FILES["sap"])
    s7 = _economics(name, r.get("eco"), r.get("efs"), figs) + cites(_PKG_FILES["eco"], _PKG_FILES["efs"])
    qs = [_c(q) for q in s.get("questions", [])]
    bench_items = [a for a in v.get("completed_dhf_artifacts", []) if site.BENCH in a]
    s8 = "<ol>" + "".join(f"<li>{esc(q)}</li>" for q in qs) + "</ol>"
    if bench_items:
        s8 += _note("The catch: the repository says all outputs are in-silico, yet this startup's vision file lists "
                    f"<code>{esc(bench_items[0])}</code> as a finished design-history item, and it raises the readiness "
                    f"score in §6. No bench data backs it in this repository: Not run. {cite(srcs[0])}")
    s8 += _facts([("Bench measurements", None), ("Results from people", None)])
    s9 = _p("This paper is generated by <code>guide/paper.py</code> from the startup's vision file and its app. Each "
            "figure is the return value of a function the app itself calls. Each call is run once on this host, with "
            f"the default settings in the vision file, and cached; nothing is typed in. Every result is {_SIM}. "
            "Regulatory text is an in-silico draft, not an FDA review. A value a function did not return is drawn as a "
            "hatched gap, never a zero. Bench and human results are marked not run, because none exist here. Names of "
            "models, platforms and companies are removed from all text.")
    refs = "".join(f'<li id="ref-{i}"><span class="pp-ref">[{i}]</span> <code>{esc(p)}</code></li>'
                   for i, p in enumerate(srcs, 1))
    refs = f'<ol class="pp-refs">{refs}</ol>'

    body_secs = "".join(_sec(i, b) for i, b in enumerate([s1, s2, s3, s4, s5, s6, s7, s8, s9, refs]))
    links = (f'<ul class="pp-links"><li><a href="./">Landing page</a></li><li><a href="deck.html">Slides</a></li>'
             f'<li><a href="../{esc(slug)}.html">Startup sheet</a></li>'
             f'<li><a href="../../bench/startups/{esc(slug)}.html">Workbench</a></li></ul>')
    kicker = f'<p class="pp-k">White paper · {esc(s["group_name"])}</p>'
    from . import guide_hero as hero_

    x = hero_.facts(s)
    idx = next((i for i, y in enumerate(startups or [s]) if y["slug"] == slug), 0) + 1
    hero = (hero_.hero(f, s, v, n=1, idx=idx, extra={"done": x["done"], "req": x["req"]}, status="PUBLIC · PAPER")
            + '<p class="pp-k pp-kn">The key numbers</p>' + hero_.stats(x, "pp-stats"))
    body = (f'{CSS}<main id="main" class="pp"><article aria-labelledby="pp-h">'
            f'<header>{kicker}<h1 id="pp-h">{esc(name)}, <em>worked out on paper.</em></h1>'
            f'<p class="pp-abs"><span class="pp-k" style="display:block">Abstract</span>{abstract}</p>'
            f'{links}</header>'
            f'{hero}{_toc()}{body_secs}</article></main>')
    seq = iter(range(1, 1000))
    body = re.sub(r"FIG\. \d+", lambda _m: f"FIG. {next(seq)}", body)
    where = core._where("White paper", name, (name, "./"), ("Slides", "deck.html"))
    return core._shell(f, title=f"{name} · white paper · {f['name']}", depth=2, active="index", body=body,
                       internal=False, where=where)
