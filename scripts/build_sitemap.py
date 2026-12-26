"""Generate docs/sitemap.xml covering all flagship portals, keynotes, reports, 85 startup decks/papers,
and 85 external company Lean profiles for GitHub Pages SEO and instant indexing."""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
BASE = "https://mehtama1234.github.io/bci-startup-factory"


def main() -> None:
    urls: list[str] = []
    for p in sorted(DOCS.glob("*.html")):
        if p.name == "404.html":
            continue
        urls.append(f"{BASE}/{p.name}")
    for sub in ("decks", "papers", "research", "lean", "ecosystem", "course"):
        d = DOCS / sub
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.html")):
            urls.append(f"{BASE}/{sub}/{p.name}")

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        lines.append(f"  <url><loc>{escape(u)}</loc></url>")
    lines.append("</urlset>")
    (DOCS / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "OK", "sitemap_urls": len(urls)}, indent=2))


if __name__ == "__main__":
    main()
