"""Idempotently inject contextual Plain-English Reader Guides into heavy-acronym HTML pages.

Covers:
  - docs/ONE_PAGER.html
  - docs/INTERACTIVE_LAB.html
  - docs/memos/index.html
  - All 45 apps/<slug>/{landing.html,deck.html,app.html}

Each injected collapsible <details class="sd-plain-guide"> box defines ONLY the
acronyms actually used on that page in one plain everyday sentence, with a direct
link to the full Zero-Know-How Glossary (/glossary).
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Dict, List

FACTORY_ROOT = Path(__file__).resolve().parents[1]

GLOSSARY_MAP: Dict[str, str] = {
    "510(k)": "Fastest FDA Class II clearance path (~12-18 mo) by proving a device matches a cleared predicate.",
    "PMA": "FDA Premarket Approval — full multi-center human trial approval for permanent Class III implants (~5-7 yrs).",
    "IDE": "Investigational Device Exemption (21 CFR 812) — FDA permission to begin human trials of an unapproved implant.",
    "Q-Sub": "Formal pre-submission FDA meeting to confirm testing rules before spending millions on trials.",
    "PCCP": "Predetermined Change Control Plan — FDA-approved safety guardrails for updating decoder software.",
    "DHF": "Design History File — auditable proof that a medical device was engineered and tested safely.",
    "HITL": "Human-in-the-Loop — mandatory clinician or engineer sign-off before releasing a critical output.",
    "MS-DRG": "Medicare inpatient lump-sum payment bundle that reimburses a hospital for an entire surgical stay.",
    "NTAP": "New Technology Add-on Payment — extra Medicare payment protecting hospital margins on breakthrough devices.",
    "TCET": "Transitional Coverage for Emerging Technologies — CMS pathway speeding up Medicare coverage for breakthrough devices.",
    "ECoG": "Electrocorticography — an ultra-thin flexible electrode film resting on the brain surface without poking needles into tissue.",
    "tFUS": "Transcranial Focused Ultrasound — aimed sound waves sent through the skull to nudge deep brain circuits without surgery.",
    "TD-fNIRS": "Time-Domain Functional Near-Infrared Spectroscopy — safe light pulses measuring ICU brain blood flow through the scalp.",
    "AFE": "Analog Front-End — ultra-low-power custom chip that amplifies whisper-quiet brain signals cleanly.",
    "SAR": "Specific Absorption Rate — limit on wireless radio energy so brain tissue never warms above 2.0 degrees C.",
    "RNS": "Responsive Neurostimulation — a closed-loop brain implant that senses and stops seizures automatically.",
    "DBS": "Deep Brain Stimulation — steady or adaptive electrical pulses to deep brain targets for Parkinson's or tremor.",
    "VNS": "Vagus Nerve Stimulation — gentle pulses to a neck nerve to calm epilepsy or autoimmune inflammation.",
}

MARKER_START = "<!-- SD_PLAIN_GUIDE_START -->"
MARKER_END = "<!-- SD_PLAIN_GUIDE_END -->"


def _build_guide_block(terms: List[str], glossary_href: str) -> str:
    items = "".join(
        f'<div style="padding:4px 0;font-size:13.5px;line-height:1.45;">'
        f'<strong style="font-family:monospace;">{html.escape(t)}:</strong> {html.escape(GLOSSARY_MAP[t])}</div>'
        for t in terms
    )
    return (
        f"\n{MARKER_START}\n"
        '<details class="sd-plain-guide no-print" style="margin:10px auto 14px;max-width:1120px;'
        'padding:10px 14px;border:1px solid #d5cab9;border-left:4px solid #9a4a22;border-radius:6px;'
        'background:#fbf7f0;color:#2b2622;font-family:system-ui,-apple-system,sans-serif;">'
        '<summary style="cursor:pointer;font-weight:700;font-size:13.5px;color:#2b2622;">'
        'New to Brain Devices? Plain-English Glossary for This Page '
        f'({len(terms)} terms defined) &mdash; <a href="{glossary_href}" style="color:#9a4a22;">Full Zero-Know-How Glossary &rarr;</a>'
        '</summary>'
        f'<div style="margin-top:8px;padding-top:8px;border-top:1px solid #e4dac9;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:6px 14px;">'
        f"{items}</div></details>\n"
        f"{MARKER_END}\n"
    )


def process_file(path: Path, glossary_href: str) -> bool:
    txt = path.read_text(encoding="utf-8", errors="ignore")
    # Strip any prior injected block so detection is clean & idempotent
    clean = re.sub(
        re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END) + r"\s*",
        "",
        txt,
        flags=re.DOTALL,
    )
    found = [t for t in GLOSSARY_MAP if t in clean]
    if not found:
        return False
    block = _build_guide_block(found, glossary_href)
    m = re.search(r"<body[^>]*>", clean, flags=re.IGNORECASE)
    if not m:
        return False
    updated = clean[: m.end()] + block + clean[m.end() :]
    path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    targets = [
        (FACTORY_ROOT / "docs" / "ONE_PAGER.html", "BCI_PLAIN_GLOSSARY.html"),
        (FACTORY_ROOT / "docs" / "INTERACTIVE_LAB.html", "BCI_PLAIN_GLOSSARY.html"),
        (FACTORY_ROOT / "docs" / "memos" / "index.html", "../BCI_PLAIN_GLOSSARY.html"),
    ]
    for p in sorted((FACTORY_ROOT / "apps").glob("*/*.html")):
        targets.append((p, "/glossary"))

    updated = 0
    for path, href in targets:
        if path.is_file() and process_file(path, href):
            updated += 1
    print(f"[OK] Injected contextual Plain-English Reader Guides into {updated} HTML pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
