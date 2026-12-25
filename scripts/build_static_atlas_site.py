"""Build the zero-server GitHub Pages Deal-Room bundle under docs/.

1. Syncs all 8 canonical atlas_data/*.json files -> docs/atlas_data/
2. Pre-renders all 38 standalone 7-layer Diligence Memos -> docs/memos/<startup_id>.html
   with relative ../sd-kit/ CSS paths and ../BCI_INTELLIGENCE_ATLAS.html back-links.
3. Generates docs/memos/index.html linking all 38 memos.
"""
from __future__ import annotations

import hashlib
import html
import json
import shutil
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from scripts.export_diligence_memo import render_memo_html  # noqa: E402

ATLAS_FILES = (
    "startups.json",
    "patents.json",
    "literature.json",
    "clinical_trials.json",
    "regulatory_reimbursement.json",
    "capital_ma.json",
    "supply_chain_sites.json",
    "knowledge_graph.json",
    "strategy_matrix.json",
)


def memo_link(s: dict) -> str:
    """One row of the memo list: the company's name (a link to its memo) and its kind of device, word for word."""
    return (f'<li><a href="{html.escape(s["id"])}.html"><strong>{html.escape(s["name"])}</strong></a>'
            f' &mdash; {html.escape(s["modality_label"])}</li>')


# The list's own three categories, in plain words, in the order the chart draws them.
KINDS = (
    ("implant", "Placed inside the body"),
    ("noninvasive", "Used from outside the head"),
    ("infra", "Parts, software and lab systems"),
)


def kinds_chart(startups: list) -> str:
    """A hand-made count chart, one square per company or idea, drawn to scale from atlas_data/startups.json.
    One rust mark: the outline round our 15 ideas (the row a reader most needs to tell apart)."""
    rows = (("ours", "Our 15 NeuroForge Startups"), ("peer", "23 Real-World BCI Peers"))
    counts = {c: {k: sum(1 for s in startups if s["cohort"] == c and s["category"] == k) for k, _ in KINDS} for c, _ in rows}
    for c, _ in rows:
        assert sum(counts[c].values()) == sum(1 for s in startups if s["cohort"] == c), "a company has a category outside KINDS"
    side, gap, kgap = 12, 2, 8
    tone = {"implant": "mc-a", "noninvasive": "mc-b", "infra": "mc-c"}
    out_rows = []
    for c, name in rows:
        x, rects = 0, []
        for k, _ in KINDS:
            for _ in range(counts[c][k]):
                rects.append(f'<rect class="{tone[k]}" x="{x}" y="4" width="{side}" height="{side}"/>')
                x += side + gap
            x += kgap - gap
        w = x - kgap + gap
        focus = f'<rect class="mc-focus" x="-3" y="1" width="{w + 4}" height="{side + 6}" rx="2"/>' if c == "ours" else ""
        total = sum(counts[c].values())
        aria = f"{name}: " + ", ".join(f"{counts[c][k]} {label.lower()}" for k, label in KINDS)
        out_rows.append(
            f'<div class="mc-row"><p class="mc-name">{html.escape(name)}</p>'
            f'<svg class="mc-bar" viewBox="-4 0 {14 * 23 + 2 * kgap + 4} 20" role="img" aria-label="{html.escape(aria)}">'
            f'<title>{html.escape(aria)}</title>{focus}{"".join(rects)}</svg>'
            f'<p class="mc-sum">{total}</p></div>'
        )
    key_rows = "".join(
        f'<tr><th scope="row"><span class="mc-key {tone[k]}" aria-hidden="true"></span>{label}</th>'
        f'<td>{counts["ours"][k]}</td><td>{counts["peer"][k]}</td></tr>' for k, label in KINDS
    )
    return (
        '<figure class="mc-fig" data-hk-signature>'
        f'<div class="mc-rows">{"".join(out_rows)}</div>'
        '<table class="mc-key-table"><caption class="hk-sr">Count of memos by kind of device</caption>'
        '<thead><tr><th scope="col">Kind</th><th scope="col">Ours</th><th scope="col">Real</th></tr></thead>'
        f'<tbody>{key_rows}</tbody></table>'
        '<figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 1</b>'
        '<span class="hk-figplate__t">One square for each memo below, grouped by the kind of device in the site&rsquo;s company list. '
        'Counted from that list, so it shows what we track, not the whole field.</span>'
        '<span class="hk-pill hk-label" data-hk-label>Planning estimate</span></figcaption>'
        '</figure>'
    )


