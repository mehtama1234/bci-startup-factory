"""Repo-wide plain-English scrubber for all HTML decks, white papers, and Markdown (.md) files.

- For HTML: transforms ONLY visible text outside <script>, <style>, <code>, and HTML tag attributes.
- For Markdown: transforms ONLY prose outside fenced code blocks, inline code spans, and URLs.
- Replaces unexplained acronyms, regulatory codes, and medical/silicon jargon with direct,
  everyday, zero-background plain English (no analogies, no clichés).
"""
from __future__ import annotations

import pathlib
import re
import sys
from typing import List, Tuple

ROOT = pathlib.Path(__file__).resolve().parents[1]

REPLACEMENTS: List[Tuple[str, str]] = [
    # Regulatory & FDA codes (note: no trailing \b after ')' since ')' is non-word!)
    (r"\b21 CFR 812/820\b", "US human-trial and quality rules"),
    (r"\b21 CFR 812\b", "US human-trial safety rules"),
    (r"\b21 CFR 820\b", "US medical manufacturing quality rules"),
    (r"\b21 CFR\b", "US medical safety rules"),
    (r"\bFDA Section 524B cybersecurity\b", "US medical cybersecurity law"),
    (r"\bFDA Section 524B\b", "US medical cybersecurity law"),
    (r"\bSection 524B cybersecurity\b", "US medical cybersecurity law"),
    (r"\bSection 524B\b", "US medical cybersecurity law"),
    (r"\bFDA 524B cybersecurity\b", "US medical cybersecurity law"),
    (r"\bFDA 524B\b", "US medical cybersecurity law"),
    (r"\b524B cybersecurity\b", "US medical cybersecurity law"),
    (r"\b524B\b", "US medical cybersecurity law"),
    (r"\bFDA 510\(k\)", "1-to-2-year US safety review"),
    (r"\b510\(k\)", "1-to-2-year US safety review"),
    (r"\bClass III IDE / PMA\b", "permanent high-risk implant (5-to-7-year human trials)"),
    (r"\bClass III IDE\b", "permanent high-risk human trial"),
    (r"\bClass III PMA\b", "full multi-year permanent-implant approval"),
    (r"\bFDA IDE\b", "government human safety trial"),
    (r"\bDe Novo\b", "3-to-4-year new-device safety review"),
    (r"\bCDRH \+ CBER\b", "US device and living-cell safety reviewers"),
    (r"\bCDRH\b", "US medical device reviewers"),
    (r"\bCBER\b", "US living-cell therapy reviewers"),
    (r"\bPMA\b", "permanent-implant approval"),
    (r"\bIDE(?!-Pilot)\b", "human safety trial"),
    (r"\bPCCP\b", "pre-approved software update rules"),
    (r"\bSBOM\b", "full software parts list"),
    (r"\bIRB\b", "hospital ethics review board"),
    # Reimbursement & Medicare billing
    (r"\bCMS NTAP\b", "extra Medicare new-technology hospital payment"),
    (r"\bNTAP\b", "extra Medicare hospital payment"),
    (r"\bHOPPS TPT\b", "extra Medicare outpatient payment"),
    (r"\bTPT\b", "extra Medicare outpatient payment"),
    (r"\bMS-DRG\b", "fixed Medicare surgery payment"),
    (r"\bCPT 95700\b", "existing hospital brain-monitoring billing code"),
    (r"\bCPT 95829\b", "existing surgical brain-mapping billing code"),
    (r"\bCPT 0398T\b", "existing focused-ultrasound billing code"),
    (r"\bCPT\b", "existing hospital billing code"),
    (r"\bICER / QALY\b", "5-year patient health-value cost"),
    (r"\bQALY\b", "5-year patient health-value"),
    (r"\bICER\b", "health-value"),
    # Physics, biology, silicon & AI terms
    (r"\bISO 14708-3\b", "international implant heat-safety standard (max +2 °C)"),
    (r"\bShannon k <= 1\.5\b", "safe electric-charge tissue limits"),
    (r"\bShannon k ≤ 1\.5\b", "safe electric-charge tissue limits"),
    (r"\bShannon safety limits\b", "safe electric-charge tissue limits"),
    (r"\bShannon\b", "safe electric-charge"),
    (r"\bCMOS AFE\b", "low-power brain recording chip"),
    (r"\bSAR ADC\b", "digital signal converter"),
    (r"\bCMOS\b", "low-power silicon"),
    (r"\bAFE\b", "listening amplifier"),
    (r"\bAES-256-GCM\b", "strong private"),
    (r"\bNDT3\b", "self-updating brain-reading software"),
    (r"\bHMM\b", "speech-pattern software"),
    (r"\bTD-fNIRS\b", "timed light brain-oxygen sensing"),
    (r"\btFUS\b", "focused sound waves through skull bone"),
    (r"\bMicro-ECoG\b", "fine brain-surface thin sheet"),
    (r"\bECoG\b", "brain-surface thin sheet"),
    (r"\bIntracortical\b", "Inside-the-brain"),
    (r"\bintracortical\b", "inside-the-brain"),
    (r"\bEndovascular\b", "Blood-vein"),
    (r"\bendovascular\b", "blood-vein"),
    (r"\bGlial\b", "Scar-cell"),
    (r"\bglial\b", "scar-cell"),
    (r"\bmicroglia\b", "brain immune cells"),
    (r"\bHermetic\b", "Watertight"),
    (r"\bhermetic\b", "watertight"),
    (r"\bfeedthroughs\b", "sealed wire openings"),
    (r"\bBiphasic\b", "Zero-balance two-way"),
    (r"\bbiphasic\b", "zero-balance two-way"),
    (r"\battenuation\b", "signal weakening"),
    (r"\bimpedance\b", "electrical resistance"),
    # Compressed insider shorthand -> complete everyday phrases
    (r"\bRefuse-to-Accept\b", "automatic government rejection"),
    (r"\bRTA\b", "automatic government rejection"),
    (r"\bQ-Sub\b", "early FDA feedback meeting"),
    (r"\bPre-Sub\b", "early FDA feedback meeting"),
    (r"\bDHF\b", "design safety record folder"),
    (r"\bGLP\b", "certified lab safety"),
    (r"\bCRO\b", "clinical trial contractor"),
    (r"\bEFS\b", "early human safety study"),
    (r"\bVAC\b", "hospital purchasing committee"),
    (r"\bSOUP\b", "third-party software"),
    (r"\bchip die area\b", "physical chip size"),
    (r"\bdie area\b", "physical chip size"),
    # Remove any leftover clichés
    (r"\bparadigm shift\b", "major practical change"),
    (r"\bcutting-edge\b", "current"),
    (r"\bgame-changing\b", "high-impact"),
    (r"\brevolutionary\b", "major"),
    (r"\bdisruptive\b", "new"),
    (r"\bworld-class\b", "high-standard"),
    (r"\bbest-in-class\b", "top-performing"),
    (r"\bnext-gen\b", "newer"),
    (r"\bsynergy\b", "shared benefit"),
]

