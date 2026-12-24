"""Automated Plain-Language, Zero-Cliché, Zero-Analogy & HCI Accessibility Audit across all 61 startups.

Audits:
  - 61 Lean Startup & Investor Briefs (docs/lean/*.html) + index
  - 61 Startup READMEs (apps/*/README.md + products/*/README.md)
  - 15 Hardware Studio Landing Pages (apps/*/landing.html) for live pilot intake & ARIA
  - Conference Presenter Mode in docs/sd-kit/house-kit/deck.js & deck.css
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]

BANNED_CLICHES = [
    r"\bgame[- ]changer\b",
    r"\brevolutionary\b",
    r"\bdisruptive\b",
    r"\bsynergy\b",
    r"\bbest[- ]in[- ]class\b",
    r"\bcutting[- ]edge\b",
    r"\bnext[- ]generation\b",
    r"\bparadigm shift\b",
    r"\bworld[- ]class\b",
    r"\bunlock the power\b",
]

BANNED_ANALOGIES = [
    r"\bthink of it like\b",
    r"\bjust like a\b",
    r"\bacts like a\b",
    r"\bimagine a\b",
]

BANNED_META = [
    r"\bin plain english\b",
    r"\bzero background\b",
    r"\bno jargon\b",
    r"\bno clich[eé]s?\b",
]


def _scan_text(text: str, rel: str, errors: List[str]) -> None:
    low = text.lower()
    for pat in BANNED_CLICHES:
        if re.search(pat, low):
            errors.append(f"{rel}: banned cliche matching {pat}")
    for pat in BANNED_ANALOGIES:
        if re.search(pat, low):
            errors.append(f"{rel}: banned analogy matching {pat}")
    for pat in BANNED_META:
        if re.search(pat, low):
            errors.append(f"{rel}: banned meta-copy matching {pat}")


def main() -> None:
    errors: List[str] = []
    lean_files = sorted(p for p in (ROOT / "docs" / "lean").glob("*.html") if p.name != "index.html")
    assert len(lean_files) == 61, f"Expected 61 lean pages, found {len(lean_files)}"

    for f in lean_files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        rel = str(f.relative_to(ROOT))
        _scan_text(txt, rel, errors)
        for req in ('lang="en"', "<main>", "<h1>", 'aria-live="polite"', 'id="pilotForm"', "/api/leads"):
            if req not in txt:
                errors.append(f"{rel}: missing required HCI/Lean marker {req}")

    readme_files = sorted(
        list((ROOT / "apps").glob("*/README.md")) + list((ROOT / "products").glob("*/README.md"))
    )
    assert len(readme_files) == 61, f"Expected 61 READMEs, found {len(readme_files)}"
    for f in readme_files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        _scan_text(txt, str(f.relative_to(ROOT)), errors)

    landing_files = sorted((ROOT / "apps").glob("*/landing.html"))
    assert len(landing_files) == 15, f"Expected 15 hardware landing pages, found {len(landing_files)}"
    for f in landing_files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        rel = str(f.relative_to(ROOT))
        for req in ("NF_PILOT_INTAKE_V1", 'id="nfPilotForm"', 'aria-live="polite"', "/api/leads"):
            if req not in txt:
                errors.append(f"{rel}: missing pilot intake marker {req}")

    deck_js = (ROOT / "docs" / "sd-kit" / "house-kit" / "deck.js").read_text(encoding="utf-8")
    deck_css = (ROOT / "docs" / "sd-kit" / "house-kit" / "deck.css").read_text(encoding="utf-8")
    for req in ("hk-presenter-toggle", "hkPresTimer", "hkPresNotes", "hkPresPrint"):
        if req not in deck_js:
            errors.append(f"deck.js missing conference presenter element: {req}")
    if ".hk-presenter-toggle" not in deck_css:
        errors.append("deck.css missing .hk-presenter-toggle print-hide rule")

    report = {
        "status": "PASS" if not errors else "FAIL",
        "lean_pages_audited": len(lean_files),
        "readmes_audited": len(readme_files),
        "landing_pages_audited": len(landing_files),
        "conference_presenter_mode": "PASS" if not any("deck." in e for e in errors) else "FAIL",
        "error_count": len(errors),
        "errors": errors[:20],
    }
    print(json.dumps(report, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
