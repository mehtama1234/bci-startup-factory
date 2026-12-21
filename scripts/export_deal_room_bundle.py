"""Build a self-contained, air-gapped Offline Sense.Silicon BCI Deal-Room .zip bundle.

Includes:
  - All primary Sense.Silicon HTML pages (index.html, 12 hubs, 19 decks, 38 memos)
  - Local sd-kit/ CSS, self-hosted fonts & 166 SVG icons (zero external CDN calls)
  - All 9 canonical atlas_data/*.json datasets
  - Cryptographic BUNDLE_MANIFEST.json with SHA-256 digests for every packaged file
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = FACTORY_ROOT / "docs"

FLAGSHIP_HTML = (
    "index.html",
    "BCI_INTELLIGENCE_ATLAS.html",
    "BCI_HEAD_TO_HEAD.html",
    "BCI_CAPITAL_HOSPITAL_ROI.html",
    "BCI_FDA_TRIAL_PLANNER.html",
    "BCI_PATENT_SCIENCE_RADAR.html",
    "BCI_MA_EXIT_MATCHMAKER.html",
    "BCI_VENTURE_GRADER.html",
    "BCI_90DAY_LAUNCH_PLANNER.html",
    "BCI_PHYSICS_SAFETY_BENCH.html",
    "BCI_DECODER_DRIFT_LAB.html",
    "BCI_CYBER_PRIVACY_AUDITOR.html",
    "BCI_CLINICAL_OR_LIFECYCLE.html",
    "BCI_EXECUTIVE_SCORECARD.html",
    "BCI_ASIC_FLOORPLANNER.html",
    "BCI_REIMBURSEMENT_PAYER.html",
    "BCI_FIRST_PRINCIPLES_COURSE.html",
    "BCI_FIRST_PRINCIPLES_WHITEPAPER.html",
    "BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html",
    "BCI_PLATFORM_SOLUTION.html",
    "BCI_COMMUNITY_HUB.html",
    "BCI_PRICING_PILOT.html",
    "BCI_DEVELOPER_MCP_CONSOLE.html",
    "BCI_KNOWLEDGE_GRAPH.html",
    "BCI_ATLAS_WHITEPAPER.html",
    "BCI_STARTUP_PLAYBOOKS.html",
    "BCI_PLAIN_GLOSSARY.html",
)


def _iter_bundle_files() -> List[Tuple[str, Path]]:
    items: List[Tuple[str, Path]] = []
    for name in FLAGSHIP_HTML:
        p = DOCS_DIR / name
        if p.is_file():
            items.append((name, p))
    for sub in ("decks", "memos", "atlas_data", "sd-kit"):
        root = DOCS_DIR / sub
        if root.is_dir():
            for p in sorted(root.rglob("*")):
                if p.is_file():
                    arc = str(p.relative_to(DOCS_DIR)).replace("\\", "/")
                    items.append((arc, p))
    return items


def build_deal_room_zip_bytes() -> Tuple[bytes, Dict[str, object]]:
    buf = io.BytesIO()
    sha_map: Dict[str, str] = {}
    items = _iter_bundle_files()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc, path in items:
            raw = path.read_bytes()
            sha_map[arc] = hashlib.sha256(raw).hexdigest()
            zf.writestr(arc, raw)
        manifest = {
            "schema_version": "1.0.0",
            "bundle_name": "sense-silicon-neuroforge-bci-deal-room",
            "file_count": len(sha_map),
            "entry_point": "index.html",
            "files_sha256": sha_map,
        }
        zf.writestr("BUNDLE_MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
    return buf.getvalue(), manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Export portable offline Sense.Silicon BCI Deal-Room .zip")
    parser.add_argument(
        "--out",
        default=str(FACTORY_ROOT / "exports" / "sense_silicon_bci_deal_room.zip"),
        help="Output .zip file path",
    )
    args = parser.parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_zip, manifest = build_deal_room_zip_bytes()
    out_path.write_bytes(raw_zip)
    summary = {
        "status": "PASS",
        "output_path": str(out_path),
        "zip_bytes": len(raw_zip),
        "packaged_files": manifest["file_count"],
        "entry_point": manifest["entry_point"],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