COMPILED = [(re.compile(pat), rep) for pat, rep in REPLACEMENTS]

HTML_SKIP_RE = re.compile(
    r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<code\b[^>]*>.*?</code>|<[^>]+>)",
    re.DOTALL | re.IGNORECASE,
)

MD_SKIP_RE = re.compile(
    r"(```[\s\S]*?```|`[^`\n]+`|\]\([^)]+\)|https?://\S+)",
)


def _apply_rules(text: str) -> str:
    out = text
    for rx, rep in COMPILED:
        out = rx.sub(rep, out)
    return out


def scrub_html(raw: str) -> str:
    parts = HTML_SKIP_RE.split(raw)
    for i in range(0, len(parts), 2):
        if parts[i]:
            parts[i] = _apply_rules(parts[i])
    return "".join(parts)


def scrub_markdown(raw: str) -> str:
    parts = MD_SKIP_RE.split(raw)
    for i in range(0, len(parts), 2):
        if parts[i]:
            parts[i] = _apply_rules(parts[i])
    return "".join(parts)


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_scope  # noqa: E402


def main() -> int:
    only = page_scope.only_arg(sys.argv[1:])
    if only is not None:
        html_targets = page_scope.scoped_pages(only)
        md_targets: List[pathlib.Path] = []
        return _scrub(html_targets, md_targets)
    html_targets = (
        sorted((ROOT / "docs" / "decks").glob("*.html"))
        + sorted((ROOT / "docs" / "memos").glob("*.html"))
        + sorted((ROOT / "docs").glob("*WHITEPAPER*.html"))
        + sorted(
            p
            for p in (ROOT / "docs").glob("BCI_*.html")
            if p.name not in ("BCI_PLAIN_GLOSSARY.html", "BCI_DEVELOPER_MCP_CONSOLE.html")
        )
    )
    md_targets = sorted(
        p
        for p in ROOT.rglob("*.md")
        if ".git" not in p.parts
        and "node_modules" not in p.parts
        and ".pytest_cache" not in p.parts
    )

    return _scrub(html_targets, md_targets)


def _scrub(html_targets, md_targets) -> int:
    changed_html = 0
    for p in html_targets:
        old = p.read_text(encoding="utf-8", errors="ignore")
        new = scrub_html(old)
        if new != old:
            p.write_text(new, encoding="utf-8")
            changed_html += 1

    changed_md = 0
    for p in md_targets:
        old = p.read_text(encoding="utf-8", errors="ignore")
        new = scrub_markdown(old)
        if new != old:
            p.write_text(new, encoding="utf-8")
            changed_md += 1

    print(f"SCRUBBED: {changed_html}/{len(html_targets)} HTML decks/whitepapers | {changed_md}/{len(md_targets)} Markdown (.md) files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
