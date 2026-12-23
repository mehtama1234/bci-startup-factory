"""Remove self-referential meta-copy ('in plain English', 'zero background assumed',
'no jargon / no clichés / no analogies') and noisy internal counts from visible HTML text."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

# Ordered regex replacements applied ONLY outside <script> and <style> blocks
REPLACEMENTS = [
    # Remove explicit rule-announcement banners/kickers
    (r"\s*·\s*ZERO[- ]BACKGROUND ASSUMED", ""),
    (r"\s*·\s*PLAIN-ENGLISH EDITION", ""),
    (r"\s*·\s*PLAIN ENGLISH", ""),
    (r"ZERO-BACKGROUND PUBLICATIONS HUB\s*·\s*NO JARGON\s*·\s*NO ANALOGIES\s*·\s*NO CLICH[ÉE]S", "REPORTS & PRESENTATIONS · SENSE.SILICON"),
    (r"No medical, electronics, or finance background needed\.\s*", ""),
    (r"with zero assumed medical or engineering background", "for clinicians, engineers, and investors"),
    (r"with zero unexplained jargon", "with direct physical and clinical explanations"),
    (r"in plain everyday English", "clearly"),
    (r"in plain everyday words", "directly"),
    (r"in plain English", ""),
    (r"Plain-English\s+", ""),
    (r"plain-English\s+", ""),
    (r"Plain English\s*·\s*", ""),
    (r"\(Plain English\)", ""),
    (r"\(PLAIN ENGLISH\)", ""),
    (r"Zero-Background\s+", ""),
    (r"zero-background\s+", ""),
    (r":\s*Zero Background Assumed", ""),
    (r"Zero-Know-How\s+", ""),
    (r"A PLAIN GUIDE TO BRAIN DEVICES", "BRAIN-COMPUTER INTERFACE ATLAS"),
    (r"188 physics/safety tools,\s*", "Hardware physics & safety calculators, "),
    (r"180\s+tools", "engineering calculators"),
    # Cleanup punctuation/spaces left behind
    (r"\s+([.,;:])", r"\1"),
    (r"·\s*·", "·"),
    (r"  +", " "),
]


def clean_html_segment(seg: str) -> str:
    # Preserve HTML tags untouched; only scrub text nodes between > and <
    def repl_text(m: re.Match) -> str:
        text = m.group(0)
        for pat, rep in REPLACEMENTS:
            text = re.sub(pat, rep, text, flags=re.IGNORECASE if pat.startswith("in plain") else 0)
        return text

    return re.sub(r"(?<=>)[^<]+(?=<)", repl_text, seg)


def scrub_file(path: Path) -> bool:
    orig = path.read_text(encoding="utf-8")
    # Split out <script>...</script> and <style>...</style> so code/CSS is never altered
    parts = re.split(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)", orig, flags=re.DOTALL | re.IGNORECASE)
    for i in range(0, len(parts), 2):
        parts[i] = clean_html_segment(parts[i])
    updated = "".join(parts)
    if updated != orig:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> None:
    targets = list(DOCS.glob("*.html")) + list((DOCS / "decks").glob("*.html")) + list((DOCS / "memos").glob("*.html"))
    if (DOCS / "startups").exists():
        targets += list((DOCS / "startups").glob("*.html"))
    if (DOCS / "products").exists():
        targets += list((DOCS / "products").glob("*.html"))
    changed = sum(1 for p in targets if scrub_file(p))
    print(f"Scrubbed self-referential meta-copy across {changed} / {len(targets)} HTML pages.")


if __name__ == "__main__":
    main()
