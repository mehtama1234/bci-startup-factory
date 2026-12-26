"""Build the Sense-to-Silicon House-Kit Interactive Global Ecosystem Web Hub (`docs/ecosystem/index.html`
+ 85 individual company HTML pages) AND the 158-Company Interactive Comparison Workbench
(`docs/BCI_HEAD_TO_HEAD_V2.html` + `docs/atlas_data/all_150_companies_compare.json`)."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"
ECO_OUT = DOCS / "ecosystem"

MODALITY_GROUPS = [
    ("Intracortical & Surface Implants", ["axoft", "ability-neurotech", "neurosoft-bioelectronics", "panaxium", "inner-cosmos", "neuroone-medical", "neuracle-medical", "neuroxess", "stairmed", "neucyber", "neuralink", "blackrock-neurotech", "paradromics", "synchron", "precision-neuroscience", "inbrain-neuroelectronics", "cortec", "motif-neurotech", "mintneuro"]),
    ("Ultrasound, Optical & Magnetic", ["merge-labs", "lotus-neuro", "sanmai", "cordance-medical", "navifus", "attune-neurosciences", "sonomind", "neuroharmonics", "gestala", "magnus-medical", "flow-neuroscience", "insightec", "carthera", "nudge", "forest-neurotech", "kernel", "brainsway", "neuronetics-neurostar"]),
    ("Clinical EEG, OPM-MEG & Ear Wearables", ["beacon-biosignals", "cerca-magnetics", "fieldline", "idun-technologies", "nextsense", "elemind", "zeto", "epitel", "uneeg-medical", "cognixion", "arctop", "naqi-logix", "mindportal", "ceribell", "emotiv", "neurable", "openbci"]),
    ("Research Wearables, EMG & Rehab", ["brainco", "g-tec", "bitbrain", "neurosity", "muse-interaxon", "prophetic", "cionic", "myomo"]),
    ("Bioelectronics, DBS, Vision & Commercial", ["saluda-medical", "cala-health", "rune-labs", "newronika", "amber-therapeutics", "neurolutions", "mindmaze", "cortigent", "phosphoenix", "bioinduction-picostim", "neuspera-medical", "galvani-bioelectronics", "neuropace", "onward-medical", "setpoint-medical", "science-corp", "cortical-labs", "inspire-medical", "nyxoah", "cvrx", "mainstay-medical", "neuros-medical", "iota-biosciences"]),
]


def _e(s: str) -> str:
    return html.escape(s, quote=True)


def _md_inline(s: str) -> str:
    esc = _e(s)
    esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    return esc


def _modality_for(slug: str) -> str:
    for gname, slugs in MODALITY_GROUPS:
        if slug in slugs:
            return gname
    return "Other Neurotech"


def _parse_eco_md(path: Path) -> Dict[str, Any]:
    txt = path.read_text(encoding="utf-8")
    m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
    raw_title = m_h1.group(1).strip() if m_h1 else path.stem
    name = raw_title.split("—")[0].strip()
    m_bet = re.search(r"\*\*Core Bet:\*\*\s*(.+)$", txt, re.M)
    bet = m_bet.group(1).strip() if m_bet else ""
    m_h1s = re.search(r"^##\s+1\.\s+(.+)$", txt, re.M)
    h1_aha = m_h1s.group(1).strip() if m_h1s else ""
    m_h2s = re.search(r"^##\s+2\.\s+(.+)$", txt, re.M)
    h2_aha = m_h2s.group(1).strip() if m_h2s else ""

    pairs: List[Tuple[str, str]] = []
    qas: List[str] = []
    sec1_m = re.search(r"^##\s+1\..*$", txt, re.M)
    sec2_m = re.search(r"^##\s+2\..*$", txt, re.M)
    if sec1_m:
        sec1 = txt[sec1_m.end(): sec2_m.start() if sec2_m else len(txt)]
        cur_p = ""
        for ln in sec1.splitlines():
            s = ln.strip()
            if s.startswith("- **Problem"):
                cur_p = _md_inline(s[2:].strip())
            elif s.startswith("- **Solution") and cur_p:
                pairs.append((cur_p, _md_inline(s[2:].strip())))
                cur_p = ""
    if sec2_m:
        for ln in txt[sec2_m.end():].splitlines():
            s = ln.strip()
            if s.startswith("- **Q"):
                qas.append(_md_inline(s[2:].strip()))
    return {
        "slug": path.stem,
        "name": name,
        "modality": _modality_for(path.stem),
        "core_bet": bet,
        "h1_aha": h1_aha,
        "h2_aha": h2_aha,
        "pairs": pairs,
        "qas": qas,
    }


def _build_modality_chart(counts: List[Tuple[str, int]]) -> str:
    W, H = 760, 230
    pad_l, pad_r, pad_t = 240, 64, 34
    plot_w = W - pad_l - pad_r
    mx = max(c for _, c in counts) or 1
    bars = []
    for i, (label, cnt) in enumerate(counts):
        y = pad_t + i * 36
        bw = (cnt / mx) * plot_w
        fill = "var(--rust)" if i == 2 else "var(--ink)"
        bars.append(
            f'<text x="{pad_l - 10}" y="{y + 15}" text-anchor="end" font-family="var(--font-ui)" font-size="12" font-weight="600" fill="var(--ink)">{_e(label)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="22" rx="3" fill="{fill}" />'
            f'<text x="{pad_l + bw + 8:.1f}" y="{y + 15}" font-family="var(--font-mono)" font-size="12" font-weight="700" fill="{fill}">{cnt}</text>'
        )
    return (
        f'<figure class="nf-chart-card" aria-label="External BCI startups by technology area">\n'
        f'  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Distribution of 85 mapped external BCI and neuromodulation companies across five technology areas">\n'
        f'    <text x="16" y="20" font-family="var(--font-mono)" font-size="11.5" letter-spacing="1.1" fill="var(--mute)">ACTIVE EXTERNAL BCI &amp; NEUROTECH COMPANIES BY TECHNOLOGY AREA (85 COMPANIES)</text>\n'
        f'    {"".join(bars)}\n'
        f'  </svg>\n'
        f'  <figcaption class="hk-figplate"><b class="hk-figplate__n">FIG. 1</b>'
        f'<span class="hk-figplate__t">All 85 external startups, benchmark peers, and commercial neuromodulation leaders mapped across five technology groups.</span>'
        f'<span class="hk-pill hk-label">Public record</span></figcaption>\n'
        f'</figure>'
    )


def build_ecosystem_hub() -> List[Dict[str, Any]]:
    ECO_OUT.mkdir(parents=True, exist_ok=True)
    eco_records: List[Dict[str, Any]] = []
    for mdf in sorted((CONTENT / "ecosystem").glob("*.md")):
        if mdf.name == "REGISTRY.md":
            continue
        rec = _parse_eco_md(mdf)
        eco_records.append(rec)
        pair_cards = "".join(
            f'<div class="card"><p style="margin:0 0 8px">{p}</p><p style="margin:0;color:var(--mute)">{s}</p></div>'
            for p, s in rec["pairs"]
        )
        qa_li = "".join(
            f'<li style="background:var(--card);border:1px solid var(--line);border-left:4px solid var(--rust);border-radius:8px;padding:13px 15px">{q}</li>'
            for q in rec["qas"]
        )
        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(rec['name'])} — Global BCI Ecosystem Profile</title>
<meta name="description" content="{_e(rec['core_bet'][:200])}">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<style>
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:var(--font-read); line-height:1.6; }}
  header.bar {{ background:var(--bar); color:var(--on-bar); padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header.bar a {{ color:var(--on-bar); text-decoration:none; font-family:var(--font-ui); font-size:13.5px; padding:8px 12px; border:1px solid var(--bar-line); border-radius:var(--r); min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:940px; margin:0 auto; padding:28px 18px 64px; }}
  .kicker {{ font-family:var(--font-mono); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--rust); font-weight:700; }}
  h1,h2 {{ font-family:var(--font-display); color:var(--espresso); }}
  h1 {{ font-size:clamp(28px,4vw,40px); margin:8px 0 12px; line-height:1.15; }}
  h2 {{ font-size:22px; margin:28px 0 12px; border-bottom:1px solid var(--line); padding-bottom:6px; }}
  .bet {{ background:var(--sand); border:1px solid var(--line); border-radius:8px; padding:14px 16px; font-size:16px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; font-size:15px; }}
  @media print {{ header.bar {{ display:none!important; }} body {{ background:#fff; }} }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>{_e(rec['name'])}</strong> &middot; {_e(rec['modality'])}</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px">
    <a href="index.html">All 85 External Companies</a>
    <a href="../BCI_HEAD_TO_HEAD_V2.html">Compare Any 2 Companies</a>
    <a href="../index.html">Home</a>
  </nav>
</header>
<main data-ssot="content/ecosystem/{_e(rec['slug'])}.md">
  <div class="kicker">GLOBAL ECOSYSTEM &middot; {_e(rec['modality'])}</div>
  <h1>{_e(rec['name'])}</h1>
  <p class="bet"><strong>Core bet:</strong> {_md_inline(rec['core_bet'])}</p>
  <h2>1. {_e(rec['h1_aha'])}</h2>
  <div class="grid">{pair_cards}</div>
  <h2>2. {_e(rec['h2_aha'])}</h2>
  <ul style="list-style:none;padding:0;margin:0;display:grid;gap:10px">{qa_li}</ul>
</main>
</body>
</html>
"""
        (ECO_OUT / f"{rec['slug']}.html").write_text(page_html, encoding="utf-8")

    # Build modality counts for FIG. 1
    counts = [(gname, sum(1 for r in eco_records if r["modality"] == gname)) for gname, _ in MODALITY_GROUPS]
    chart_svg = _build_modality_chart(counts)

    all_cards = [
        {"slug": r["slug"], "name": r["name"], "modality": r["modality"], "core_bet": r["core_bet"], "url": f"{r['slug']}.html"}
        for r in eco_records
    ]

    cards_html = "".join(
        f'<article class="eco-card" data-mod="{_e(c["modality"])}" data-search="{_e((c["name"] + " " + c["modality"] + " " + c["core_bet"]).lower())}">'
        f'<div class="kicker">{_e(c["modality"])}</div>'
        f'<h3><a href="{_e(c["url"])}">{_e(c["name"])}</a></h3>'
        f'<p>{_e(c["core_bet"][:170])}</p>'
        f'<a class="go" href="{_e(c["url"])}">Read Lean analysis &rarr;</a>'
        f'</article>'
        for c in all_cards
    )
    mod_buttons = f'<button type="button" class="pill is-on" data-filter="ALL">All ({len(all_cards)})</button>' + "".join(
        f'<button type="button" class="pill" data-filter="{_e(m)}">{_e(m)}</button>'
        for m in [g for g, _ in MODALITY_GROUPS]
    )

    idx_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Global BCI &amp; Neurotech Directory (85 External Companies)</title>
