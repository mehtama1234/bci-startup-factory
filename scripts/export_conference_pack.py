"""Export a self-contained Offline Conference Pack (.zip) that opens cleanly with zero Wi-Fi.

Bundles:
  - decks/state-of-bci-2026-keynote.html (12-slide House-Kit Keynote + Presenter Mode)
  - papers/state-of-bci-2026-whitepaper.html (Companion Executive White Paper)
  - research/index.html (61-startup SOTA & Patent Survey Directory)
  - lean/index.html (61-startup Lean Canvas & Investor Directory)
  - sd-kit/house-kit/{tokens.css,fonts.css,components.css,premium.css,deck.css,deck.js,fonts/*}
  - sd-kit/illustrations/keynote_*.jpg (3 bespoke 2.5D illustrations)
  - README_OFFLINE.txt
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
EXPORTS = ROOT / "exports"


def export_conference_pack(out_zip: Path | None = None) -> Path:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    target = out_zip or (EXPORTS / "neuroforge_conference_pack_2026.zip")

    include_files = [
        DOCS / "decks" / "state-of-bci-2026-keynote.html",
        DOCS / "papers" / "state-of-bci-2026-whitepaper.html",
        DOCS / "research" / "index.html",
        DOCS / "lean" / "index.html",
        DOCS / "sd-kit" / "house-kit" / "tokens.css",
        DOCS / "sd-kit" / "house-kit" / "fonts.css",
        DOCS / "sd-kit" / "house-kit" / "components.css",
        DOCS / "sd-kit" / "house-kit" / "premium.css",
        DOCS / "sd-kit" / "house-kit" / "deck.css",
        DOCS / "sd-kit" / "house-kit" / "deck.js",
        DOCS / "sd-kit" / "illustrations" / "keynote_01_modalities_cutaway.jpg",
        DOCS / "sd-kit" / "illustrations" / "keynote_02_whitespace_ecosystem.jpg",
        DOCS / "sd-kit" / "illustrations" / "keynote_03_modular_platform.jpg",
    ]
    fonts_dir = DOCS / "sd-kit" / "house-kit" / "fonts"
    if fonts_dir.is_dir():
        include_files.extend(sorted(p for p in fonts_dir.iterdir() if p.is_file()))

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in include_files:
            assert f.is_file(), f"Missing conference pack asset: {f}"
            arcname = str(f.relative_to(DOCS)).replace("\\", "/")
            zf.write(f, arcname=arcname)
        readme = (
            "NeuroForge Offline Conference Pack (2026)\n"
            "=========================================\n"
            "1. Unzip this folder anywhere on your laptop (no internet needed).\n"
            "2. Open decks/state-of-bci-2026-keynote.html in any browser.\n"
            "3. Use Left/Right arrows to step through the 12 slides.\n"
            "4. Press 'P' to open Conference Presenter Mode (spoken notes + 5 min / 20 min timers + Print/PDF).\n"
            "5. Open papers/state-of-bci-2026-whitepaper.html for the companion executive handout.\n"
        )
        zf.writestr("README_OFFLINE.txt", readme)

    return target


def main() -> None:
    out = export_conference_pack()
    with zipfile.ZipFile(out, "r") as zf:
        names = zf.namelist()
    print(json.dumps({"status": "OK", "zip_path": str(out), "size_kb": round(out.stat().st_size / 1024, 1), "file_count": len(names)}, indent=2))


if __name__ == "__main__":
    main()
