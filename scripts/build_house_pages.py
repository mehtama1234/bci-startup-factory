"""Wire the house-style layer into the older pages people open most from the home page, and draw their figures.

    python3 scripts/build_house_pages.py

What it does, on each page in PAGES (idempotent; run it again after any script that rewrites these pages):
  1. marks <html> with data-hp="<name>", so sd-kit/house-pages.css applies only there;
  2. links house-kit/drawkit/drawkit.css and sd-kit/house-pages.css, and loads sd-kit/house-theme.js
     (dark mode follows the system setting unless the reader saved a choice);
  3. fills <!-- hp:fig:start --> ... <!-- hp:fig:end --> with the page's drawing, and puts the drawkit hatch
     patterns (defs) once after <body>.
House kit: docs/sd-kit/house-kit (MIT). Labels: house/bci-labels.txt. Design record: house/PAGES_DESIGN.md.
scripts/apply_house_finish.py keeps house-finish.css just before house-pages.css, so this layer stays last."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "scripts"))
from house_drawkit.scene import defs  # noqa: E402
import platform_drawing  # noqa: E402

LABELS = tuple(x.strip() for x in (ROOT / "house" / "bci-labels.txt").read_text().splitlines() if x.strip())


def platform_fig() -> str:
    return platform_drawing.tour().figure(platform_drawing.TITLE, "Teaching picture", 1, platform_drawing.CAPTION,
                                          cls="hp-fig", loupe=False, first=False, labels_ok=LABELS)


# page -> (data-hp name, figure builder or None)
PAGES = {
    "BCI_PLATFORM_SOLUTION.html": ("platform", platform_fig),
    "BCI_INTELLIGENCE_ATLAS.html": ("atlas", None),
}

FIG = re.compile(r"<!-- hp:fig:start -->.*?<!-- hp:fig:end -->", re.S)
DEFS = re.compile(r"<!-- hp:defs:start -->.*?<!-- hp:defs:end -->", re.S)
HEAD_MARK = re.compile(r'\s*<!-- hp:head:start -->.*?<!-- hp:head:end -->', re.S)


def wire(path: Path, name: str, fig) -> bool:
    t0 = path.read_text(encoding="utf-8")
    pre = "../" * (len(path.relative_to(DOCS).parts) - 1)
    t = HEAD_MARK.sub("", t0)
    # 1. scope attribute on <html>
    m = re.search(r"<html\b[^>]*>", t, re.I)
    tag = m.group(0)
    new_tag = re.sub(r'\sdata-hp="[^"]*"', "", tag)
    new_tag = new_tag[:-1] + f' data-hp="{name}">'
    t = t[: m.start()] + new_tag + t[m.end():]
    # 2. head links, last in <head>
    head = (
        "\n  <!-- hp:head:start -->"
        f'\n  <link rel="stylesheet" href="{pre}sd-kit/house-kit/drawkit/drawkit.css" />'
        f'\n  <link rel="stylesheet" href="{pre}sd-kit/house-pages.css" data-hp />'
        f'\n  <script src="{pre}sd-kit/house-theme.js"></script>'
        "\n  <!-- hp:head:end -->"
    )
    i = t.index("</head>")
    t = t[:i].rstrip() + head + "\n" + t[i:]
    # 3. drawing and its hatch patterns
    if fig is not None:
        if "<!-- hp:fig:start -->" not in t:
            raise SystemExit(f"{path.name}: no <!-- hp:fig:start --> marker")
        t = FIG.sub(lambda _: "<!-- hp:fig:start -->" + fig() + "<!-- hp:fig:end -->", t)
        block = "<!-- hp:defs:start -->" + defs() + "<!-- hp:defs:end -->"
        if DEFS.search(t):
            t = DEFS.sub(lambda _: block, t)
        else:
            b = re.search(r"<body[^>]*>", t, re.I)
            t = t[: b.end()] + "\n" + block + t[b.end():]
    if t != t0:
        path.write_text(t, encoding="utf-8")
        return True
    return False


def main() -> int:
    changed = [p for p, (n, f) in PAGES.items() if wire(DOCS / p, n, f)]
    print(json.dumps({"status": "PASS", "pages": list(PAGES), "changed": changed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
