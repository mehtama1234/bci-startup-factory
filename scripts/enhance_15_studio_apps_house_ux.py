"""Upgrade all 15 Hardware Studio Apps (apps/<id>/app.html) with Claude's House-Style UX:
1. Removes the old self-referential 'New to Brain Devices? Plain-English Glossary' banner.
2. Injects a House-Style `.hk-where` breadcrumb & step bar + 4-tile House Counts Row (with the
   signature diagonal-hatched 'Human Trials: None' tile) + direct links to the startup's
   House Landing Page, 8-Slide Deal Deck, and 6-Layer Diligence Memo.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "apps"
STARTUPS_JSON = ROOT / "docs" / "atlas_data" / "startups.json"

HOUSE_CSS = """
    /* House-Style Step Strip & Counts Row */
    .hk-where{display:flex;align-items:center;flex-wrap:wrap;gap:8px 16px;min-height:48px;padding:6px 20px;border-bottom:1px solid var(--line);background:var(--page);font-family:system-ui,-apple-system,sans-serif;font-size:13.5px}
    .hk-where__k{font-family:ui-monospace,monospace;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
    .hk-where__links{display:flex;gap:12px;flex-wrap:wrap;margin-left:auto}
    .hk-where__links a{color:var(--rust-dark);text-decoration:underline;text-underline-offset:3px;font-weight:600;font-size:13px}
    .hk-counts{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:1px;margin:0 0 18px;background:var(--line);border:1px solid var(--line);border-radius:8px;overflow:hidden}
    .hk-counts>div{padding:14px 16px;background:var(--paper)}
    .hk-counts dt{font-family:ui-monospace,monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
    .hk-counts dd{margin:4px 0 0}
    .hk-counts b{display:block;font-family:Fraunces,Georgia,serif;font-size:24px;font-weight:400;line-height:1.15;color:var(--ink)}
    .hk-counts dd span{font-family:system-ui,-apple-system,sans-serif;font-size:12.5px;color:var(--muted)}
    .hk-counts>div[data-state=notrun]{background:repeating-linear-gradient(135deg,transparent 0 6px,rgba(125,114,104,.22) 6px 7.25px),var(--paper)}
    .hk-counts>div[data-state=notrun] b{font-style:italic;color:var(--muted)}
    .hk-pm-panel{background:var(--paper);border:1px solid var(--line);border-top:3px solid var(--ink);border-radius:8px;padding:18px 20px;margin-top:18px}
    .hk-pm-rows{list-style:none;margin:10px 0 0;padding:0;border-top:1px solid var(--line)}
    .hk-pm-rows li{display:grid;grid-template-columns:28px 1fr;gap:10px;padding:10px 0;border-bottom:1px dashed var(--line);font-family:system-ui,-apple-system,sans-serif;font-size:14px}
    .hk-pm-rows li:last-child{border-bottom:0}
    .hk-disc{width:26px;height:26px;border-radius:50%;background:var(--ink);color:var(--page);display:inline-flex;align-items:center;justify-content:center;font:600 12px/1 ui-monospace,monospace}
"""


def esc(v: object) -> str:
    return html.escape(str(v or ""), quote=True)


def upgrade_app(s: dict) -> bool:
    sid = s["id"]
    p = APPS_DIR / sid / "app.html"
    if not p.is_file():
        return False
    txt = p.read_text(encoding="utf-8")

    # 1. Remove old noisy plain-English meta-banner
    txt = re.sub(r"<!-- SD_PLAIN_GUIDE_START -->.*?<!-- SD_PLAIN_GUIDE_END -->\s*", "", txt, flags=re.DOTALL)

    # 2. Inject House CSS once
    if ".hk-pm-panel{" not in txt and "</style>" in txt:
        txt = txt.replace("</style>", HOUSE_CSS + "\n  </style>", 1)

    # 3. Inject House-Style breadcrumb bar + 4-tile counts row once
    if "<!-- HK_HOUSE_STRIP -->" not in txt and '<main class="wrap">' in txt:
        co = s.get("coordinates_2x2") or {}
        inv = co.get("invasiveness_0_to_100", 50)
        bw = co.get("signal_bandwidth_0_to_100", 50)
        mod = s.get("modality_label", "BCI System")
        path_lbl = s.get("regulatory_pathway", "Pre-clinical Model")
        strip = f"""<!-- HK_HOUSE_STRIP -->
  <nav class="hk-where no-print" aria-label="Startup navigation">
    <span class="hk-where__k">You are at</span>
    <strong>{esc(s["name"])} · Live Workbench</strong>
    <div class="hk-where__links">
      <a href="/docs/startups/{esc(sid)}.html">Overview Page</a>
      <a href="/docs/decks/{esc(sid)}.html">8-Slide Deck</a>
      <a href="/docs/memos/{esc(sid)}.html">Diligence Memo</a>
      <a href="/fleet">All 60 Products</a>
    </div>
  </nav>
  <main class="wrap">
    <dl class="hk-counts" aria-label="{esc(s["name"])} key profile">
      <div><dt>Approach</dt><dd><b>{esc(mod)}</b><span>{esc(path_lbl)}</span></dd></div>
      <div><dt>Surgical depth</dt><dd><b>{esc(inv)} / 100</b><span>higher means deeper inside skull</span></dd></div>
      <div><dt>Signal sharpness</dt><dd><b>{esc(bw)} / 100</b><span>estimated recording clarity</span></dd></div>
      <div data-state="notrun"><dt>Tests in people</dt><dd><b>None</b><span>in-silico studio model; not FDA-cleared</span></dd></div>
    </dl>"""
        txt = txt.replace('<main class="wrap">', strip, 1)

    # 4. Inject PM & Clinical Readiness Panel (Target Buyer, Revenue, Distribution, SVG 3-Stage Maturity Bar & Copy PM Brief)
    if "<!-- HK_PM_READINESS -->" not in txt and "</main>" in txt:
        pb = s.get("playbook") or {}
        buyer = pb.get("target_buyer", "Academic medical centers and clinical trial sponsors")
        money = pb.get("monetization", "Illustrative hardware kit + clinical software subscription")
        chans = "; ".join(pb.get("distribution_channels") or ["Major neurosurgery centers", "Specialty clinical networks"])
        pm_block = f"""
    <!-- HK_PM_READINESS -->
    <section class="hk-pm-panel" aria-label="Product Management and Clinical Readiness">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
        <h3 style="margin:0;font-family:Fraunces,Georgia,serif;font-size:20px;">Product Management &amp; Clinical Readiness Ledger</h3>
        <button type="button" class="sd-btn no-print" id="hkCopyPmBtn">Copy PM Brief (.md)</button>
      </div>
      <svg viewBox="0 0 720 64" role="img" aria-label="Three-stage maturity bar: Stage 1 in-silico model complete, Stage 2 bench and animal not run, Stage 3 human trial not run" style="width:100%;height:auto;margin:12px 0 4px;display:block;">
        <defs><pattern id="pm-h" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="5" stroke="#7d7268" stroke-width="1.2"/></pattern></defs>
        <rect x="0" y="18" width="232" height="32" rx="4" fill="#2b2622"/><text x="12" y="38" font-family="ui-monospace,monospace" font-size="11" fill="#fbf7f0">1. IN-SILICO MODEL (BUILT)</text>
        <rect x="242" y="18" width="232" height="32" rx="4" fill="url(#pm-h)" stroke="#8f7d69" stroke-dasharray="4 3"/><text x="254" y="38" font-family="ui-monospace,monospace" font-size="11" fill="#2b2622">2. BENCH / ANIMAL (NOT RUN)</text>
        <rect x="484" y="18" width="236" height="32" rx="4" fill="url(#pm-h)" stroke="#8f7d69" stroke-dasharray="4 3"/><text x="496" y="38" font-family="ui-monospace,monospace" font-size="11" fill="#2b2622">3. HUMAN TRIAL / FDA (NOT RUN)</text>
      </svg>
      <ol class="hk-pm-rows">
        <li><span class="hk-disc">1</span><div><strong>Target Buyer:</strong> {esc(buyer)}</div></li>
        <li><span class="hk-disc">2</span><div><strong>Illustrative Revenue Model:</strong> {esc(money)}</div></li>
        <li><span class="hk-disc">3</span><div><strong>Distribution Channels:</strong> {esc(chans)}</div></li>
      </ol>
    </section>
    <script>
      (function(){{
        var b = document.getElementById("hkCopyPmBtn");
        if (!b) return;
        b.addEventListener("click", function(){{
          var md = "# {esc(s['name'])} — PM & Clinical Readiness Brief\\n\\n- Buyer: {esc(buyer)}\\n- Model: {esc(money)}\\n- Channels: {esc(chans)}\\n- Status: In-silico engineering model only (not tested in humans, not FDA-cleared).\\n";
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(md).catch(function(){{}});
          b.textContent = "Copied PM Brief!";
          setTimeout(function(){{ b.textContent = "Copy PM Brief (.md)"; }}, 1800);
        }});
      }})();
    </script>
  </main>"""
        txt = txt.replace("</main>", pm_block, 1)

    p.write_text(txt, encoding="utf-8")
    return True


def main() -> None:
    data = json.loads(STARTUPS_JSON.read_text(encoding="utf-8"))
    ours = [s for s in data["startups"] if s.get("cohort") == "ours"]
    n = sum(1 for s in ours if upgrade_app(s))
    print(f"Upgraded {n} / {len(ours)} hardware studio apps with House-Style UX strip & counts row.")


if __name__ == "__main__":
    main()