def build_memos_index(startups: list, links_ours: list, links_peers: list) -> str:
    """docs/memos/index.html on the house kit (docs/sd-kit/house-kit, MIT). Every heading and sentence is the page's own;
    the chart and its caption are the only additions."""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>38 BCI Diligence Memos · NeuroForge OS</title>
  <script>
    /* The site remembers "research-dark" or "research-light"; the house kit reads data-theme dark or light.
       With no saved choice, the house kit follows the system setting. */
    (function () {{
      try {{
        var t = localStorage.getItem("sd_theme");
        if (t === "research-dark") document.documentElement.setAttribute("data-theme", "dark");
        if (t === "research-light") document.documentElement.setAttribute("data-theme", "light");
      }} catch (e) {{}}
    }})();
  </script>
  <link rel="stylesheet" href="../sd-kit/bci-sense-board.css" />
  <link rel="stylesheet" href="../sd-kit/house-kit/fonts.css" />
  <link rel="stylesheet" href="../kit/tokens.css" />
  <link rel="stylesheet" href="../sd-kit/kit-bridge-house.css" />
  <link rel="stylesheet" href="../sd-kit/house-kit/components.css" />
  <link rel="stylesheet" href="../sd-kit/house-kit/premium.css" />
  <link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css" />
  <link rel="stylesheet" href="../sd-kit/memos-index.css" />
  <script src="../sd-kit/sense-cmdk.js" defer></script>
  <script src="../sd-kit/sense-cloud.js" defer></script>
</head>
<body>
  <a class="hk-skip" href="#main">Skip to the page</a>
  <header class="hk-appbar sd-espresso-bar no-print">
    <a class="hk-appbar__brand" href="../index.html"><b>NeuroForge</b></a>
    <nav class="hk-appbar__nav" aria-label="Sections">
      <a href="../index.html">Home</a>
      <a href="../BCI_INTELLIGENCE_ATLAS.html">7-Layer Atlas</a>
      <a href="../BCI_KNOWLEDGE_GRAPH.html">Knowledge Graph</a>
      <a href="../decks/index.html">90 Decks <span class="hk-pill hk-label">Planning estimate</span></a>
    </nav>
    <div class="hk-appbar__end"></div><!-- sense-cloud.js puts the #sense-account-pill here -->
  </header>
  <main id="main" class="mi-wrap">
    <section class="mi-head" aria-labelledby="mi-h">
      <p class="hk-kicker"><span>NEUROFORGE DEAL ROOM</span><span>PRINT-READY 6-LAYER DOSSIERS <span class="hk-pill hk-label">Planning estimate</span></span></p>
      <h1 id="mi-h">38 Standalone <em>BCI Diligence Memos</em></h1>
      <p class="mi-lede">Every internal NeuroForge startup and real-world BCI peer packaged as a self-contained, print-to-PDF diligence brief covering playbook, patents, literature, clinical trials, FDA path, and CMS billing.</p>
    </section>
    {kinds_chart(startups)}
    <div class="mi-grid">
      <section class="hk-panel mi-list" aria-labelledby="mi-ours"><h2 id="mi-ours" class="hk-panel__title">Our 15 NeuroForge Startups</h2><ul>{''.join(links_ours)}</ul></section>
      <section class="hk-panel mi-list" aria-labelledby="mi-peers"><h2 id="mi-peers" class="hk-panel__title">23 Real-World BCI Peers</h2><ul>{''.join(links_peers)}</ul></section>
    </div>
  </main>
