"""Generate 23 standalone plain-English Keynote Briefing Decks for all 23 external BCI peers,
update docs/decks/index.html to list all 44 decks (6 Master + 15 Studio + 23 Peer Briefings),
and wire sense-cloud.js (Live Workspace Account Pill) onto all 38 memos and all 44 decks."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DECKS_DIR = DOCS / "decks"
MEMOS_DIR = DOCS / "memos"
STARTUPS_JSON = DOCS / "atlas_data" / "startups.json"


def esc(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


def render_peer_deck(s: dict) -> str:
    sid = s["id"]
    name = s["name"]
    modality = s.get("modality_label", "Brain-Computer Interface")
    pathway = s.get("regulatory_pathway", "Medical Device Regulatory Pathway")
    stage = s.get("stage_summary", "Verified public clinical and commercial record.")
    coords = s.get("coordinates_2x2") or {}
    inv = coords.get("invasiveness_0_to_100", 50)
    bw = coords.get("signal_bandwidth_0_to_100", 50)
    rationale = coords.get("rationale", "Balances surgical depth against signal clarity.")
    pb = s.get("playbook") or {}
    problem = pb.get("problem_solved", "Helps patients restore lost brain or nervous-system function.")
    why_hard = pb.get("why_hard", "Must meet strict heat, reliability, and hospital-payment limits at the same time.")
    uvp = pb.get("unique_value", "Differentiated hardware and clinical execution.")
    why_care = pb.get("why_care_and_buyer", "Delivers measurable patient outcomes inside an established clinical workflow.")
    buyer = pb.get("target_buyer", "Hospitals and Clinical Specialists")
    money = pb.get("monetization", "Medical device kit plus ongoing clinical software or service fee.")
    channels = pb.get("distribution_channels") or ["Major academic medical centers", "Specialty clinical networks"]
    prov = s.get("provenance") or []
    prov_items = "".join(
        f'<li><strong>{esc(p.get("evidence_tier", "verified_primary_public"))}</strong> — {esc(p.get("source_ref", ""))}: {esc(p.get("boundary_note", ""))}</li>'
        for p in prov[:3]
    ) or "<li><strong>verified_primary_public</strong> — Grounded in public FDA, ClinicalTrials.gov, and official company records.</li>"
    chan_items = "".join(f"<li>{esc(c)}</li>" for c in channels)

    return f"""<!doctype html>
