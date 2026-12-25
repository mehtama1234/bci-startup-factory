"""Upgrade generic/short <h2> headers across ALL docs/decks/*.html, docs/papers/*.html, and docs/ONE_PAGER.html
into deep, standalone, plain-language executive claims.

Idempotent and safe to re-run.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
STARTUPS_JSON = ROOT / "atlas_data" / "startups.json"


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _load_peer_map() -> Dict[str, Dict[str, Any]]:
    data = json.loads(STARTUPS_JSON.read_text(encoding="utf-8"))
    out: Dict[str, Dict[str, Any]] = {}
    for s in data.get("startups", []):
        out[str(s.get("id", "")).lower()] = s
    return out


def upgrade_peer_decks(peer_map: Dict[str, Dict[str, Any]]) -> int:
    changed = 0
    for f in sorted((DOCS / "decks").glob("*.html")):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        orig = txt
        slug = f.stem.lower()
        meta = peer_map.get(slug, {})
        mod = str(meta.get("modality_label") or "neural interface").strip()
        reg = str(meta.get("regulatory_pathway") or "FDA clinical pathway").strip()

        def _rep_h2(m: re.Match) -> str:
            open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", inner)).strip()
            plain_unesc = html.unescape(plain)

            m_prob = re.match(r"^What Human Problem (.+?) Solves$", plain_unesc)
            if m_prob:
                nm = m_prob.group(1)
                return f"{open_tag}{_e(nm)} addresses unmet neurological loss using {_e(mod.lower())}{close_tag}"

            m_stand = re.match(r"^How (.+?) Stands Out$", plain_unesc)
            if m_stand:
                nm = m_stand.group(1)
                return f"{open_tag}{_e(nm)} differentiates on {_e(mod.lower())} architecture and {_e(reg)} execution{close_tag}"

            if plain_unesc in ("Who Pays & How Money Flows", "Who Pays & How Money Flows:"):
                nm = str(meta.get("name") or slug.replace("-", " ").title())
                return f"{open_tag}Hospital reimbursement, payer coverage, and clinical revenue flow for {_e(nm)}{close_tag}"

            m_cmp = re.match(r"^Compare (.+?) Live in NeuroForge$", plain_unesc)
            if m_cmp:
                nm = m_cmp.group(1)
                return f"{open_tag}Benchmark {_e(nm)} side-by-side against our 15 studios and 6-part safety gates{close_tag}"

            if plain_unesc == "On this page":
                return f"{open_tag}Directory of all 92 conference, investor, and startup slide decks{close_tag}"
            if plain_unesc == "Our 15 untested brain-device ideas":
                return f"{open_tag}Fifteen hardware studio concepts awaiting independent bench and clinical proof{close_tag}"
            if plain_unesc == "Our 45 software prototypes":
                return f"{open_tag}Forty-five software tools verified across six automated engineering and usability gates{close_tag}"
            if plain_unesc == "Studio-wide decks and reports":
                return f"{open_tag}Studio-wide keynote, investor fundraising, and system architecture decks{close_tag}"

            return m.group(0)

        txt = re.sub(r"(<h2[^>]*>)(.*?)(</h2>)", _rep_h2, txt, flags=re.S | re.I)
        if txt != orig:
            f.write_text(txt, encoding="utf-8")
            changed += 1
    return changed


def upgrade_startup_papers() -> int:
    changed = 0
    for f in sorted((DOCS / "papers").glob("*.html")):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        orig = txt

        def _rep_h2(m: re.Match) -> str:
            open_tag, inner, close_tag = m.group(1), m.group(2), m.group(3)
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", inner)).strip()
            plain_unesc = html.unescape(plain)

            if plain_unesc == "Contents":
                return f"{open_tag}Sections in this paper — jump directly to any chapter{close_tag}"
            if plain_unesc == "On this page":
                return f"{open_tag}Directory of all 61 startup white papers and engineering briefs{close_tag}"
            if plain_unesc == "Words used in this paper":
                return f"{open_tag}Plain definitions for every technical and regulatory term used in this paper{close_tag}"
            if plain_unesc == "Six questions we have not answered":
                return f"{open_tag}Six open engineering, clinical, and billing questions still to prove{close_tag}"
            if plain_unesc == "Our 15 untested brain-device ideas":
                return f"{open_tag}Fifteen hardware studio concepts awaiting independent bench and clinical proof{close_tag}"
            if plain_unesc == "Our 45 software prototypes":
                return f"{open_tag}Forty-five software tools verified across six automated engineering and usability gates{close_tag}"
            if plain_unesc == "Two studio-wide white papers":
                return f"{open_tag}Studio-wide executive white papers covering research, patents, and architecture{close_tag}"
            if plain_unesc == "Four choices the team has not made":
                return f"{open_tag}Four open engineering and clinical choices the team has not yet finalized{close_tag}"
            if plain_unesc == "Four choices the makers still face":
                return f"{open_tag}Four open surgical, validation, and workflow choices the makers still face{close_tag}"
            if plain_unesc == "Seven choices we have not made":
                return f"{open_tag}Seven open retinal stimulation, safety, and trial choices we have not yet made{close_tag}"
            if plain_unesc == "Eight choices we have not settled":
                return f"{open_tag}Eight open acoustic safety, skull-model, and clinical choices we have not settled{close_tag}"
            m_five = re.match(r"^(.+?) in five lines$", plain_unesc)
            if m_five:
                nm = m_five.group(1)
                return f"{open_tag}{_e(nm)} at a glance: the problem, the safety limit, and the proof required{close_tag}"
            if plain_unesc == "On this page":
                return f"{open_tag}Directory of all 92 conference, investor, and startup slide decks{close_tag}"
            if plain_unesc == "Our 15 untested brain-device ideas":
                return f"{open_tag}Fifteen hardware studio concepts awaiting independent bench and clinical proof{close_tag}"
            if plain_unesc == "Our 45 software prototypes":
                return f"{open_tag}Forty-five software tools verified across six automated engineering and usability gates{close_tag}"
            if plain_unesc == "Studio-wide decks and reports":
                return f"{open_tag}Studio-wide keynote, investor fundraising, and system architecture decks{close_tag}"

            return m.group(0)

        txt = re.sub(r"(<h2[^>]*>)(.*?)(</h2>)", _rep_h2, txt, flags=re.S | re.I)
        if txt != orig:
            f.write_text(txt, encoding="utf-8")
            changed += 1
    return changed


def upgrade_one_pager() -> int:
    f = DOCS / "ONE_PAGER.html"
    if not f.is_file():
        return 0
    txt = f.read_text(encoding="utf-8", errors="ignore")
    new_txt = txt.replace(
        "Interactive Implant Layer Cutaway",
        "Explore all six brain-interface anatomical layers from scalp sensors to deep leads",
    )
    if new_txt != txt:
        f.write_text(new_txt, encoding="utf-8")
        return 1
    return 0


def main() -> None:
    peer_map = _load_peer_map()
    d = upgrade_peer_decks(peer_map)
    p = upgrade_startup_papers()
    o = upgrade_one_pager()
    print(json.dumps({"status": "OK", "decks_updated": d, "papers_updated": p, "one_pager_updated": o}, indent=2))


if __name__ == "__main__":
    main()
