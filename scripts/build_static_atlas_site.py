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
        item = f'<li><a href="{html.escape(sid)}.html"><strong>{html.escape(s["name"])}</strong></a> &mdash; {html.escape(s["modality_label"])}</li>'
        if s["cohort"] == "ours":
            links_ours.append(item)
        else:
            links_peers.append(item)

    if memos_only:
        print(f"[OK] Re-rendered {len(startups)} static memos in docs/memos/ (memos only)")
        return 0

    index_html = f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>38 BCI Diligence Memos · Sense.Silicon NeuroForge OS</title>
  <link rel="stylesheet" href="../sd-kit/tokens.css" />
  <link rel="stylesheet" href="../sd-kit/fonts.css" />
  <link rel="stylesheet" href="../sd-kit/signal-desk-ui.css" />
  <link rel="stylesheet" href="../sd-kit/bci-sense-board.css" />
  <script src="../sd-kit/sense-cmdk.js" defer></script>
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem("sd_theme");
        document.documentElement.setAttribute("data-theme", saved === "research-dark" ? "research-dark" : "research-light");
      }} catch (_) {{}}
    }})();
  </script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--page); color: var(--ink); font-family: var(--font-body); line-height: 1.55; overflow-x: clip; }}
    .m-top {{ position: sticky; top: 0; z-index: 40; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; padding: 8px 18px; font-family: var(--font-label); }}
    .m-top a {{ color: var(--peach); text-decoration: none; font-weight: 600; font-size: 13.5px; margin-right: 12px; display: inline-flex; align-items: center; }}
    .m-top a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1040px; margin: 0 auto; padding: 24px 18px 60px; display: flex; flex-direction: column; gap: 18px; }}
    .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }}
    .card {{ background: var(--paper); border: 1.5px solid var(--line); border-top: 3px solid var(--espresso); border-radius: var(--radius); padding: 18px 20px; }}
    .card h2 {{ margin: 0 0 10px; font-family: var(--font-display); font-size: 20px; }}
    .card ul {{ margin: 0; padding-left: 18px; display: grid; gap: 7px; font-size: 14.5px; }}
    .card a {{ color: var(--rust-dark); text-decoration: none; }}
    .card a:hover {{ text-decoration: underline; }}
    [data-theme="research-dark"] .card a {{ color: var(--peach); }}
    @media (max-width: 720px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <header class="m-top sd-espresso-bar no-print">
    <div>
      <a href="../index.html"><span class="sd-ico sm" style="-webkit-mask-image:url('../sd-kit/icons/cpu.svg');mask-image:url('../sd-kit/icons/cpu.svg');" aria-hidden="true"></span> Home</a>
      <a href="../BCI_INTELLIGENCE_ATLAS.html"><span class="sd-ico sm" style="-webkit-mask-image:url('../sd-kit/icons/compass.svg');mask-image:url('../sd-kit/icons/compass.svg');" aria-hidden="true"></span> 7-Layer Atlas</a>
      <a href="../BCI_KNOWLEDGE_GRAPH.html"><span class="sd-ico sm" style="-webkit-mask-image:url('../sd-kit/icons/flow.svg');mask-image:url('../sd-kit/icons/flow.svg');" aria-hidden="true"></span> Knowledge Graph</a>
      <a href="../decks/index.html"><span class="sd-ico sm" style="-webkit-mask-image:url('../sd-kit/icons/columns.svg');mask-image:url('../sd-kit/icons/columns.svg');" aria-hidden="true"></span> 19 Decks</a>
    </div>
  </header>
  <main class="wrap">
    <section class="sd-espresso-band" style="border-top:4px solid var(--rust);">
      <p class="sd-band-kicker"><span class="sd-ico sm" style="-webkit-mask-image:url('../sd-kit/icons/briefcase.svg');mask-image:url('../sd-kit/icons/briefcase.svg');" aria-hidden="true"></span> SENSE.SILICON DEAL ROOM · PRINT-READY 6-LAYER DOSSIERS</p>
      <h1 style="font-family:var(--font-display);margin:6px 0 8px;font-size:32px;color:var(--on-espresso);">38 Standalone BCI Diligence Memos</h1>
      <p style="margin:0;color:var(--on-espresso-muted);">Every internal NeuroForge startup and real-world BCI peer packaged as a self-contained, print-to-PDF diligence brief covering playbook, patents, literature, clinical trials, FDA path, and CMS billing.</p>
    </section>
    <div class="grid">
      <section class="card"><h2>Our 15 NeuroForge Startups</h2><ul>{''.join(links_ours)}</ul></section>
      <section class="card"><h2>23 Real-World BCI Peers</h2><ul>{''.join(links_peers)}</ul></section>
    </div>
  </main>
</body>
</html>
"""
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


if __name__ == "__main__":
    raise SystemExit(build_static_site(memos_only="--memos-only" in sys.argv[1:]))
