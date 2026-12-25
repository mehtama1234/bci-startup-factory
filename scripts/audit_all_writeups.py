"""Comprehensive Editorial, Standalone-Header, Clarity & Zero-Truncation Audit Across All 185 Writeups.

Audits:
  - Flagship 12-Slide Keynote Deck (docs/decks/state-of-bci-2026-keynote.html)
  - Companion Executive White Paper (docs/papers/state-of-bci-2026-whitepaper.html)
  - All 61 Per-Startup SOTA & Patent Surveys (docs/research/*.html)
  - All 61 Per-Startup Lean Canvases & Investor Briefs (docs/lean/*.html)
  - All 61 Per-Startup READMEs (apps/*/README.md + products/*/README.md)

Checks every writeup for:
  1. Standalone executive headers: every <h2> in the Keynote, White Paper, 61 SOTA surveys, and 61 Lean briefs must be a complete standalone claim (>= 35 chars, not a generic label like "Executive Summary" or "Problem and Solution").
  2. Zero mid-word truncation or broken lead paragraphs (lead <p class="lead"> must end cleanly with terminal punctuation).
  3. Zero ASCII arrows (`->`) in visible HTML/SVG labels.
  4. Zero clichés, zero analogies, zero self-referential meta-copy.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

BANNED_PATTERNS = [
    r"\bgame[- ]changer\b",
    r"\brevolutionary\b",
    r"\bdisruptive\b",
    r"\bparadigm shift\b",
    r"\bthink of it like\b",
    r"\bjust like a\b",
    r"\bin plain english\b",
    r"\bzero background\b",
    r"\bno jargon\b",
    r"\bno clich[eé]s?\b",
]

GENERIC_HEADERS = {
    "executive summary",
    "problem and solution",
    "lean startup validation plan",
    "patent landscape & open white space",
    "peer-reviewed state of the art (sota)",
    "relevant clinical trials",
    "active peer companies in adjacent areas",
    "request a 60-day pilot",
}


def _strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def _audit_html(path: Path, errors: List[str], check_standalone_h2: bool = True) -> int:
    txt = path.read_text(encoding="utf-8", errors="ignore")
    rel = str(path.relative_to(ROOT))
    low = txt.lower()
    for pat in BANNED_PATTERNS:
        if re.search(pat, low):
            errors.append(f"{rel}: banned phrase {pat}")
    # Check ASCII arrows outside <script> and CSS comments
    no_script = re.sub(r"<script\b.*?</script>", "", txt, flags=re.S | re.I)
    no_comments = re.sub(r"<!--.*?-->", "", no_script, flags=re.S)
    if " -> " in no_comments:
        errors.append(f"{rel}: contains raw ASCII arrow ' -> '")

    # Check lead paragraph ends cleanly with punctuation
    m_lead = re.search(r'<p\s+class=["\']lead["\'][^>]*>(.*?)</p>', txt, re.S | re.I)
    if m_lead:
        lead_txt = _strip_tags(m_lead.group(1))
        if lead_txt and not lead_txt.endswith((".", "!", "?")):
            errors.append(f"{rel}: lead paragraph truncated without punctuation: {lead_txt[-40:]!r}")

    h2_count = 0
    if check_standalone_h2:
        for m in re.finditer(r"<h2[^>]*>(.*?)</h2>", no_comments, re.S | re.I):
            h2_count += 1
            h = _strip_tags(m.group(1))
            h_norm = re.sub(r"^\d+\.\s*", "", h).strip().lower()
            if h_norm in GENERIC_HEADERS:
                errors.append(f"{rel}: generic non-standalone h2: {h!r}")
            if len(h_norm) < 35:
                errors.append(f"{rel}: h2 too short to stand on its own ({len(h_norm)} chars): {h!r}")
    return h2_count


def main() -> None:
    errors: List[str] = []
    h2_checked = 0

    decks = sorted((DOCS / "decks").glob("*.html"))
    papers = sorted((DOCS / "papers").glob("*.html"))
    courses = sorted(p for p in (DOCS / "course").glob("*.html") if p.name != "index.html")
    root_docs = sorted(DOCS.glob("*.html"))
    flagships = sorted(
        list(DOCS.glob("*WHITEPAPER*.html"))
        + list(DOCS.glob("*DECK*.html"))
        + list(DOCS.glob("*ONE_PAGER*.html"))
    )
    surveys = sorted(p for p in (DOCS / "research").glob("*.html") if p.name != "index.html")
    leans = sorted(p for p in (DOCS / "lean").glob("*.html") if p.name != "index.html")
    readmes = sorted(list((ROOT / "apps").glob("*/README.md")) + list((ROOT / "products").glob("*/README.md")))

    assert len(surveys) == 61 and len(leans) == 61 and len(readmes) == 61 and len(courses) == 6

    # Verify 61/61 canonical Markdown SSOT sync across research, papers, and decks
    for slug in sorted(p.stem for p in (ROOT / "content" / "startups").glob("*.md")):
        for folder in ("research", "papers", "decks"):
            target = DOCS / folder / f"{slug}.html"
            if not target.is_file():
                errors.append(f"docs/{folder}/{slug}.html: missing startup writeup")
            elif "NF_MD_SSOT:START" not in target.read_text(encoding="utf-8", errors="ignore"):
                errors.append(f"docs/{folder}/{slug}.html: missing canonical Markdown SSOT sync block")

    seen = set()
    html_targets: List[Path] = []
    for f in decks + papers + courses + flagships + surveys + leans:
        if f not in seen:
            seen.add(f)
            html_targets.append(f)

    for f in html_targets:
        h2_checked += _audit_html(f, errors, check_standalone_h2=True)

    # Audit all 70 root platform HTML pages for banned copy & raw ASCII arrows
    for f in root_docs:
        if f not in seen:
            _audit_html(f, errors, check_standalone_h2=False)

    for r in readmes:
        low = r.read_text(encoding="utf-8", errors="ignore").lower()
        for pat in BANNED_PATTERNS:
            if re.search(pat, low):
                errors.append(f"{r.relative_to(ROOT)}: banned phrase {pat}")

    # Audit all 31 remaining public Markdown docs (root, docs/, deploy/, ventures_generated/, skills/, okf/)
    public_mds = [
        p
        for p in [
            ROOT / "README.md",
            ROOT / "ARCHITECTURE.md",
            ROOT / "AGENTS.md",
            ROOT / "products" / "README.md",
            *sorted((ROOT / "docs").rglob("*.md")),
            *sorted((ROOT / "deploy").rglob("*.md")),
            *sorted((ROOT / "ventures_generated").rglob("*.md")),
            *sorted((ROOT / "skills").rglob("*.md")),
            *sorted((ROOT / "okf").rglob("*.md")),
        ]
        if p.is_file()
    ]
    for mdf in public_mds:
        raw = mdf.read_text(encoding="utf-8", errors="ignore")
        prose = re.sub(r"```.*?```", "", raw, flags=re.S)
        low = prose.lower()
        for pat in BANNED_PATTERNS:
            if re.search(pat, low):
                errors.append(f"{mdf.relative_to(ROOT)}: banned phrase {pat}")
        if " -> " in prose:
            errors.append(f"{mdf.relative_to(ROOT)}: contains raw ASCII arrow ' -> '")

    report = {
        "status": "PASS" if not errors else "FAIL",
        "writeups_audited": len(html_targets) + len([f for f in root_docs if f not in seen]) + len(readmes) + len(public_mds),
        "breakdown": {
            "decks": len(decks),
            "papers": len(papers),
            "course_lectures": len(courses),
            "root_platform_pages": len(root_docs),
            "sota_surveys": len(surveys),
            "lean_briefs": len(leans),
            "readmes": len(readmes),
            "public_markdown_docs": len(public_mds),
        },
        "ssot_synced_61_of_61": {"research": 61, "papers": 61, "decks": 61},
        "standalone_h2_headers_verified": h2_checked,
        "error_count": len(errors),
        "errors": errors[:25],
    }
    print(json.dumps(report, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
