"""Recursive First-Principles, 5-Whys, Jargon-Definition & Plain-Language Audit for `content/**/*.md`.

Audits all 68 canonical Markdown files:
  - content/field/state-of-bci-2026.md
  - content/course/*.md (6 lectures)
  - content/startups/*.md (61 startups)

Checks:
  1. Every file contains all 5 Whys (Why 1 .. Why 5).
  2. Every `## ` heading is a complete standalone claim (>= 35 chars).
  3. Every specialist acronym/term used in the prose is defined in that file's Plain Definitions section.
  4. Zero clichés, zero analogies, zero self-referential meta-copy, zero ASCII ` -> ` arrows.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"

# Import canonical plain definitions
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
from build_first_principles_markdown_ssot import PLAIN_GLOSSARY  # noqa: E402

BANNED = [
    r"\bgame[- ]changer\b",
    r"\brevolutionary\b",
    r"\bdisruptive\b",
    r"\bparadigm shift\b",
    r"\bbest[- ]in[- ]class\b",
    r"\bcutting[- ]edge\b",
    r"\bthink of it like\b",
    r"\bjust like a\b",
    r"\bacts like a\b",
    r"\bin plain english\b",
    r"\bzero background\b",
    r"\bno jargon\b",
    r"\bno clich[eé]s?\b",
]


def audit_all_markdown() -> Dict[str, object]:
    all_mds = sorted(CONTENT.rglob("*.md"))
    lean_mds = [p for p in all_mds if p.parent.name == "lean"]
    research_mds = [p for p in all_mds if p.parent.name == "research"]
    ecosystem_mds = [p for p in all_mds if p.parent.name == "ecosystem" and p.name != "REGISTRY.md"]
    md_files = [p for p in all_mds if p.name != "README.md" and p.parent.name not in ("lean", "research", "ecosystem")]
    assert (CONTENT / "README.md").is_file(), "Missing content/README.md"
    assert len(md_files) == 92, f"Expected 92 canonical .md files under content/ (1 field + 1 keynote + 6 course + 61 startups + 23 peers), found {len(md_files)}"
    assert len(lean_mds) == 61, f"Expected 61 Lean Startup .md files under content/lean/, found {len(lean_mds)}"
    assert len(research_mds) == 3, f"Expected 3 Academic/Nature research .md files under content/research/, found {len(research_mds)}"
    assert len(ecosystem_mds) >= 54, f"Expected >= 54 external ecosystem Lean .md files under content/ecosystem/, found {len(ecosystem_mds)}"

    errors: List[str] = []
    total_h2 = 0
    total_whys = 0
    total_defs = 0

    for f in md_files:
        txt = f.read_text(encoding="utf-8")
        rel = str(f.relative_to(ROOT))
        low = txt.lower()
        is_keynote = f.parent.name == "decks"

        for pat in BANNED:
            if re.search(pat, low):
                errors.append(f"{rel}: banned phrase {pat}")
        if " -> " in txt:
            errors.append(f"{rel}: contains raw ASCII arrow ' -> '")

        # 5-Whys check on all narrative/course/startup/peer writeups
        if not is_keynote:
            for n in range(1, 6):
                if f"Why {n}" not in txt:
                    errors.append(f"{rel}: missing Why {n}")
                else:
                    total_whys += 1

        # Standalone ## headings
        for m in re.finditer(r"^##\s+(.+)$", txt, re.M):
            total_h2 += 1
            h = re.sub(r"^(?:\d+\.\s*|Slide\s+\d+:\s*)", "", m.group(1).strip())
            if len(h) < 35:
                errors.append(f"{rel}: short/non-standalone heading ({len(h)} chars): {h!r}")

        # Split body vs Plain Definitions section
        parts = re.split(r"^##\s+Plain Definitions.*$", txt, maxsplit=1, flags=re.M)
        if len(parts) < 2:
            errors.append(f"{rel}: missing Plain Definitions section")
            continue
        body_part, gloss_part = parts[0], parts[1]
        defined_headers = re.findall(r"^- \*\*([^*:]+):\*\*", gloss_part, re.M)
        defined_blob = "\n".join(defined_headers)
        total_defs += len(defined_headers)

        for term in PLAIN_GLOSSARY:
            if re.search(rf"\b{re.escape(term)}\b", body_part) and not re.search(rf"\b{re.escape(term)}\b", defined_blob):
                errors.append(f"{rel}: unexplained term '{term}' missing from Plain Definitions")

    return {
        "status": "PASS" if not errors else "FAIL",
        "markdown_files_audited": len(md_files) + 1,
        "five_whys_verified": total_whys,
        "standalone_h2_verified": total_h2,
        "plain_definitions_verified": total_defs,
        "error_count": len(errors),
        "errors": errors[:25],
    }


def main() -> None:
    report = audit_all_markdown()
    print(json.dumps(report, indent=2))
    if report["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
