"""Optional page scoping for the repo-wide HTML passes (polish, headings, quality, house finish).

    --only company-pages     docs/memos/<id>.html and docs/decks/<id>.html for every company in startups.json
    --only memos,decks       every docs/<folder>/*.html in the named folders

Without --only a pass keeps its original full scope. Rebuilding the 38 memo and deck pages uses
`--only company-pages` so the white papers, master decks, index pages and docs/startups/ are left alone.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional, Sequence

DOCS = Path(__file__).resolve().parents[1] / "docs"


def only_arg(argv: Sequence[str]) -> Optional[List[str]]:
    for i, a in enumerate(argv):
        if a.startswith("--only="):
            return [x for x in a.split("=", 1)[1].split(",") if x]
        if a == "--only" and i + 1 < len(argv):
            return [x for x in argv[i + 1].split(",") if x]
    return None


def company_ids() -> List[str]:
    data = json.loads((DOCS / "atlas_data" / "startups.json").read_text(encoding="utf-8"))
    return [s["id"] for s in data["startups"]]


def scoped_pages(tokens: Sequence[str]) -> List[Path]:
    out: List[Path] = []
    for tok in tokens:
        if tok == "company-pages":
            for sid in company_ids():
                out += [p for p in (DOCS / "memos" / f"{sid}.html", DOCS / "decks" / f"{sid}.html") if p.is_file()]
        else:
            out += sorted((DOCS / tok).glob("*.html"))
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq
