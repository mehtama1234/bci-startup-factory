"""Assemble the GitHub Pages site in _site/: the docs/ site at the root, the showcase under /showcase/.

GitHub Pages serves this repository under /<repo>/, so root-absolute kit links such as
href="/sd-kit/fonts.css" (which work behind the fleet server) are rewritten to relative
links in the published copy only. docs/ itself is not changed.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SHOWCASE = ROOT / "site"
OUT = ROOT / "_site"

ABS_KIT = re.compile(r'((?:href|src)=")/((?:sd-kit|ux-kit|kit)/)')


def main() -> int:
    if not (DOCS / "index.html").is_file():
        print("[FAIL] docs/index.html is missing")
        return 1
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(DOCS, OUT)
    if SHOWCASE.is_dir():
        shutil.copytree(SHOWCASE, OUT / "showcase")

    rewritten = 0
    for page in OUT.rglob("*.html"):
        if (OUT / "showcase") in page.parents:
            continue
        depth = len(page.relative_to(OUT).parts) - 1
        prefix = "../" * depth
        text = page.read_text(encoding="utf-8")
        new = ABS_KIT.sub(lambda m: m.group(1) + prefix + m.group(2), text)
        if new != text:
            page.write_text(new, encoding="utf-8")
            rewritten += 1

    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    pages = sum(1 for _ in OUT.rglob("*.html"))
    print(f"[PASS] Assembled _site/: {pages} pages, kit links made relative on {rewritten} pages, showcase under /showcase/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
