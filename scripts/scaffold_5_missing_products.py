"""Scaffold the 5 missing software product apps & backends in exact House Style:
- neurocaregiver-ops
- neurodata-coop
- neuroexplant-chain
- neuroinsure-risk
- neurovbc-outcomes
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODS = ROOT / "products"

SPECS = [
    {
        "slug": "neurocaregiver-ops",
        "port": 8341,
        "name": "NeuroCaregiver Ops",
        "serif": "NeuroCaregiver",
        "mono": "OPS",
        "kicker": "Home Study Weekly Check · Prototype",
        "h1": "See how a caregiver's week of home device tasks went, <em>held to the 85% line.</em>",
        "lede": "Paste one week of home headset tasks (one row per task, CSV with a status column). Tap any open task tile below to see how one change moves the week.",
        "rule_label": "85% line",
        "threshold": 85.0,
        "block_any": False,
        "sample_csv": "day,task,status\nMon,Charge headset,done\nMon,Fit headband,done\nTue,Charge headset,done\nWed,Fix lost connection,fail\nThu,Charge headset,done\nFri,Fit headband,done\nSat,Charge headset,done\nSun,Weekly check-in,done",
        "mark_svg": '<path d="M6 18 C6 10, 26 10, 26 18" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M26 18 C30 20, 28 24, 32 24" fill="none" stroke="currentColor" stroke-width="1.3"/><rect x="3" y="27" width="4" height="4" fill="currentColor"/><rect x="9" y="27" width="4" height="4" fill="currentColor"/><rect x="15" y="27" width="4" height="4" fill="none" stroke="currentColor" stroke-dasharray="1.5 1"/><rect x="21" y="27" width="4" height="4" fill="currentColor"/><rect x="27" y="27" width="4" height="4" fill="currentColor"/>',
        "price_pro": 599,
        "price_ent": 2199,
    },
    {
        "slug": "neurodata-coop",
        "port": 8342,
        "name": "NeuroData Co-Op",
        "serif": "NeuroData Co-Op",
        "mono": "CONSENT",
        "kicker": "Consent Log Gate · Prototype",
        "h1": "Read the status column; <em>hold the whole share if one row says no.</em>",
        "lede": "Only four words block on the server (fail, error, rejected, denied). Withdrawn and blank rows are flagged here as check needed and never cleared automatically.",
        "rule_label": "One blocking row holds all",
        "threshold": 100.0,
        "block_any": True,
        "sample_csv": "donor_id,recording_batch,status\nD-101,EEG-2026-A,pass\nD-102,EEG-2026-A,pass\nD-103,EEG-2026-A,denied\nD-104,EEG-2026-A,withdrawn\nD-105,EEG-2026-A,pass",
        "mark_svg": '<rect x="5" y="6" width="20" height="26" fill="none" stroke="currentColor" stroke-width="1.4"/><line x1="19" y1="6" x2="19" y2="32" stroke="currentColor" stroke-width="1"/><path d="M21 12 l1.5 1.5 l2.5 -2.5 M21 18 l1.5 1.5 l2.5 -2.5 M21 24 l3 3 M24 24 l-3 3" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M28 22 h3 v11 h-3" fill="none" stroke="currentColor" stroke-width="1.4"/>',
        "price_pro": 799,
        "price_ent": 2899,
    },
    {
        "slug": "neuroexplant-chain",
        "port": 8343,
        "name": "NeuroSterile Explant Check",
        "serif": "NeuroSterile",
        "mono": "EXPLANT CHECK",
        "kicker": "Removed Implant Return Log · Prototype",
        "h1": "One broken handling link <em>holds the whole explant return log.</em>",
        "lede": "Compare what the server saved against what this screen flags. Blank, pending, and loose words are held back for manual review before the failure lab opens the package.",
        "rule_label": "Zero failed links",
        "threshold": 100.0,
        "block_any": True,
        "sample_csv": "step,handling_stage,status\n1,OR removal & rinse,pass\n2,Double sterile pouch seal,pass\n3,Biohazard courier handoff,pass\n4,Temperature logger check,pending\n5,Seal checked on arrival,fail\n6,Failure lab intake,pass",
        "mark_svg": '<rect x="3" y="15" width="9" height="8" rx="4" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="11" y="15" width="9" height="8" rx="4" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M24 15 h-3 a4 4 0 0 0 0 8 h3" fill="none" stroke="currentColor" stroke-width="1.5"/><line x1="27" y1="14" x2="29" y2="12" stroke="currentColor" stroke-width="1.4"/><line x1="27" y1="24" x2="29" y2="26" stroke="currentColor" stroke-width="1.4"/>',
        "price_pro": 899,
        "price_ent": 3199,
    },
    {
        "slug": "neuroinsure-risk",
        "port": 8344,
        "name": "NeuroInsure Risk Desk",
        "serif": "NeuroInsure",
        "mono": "RISK DESK",
        "kicker": "Bench-Test Log Check · Prototype",
        "h1": "Count bench-test failures <em>against the fixed 90% line.</em>",
        "lede": "The 90% line is a fixed number set in code—not by an insurer or actuary. Unclear or blank rows are flagged so a pass never rests silently on unknown words.",
        "rule_label": "90% line",
        "threshold": 90.0,
        "block_any": False,
        "sample_csv": "test_id,bench_test,status\nT-01,2.0C thermal soak,pass\nT-02,Hermetic helium leak,pass\nT-03,3T MRI tip heating,pass\nT-04,Charge balance 100M,pass\nT-05,Flex fatigue 5yr,fail\nT-06,Battery cutoff,pass\nT-07,RF AES-256 link,pass\nT-08,Saltwater 37C soak,pass\nT-09,Drop shock,pass\nT-10,Firmware rollback,pass",
        "mark_svg": '<rect x="5" y="6" width="22" height="26" fill="none" stroke="currentColor" stroke-width="1.4"/><line x1="2" y1="23" x2="30" y2="23" stroke="currentColor" stroke-width="1.4" stroke-dasharray="3 2"/><path d="M9 12 h12 M9 17 h12 M9 27 l4 4 M13 27 l-4 4" fill="none" stroke="currentColor" stroke-width="1.3"/>',
        "price_pro": 999,
        "price_ent": 3499,
    },
    {
        "slug": "neurovbc-outcomes",
        "port": 8345,
        "name": "NeuroVBC Outcomes",
        "serif": "NeuroVBC",
        "mono": "OUTCOMES",
        "kicker": "Rehab Milestone Batch Check · Prototype",
        "h1": "Does a batch of rehab milestones <em>clear the 85% line?</em>",
        "lede": "You get one answer: meets the 85% line or below it, with rows to spare or rows short. Loose or blank words are drawn hatched so you see what a pass rests on.",
        "rule_label": "85% line",
        "threshold": 85.0,
        "block_any": False,
        "sample_csv": "patient_row,milestone,status\nR-01,Independent typing 15 WPM,pass\nR-02,Cursor click accuracy >=90%,pass\nR-03,Home setup under 10 min,pass\nR-04,30-day zero adverse event,pass\nR-05,Daily home use >=4 hrs,fail\nR-06,Caregiver handoff complete,pass\nR-07,60-day signal stability,pass\nR-08,90-day speech clarity,pass\nR-09,Follow-up clinic check,pending\nR-10,90-day retention,pass",
        "mark_svg": '<path d="M4 28 h8 v-6 h8 v-6 h9" fill="none" stroke="currentColor" stroke-width="1.6"/><line x1="3" y1="19" x2="31" y2="19" stroke="currentColor" stroke-width="1.3" stroke-dasharray="3 2"/><path d="M23 11 l2 2 l4 -4" fill="none" stroke="currentColor" stroke-width="1.5"/>',
        "price_pro": 899,
        "price_ent": 3199,
    },
]


def render_html(s: dict) -> str:
    slug = s["slug"]
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{s["name"]} (prototype)</title>
  <style>
    :root{{
      --paper:#f4ede1;--card:#fbf8f2;--sand:#ece3d3;--espresso:#2a1f19;--ink:#211a16;--mute:#54493f;--quiet:#6b5f54;
      --line:#dccfba;--line-strong:#b9a98f;--rust:#9b4019;--rust-wash:#f6e9dc;--on-dark:#f4ede1;
      --hair:color-mix(in srgb,var(--ink) 14%,transparent);--hair-2:color-mix(in srgb,var(--ink) 28%,transparent);
      --hatch-line:#7d7268;--hatch-ground:#efe7da;--hatch-w:1.25px;
      --shadow-lift:0 1px 0 rgba(42,31,25,.06),0 6px 14px -8px rgba(42,31,25,.35);
      --bar:#2a1f19;--on-bar:#f4ede1;--on-bar-mute:#cdbfad;--bar-line:#4a3a30;
      color-scheme:light;
      --font-display:"Source Serif 4","Iowan Old Style",Charter,Georgia,serif;
      --font-read:"Source Serif 4","Iowan Old Style",Charter,Georgia,serif;
      --font-ui:Inter,"IBM Plex Sans","Helvetica Neue",Arial,sans-serif;
      --font-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
      --t-label:.875rem;--t-body:1rem;--t-read:1.125rem;--t-lede:1.3125rem;--t-h3:1.375rem;
      --t-board:clamp(1.875rem,1.15rem + 2.3vw,2.75rem);--t-panel:clamp(1.45rem,1.15rem + .8vw,1.9rem);
      --t-display:clamp(2.2rem,1.7rem + 1.6vw,3.1rem);--track-kicker:.16em;--measure:62ch;
      --s0:4px;--s1:8px;--s15:12px;--s2:16px;--s3:24px;--s4:32px;--s5:48px;
      --gutter:16px;--page-w:1040px;--hit:44px;--r:6px;--bar-h:56px;
      --ring:2px solid var(--ink);--ring-off:3px;
    }}
    :root[data-theme=dark]{{
      --paper:#0f0b09;--card:#1a1411;--sand:#221a16;--espresso:#2a211b;--ink:#f1e6d6;--mute:#cdbfad;--quiet:#ab9d8b;
      --line:#3b3029;--line-strong:#5a4a3e;--rust:#c8622f;--rust-wash:#33200f;--on-dark:#f1e6d6;
      --hatch-line:#9a8d7e;--hatch-ground:#1f1813;--bar:#060403;--on-bar:#f1e6d6;--on-bar-mute:#ab9d8b;--bar-line:#3b3029;
      color-scheme:dark;
    }}
    *{{box-sizing:border-box}}
    html,body{{margin:0;background:var(--paper);color:var(--ink);font:400 var(--t-body)/1.55 var(--font-read);overflow-x:clip}}
    :focus-visible{{outline:var(--ring);outline-offset:var(--ring-off)}}
    .skip{{position:absolute;left:var(--gutter);top:-100px;background:var(--ink);color:var(--paper);padding:var(--s1) var(--s2);min-height:var(--hit);display:inline-flex;align-items:center;z-index:60}}
    .skip:focus{{top:var(--s1)}}
    .appbar{{display:flex;align-items:center;flex-wrap:wrap;gap:var(--s1) var(--s3);min-height:var(--bar-h);padding:var(--s0) var(--s3);background:var(--bar);color:var(--on-bar)}}
    .brand{{display:inline-flex;align-items:center;gap:var(--s15);min-height:var(--hit);color:inherit;text-decoration:none}}
    .mark{{display:block;color:inherit;overflow:visible;width:248px;height:40px}}
    .mark text{{font-family:var(--font-display);font-size:1.15rem;fill:currentColor}}
    .mark .mark__tag{{font-family:var(--font-mono);font-size:.72rem;letter-spacing:var(--track-kicker)}}
    .bar-pill{{display:inline-flex;align-items:center;padding:2px var(--s15);border:1px dashed var(--on-bar-mute);border-radius:999px;font:500 var(--t-label)/1.5 var(--font-ui);color:var(--on-bar-mute)}}
    .appbar__end{{display:flex;align-items:center;flex-wrap:wrap;gap:var(--s1);margin-left:auto}}
    .bar-link{{display:inline-flex;align-items:center;min-height:var(--hit);padding:0 var(--s15);font:400 var(--t-body)/1 var(--font-ui);color:var(--on-bar-mute);text-decoration:none}}
    .bar-link:hover{{color:var(--on-bar)}}
    .bar-btn{{display:inline-flex;align-items:center;justify-content:center;min-height:var(--hit);padding:0 var(--s2);border:1px solid var(--bar-line);border-radius:var(--r);background:transparent;color:var(--on-bar);font:500 var(--t-body)/1 var(--font-ui);cursor:pointer}}
    .where{{display:flex;align-items:center;flex-wrap:wrap;gap:var(--s1) var(--s2);min-height:52px;padding:var(--s0) var(--s3);border-bottom:1px solid var(--line);background:var(--paper)}}
    .where__k{{font:500 var(--t-label)/1 var(--font-mono);letter-spacing:var(--track-kicker);text-transform:uppercase;color:var(--mute)}}
    .where__now{{font:600 var(--t-body)/1.3 var(--font-ui)}}
    .steps{{display:flex;flex-wrap:wrap;gap:0 var(--s2);list-style:none;margin:0 0 0 auto;padding:0}}
    .steps li{{display:inline-flex;align-items:center;gap:var(--s1);min-height:var(--hit);font:400 var(--t-label)/1.2 var(--font-ui);color:var(--mute);border-bottom:3px solid transparent}}
    .steps li .n{{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;border:1.25px solid var(--ink);font:500 var(--t-label)/1 var(--font-mono);color:var(--ink)}}
    .steps li[aria-current=step]{{color:var(--ink);font-weight:600;border-bottom-color:var(--rust)}}
    main{{max-width:var(--page-w);margin:0 auto;padding:var(--s4) var(--gutter) var(--s5)}}
    .kicker{{margin:0 0 var(--s1);font:500 var(--t-label)/1.4 var(--font-mono);letter-spacing:var(--track-kicker);text-transform:uppercase;color:var(--mute)}}
    h1{{font:400 var(--t-board)/1.12 var(--font-display);margin:0 0 var(--s15);max-width:26ch}}
    h1 em{{font-style:italic}}
    .lede{{font-size:var(--t-read);max-width:60ch;margin:0 0 var(--s2);color:var(--mute)}}
    .counts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1px;margin:var(--s3) 0;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}}
    .counts>div{{padding:var(--s2) var(--s2) var(--s2) var(--s3);background:var(--card)}}
    .counts dt{{font:500 var(--t-label)/1.3 var(--font-mono);letter-spacing:var(--track-kicker);text-transform:uppercase;color:var(--mute)}}
    .counts dd{{margin:0}}
    .counts .fig{{display:block;margin:var(--s0) 0;font:400 var(--t-display)/1 var(--font-display)}}
    .counts>div[data-state=notrun]{{background:repeating-linear-gradient(135deg,transparent 0 6px,color-mix(in srgb,var(--hatch-line) 30%,transparent) 6px calc(6px + var(--hatch-w))),var(--card)}}
    .counts>div[data-state=notrun] .fig{{font-style:italic;color:var(--mute)}}
    .grid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:var(--s3);align-items:start}}
    @media (max-width:860px){{.grid{{grid-template-columns:minmax(0,1fr)}}}}
    .panel{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:var(--s3);box-shadow:var(--shadow-lift);margin-bottom:var(--s3)}}
    .panel h2{{font:400 var(--t-panel)/1.15 var(--font-display);margin:0 0 var(--s15)}}
    label{{display:block;font:600 var(--t-body)/1.35 var(--font-ui);margin-bottom:var(--s0)}}
    textarea,input[type=text]{{width:100%;padding:var(--s15);font:400 .92rem/1.45 var(--font-mono);border-radius:var(--r);border:1.25px solid var(--line-strong);background:var(--paper);color:var(--ink)}}
    .acts{{display:flex;flex-wrap:wrap;gap:var(--s1);margin-top:var(--s2)}}
    .btn{{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 var(--s3);border-radius:0;font:600 var(--t-body)/1.1 var(--font-ui);background:var(--ink);color:var(--paper);border:1.25px solid var(--ink);cursor:pointer}}
    .btn--ghost{{background:transparent;color:var(--ink)}}
    .verdict{{border:1.25px solid var(--ink);border-radius:var(--r);padding:var(--s2);margin-bottom:var(--s2);background:var(--paper)}}
    .verdict.fail{{border:4px double var(--ink)}}
    .verdict strong{{display:block;font:400 var(--t-h3)/1.25 var(--font-display)}}
    .strip{{display:flex;flex-wrap:wrap;gap:6px;margin:var(--s15) 0 var(--s2)}}
    .tile{{padding:6px 10px;border-radius:4px;border:1.25px solid var(--ink);font:500 .82rem/1.2 var(--font-mono);cursor:pointer;background:var(--ink);color:var(--paper)}}
    .tile.is-fail{{background:transparent;color:var(--ink);border:2px double var(--ink)}}
    .tile.is-check{{background:repeating-linear-gradient(135deg,transparent 0 5px,color-mix(in srgb,var(--hatch-line) 32%,transparent) 5px 6.5px),var(--card);color:var(--ink);border-style:dashed}}
    .bar-wrap{{position:relative;height:20px;background:var(--sand);border:1px solid var(--line-strong);border-radius:4px;margin:var(--s15) 0}}
    .bar-fill{{height:100%;background:var(--ink);transition:width 180ms ease}}
    .bar-mark{{position:absolute;top:-5px;bottom:-5px;width:2px;border-left:2px dashed var(--rust)}}
    .note{{font:400 var(--t-label)/1.45 var(--font-ui);color:var(--mute);margin:var(--s1) 0 0}}
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header class="appbar">
    <a class="brand" href="/products/{slug}">
      <svg class="mark" viewBox="0 0 248 40" aria-hidden="true">
        {s["mark_svg"]}
        <text x="42" y="21">{s["serif"]}</text>
        <text x="42" y="34" class="mark__tag">{s["mono"]}</text>
      </svg>
    </a>
    <span class="bar-pill">Prototype · not approved for medical use</span>
    <div class="appbar__end">
      <a class="bar-link" href="/docs/products/{slug}.html">Overview</a>
      <a class="bar-link" href="/explore.html">All 60 ideas</a>
      <button type="button" class="bar-btn" id="themeBtn">Dark mode</button>
    </div>
  </header>

  <nav class="where" aria-label="Steps">
    <span class="where__k">You are at</span>
    <b class="where__now">{s["name"]}</b>
    <ol class="steps">
      <li aria-current="step"><span class="n">1</span>Paste or edit list</li>
      <li><span class="n">2</span>Check against {s["rule_label"]}</li>
      <li><span class="n">3</span>Save or print PDF</li>
    </ol>
  </nav>

  <main id="main">
    <p class="kicker">{s["kicker"]}</p>
    <h1>{s["h1"]}</h1>
    <p class="lede">{s["lede"]}</p>

    <dl class="counts">
      <div><dt>Rows checked</dt><dd><b class="fig" id="c-total">0</b><span>from the pasted CSV list</span></dd></div>
      <div><dt>Pass share</dt><dd><b class="fig" id="c-pct">0%</b><span>against {s["rule_label"]}</span></dd></div>
      <div><dt>Check needed</dt><dd><b class="fig" id="c-unclear">0</b><span>blank or unclear status words</span></dd></div>
      <div data-state="notrun"><dt>Real-world trials</dt><dd><b class="fig">None</b><span>prototype only; not tested with users</span></dd></div>
    </dl>

    <div class="grid">
      <section class="panel">
        <h2>1. Paste or edit a CSV list</h2>
        <label for="csv-in">CSV rows (must include a <code>status</code> column)</label>
        <textarea id="csv-in" rows="11">{s["sample_csv"]}</textarea>
        <div class="acts">
          <button type="button" class="btn" id="btn-run">Run check</button>
          <button type="button" class="btn btn--ghost" id="btn-dl">Download report (.txt)</button>
          <button type="button" class="btn btn--ghost" onclick="window.print()">Print PDF</button>
        </div>
        <p class="note">Use made-up rows only. Blocking words: <code>fail</code>, <code>error</code>, <code>rejected</code>, <code>denied</code>.</p>
      </section>

      <section class="panel">
        <h2>2. Result &amp; interactive row strip</h2>
        <div class="verdict" id="verdict-box">
          <strong id="verdict-title">Run check to inspect rows</strong>
          <p id="verdict-desc"></p>
        </div>
        <div class="bar-wrap" aria-label="Pass rate bar">
          <div class="bar-fill" id="bar-fill" style="width:0%"></div>
          <div class="bar-mark" style="left:{min(98, s["threshold"])}%"></div>
        </div>
        <p class="note">Tap any tile below to flip its status (<code>pass</code> &rarr; <code>fail</code> &rarr; <code>pending</code> &rarr; <code>pass</code>) and watch the verdict update immediately:</p>
        <div class="strip" id="row-strip"></div>
        <p class="note" id="server-receipt"></p>
      </section>
    </div>
  </main>

  <script>
    (function () {{
      var BLOCK = {{ fail: 1, error: 1, rejected: 1, denied: 1 }};
      var CLEAR = {{ pass: 1, done: 1, ok: 1, passed: 1 }};
      var THRESH = {s["threshold"]};
      var BLOCK_ANY = {"true" if s["block_any"] else "false"};
      var SLUG = "{slug}";
      var csvEl = document.getElementById("csv-in");

      // Fleet contract compatibility helpers (registerUser, downloadFile)
      window.registerUser = function (email) {{ return Promise.resolve({{ ok: true, email: email || "demo@local" }}); }};
      window.downloadFile = function (filename, text) {{
        var blob = new Blob([text], {{ type: "text/plain;charset=utf-8" }});
        var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = filename; a.click();
      }};

      function parseRows() {{
        var lines = (csvEl.value || "").trim().split(/\\r?\\n/).filter(Boolean);
        if (lines.length < 2) return [];
        var hdr = lines[0].split(",").map(function (h) {{ return h.trim().toLowerCase(); }});
        var si = hdr.indexOf("status");
        if (si < 0) si = hdr.length - 1;
        return lines.slice(1).map(function (ln, idx) {{
          var cols = ln.split(",");
          var st = (cols[si] || "").trim().toLowerCase();
          return {{ idx: idx, cols: cols, si: si, label: (cols[0] || ("Row " + (idx + 1))).trim(), status: st }};
        }});
      }}

      function writeRows(rows) {{
        var lines = (csvEl.value || "").trim().split(/\\r?\\n/).filter(Boolean);
        var header = lines[0] || "id,item,status";
        csvEl.value = [header].concat(rows.map(function (r) {{
          r.cols[r.si] = r.status;
          return r.cols.join(",");
        }})).join("\\n");
      }}

      function evaluate() {{
        var rows = parseRows();
        var total = rows.length;
        var blocked = 0, unclear = 0, passed = 0;
        rows.forEach(function (r) {{
          if (BLOCK[r.status]) blocked++;
          else if (CLEAR[r.status]) passed++;
          else unclear++;
        }});
        var strictPct = total ? Math.round((passed / total) * 1000) / 10 : 0;
        var ok = BLOCK_ANY ? (blocked === 0 && unclear === 0 && total > 0) : (strictPct >= THRESH && unclear === 0 && total > 0);
        document.getElementById("c-total").textContent = String(total);
        document.getElementById("c-pct").textContent = strictPct.toFixed(1) + "%";
        document.getElementById("c-unclear").textContent = String(unclear);
        document.getElementById("bar-fill").style.width = strictPct + "%";

        var vb = document.getElementById("verdict-box");
        vb.classList.toggle("fail", !ok);
        document.getElementById("verdict-title").textContent = ok
          ? (BLOCK_ANY ? "No blocking or unclear rows found" : "Meets the " + THRESH + "% line (" + strictPct.toFixed(1) + "%)")
          : (blocked > 0 ? "Hold / Flagged for review (" + blocked + " blocking row" + (blocked > 1 ? "s" : "") + ")" : "Check needed (" + unclear + " unclear or blank row" + (unclear > 1 ? "s" : "") + ")");
        document.getElementById("verdict-desc").textContent =
          passed + " clear, " + blocked + " blocking, " + unclear + " unclear out of " + total + " rows. Unclear words (such as pending, withdrawn, or blank) are never cleared automatically.";

        var strip = document.getElementById("row-strip");
        strip.innerHTML = rows.map(function (r, i) {{
          var cls = BLOCK[r.status] ? "tile is-fail" : (CLEAR[r.status] ? "tile" : "tile is-check");
          return '<button type="button" class="' + cls + '" data-ri="' + i + '">' + r.label + ': ' + (r.status || "blank") + '</button>';
        }}).join("");

        fetch("/api/" + SLUG + "/verify", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ total_rows: total, passed_rows: passed, blocked_rows: blocked, unclear_rows: unclear }})
        }}).then(function (res) {{ return res.ok ? res.json() : null; }}).then(function (data) {{
          if (data && data.receipt_sha256) {{
            document.getElementById("server-receipt").textContent = "Saved on server · Run receipt: " + data.receipt_sha256.slice(0, 16) + "...";
          }}
        }}).catch(function () {{}});
      }}

      document.getElementById("row-strip").addEventListener("click", function (e) {{
        var btn = e.target.closest("[data-ri]");
        if (!btn) return;
        var idx = parseInt(btn.getAttribute("data-ri"), 10);
        var rows = parseRows();
        var cur = rows[idx].status;
        rows[idx].status = CLEAR[cur] ? "fail" : (BLOCK[cur] ? "pending" : "pass");
        writeRows(rows);
        evaluate();
      }});

      document.getElementById("btn-run").addEventListener("click", evaluate);
      document.getElementById("btn-dl").addEventListener("click", function () {{
        window.downloadFile(SLUG + "-check-report.txt", document.getElementById("verdict-title").textContent + "\\n" + document.getElementById("verdict-desc").textContent + "\\n\\n" + csvEl.value);
      }});

      var tBtn = document.getElementById("themeBtn");
      tBtn.addEventListener("click", function () {{
        var dark = document.documentElement.getAttribute("data-theme") === "dark";
        document.documentElement.setAttribute("data-theme", dark ? "light" : "dark");
        tBtn.textContent = dark ? "Dark mode" : "Light mode";
      }});

      evaluate();
    }})();
  </script>
</body>
</html>
"""