</body>
</html>
"""


def build_static_site(memos_only: bool = False) -> int:
    """memos_only=True re-renders the 38 memo pages only: no data sync, no memos/index.html, no manifest write
    (scripts/enhance_startup_pages.py re-hashes the memos into atlas_manifest.json at the end of the chain)."""
    src_dir = FACTORY_ROOT / "atlas_data"
    dst_data = FACTORY_ROOT / "docs" / "atlas_data"
    dst_memos = FACTORY_ROOT / "docs" / "memos"
    dst_data.mkdir(parents=True, exist_ok=True)
    dst_memos.mkdir(parents=True, exist_ok=True)

    if not memos_only:
        for fname in ATLAS_FILES:
            shutil.copyfile(src_dir / fname, dst_data / fname)

    startups = json.loads((src_dir / "startups.json").read_text(encoding="utf-8"))["startups"]
    links_ours, links_peers = [], []
    for s in startups:
        sid = s["id"]
        raw_html = render_memo_html(sid)
        assert raw_html is not None, f"Failed rendering memo for {sid}"
        static_html = (
            raw_html
            .replace('href="/sd-kit/', 'href="../sd-kit/')
            .replace("url('/sd-kit/", "url('../sd-kit/")
            .replace('href="/atlas"', 'href="../BCI_INTELLIGENCE_ATLAS.html"')
        )
        (dst_memos / f"{sid}.html").write_text(static_html, encoding="utf-8")
        item = memo_link(s)
        if s["cohort"] == "ours":
            links_ours.append(item)
        else:
            links_peers.append(item)

    if memos_only:
        print(f"[OK] Re-rendered {len(startups)} static memos in docs/memos/ (memos only)")
        return 0

    index_html = build_memos_index(startups, links_ours, links_peers)
    (dst_memos / "index.html").write_text(index_html, encoding="utf-8")

    # Compute deterministic SHA-256 provenance manifest across all 8 canonical JSONs + 38 static memos
    atlas_hashes = {}
    for fname in ATLAS_FILES:
        src_sha = hashlib.sha256((src_dir / fname).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        dst_sha = hashlib.sha256((dst_data / fname).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        assert src_sha == dst_sha, f"Static parity mismatch on {fname}"
        atlas_hashes[fname] = src_sha

    memo_hashes = {}
    for s in startups:
        sid = s["id"]
        memo_hashes[f"{sid}.html"] = hashlib.sha256((dst_memos / f"{sid}.html").read_bytes()).hexdigest()

    manifest = {
        "schema_version": "1.0.0",
        "generated_at": "2026-12-18",
        "parity_verified": True,
        "atlas_data_count": len(atlas_hashes),
        "static_memo_count": len(memo_hashes),
        "atlas_data_sha256": atlas_hashes,
        "static_memos_sha256": memo_hashes,
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (src_dir / "atlas_manifest.json").write_bytes(manifest_bytes)
    (dst_data / "atlas_manifest.json").write_bytes(manifest_bytes)
    print(
        f"[OK] Synced {len(ATLAS_FILES)} JSON files to docs/atlas_data/, generated {len(startups)} static memos in docs/memos/, "
        f"and wrote SHA-256 atlas_manifest.json"
    )
    return 0


def write_memos_index() -> int:
    """Rewrite docs/memos/index.html only (no data sync, no memo pages, no manifest)."""
    startups = json.loads((FACTORY_ROOT / "atlas_data" / "startups.json").read_text(encoding="utf-8"))["startups"]
    ours = [memo_link(s) for s in startups if s["cohort"] == "ours"]
    peers = [memo_link(s) for s in startups if s["cohort"] != "ours"]
    (FACTORY_ROOT / "docs" / "memos" / "index.html").write_text(build_memos_index(startups, ours, peers), encoding="utf-8")
    print(f"[OK] Wrote docs/memos/index.html ({len(ours)} ours, {len(peers)} peers)")
    return 0


if __name__ == "__main__":
    if "--index-only" in sys.argv[1:]:
        raise SystemExit(write_memos_index())
    raise SystemExit(build_static_site(memos_only="--memos-only" in sys.argv[1:]))
