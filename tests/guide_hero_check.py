"""Guide hero picker: every startup gets a product drawing chosen from its own vision file, never from a slug list.

    python3 tests/guide_hero_check.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))


def run_tests() -> None:
    from guide import bench_startup, deck, landing, paper, guide_hero as hero, site

    # The picker reads the vision file: a software / quality-system tool, then the modality, then its own words.
    assert hero.pick({"name": "X QMS", "tagline": "Design History File traceability and audit trails", "modality": "cmos_afe"}) == "qms"
    assert hero.pick({"name": "X", "tagline": "Spike decoding with traceability", "modality": "intracortical"}) == "intracortical"
    assert hero.pick({"name": "X", "tagline": "A stent electrode in a vein", "modality": "new-kind"}) == "stent"
    assert hero.pick({"name": "X", "tagline": "Something else", "modality": "new-kind"}) in hero.TEMPLATES
    for m, key in hero.BY_MODALITY.items():
        assert hero.pick({"name": "X", "tagline": "", "modality": m}) == key, m
    assert set(hero.DRAW) == set(hero.TEMPLATES)

    f, startups = site.load()
    assert startups, "no startups loaded"
    seen = {}
    for i, s in enumerate(startups, 1):
        v = json.loads((site.REPO / "visions" / f"{s['slug']}.json").read_text(encoding="utf-8"))
        tpl = hero.pick(v)
        assert tpl in hero.TEMPLATES, (s["slug"], tpl)
        seen[s["slug"]] = tpl
        html = hero.hero(f, s, v, n=1, idx=i)
        assert html.count('class="focus"') >= 1 and "Rust: " in html and "Illustrative" in html, s["slug"]
        for cell in ("DWG", "REV", "SCALE", "STATUS"):
            assert f"<dt>{cell}</dt>" in html, (s["slug"], cell)
        assert "gradient" not in html and "<img" not in html, s["slug"]
        assert s.get("art") and f'data-template="{tpl}"' in s["art"], s["slug"]
        # the same drawing is the hero of every page of the startup
        for page in (landing.render(f"startups/{s['slug']}/", f, startups), deck.render(f"startups/{s['slug']}/deck.html", f, startups),
                     paper.render(f"startups/{s['slug']}/paper.html", f, startups),
                     bench_startup.render(f"startups/{s['slug']}.html", f, startups)):
            assert page and f'data-template="{tpl}"' in page, (s["slug"], tpl)
            assert not re.search(r"\b(?:port|PORT)\s*[:=]?\s*8\d{3}\b|127\.0\.0\.1|localhost:\d", re.sub(r"<[^>]+>", " ", page)), s["slug"]
    # startups of different modalities draw different products
    by_mod = {}
    for s in startups:
        by_mod.setdefault(s["group"], set()).add(seen[s["slug"]])
    assert len(set().union(*by_mod.values())) >= min(len(by_mod), len(hero.TEMPLATES)), by_mod
    print(f"guide hero check: {len(startups)} startups, {len(set(seen.values()))} templates - OK")


if __name__ == "__main__":
    run_tests()
