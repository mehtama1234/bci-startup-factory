"""House-style startup sheets for the BCI startup factory: one generator, one page per startup.

Startups are the visions/<slug>.json files that have a complete apps/<slug>/ folder (the same rule the gateway
uses to load its fleet), so adding a startup adds a sheet. Every value is read from those files or from the
gateway's own endpoints; nothing is typed in here. Served by gateway.py at /guide/.

Static export:  python -m guide.site --out build/guide
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from . import guide_core as core

REPO = Path(__file__).resolve().parents[1]
# Sibling-platform names stay off the sheets; neural model names are added from the repo's own catalogue in _clean.
PLATFORMS = {"NeuroFlow-FM", "NeuroFlow", "SDL-OS"}
MODALITY = {
    "intracortical": ("In-brain electrodes", "In-brain"),
    "ecog": ("Brain-surface film", "Surface film"),
    "endovascular": ("Through a blood vessel", "Vessel"),
    "retinal": ("Retinal implant", "Retina"),
    "tfus": ("Focused ultrasound", "Ultrasound"),
    "td-fnirs": ("Light through the skull", "Light"),
    "cmos_afe": ("Implant front-end circuits", "Front end"),
    "biohybrid": ("Biohybrid interface", "Biohybrid"),
}
VARIANTS = ["stack", "box", "press", "cyl", "tall", "gate", "box", "press"]
BENCH = "bench_trace"


def _clean(text: str) -> str:
    import sys

    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from packages.bci_decoders import NFM_CATALOG

    t = text or ""
    for w in sorted(PLATFORMS | set(NFM_CATALOG), key=len, reverse=True):  # deny words only: this repo's parentheticals are standards, not names
        t = re.sub(r"(?<![\w-])" + re.escape(w) + r"(?![\w])", "", t)
    t = re.sub(r"\s*/\s*(?=[\s,.&]|$)", " ", t)
    t = re.sub(r"\s{2,}", " ", t)
    t = re.sub(r"(?i)\bk-?wave\b", "acoustic simulation", t)  # a third-party toolbox: keep its job, drop its name
    return re.sub(r"\b[Pp]owered by\s*(?=[.,;]|$)", "", t).strip(" ,;")


def _line(rel: str, needle: str) -> str:
    """file:line of the first line containing needle, read from disk so the evidence page never drifts."""
    p = REPO / rel
    for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1) if p.is_file() else []:
        if needle in ln:
            return f"{rel}:{i}"
    return rel


def _dhf(v: dict[str, Any]) -> dict[str, Any]:
    import sys

    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from packages.bci_regulatory import REGULATORY_STANDARDS, build_dhf_readiness_report

    rep = build_dhf_readiness_report(v["name"], v["modality"], v["device_class"], v["completed_dhf_artifacts"], v["standards"])
    rep["known"] = [s for s in v["standards"] if s in REGULATORY_STANDARDS]
    return rep


def _startups() -> list[dict[str, Any]]:
    out = []
    for f in sorted((REPO / "visions").glob("*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        app = REPO / "apps" / v.get("slug", "")
        if v.get("slug") and (app / "server.py").is_file() and (app / "dhf_manifest.json").is_file():
            out.append(v)
    return out


def _sheet(v: dict[str, Any]) -> dict[str, Any]:
    slug = v["slug"]
    rep = _dhf(v)
    done, req = rep["completed_artifacts_count"], rep["required_artifacts_count"]
    group_name = MODALITY.get(v["modality"], (v["modality"], v["modality"]))[0]
    vision = f"visions/{slug}.json"
    test = REPO / "apps" / slug / "test_app.py"
    bench = [a for a in v["completed_dhf_artifacts"] if BENCH in a]
    q = []
    if bench:
        q.append("Its design history file counts a bench trace as done, yet the repo holds no bench data. Which capture is it?")
    if len(rep["known"]) < len(v["standards"]):
        q.append("Some of its standards are spelled differently from the readiness table, so they are not scored. Which spelling is right?")
    if req and done < req:
        q.append(f"{req - done} design-history items are still open. Which one comes first?")
    q.append("Every result here is worked out on a computer. Which result should a bench test confirm first?")
    from . import guide_hero

    return {
        "slug": slug,
        "art": guide_hero.mini({"name": _clean(v["name"]) or slug}, v),
        "name": _clean(v["name"]) or slug,
        "full_name": _clean(v["name"]),
        "group": v["modality"],
        "group_name": group_name,
        "h1_turn": "on one sheet",
        "stamp": "From files",
        "builds": f"{_clean(v['tagline']).rstrip('.')}. For {_clean(v['indication'])[:1].lower() + _clean(v['indication'])[1:]}.",
        "stage": f"{done} of {req} design-history items done" if req else "Design history not yet scored",
        "facts": [
            ("Approach", group_name, vision),
            ("Device class", v["device_class"], vision),
            ("Standards", ", ".join(v["standards"]), vision),
            ("What sets it apart", _clean(v["moat"]), vision),
        ],
        "evidence": [
            ("Design-history items marked done", len(v["completed_dhf_artifacts"]), "sourced", vision),
            ("Items the scored standards need", req if rep["known"] else None, "worked out" if rep["known"] else "unknown",
             "packages/bci_regulatory/dhf.py"),
            ("Standards the table can score", f"{len(rep['known'])} of {len(v['standards'])}", "worked out", "packages/bci_regulatory/dhf.py"),
            ("Startup test suite", "yes" if test.is_file() else "none", "sourced", f"apps/{slug}/test_app.py"),
            ("Bench measurements", None, "unknown", "none in the repo"),
        ],
        "questions": q,
        "sources": [vision, f"apps/{slug}/dhf_manifest.json", f"apps/{slug}/server.py", "packages/bci_regulatory/dhf.py"]
                   + ([f"apps/{slug}/test_app.py"] if test.is_file() else []),
        "bench": f"bench/startups/{slug}.html",
        "pages": [("Landing page", f"startups/{slug}/"), ("Slides", f"startups/{slug}/deck.html"),
                  ("White paper", f"startups/{slug}/paper.html")],
        "live": {
            "title": "How ready is its design history file?",
            "src": f"/{slug}/api/regulatory/dhf",
            "emptyIf": "required_artifacts_count",
            "fields": [["Readiness, percent", "overall_readiness_pct"], ["Items done", "completed_artifacts_count"],
                       ["Items needed", "required_artifacts_count"], ["Ready to file", "ide_submission_ready"]],
            "empty": "The startup answered, but none of its standards match the readiness table, so nothing is scored.",
            "note": "Answered by this startup's server through the gateway. A draft worked out on a computer, not an FDA review.",
        },
    }


def load() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    visions = _startups()
    order: list[str] = []
    for v in visions:
        if v["modality"] not in order:
            order.append(v["modality"])
    order.sort(key=lambda m: (-sum(v["modality"] == m for v in visions), m))
    startups = [_sheet(v) for v in sorted(visions, key=lambda v: (order.index(v["modality"]), v["slug"]))]
    stations = []
    for i, m in enumerate(order):
        n = sum(v["modality"] == m for v in visions)
        name, tag = MODALITY.get(m, (m, m))
        stations.append({"id": m, "tag": tag, "value": f"{n} sheet{'s' if n != 1 else ''}", "name": name,
                         "variant": VARIANTS[i % len(VARIANTS)]})
    stations.append({"id": "bench", "tag": "Bench", "value": "Not run", "name": "Bench measurements", "variant": "ghost", "ghost": True})
    version = re.search(r'^version\s*=\s*"([^"]+)"', (REPO / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    bench_at = next((_line(f"visions/{v['slug']}.json", BENCH) for v in visions if any(BENCH in a for a in v["completed_dhf_artifacts"])),
                    "visions/")
    bench_n = sum(any(BENCH in a for a in v["completed_dhf_artifacts"]) for v in visions)
    gw = (REPO / "gateway.py").read_text(encoding="utf-8")
    m = re.search(r"(\d+-Doc Data Room)", gw)
    dataroom_link = m.group(1) if m else "?"
    m = re.search(r"(\d+)-startup BCI fleet", gw)
    fleet_said = m.group(1) if m else ""
    factory = {
        "name": "NeuroForge BCI Factory",
        "generator": "guide/site.py",
        "dwg": "BCI-HK-01",
        "rev": version.group(1) if version else "—",
        "scale": "NTS",
        "status": "LIVE · FILES",
        "chip": False,
        "bench": "bench/console.html",
        "key_header": None,
        "bench_internal": False,
        "h1": "Every brain-interface startup, <em>one sheet each.</em>",
        "lead": "Each startup is one vision file and one app folder, served by the gateway.",
        "source_desc": f"visions/ and apps/ ({len(visions)} startups with a complete app folder)",
        "caption": "The fleet by approach; each block holds that approach's sheets.",
        "focus": stations[0]["id"],
        "cols": 5,
        "stations": stations,
        "home_links": [("Control tower", "/"), ("Overview", "/ux/")],
        "live": {
            "title": "Is the fleet running?",
            "src": "/health",
            "emptyIf": "apps_count",
            "fields": [["Startups running", "apps_count"], ["History logs intact", "all_ledgers_valid"],
                       ["Logs checked", "ledgers.#"]],
            "empty": "The gateway is up but no startup is loaded.",
            "note": "Answered by this gateway (GET /health), which checks each startup's history log.",
        },
        # each catch reads the code as it is now, so the status flips to Corrected by itself once the code agrees
        "catches": [
            {"claim": "Bench evidence", "said_at": _line("README.md", "not physical lab data"),
             "said": "all outputs are in-silico, “not physical lab data”",
             "code_at": bench_at if bench_n else "visions/*.json completed_dhf_artifacts",
             "code": (f"{bench_n} startups list a charge-injection bench trace as a completed design-history item, and it raises their readiness score"
                      if bench_n else "no startup lists a bench trace as a completed design-history item"),
             "status": "Open: catalogue data, not a README line." if bench_n
                       else "Corrected: the bench trace is no longer counted as done; no bench capture exists."},
            {"claim": "Data room size", "said_at": _line("README.md", "14-doc signed Data Room"), "said": "a 14-doc signed data room",
             "code_at": _line("gateway.py", "-Doc Data Room"),
             "code": f"the launcher's link says “{dataroom_link}”; each startup's server builds 14 documents",
             "status": "Open: the README is right; the link text is code." if dataroom_link != "14-Doc Data Room"
                       else "Corrected: the launcher's link now says 14 documents."},
            {"claim": "Fleet size", "said_at": _line("README.md", "9 startups"), "said": "9 startups",
             "code_at": _line("gateway.py", "BCI fleet"),
             "code": (f"the gateway's own description says an {fleet_said}-startup fleet; it loads {len(visions)}" if fleet_said
                      else "the gateway's description no longer states a fixed count; it loads every vision with an app folder"),
             "status": "Open: the README is right; the description is code." if fleet_said
                       else "Corrected: the gateway's description no longer states a fixed count."},
        ],
        "corrected": [c for c in (
            None if bench_n else "Charge-injection bench trace removed from the completed design-history items of the startups that listed it.",
            "gateway.py launcher link now says 14-Doc Data Room." if dataroom_link == "14-Doc Data Room" else None,
            None if fleet_said else "gateway.py description no longer states a fixed fleet size.",
        ) if c],
        "not_wired": [
            "Bench measurements: no startup has one in this repository.",
            "Standards spelled differently from the readiness table are not scored.",
        ],
    }
    return factory, startups


# Workbenches (/guide/bench/) and startup pages (landing, slides, white paper under startups/<slug>/) come from these
# modules; each offers render(rel, factory, startups) -> html | None. This repo has no chip figures, so there is one
# edition of each page and no staff key: the startup APIs they call are the gateway's own open routes.
BENCH_MODULES = ("bench_console", "bench_startup")
PAGE_MODULES = ("landing", "deck", "paper")


def _mods(names: tuple[str, ...]) -> list[Any]:
    import importlib

    out = []
    for name in names:
        try:
            out.append(importlib.import_module(f"{__package__}.{name}"))
        except ModuleNotFoundError as exc:
            if exc.name != f"{__package__}.{name}":
                raise
    return out


def resolve(rel: str) -> tuple[int, bytes, str]:
    r = rel.lstrip("/")
    names = BENCH_MODULES if r.startswith("bench/") else (
        PAGE_MODULES if r.count("/") >= 2 and r.startswith("startups/") else ())
    if names:
        f, st = load()
        sub = r[len("bench/"):] if r.startswith("bench/") else r
        for m in _mods(names):
            page = m.render(sub, f, st)
            if page is not None:
                return 200, page.encode("utf-8"), "text/html; charset=utf-8"
        return core.resolve("startups/__none__.html", load)
    return core.resolve(rel, load)


is_internal = core.is_internal


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Export the house-style startup sheets as static files")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    n = core.export(a.out, load, include_internal=False)
    print(f"wrote {n} startup sheets to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
