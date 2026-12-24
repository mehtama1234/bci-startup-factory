"""Link sd-kit/house-finish.css as the LAST stylesheet on every page in docs/ (idempotent), and point the
gateway chrome (/ux-kit/sd-gateway.css|js) at the bundled copy in docs/ux-kit/ so static hosting styles it too.

Usage:  python scripts/apply_house_finish.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
MARK = re.compile(r'\s*<link rel="stylesheet" href="[./]*sd-kit/house-finish\.css" data-hf />')


sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_scope  # noqa: E402


def main() -> int:
    n = gw = 0
    only = page_scope.only_arg(sys.argv[1:])
    pages = sorted(DOCS.rglob("*.html")) if only is None else page_scope.scoped_pages(only)
    for p in pages:
        rel = p.relative_to(DOCS)
        if rel.name.startswith("_") or "</head>" not in (t0 := p.read_text(encoding="utf-8")):
            continue
        pre = "../" * (len(rel.parts) - 1)
        t = MARK.sub("", t0)
        for asset in ("sd-gateway.css", "sd-gateway.js"):
            if f'"/ux-kit/{asset}"' in t:
                t = t.replace(f'"/ux-kit/{asset}"', f'"{pre}ux-kit/{asset}"')
                gw += 1
        # house-finish goes last, except on pages that carry the house-pages layer (scripts/build_house_pages.py),
        # which must stay after it.
        hp = "<!-- hp:head:start -->" in t
        i = t.index("<!-- hp:head:start -->") if hp else t.index("</head>")
        t = t[:i].rstrip() + f'\n  <link rel="stylesheet" href="{pre}sd-kit/house-finish.css" data-hf />\n' + ("  " if hp else "") + t[i:]
        if t != t0:
            p.write_text(t, encoding="utf-8")
        n += 1
    print(json.dumps({"status": "PASS", "pages_linked": n, "gateway_refs_localised": gw}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