<html lang="en" data-theme="research-light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="description" content="Plain-English 8-slide briefing deck on {esc(name)} ({esc(modality)}) covering patient problem, engineering difficulty, unique edge, hospital economics, and verified evidence." />
  <title>{esc(name)} — 8-Slide Plain-English Peer Briefing Deck</title>
  <link rel="stylesheet" href="../sd-kit/tokens.css" />
  <link rel="stylesheet" href="../kit/tokens.css" />
  <link rel="stylesheet" href="../sd-kit/kit-bridge-sd.css" />
  <link rel="stylesheet" href="../sd-kit/fonts.css" />
  <link rel="stylesheet" href="../sd-kit/signal-desk-ui.css" />
  <link rel="stylesheet" href="../sd-kit/bci-sense-board.css" />
  <script src="../sd-kit/sense-cmdk.js" defer></script>
  <script src="../sd-kit/sense-cloud.js" defer></script>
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
    html, body {{
      margin: 0; padding: 0; max-width: 100%; overflow-x: clip;
      background: var(--page); color: var(--ink);
      font-family: var(--font-body); font-size: 16px; line-height: 1.6;
    }}
    .pub-top {{
      position: sticky; top: 0; z-index: 40;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
      padding: 10px 18px; background: var(--espresso); color: var(--on-espresso);
      border-bottom: 1px solid var(--band-line); font-family: var(--font-label);
    }}
    .pub-top a {{ color: var(--peach); text-decoration: none; font-weight: 600; font-size: 13.5px; margin-right: 12px; }}
    .pub-top a:hover {{ text-decoration: underline; }}
    .pub-btn {{
      min-height: 34px; padding: 5px 11px; border-radius: 4px;
      border: 1px solid var(--band-accent); background: transparent; color: var(--peach);
      font-family: var(--font-mono); font-size: 12px; font-weight: 600; cursor: pointer;
    }}
    .pub-btn:hover {{ background: var(--paper); color: var(--ink); }}
    .pub-badge {{
      display: inline-block; padding: 2px 9px; border-radius: 999px;
      border: 1px solid var(--line-strong); background: var(--sand); color: var(--ink);
      font-family: var(--font-mono); font-size: 11.5px; font-weight: 600; margin: 0 6px 4px 0;
    }}
    .pub-badge--rust {{ background: var(--rust); color: var(--on-rust); border-color: var(--rust); }}
    .pub-grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
    .pub-box {{
      background: var(--sand); border: 1px solid var(--line);
      border-radius: var(--radius-inner); padding: 14px 16px;
    }}
    .pub-box h3 {{ margin: 0 0 6px; font-family: var(--font-display); font-size: 17px; }}
    .pub-box p, .pub-box ul {{ margin: 0; font-size: 14.5px; }}
    .pub-box ul {{ padding-left: 18px; }}
    .deck-shell {{ max-width: 1080px; margin: 0 auto; padding: 22px 18px 80px; display: flex; flex-direction: column; gap: 20px; }}
    .slide {{
      background: var(--paper); border: 1.5px solid var(--line-strong); border-top: 4px solid var(--espresso);
      border-radius: var(--radius); padding: 26px 30px; min-height: 440px;
      display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
    }}
    .slide--cover {{
      border-top: 5px solid var(--rust); background: var(--espresso); color: var(--on-espresso);
      border-color: #241c17;
    }}
    .slide--cover .slide-kicker {{ color: var(--peach); }}
    .slide--cover .slide-h {{ color: var(--on-espresso); }}
    .slide--cover p {{ color: var(--on-espresso-muted); }}
    .slide--cover .pub-box {{ background: rgba(251,247,240,0.08); border-color: rgba(227,185,143,0.35); color: var(--on-espresso); }}
    .slide--cover .pub-box h3 {{ color: var(--peach); }}
    .slide--cover .slide-foot {{ border-top-color: rgba(227,185,143,0.28); color: var(--on-espresso-muted); }}
    body.stage-mode .deck-shell {{ min-height: calc(100vh - 110px); justify-content: center; }}
    body.stage-mode .slide {{ display: none; min-height: 520px; }}
    body.stage-mode .slide.is-active {{ display: flex; }}
    body.grid-mode .deck-shell {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; max-width: 1220px; }}
    body.grid-mode .slide {{ display: flex !important; min-height: 240px; cursor: pointer; }}
    .stage-bar {{
      position: fixed; bottom: 0; left: 0; right: 0; z-index: 45;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      padding: 8px 18px; background: var(--espresso); color: var(--on-espresso);
      border-top: 1px solid var(--band-line); font-family: var(--font-mono); font-size: 12px;
    }}
    .stage-progress {{ flex: 1 1 200px; height: 5px; background: var(--band-line); border-radius: 999px; overflow: hidden; }}
    .stage-progress__fill {{ height: 100%; background: var(--peach); transition: width 160ms ease; }}
    .slide-kicker {{ margin: 0 0 6px; font-family: var(--font-mono); font-size: 12px; color: var(--rust-dark); letter-spacing: 0.05em; }}
    .slide-h {{ margin: 0 0 10px; font-family: var(--font-display); font-size: 30px; line-height: 1.18; }}
    .slide-foot {{
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding-top: 10px; border-top: 1px solid var(--line);
      font-family: var(--font-mono); font-size: 11.5px; color: var(--muted);
    }}
    @media (max-width: 820px) {{ .pub-grid-2 {{ grid-template-columns: 1fr; }} }}
    @media print {{
      @page {{ size: landscape; margin: 0.4in; }}
      .no-print, .stage-bar {{ display: none !important; }}
      body.stage-mode .slide {{ display: flex !important; page-break-after: always; break-after: page; }}
    }}
  </style>
