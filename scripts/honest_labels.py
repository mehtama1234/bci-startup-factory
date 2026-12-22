"""Honest display wording for the 15 studio ideas (cohort "ours") on generated memos and decks.

Our ideas are untested in people, have filed nothing with any regulator and have no sales. The page builders show
some data fields verbatim; the data itself is fixed elsewhere, so these helpers only change the labels around a
field (and soften the few phrases that would read as a regulator's decision). Real companies are never touched.
"""
from __future__ import annotations

import re

PRODUCT_PAGE_TEXT = "Product plan and page"

# Labels placed around verbatim data fields on our ideas' pages.
LBL_ROUTE = "Planned route, not filed"
LBL_STAGE = "Current stage (computer model only, untested in people)"
LBL_BENEFIT = "Intended benefit (a goal, not a measured result)"
LBL_MONEY = "How it could make money (example figures, not a forecast)"
LBL_BUDGET = "Example budget before any sale (example figure, not a forecast)"
LBL_MONTHS = "Example months to a first sale (example figure, not a forecast)"
LBL_CAP_NOTE = "Studio reasoning (example figures, not a forecast)"
LBL_ACQUIRERS = "Possible acquirers (examples only; no talks held)"
LBL_PRECEDENT = "Nearest precedent (other companies' public records)"

_ROUTE_FIXES = (
    (re.compile(r"\s*Cleared Pathway", re.I), " route"),
    (re.compile(r"\bClearance\b"), "route"),
    (re.compile(r"\bCleared\b"), "planned"),
    (re.compile(r"\bApproved\b"), "planned"),
)


def is_ours(s: dict) -> bool:
    return (s or {}).get("cohort") == "ours"


def route_text(s: dict, text: str | None = None) -> str:
    """Regulatory-route text for display. For our ideas, words that read as a regulator's decision
    ("Cleared Pathway", "Clearance") become a plain route name; real companies keep their sourced wording."""
    t = str(text if text is not None else (s or {}).get("regulatory_pathway", "") or "")
    if not is_ours(s):
        return t
    for rx, rep in _ROUTE_FIXES:
        t = rx.sub(rep, t)
    return re.sub(r"\(\s+", "(", re.sub(r"\s{2,}", " ", t)).strip()


def route_label(s: dict, text: str | None = None) -> str:
    """'Planned route, not filed: <route>' for our ideas; the sourced pathway text for real companies."""
    t = route_text(s, text)
    return f"{LBL_ROUTE}: {t}" if is_ours(s) else t
