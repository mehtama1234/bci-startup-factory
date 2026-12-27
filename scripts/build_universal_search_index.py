"""Build the Universal Search Index (`docs/atlas_data/universal_search_index.json`) covering
all 85 built startups, 85 external companies, 10 flagship portals, 6 course lectures, and 4 keynotes."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"

WHITE_SPACE_9 = {
    "orphan-escrow-vault", "caregiver-setup-check", "tonal-speech-bci", "optical-helmet-snr",
    "opmmeg-shield", "explant-failure-lab", "pccp-drift-verifier", "aged-lead-mri-guard",
    "cpt-bridge-simulator",
}

FLAGSHIP_ENTRIES = [
    ("North Star Command Center", "Flagship Portal", "Unified executive hub for 170 companies, 9/9 white-space products, and Fortune-500 10-K benchmarks.", "BCI_NORTH_STAR_COMMAND_CENTER.html"),
    ("Executive Role Guide", "Flagship Portal", "Pick Hospital CFO, Device Founder, VC/M&A Investor, or IRB Ethics Board for tailored tools.", "BCI_EXECUTIVE_GUIDE.html"),
    ("24-Verifier Pre-Submission Audit Runner", "Flagship Portal", "Run all 24 safety, equity, MRI, FDA PCCP, and CPT billing verifiers in one click.", "BCI_PRESUB_AUDIT_RUNNER.html"),
    ("Team Workspaces & API Keys Portal", "Flagship Portal", "Private organization rooms, SHA-256 nf_live_ API keys, 30-day metering, and CSV exports.", "BCI_WORKSPACE_PORTAL.html"),
    ("ROI & 14-Day Pilot Savings Calculator", "Flagship Portal", "Model hospital MRI savings, FDA update months saved, and payback period.", "BCI_ROI_AND_PILOT_CALCULATOR.html"),
    ("Hospital IT Security & Trust Center", "Flagship Portal", "Plain answers on zero PHI, strict org isolation, SHA-256 hashing, and non-root Docker.", "BCI_SECURITY_AND_TRUST_CENTER.html"),
    ("Developer API & OpenAPI 3.1 Docs", "Flagship Portal", "Live OpenAPI 3.1 tester, Agent Discovery Card, curl, and Python CLI examples.", "BCI_API_DOCS.html"),
    ("2026–2031 Clinical Trials & Patent Radar", "Flagship Portal", "Filter open patent white space versus dense patent walls across three commercial waves.", "BCI_CLINICAL_TRIALS_AND_PATENTS.html"),
    ("170-Company Head-to-Head Comparator", "Flagship Portal", "Compare any two of 85 built startups and 85 external companies side by side with CSV export.", "BCI_HEAD_TO_HEAD_V2.html"),
    ("All 85 Live Prototypes Launchpad", "Flagship Portal", "Browse and preview all 15 hardware studio workbenches and 70 software products.", "BCI_FLEET_LAUNCHPAD.html"),
    ("158-Company Affinity & Fortune-500 Earnings Keynote (16 Slides)", "Flagship Keynote", "Seven plain-word truths, 2.5D market architecture, 8 clusters, and audited FY2025–FY2026 10-K filings.", "decks/affinity-diagram-and-fortune500-earnings-2026.html"),
    ("Cluster-8 Commercial Opportunity Pitch Deck (10 Slides)", "Flagship Keynote", "Why selling B2B safety, MRI, FDA-update, and billing software beats betting 10 years on one chip.", "decks/cluster8-commercial-opportunity-2026.html"),
    ("Nature, Science, NEJM & Conferences Deck (8 Slides)", "Flagship Keynote", "Published human speech, sight, and walking trials alongside seven remaining home-care gaps.", "decks/academic-conferences-and-nature-2026.html"),
    ("State of BCI 2026 Executive Keynote (12 Slides)", "Flagship Keynote", "Skull physics, 2 C chip heat ceiling, Day-90 drift, and hospital economics.", "decks/state-of-bci-2026-keynote.html"),
]


def main() -> None:
    items: List[Dict[str, Any]] = []
    for title, cat, summary, url in FLAGSHIP_ENTRIES:
        items.append({"title": title, "category": cat, "summary": summary, "url": url, "slug": url})

    hw_set = {p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "app.html").is_file()}
    for mdf in sorted((CONTENT / "startups").glob("*.md")):
        slug = mdf.stem
        txt = mdf.read_text(encoding="utf-8")
        m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
        title = m_h1.group(1).strip() if m_h1 else slug
        m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", txt, re.M)
        summary = m_sum.group(1).strip() if m_sum else ""
        cat = "White-Space 9/9 Product" if slug in WHITE_SPACE_9 else ("Built Hardware Studio" if slug in hw_set else "Built Software Product")
        items.append({
            "title": title,
            "category": cat,
            "summary": summary[:220],
            "url": f"decks/{slug}.html",
            "app_url": f"/apps/{slug}" if slug in hw_set else f"/products/{slug}/",
            "slug": slug,
        })

    for mdf in sorted((CONTENT / "ecosystem").glob("*.md")):
        if mdf.name == "REGISTRY.md":
            continue
        slug = mdf.stem
        txt = mdf.read_text(encoding="utf-8")
        m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
        title = (m_h1.group(1).strip() if m_h1 else slug).split("—")[0].strip()
        m_bet = re.search(r"\*\*Core Bet:\*\*\s*(.+)$", txt, re.M)
        summary = m_bet.group(1).strip() if m_bet else ""
        items.append({
            "title": title,
            "category": "External BCI Company",
            "summary": summary[:220],
            "url": f"ecosystem/{slug}.html",
            "slug": slug,
        })

    out_path = DOCS / "atlas_data" / "universal_search_index.json"
    out_path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    print(json.dumps({"status": "OK", "indexed_items": len(items), "output": "docs/atlas_data/universal_search_index.json"}, indent=2))


if __name__ == "__main__":
    main()