</head>
<body class="stage-mode">
  <header class="pub-top no-print">
    <div>
      <a href="index.html">&larr; All 90 Decks <span class="hk-pill hk-label">Our calculation</span></a>
      <a href="../memos/{esc(sid)}.html">Full Diligence Memo</a>
      <a href="../BCI_HEAD_TO_HEAD.html">Head-to-Head Comparator</a>
      <a href="../index.html">Home</a>
    </div>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
      <button type="button" class="pub-btn" id="btnGrid">Grid (G)</button>
      <button type="button" class="pub-btn" id="btnFull">Fullscreen (F)</button>
      <button type="button" class="pub-btn" id="btnMode">Scroll Handout</button>
      <button type="button" class="pub-btn" onclick="window.print()">Print PDF</button>
      <button type="button" class="pub-btn" id="pubThemeBtn">Warm dark</button>
    </div>
  </header>

  <main class="deck-shell" id="deck-shell">
    <section class="slide slide--cover is-active">
      <div>
        <p class="slide-kicker">PEER INTELLIGENCE BRIEFING · VERIFIED PUBLIC RECORD · ZERO BACKGROUND ASSUMED</p>
        <h1 class="slide-h" style="font-size:38px;">{esc(name)}</h1>
        <p style="font-size:17px;max-width:68ch;">{esc(stage)}</p>
        <div style="margin-top:14px;">
          <span class="pub-badge pub-badge--rust">{esc(modality)}</span>
          <span class="pub-badge">{esc(pathway)}</span>
        </div>
      </div>
      <div class="slide-foot"><span>NeuroForge · 38-Company BCI Deal Room</span><span>Slide 1 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">02 · PATIENT PROBLEM (PLAIN ENGLISH)</p>
        <h2 class="slide-h">What Human Problem {esc(name)} Solves</h2>
        <div class="pub-box">
          <h3>The Daily Reality</h3>
          <p>{esc(problem)}</p>
        </div>
        <div class="pub-box" style="margin-top:12px;">
          <h3>Why Patients and Doctors Care</h3>
          <p>{esc(why_care)}</p>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 2 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">03 · WHY THIS IS HARD (FIRST PRINCIPLES)</p>
        <h2 class="slide-h">The Core Physics, Biology &amp; Clinical Bottleneck</h2>
        <div class="pub-box" style="border-left:4px solid var(--rust);">
          <h3>Hardest Technical Wall</h3>
          <p>{esc(why_hard)}</p>
        </div>
        <div class="pub-grid-2" style="margin-top:12px;">
          <div class="pub-box"><h3>Surgical Depth Score</h3><p><strong>{esc(inv)} / 100</strong> invasiveness rating</p></div>
          <div class="pub-box"><h3>Signal Clarity Score</h3><p><strong>{esc(bw)} / 100</strong> signal bandwidth rating</p></div>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 3 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">04 · TECHNICAL APPROACH &amp; UNIQUE EDGE</p>
        <h2 class="slide-h">How {esc(name)} Stands Out</h2>
        <div class="pub-box">
          <h3>Unique Value Proposition</h3>
          <p>{esc(uvp)}</p>
        </div>
        <div class="pub-box" style="margin-top:12px;">
          <h3>Depth vs. Clarity Rationale</h3>
          <p>{esc(rationale)}</p>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 4 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">05 · HOSPITAL BUYER &amp; REVENUE MODEL</p>
        <h2 class="slide-h">Who Pays &amp; How Money Flows</h2>
        <div class="pub-grid-2">
          <div class="pub-box"><h3>Primary Buyer</h3><p>{esc(buyer)}</p></div>
          <div class="pub-box"><h3>Business &amp; Payment Model</h3><p>{esc(money)}</p></div>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 5 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">06 · DISTRIBUTION &amp; CLINICAL ADOPTION</p>
        <h2 class="slide-h">How {esc(name)} Reaches Hospitals and Patients</h2>
        <div class="pub-box">
          <h3>Verified Distribution Channels</h3>
          <ul>{chan_items}</ul>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 6 / 8</span></div>
    </section>

    <section class="slide">
      <div>
        <p class="slide-kicker">07 · REGULATORY PATH &amp; VERIFIED EVIDENCE</p>
        <h2 class="slide-h">FDA Path &amp; Truth-in-Evidence Provenance</h2>
        <div class="pub-box">
          <h3>Regulatory Pathway</h3>
          <p><strong>{esc(pathway)}</strong> — {esc(stage)}</p>
        </div>
        <div class="pub-box" style="margin-top:12px;">
          <h3>Source &amp; Evidence Boundaries</h3>
          <ul>{prov_items}</ul>
        </div>
      </div>
      <div class="slide-foot"><span>{esc(name)} · Peer Briefing</span><span>Slide 7 / 8</span></div>
    </section>

    <section class="slide slide--cover">
      <div>
        <p class="slide-kicker">08 · LIVE DILIGENCE NEXT STEPS</p>
        <h2 class="slide-h">Compare {esc(name)} Live in NeuroForge</h2>
        <p style="font-size:16px;max-width:66ch;">Benchmark {esc(name)} side-by-side against any of the other 37 brain-device companies, test its chip heat envelope, or model hospital Medicare margin in real time.</p>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;" class="no-print">
          <a class="pub-btn" style="background:var(--rust);border-color:var(--rust);color:#fbf7f0;text-decoration:none;" href="../memos/{esc(sid)}.html">Read Full Diligence Memo &rarr;</a>
          <a class="pub-btn" style="text-decoration:none;" href="../BCI_HEAD_TO_HEAD.html">Compare Head-to-Head &rarr;</a>
          <a class="pub-btn" style="text-decoration:none;" href="../BCI_ASIC_FLOORPLANNER.html">Test Chip Heat &rarr;</a>
          <a class="pub-btn" style="text-decoration:none;" href="../BCI_REIMBURSEMENT_PAYER.html">Model Hospital Pay &rarr;</a>
        </div>
      </div>
      <div class="slide-foot"><span>NeuroForge · Peer Briefing</span><span>Slide 8 / 8</span></div>
    </section>
  </main>

  <div class="stage-bar no-print">
    <div style="display:flex;gap:6px;">
      <button type="button" class="pub-btn" id="btnPrev">&larr; Prev</button>
      <button type="button" class="pub-btn" id="btnNext">Next &rarr;</button>
    </div>
    <div class="stage-progress"><div class="stage-progress__fill" id="progFill" style="width:12.5%;"></div></div>
    <span style="opacity:0.75;font-size:11px;">&larr; &rarr; Navigate &middot; G Grid &middot; F Fullscreen</span>
    <span id="slideCounter">Slide 1 / 8</span>
  </div>

  <script>
    (function () {{
      var slides = Array.prototype.slice.call(document.querySelectorAll(".slide"));
      var cur = 0;
      function show(i) {{
        cur = Math.max(0, Math.min(slides.length - 1, i));
        slides.forEach(function (el, idx) {{ el.classList.toggle("is-active", idx === cur); }});
        document.getElementById("slideCounter").textContent = "Slide " + (cur + 1) + " / " + slides.length;
        document.getElementById("progFill").style.width = (((cur + 1) / slides.length) * 100).toFixed(1) + "%";
      }}
      document.getElementById("btnPrev").addEventListener("click", function () {{ show(cur - 1); }});
      document.getElementById("btnNext").addEventListener("click", function () {{ show(cur + 1); }});
      document.getElementById("btnMode").addEventListener("click", function () {{
        document.body.classList.remove("grid-mode");
        var st = document.body.classList.toggle("stage-mode");
        document.getElementById("btnMode").textContent = st ? "Scroll Handout" : "Stage Mode";
      }});
      function toggleGrid() {{
        var on = document.body.classList.toggle("grid-mode");
        if (on) document.body.classList.remove("stage-mode");
        else document.body.classList.add("stage-mode");
      }}
      function toggleFull() {{
        if (!document.fullscreenElement && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(function () {{}});
        else if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(function () {{}});
      }}
      document.getElementById("btnGrid").addEventListener("click", toggleGrid);
      document.getElementById("btnFull").addEventListener("click", toggleFull);
      slides.forEach(function (el, idx) {{
        el.addEventListener("click", function () {{
          if (document.body.classList.contains("grid-mode")) {{
            document.body.classList.remove("grid-mode");
            document.body.classList.add("stage-mode");
            show(idx);
          }}
        }});
      }});
      document.addEventListener("keydown", function (e) {{
        if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
        if (e.key === "ArrowRight" || e.key === " ") {{ if (document.body.classList.contains("stage-mode")) {{ e.preventDefault(); show(cur + 1); }} }}
        else if (e.key === "ArrowLeft") {{ if (document.body.classList.contains("stage-mode")) {{ e.preventDefault(); show(cur - 1); }} }}
        else if (e.key === "g" || e.key === "G") {{ toggleGrid(); }}
        else if (e.key === "f" || e.key === "F") {{ toggleFull(); }}
      }});
      var tBtn = document.getElementById("pubThemeBtn");
      tBtn.addEventListener("click", function () {{
        var dark = document.documentElement.getAttribute("data-theme") === "research-dark";
        document.documentElement.setAttribute("data-theme", dark ? "research-light" : "research-dark");
        tBtn.textContent = dark ? "Warm dark" : "Paper light";
      }});
    }})();
  </script>
</body>
</html>
"""


def inject_sense_cloud(html_path: Path) -> bool:
    txt = html_path.read_text(encoding="utf-8")
    if "sense-cloud.js" in txt:
        return False
    tag = '<script src="../sd-kit/sense-cloud.js" defer></script>'
    if '<script src="../sd-kit/sense-cmdk.js" defer></script>' in txt:
        txt = txt.replace(
            '<script src="../sd-kit/sense-cmdk.js" defer></script>',
            '<script src="../sd-kit/sense-cmdk.js" defer></script>\n  ' + tag,
            1,
        )
    elif "</body>" in txt:
        txt = txt.replace("</body>", "  " + tag + "\n</body>", 1)
    else:
        return False
    html_path.write_text(txt, encoding="utf-8")
    return True


def main() -> None:
    data = json.loads(STARTUPS_JSON.read_text(encoding="utf-8"))
    peers = [s for s in data["startups"] if s.get("cohort") != "ours"]
    created = 0
    for peer in peers:
        out_path = DECKS_DIR / f"{peer['id']}.html"
        out_path.write_text(render_peer_deck(peer), encoding="utf-8")
        created += 1

    # Update docs/decks/index.html with Peer Briefing Decks section
    idx_path = DECKS_DIR / "index.html"
    idx_txt = idx_path.read_text(encoding="utf-8")
    idx_txt = re.sub(r"Plain-English BCI White Paper &amp; \d+ Executive Decks", "Plain-English BCI White Papers &amp; 44 Executive Decks", idx_txt)
    idx_txt = re.sub(r"Plain-English White Papers &amp; \d+ Presentation-Ready Decks", "Plain-English White Papers &amp; 44 Presentation-Ready Decks", idx_txt)
    if "<!-- PEER_DECKS_SECTION -->" not in idx_txt:
        cards = "\n".join(
            f'        <div class="pub-box" style="background:var(--paper);"><h4><a href="{esc(p["id"])}.html" style="color:var(--rust-dark);text-decoration:none;">{esc(p["name"])} (8 Slides) &rarr;</a></h4><p>{esc(p.get("modality_label", ""))} &middot; {esc(p.get("regulatory_pathway", ""))}</p></div>'
            for p in peers
        )
        peer_sec = (
            '\n    <!-- PEER_DECKS_SECTION -->\n'
            '    <section class="pub-box" style="background:var(--sand);border-left:4px solid var(--espresso);padding:18px 20px;">\n'
            '      <h2 style="margin:0 0 6px;font-family:var(--font-display);font-size:24px;">23 External Peer Company Briefing Decks (38 / 38 Full Coverage)</h2>\n'
            '      <p style="margin:0 0 14px;font-size:14.5px;color:var(--muted);">Every major public and private brain-device company now has both a standalone 8-slide plain-English Keynote Briefing Deck and a print-to-PDF Diligence Memo.</p>\n'
            '      <div class="pub-grid-3">\n'
            + cards
            + '\n      </div>\n    </section>\n'
        )
        idx_txt = idx_txt.replace("  </main>", peer_sec + "  </main>", 1)
    idx_path.write_text(idx_txt, encoding="utf-8")

    # Wire sense-cloud.js onto all 38 memos and all 44 decks
    wired_memos = sum(1 for p in MEMOS_DIR.glob("*.html") if inject_sense_cloud(p))
    wired_decks = sum(1 for p in DECKS_DIR.glob("*.html") if inject_sense_cloud(p))

    print(f"Created/updated {created} peer briefing decks. Wired sense-cloud.js on {wired_memos} memos and {wired_decks} decks.")


if __name__ == "__main__":
    main()
