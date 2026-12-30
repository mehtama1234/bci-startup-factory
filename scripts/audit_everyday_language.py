"""Exhaustive deep audit for jargon, clichés, vague buzzwords, and internal process meta-copy
across all 93 canonical Markdown files and all 315+ public HTML pages.

Strips <script>, <style>, code blocks, inline <code>, and URLs so literal code identifiers
or filenames do not trigger false positives, while failing on ANY jargon/cliché/vague/meta
term in reader-facing prose, headings, captions, or SVG chart text.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]

BANNED_TERMS = [
    # Clichés & hype (from house/bci-banned-terms.txt + expanded)
    "synergy", "disruptive", "revolutionary", "game-changer", "game changer",
    "world-class", "world class", "cutting-edge", "cutting edge", "paradigm shift",
    "next-generation", "next generation", "best-in-class", "best in class",
    "unprecedented", "holistic", "leverage", "unlock", "democratize", "moonshot",
    "turnkey", "silver bullet", "bleeding edge", "robust", "seamless", "guaranteed",
    "transformative", "groundbreaking", "gold standard", "mission-critical",
    "frictionless", "actionable", "empower", "streamline", "flywheel",
    "value proposition", "north star", "deep dive", "playbook", "bespoke",
    # Internal engineering / process jargon that readers do not care about
    "fail-closed", "canonical", "first-principles", "first principles",
    "five-whys", "five whys", "root-cause", "root cause", "sota",
    "state-of-the-art", "state of the art", "cryptographic", "deterministic",
    "telemetry", "workflow", "pipeline", "bottleneck", "control plane",
    "curated", "rigorous", "whitespace", "orchestrate", "orchestration",
    "stakeholder", "monorepo", "ssot",
]

PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in sorted(BANNED_TERMS, key=len, reverse=True)) + r")\b",
    re.I,
)


def _visible_prose(path: Path) -> str:
    txt = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix == ".html":
        txt = re.sub(r"<(script|style|code|pre)[^>]*>.*?</\1>", " ", txt, flags=re.S | re.I)
        txt = re.sub(r"<[^>]+>", " ", txt)
    else:
        txt = re.sub(r"```.*?```", " ", txt, flags=re.S)
        txt = re.sub(r"`[^`]+`", " ", txt)
        txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    # Ignore literal API route paths like /api/trial/orchestrate
    txt = re.sub(r"/api/[a-zA-Z0-9_/-]+", " ", txt)
    return txt


def audit_all() -> Dict[str, object]:
    targets: List[Path] = []
    targets.extend(sorted((ROOT / "content").rglob("*.md")))
    targets.extend(sorted(ROOT.glob("apps/*/landing.html")))
    targets.extend(sorted(ROOT.glob("products/*/landing.html")))
    for sub in ("lean", "research", "papers", "decks", "course", "trends"):
        for p in sorted((ROOT / "docs" / sub).glob("*.html")):
            if p.name != "index.html":
                targets.append(p)

    term_counts: Counter = Counter()
    file_hits: List[Tuple[str, List[str]]] = []

    for p in targets:
        prose = _visible_prose(p)
        matches = [m.group(0).lower() for m in PATTERN.finditer(prose)]
        if matches:
            for m in matches:
                term_counts[m] += 1
            file_hits.append((str(p.relative_to(ROOT)), sorted(set(matches))))

    report = {
        "status": "PASS" if not file_hits else "FAIL",
        "files_audited": len(targets),
        "files_with_hits": len(file_hits),
        "total_hits": sum(term_counts.values()),
        "top_terms": term_counts.most_common(25),
        "sample_files": file_hits[:20],
    }
    print(json.dumps(report, indent=2))
    return report


def main() -> None:
    rep = audit_all()
    if rep["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