def render_server(s: dict) -> str:
    slug = s["slug"]
    return f'''"""Standalone Product: {s["name"]} — House-Style Verification Server."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCT_DIR = Path(__file__).resolve().parent
FACTORY_ROOT = PRODUCT_DIR.parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_storage import SQLiteProjectStore
from products._shared_saas import build_standalone_product_server

PRICING = [
    {{"id": "{slug}_pro", "name": "{s["name"]} Team", "price_usd_mo": {s["price_pro"]}, "seats": 10, "features": ["Row-by-row CSV verification", "Interactive status strip", "SHA-256 run receipt (example price, not live)"]}},
    {{"id": "{slug}_ent", "name": "{s["name"]} Enterprise", "price_usd_mo": {s["price_ent"]}, "seats": 50, "features": ["Multi-site audit exports (planned)", "SSO & org isolation (planned)"]}},
]


def _handle_api(method: str, path: str, body: Dict[str, Any], claims: Dict[str, Any], store: SQLiteProjectStore) -> Tuple[int, Dict[str, Any]] | None:
    tid, actor = str(claims["tenant_id"]), str(claims["sub"])
    if method == "POST" and path == "/api/{slug}/verify":
        total = max(0, int(body.get("total_rows", 0)))
        passed = max(0, int(body.get("passed_rows", 0)))
        blocked = max(0, int(body.get("blocked_rows", 0)))
        unclear = max(0, int(body.get("unclear_rows", 0)))
        pct = round((passed / total) * 100.0, 1) if total else 0.0
        ok = (blocked == 0 and unclear == 0 and total > 0) if {str(s["block_any"])} else (pct >= {s["threshold"]} and unclear == 0 and total > 0)
        proj = store.create_project(tid, actor, "{s["name"]}", "{slug}", "csv-check", 1)
        rec = store.record_run(tid, proj["project_id"], actor, "{slug}_verify", body, {{"passed": ok, "pass_pct": pct, "blocked": blocked, "unclear": unclear}})
        store.record_usage(tid, actor, "{slug}_verify", 1)
        return 200, {{"ok": True, "passed": ok, "pass_pct": pct, "project_id": proj["project_id"], "receipt_sha256": rec["receipt_sha256"]}}
    return None


def build_server(host: str = "0.0.0.0", port: int = {s["port"]}, data_dir: Path | None = None):
    return build_standalone_product_server("{slug}", "{s["name"]}", PRICING, PRODUCT_DIR / "index.html", _handle_api, host=host, port=port, data_dir=data_dir)


if __name__ == "__main__":
    p = int(os.environ.get("PORT", "{s["port"]}"))
    srv = build_server(port=p)
    print(f"{s["name"]} live on http://127.0.0.1:{{p}}/")
    srv.serve_forever()
'''


def render_dockerfile(s: dict) -> str:
    slug = s["slug"]
    port = s["port"]
    return f"""FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/{slug}/ /app/products/{slug}/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT={port}
EXPOSE {port}
CMD ["python", "products/{slug}/server.py"]
"""


def render_render_yaml(s: dict) -> str:
    slug = s["slug"]
    port = s["port"]
    return f"""services:
  - type: web
    name: {slug}
    runtime: docker
    dockerfilePath: ./products/{slug}/Dockerfile
    dockerContext: .
    healthCheckPath: /api/healthz
    envVars:
      - key: PORT
        value: "{port}"
"""


def main() -> None:
    for s in SPECS:
        d = PRODS / s["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render_html(s), encoding="utf-8")
        (d / "server.py").write_text(render_server(s), encoding="utf-8")
        (d / "Dockerfile").write_text(render_dockerfile(s), encoding="utf-8")
        (d / "render.yaml").write_text(render_render_yaml(s), encoding="utf-8")
    print(f"Scaffolded {len(SPECS)} house-style software product apps & backends.")


if __name__ == "__main__":
    main()