<meta name="description" content="Interactive directory of 85 active external brain-computer interface and neuromodulation companies across five technology areas with plain-word Lean Startup analyses.">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<style>
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:var(--font-read); line-height:1.55; }}
  header.bar {{ background:var(--bar); color:var(--on-bar); padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header.bar a {{ color:var(--on-bar); text-decoration:none; font-family:var(--font-ui); font-size:13.5px; padding:8px 12px; border:1px solid var(--bar-line); border-radius:var(--r); min-height:44px; display:inline-flex; align-items:center; }}
  main {{ max-width:1120px; margin:0 auto; padding:28px 18px 64px; }}
  h1 {{ font-family:var(--font-display); color:var(--espresso); font-size:clamp(28px,4vw,40px); margin:6px 0 10px; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:8px; margin:16px 0 20px; }}
  .controls input {{ flex:1 1 260px; min-height:44px; padding:8px 12px; border:1px solid var(--line-strong); border-radius:6px; background:var(--card); color:var(--ink); font-family:var(--font-ui); font-size:15px; }}
  .pill {{ min-height:44px; padding:6px 14px; border:1px solid var(--line-strong); border-radius:999px; background:var(--card); color:var(--ink); font-family:var(--font-ui); font-size:13px; font-weight:600; cursor:pointer; }}
  .pill.is-on {{ background:var(--espresso); color:var(--on-dark); border-color:var(--espresso); }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:14px; }}
  .eco-card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px; display:flex; flex-direction:column; gap:8px; }}
  .eco-card h3 {{ margin:0; font-family:var(--font-display); font-size:19px; }}
  .eco-card h3 a {{ color:var(--espresso); text-decoration:none; }}
  .eco-card p {{ margin:0; font-size:14.5px; color:var(--mute); flex:1; }}
  .eco-card .go {{ font-family:var(--font-ui); font-size:13.5px; font-weight:700; color:var(--rust); text-decoration:none; }}
  .kicker {{ font-family:var(--font-mono); font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--rust); font-weight:700; }}
  .nf-chart-card {{ background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:18px 20px; margin:18px 0 24px; box-shadow:var(--shadow-sheet); }}
  .nf-chart-card svg {{ width:100%; height:auto; display:block; }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>NeuroForge</strong> &middot; Global BCI Directory (85 External Companies)</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px">
    <a href="../research/affinity-diagram-and-fortune500-earnings-2026.html">Affinity &amp; Fortune-500 Report</a>
    <a href="../BCI_HEAD_TO_HEAD_V2.html">Compare Any 2 of 158</a>
    <a href="../research/academic-conferences-and-nature-2026.html">Nature &amp; Conferences Report</a>
    <a href="../index.html">Home</a>
  </nav>
</header>
<main>
  <div class="kicker">GLOBAL LANDSCAPE · VC, CVC &amp; COMMERCIAL DIRECTORY</div>
  <h1>Eighty-Five Active Brain-Computer Interface and Neuromodulation Companies Worldwide</h1>
  <p style="font-size:17px;color:var(--mute);margin:0 0 14px">Filter by technology area or search by company, clinical target, or investor. Every profile includes plain-word problem-solution pairs and honest Lean Startup Q&amp;As.</p>
  {chart_svg}
  <div class="controls">
    <input id="ecoSearch" type="search" placeholder="Search company, modality, VC/CVC, or clinical target..." aria-label="Search external BCI startups">
  </div>
  <div class="controls" id="ecoPills">{mod_buttons}</div>
  <div class="grid" id="ecoGrid">{cards_html}</div>
</main>
<script>
(function(){{
  var q = document.getElementById('ecoSearch');
  var pills = Array.from(document.querySelectorAll('#ecoPills .pill'));
  var cards = Array.from(document.querySelectorAll('#ecoGrid .eco-card'));
  var activeMod = 'ALL';
  function apply() {{
    var term = (q.value || '').trim().toLowerCase();
    cards.forEach(function(c) {{
      var okMod = activeMod === 'ALL' || c.getAttribute('data-mod') === activeMod;
      var okQ = !term || c.getAttribute('data-search').indexOf(term) !== -1;
      c.style.display = (okMod && okQ) ? '' : 'none';
    }});
  }}
  q.addEventListener('input', apply);
  pills.forEach(function(b) {{
    b.addEventListener('click', function() {{
      pills.forEach(function(x){{ x.classList.remove('is-on'); }});
      b.classList.add('is-on');
      activeMod = b.getAttribute('data-filter');
      apply();
    }});
  }});
}})();
</script>
</body>
</html>
"""
    (ECO_OUT / "index.html").write_text(idx_html, encoding="utf-8")
    return eco_records


def build_150_company_comparator(eco_records: List[Dict[str, Any]]) -> int:
    rows: List[Dict[str, Any]] = []
    # 1. All built startups (15 hardware + 58 software = 73)
    hw_set = {p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file()}
    for mdf in sorted((CONTENT / "startups").glob("*.md")):
        slug = mdf.stem
        txt = mdf.read_text(encoding="utf-8")
        m_h1 = re.search(r"^#\s+(.+)$", txt, re.M)
        name = m_h1.group(1).strip() if m_h1 else slug
        m_sum = re.search(r"\*\*Summary:\*\*\s*(.+)$", txt, re.M)
        summary = m_sum.group(1).strip() if m_sum else ""
        m_aha = re.search(r"^##\s+1\.\s+(.+)$", txt, re.M)
        aha = m_aha.group(1).strip() if m_aha else ""
        kind = "Built Hardware Studio" if slug in hw_set else "Built Software Product"
        landing = f"/apps/{slug}/landing" if slug in hw_set else f"/products/{slug}/landing"
        rows.append({
            "id": f"built:{slug}",
            "name": name,
            "group": kind,
            "summary": summary,
            "insight": aha,
            "links": {"Landing": landing, "Lean Brief": f"lean/{slug}.html", "White Paper": f"papers/{slug}.html", "Deck": f"decks/{slug}.html"},
        })

    # 2. All 85 external companies (including the 23 core peers + 8 commercial benchmarks, linking Peer Decks where available)
    peer_slugs = {pf.stem for pf in (CONTENT / "peers").glob("*.md")}
    for rec in eco_records:
        links = {"Lean Analysis": f"ecosystem/{rec['slug']}.html"}
        if rec["slug"] in peer_slugs:
            links["Peer Deck"] = f"decks/{rec['slug']}.html"
        rows.append({
            "id": f"eco:{rec['slug']}",
            "name": rec["name"],
            "group": f"External · {rec['modality']}",
            "summary": rec["core_bet"],
            "insight": rec["h1_aha"],
            "links": links,
        })

    (DOCS / "atlas_data" / "all_150_companies_compare.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    options_html = "".join(f'<option value="{_e(r["id"])}">{_e(r["name"])} ({_e(r["group"])})</option>' for r in rows)
    data_json = json.dumps(rows).replace("</", "<\\/")

    cmp_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Head-to-Head BCI Company Comparator ({len(rows)} Startups &amp; Peers)</title>
<meta name="description" content="Compare any two of {len(rows)} built and external brain-computer interface companies side by side and print a one-click PDF diligence sheet.">
<link rel="stylesheet" href="sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="sd-kit/house-kit/components.css">
<link rel="stylesheet" href="sd-kit/house-kit/premium.css">
<style>
  body {{ margin:0; background:var(--paper); color:var(--ink); font-family:var(--font-read); line-height:1.58; }}
  header.bar {{ background:var(--bar); color:var(--on-bar); padding:14px 20px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; }}
  header.bar a, header.bar button {{ color:var(--on-bar); background:transparent; text-decoration:none; font-family:var(--font-ui); font-size:13.5px; padding:8px 12px; border:1px solid var(--bar-line); border-radius:var(--r); min-height:44px; display:inline-flex; align-items:center; cursor:pointer; }}
  main {{ max-width:1100px; margin:0 auto; padding:28px 18px 64px; }}
  h1 {{ font-family:var(--font-display); color:var(--espresso); font-size:clamp(28px,4vw,40px); margin:6px 0 10px; }}
  .pickers {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:14px; margin:18px 0 22px; }}
  .pickers label {{ display:flex; flex-direction:column; gap:6px; font-family:var(--font-ui); font-size:13.5px; font-weight:700; color:var(--espresso); }}
  .pickers select {{ min-height:44px; padding:8px 12px; border:1px solid var(--line-strong); border-radius:6px; background:var(--card); color:var(--ink); font-family:var(--font-ui); font-size:14.5px; }}
  .cmp-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }}
  .cmp-card {{ background:var(--card); border:1px solid var(--line); border-top:4px solid var(--espresso); border-radius:10px; padding:20px; box-shadow:var(--shadow-sheet); }}
  .cmp-card.is-b {{ border-top-color:var(--rust); }}
  .cmp-card h2 {{ margin:6px 0 10px; font-family:var(--font-display); font-size:24px; color:var(--espresso); }}
  .kicker {{ font-family:var(--font-mono); font-size:11.5px; text-transform:uppercase; letter-spacing:.07em; color:var(--rust); font-weight:700; }}
  .box {{ background:var(--paper); border:1px solid var(--line); border-radius:8px; padding:12px 14px; margin:12px 0; font-size:15px; }}
  .links {{ display:flex; flex-wrap:wrap; gap:10px; margin-top:14px; font-family:var(--font-ui); font-size:13.5px; }}
  .links a {{ color:var(--rust); font-weight:700; text-decoration:underline; }}
  @media print {{ header.bar, .pickers {{ display:none!important; }} body {{ background:#fff; }} }}
</style>
</head>
<body>
<header class="bar">
  <div><strong>NeuroForge</strong> &middot; Head-to-Head Comparator ({len(rows)} Companies)</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px">
    <button type="button" id="btnExportCsv">Download Comparison CSV</button>
    <button type="button" id="btnSaveCmp">Save to Team Workspace</button>
    <button type="button" onclick="window.print()">Print / Save PDF Diligence Sheet</button>
    <a href="ecosystem/index.html">85 External Companies</a>
    <a href="BCI_NORTH_STAR_COMMAND_CENTER.html">Command Center</a>
    <a href="index.html">Home</a>
  </nav>
</header>
<main>
  <div class="kicker">SIDE-BY-SIDE DILIGENCE WORKBENCH · {len(rows)} COMPANIES</div>
  <h1>Compare Any Two Brain-Device Startups or Peers Side by Side</h1>
  <p style="font-size:17px;color:var(--mute);margin:0">Pick any two companies across our built studios, software verifiers, and external ecosystem startups to compare their core bet, key physical insight, and diligence links.</p>
  <div class="pickers">
    <label>Company A <select id="pickA">{options_html}</select></label>
    <label>Company B <select id="pickB">{options_html}</select></label>
  </div>
  <div class="cmp-grid">
    <article class="cmp-card" id="cardA"></article>
    <article class="cmp-card is-b" id="cardB"></article>
  </div>
  <p id="cmpMsg" aria-live="polite" style="font-family:var(--font-ui);font-size:13.5px;color:var(--rust);font-weight:600;margin-top:12px"></p>
</main>
<script>
(function(){{
  var DATA = {data_json};
  var byId = {{}};
  DATA.forEach(function(r){{ byId[r.id] = r; }});
  var selA = document.getElementById('pickA');
  var selB = document.getElementById('pickB');
  if (DATA.length > 1) selB.selectedIndex = Math.min(DATA.length - 1, 75);
  function render(el, r) {{
    if (!r) return;
    var links = Object.keys(r.links || {{}}).map(function(k){{
      return '<a href="' + r.links[k] + '">' + k + '</a>';
    }}).join('');
    el.innerHTML =
      '<div class="kicker">' + r.group + '</div>' +
      '<h2>' + r.name + '</h2>' +
      '<div class="box"><strong>Core bet:</strong> ' + (r.summary || '—') + '</div>' +
      '<div class="box"><strong>Key physical or clinical insight:</strong> ' + (r.insight || '—') + '</div>' +
      '<div class="links">' + links + '</div>';
  }}
  function sync() {{
    render(document.getElementById('cardA'), byId[selA.value]);
    render(document.getElementById('cardB'), byId[selB.value]);
  }}
  selA.addEventListener('change', sync);
  selB.addEventListener('change', sync);
  document.getElementById('btnExportCsv').addEventListener('click', function() {{
    var a = byId[selA.value], b = byId[selB.value];
    if (!a || !b) return;
    function q(s) {{ return '"' + String(s || '').replace(/"/g, '""') + '"'; }}
    var csv = 'Field,Company A,Company B\\n'
      + 'Name,' + q(a.name) + ',' + q(b.name) + '\\n'
      + 'Group,' + q(a.group) + ',' + q(b.group) + '\\n'
      + 'Core Bet,' + q(a.summary) + ',' + q(b.summary) + '\\n'
      + 'Key Insight,' + q(a.insight) + ',' + q(b.insight) + '\\n';
    var blob = new Blob([csv], {{type: 'text/csv;charset=utf-8'}});
    var u = URL.createObjectURL(blob);
    var el = document.createElement('a'); el.href = u; el.download = 'neuroforge-head-to-head.csv';
    document.body.appendChild(el); el.click(); el.remove();
    setTimeout(function() {{ URL.revokeObjectURL(u); }}, 1000);
  }});
  document.getElementById('btnSaveCmp').addEventListener('click', async function() {{
    var a = byId[selA.value], b = byId[selB.value];
    var msg = document.getElementById('cmpMsg');
    if (!a || !b) return;
    try {{
      var r = await fetch('/api/v1/runs', {{
        method: 'POST', headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{tool_id: 'head-to-head', title: a.name + ' vs ' + b.name, verdict: 'COMPARED', payload: {{company_a: a.id, company_b: b.id}}, is_public: false}})
      }});
      msg.textContent = r.ok ? 'Comparison saved privately to Team Workspace.' : 'Run via gateway.py and sign in to save privately.';
    }} catch (e) {{
      msg.textContent = 'Run via gateway.py and sign in to save privately.';
    }}
  }});
  sync();
}})();
</script>
</body>
</html>
"""
    (DOCS / "BCI_HEAD_TO_HEAD_V2.html").write_text(cmp_html, encoding="utf-8")
    return len(rows)


def main() -> None:
    eco_records = build_ecosystem_hub()
    total_cmp = build_150_company_comparator(eco_records)
    print(json.dumps({"status": "OK", "ecosystem_html_pages": len(eco_records), "comparator_companies": total_cmp}, indent=2))


if __name__ == "__main__":
    main()
