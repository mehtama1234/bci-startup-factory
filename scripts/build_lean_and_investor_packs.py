"""Generate Plain-Language Lean Startup Canvases, 5-Year Investor Briefs & Live Pilot Forms for all 61 startups.

Outputs:
  - docs/lean/<slug>.html (61 pages in exact House Design Style)
  - docs/lean/index.html (master directory of all 61 Lean & Investor briefs)
  - Idempotent live Pilot Request section (#pilot-intake) on all 15 apps/*/landing.html
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
LEAN_DIR = ROOT / "docs" / "lean"
CATALOG_JSON = ROOT / "docs" / ".well-known" / "agent.json"


def _esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def _financial_plan(kind: str, idx: int) -> List[Dict[str, Any]]:
    """Deterministic planning estimates tailored to hardware studio vs clinical software product."""
    if kind == "hardware_studio":
        acv = 65_000 + (idx % 4) * 15_000
        custs = [3, 10, 24, 52, 95]
        team = [4, 7, 12, 18, 26]
        burn_per_head = 185_000
    else:
        acv = 28_000 + (idx % 5) * 6_000
        custs = [5, 18, 45, 95, 175]
        team = [3, 5, 9, 14, 20]
        burn_per_head = 170_000
    rows = []
    for yr, (c, t) in enumerate(zip(custs, team), start=1):
        rev = c * acv
        cost = t * burn_per_head + 120_000
        net = rev - cost
        rows.append({"year": f"Year {yr}", "customers": c, "acv": acv, "revenue": rev, "cost": cost, "net": net, "team": t})
    return rows


def _fmt_usd(n: int) -> str:
    sign = "-" if n < 0 else ""
    v = abs(n)
    if v >= 1_000_000:
        return f"{sign}${v / 1_000_000:.2f}M"
    return f"{sign}${v:,}"


def _render_lean_page(item: Dict[str, Any], idx: int) -> str:
    slug = item["slug"]
    name = item["name"]
    kind = item["kind"]
    kind_label = "Hardware Engineering Studio" if kind == "hardware_studio" else "Clinical & Operations Software"
    summary = item["summary"]
    gateway_url = item["gateway_url"]
    primary_post = item["primary_post"]
    fin = _financial_plan(kind, idx)
    breakeven_yr = next((r["year"] for r in fin if r["net"] >= 0), "Year 4")

    buyer = (
        "Device engineering leads, quality directors, and neurosurgery trial sponsors"
        if kind == "hardware_studio"
        else "Clinical operations managers, regulatory leads, hospital payers, and neurotech founders"
    )
    today_cost = (
        "6 to 12 months of manual bench re-work, spreadsheet errors, and delayed FDA submissions"
        if kind == "hardware_studio"
        else "Manual chart review, custom one-off scripts, and costly compliance delays"
    )
    riskiest_assumption = (
        "Teams will trust an automated pass/hold check enough to run it before freezing hardware specs and sending files to reviewers."
        if kind == "hardware_studio"
        else "Buyers will pay an annual seat or site license to replace manual compliance and outcome spreadsheets."
    )
    discovery_test = (
        "Run 10 live 30-minute sessions with target buyers using their own real numbers. Measure how many export the signed receipt and ask to run a paid 60-day pilot."
    )
    stop_rule = (
        "If fewer than 3 of 10 qualified teams export a receipt or request a paid pilot within 14 days, change the primary workflow or narrow the target buyer before writing new features."
    )

    risks = [
        ("Technical accuracy", "Model limits drift from current clinical or bench standards.", "Compare outputs against 25 published reference cases.", "$15,000 / 4 weeks"),
        ("Regulatory acceptance", "Reviewers ask how each pass/hold number was calculated.", "Attach signed SHA-256 receipts and plain-text formulas to every export.", "$20,000 / 6 weeks"),
        ("Security and privacy", "Hospital IT blocks unverified web tools.", "Ship strict headers, rate limits, zero-PII summaries, and self-hosted Docker.", "$12,000 / 3 weeks"),
        ("Buyer adoption", "Teams already use internal spreadsheets.", "Import their existing CSV or JSON file in one click and cut review time by 70%.", "$10,000 / 4 weeks"),
        ("Sales cycle length", "Hospital and device procurement can take 6+ months.", "Start with a 60-day fixed-fee pilot that converts into an annual contract.", "$8,000 / 8 weeks"),
    ]

    fin_rows_html = "\n".join(
        f"<tr><td>{r['year']}</td><td>{r['customers']}</td><td>{_fmt_usd(r['acv'])}</td>"
        f"<td>{_fmt_usd(r['revenue'])}</td><td>{_fmt_usd(r['cost'])}</td>"
        f"<td class=\"{'neg' if r['net'] < 0 else 'pos'}\">{_fmt_usd(r['net'])}</td><td>{r['team']}</td></tr>"
        for r in fin
    )
    risk_rows_html = "\n".join(
        f"<tr><td><strong>{_esc(a)}</strong></td><td>{_esc(b)}</td><td>{_esc(c)}</td><td>{_esc(d)}</td></tr>"
        for a, b, c, d in risks
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(name)} — Lean Canvas &amp; Investor Brief</title>
<meta name="description" content="Plain-language problem, solution, Lean Startup test plan, 5-year financial estimate, risk table, and live pilot intake for {_esc(name)}.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019;--rust-soft:#f3e1d6}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.55}}
header.bar{{background:var(--espresso);color:#fbf8f2;padding:14px 20px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}}
header.bar a{{color:#fbf8f2;text-decoration:none;font-family:system-ui,-apple-system,sans-serif;font-size:14px;padding:8px 12px;border:1px solid rgba(251,248,242,.3);border-radius:6px;min-height:44px;display:inline-flex;align-items:center}}
header.bar a:hover{{background:rgba(251,248,242,.12)}}
main{{max-width:980px;margin:0 auto;padding:28px 18px 64px}}
.kicker{{font-family:system-ui,-apple-system,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--rust);font-weight:700}}
h1{{margin:6px 0 10px;font-size:clamp(26px,4vw,38px);line-height:1.18;color:var(--espresso)}}
h2{{margin:28px 0 12px;font-size:22px;color:var(--espresso);border-bottom:1px solid var(--line);padding-bottom:6px}}
p.lead{{font-size:18px;color:var(--muted);margin:0 0 18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px}}
.card h3{{margin:0 0 8px;font-size:16px;font-family:system-ui,-apple-system,sans-serif;color:var(--espresso)}}
.card p{{margin:0;font-size:15px;color:var(--ink)}}
.tbl-wrap{{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}}
table{{width:100%;border-collapse:collapse;font-family:system-ui,-apple-system,sans-serif;font-size:14px}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line)}}
th{{background:#efe5d4;color:var(--espresso);font-weight:700}}
td.neg{{color:var(--rust);font-weight:600}}
td.pos{{color:var(--espresso);font-weight:700}}
.note{{font-family:system-ui,-apple-system,sans-serif;font-size:13px;color:var(--muted);margin-top:8px}}
form.pilot{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
form.pilot label{{display:flex;flex-direction:column;gap:5px;font-family:system-ui,-apple-system,sans-serif;font-size:13px;font-weight:600;color:var(--espresso)}}
form.pilot input,form.pilot select,form.pilot textarea{{font:inherit;font-weight:400;padding:10px 12px;border:1px solid var(--line);border-radius:6px;background:#fff;color:var(--ink);min-height:44px}}
form.pilot .full{{grid-column:1 / -1}}
form.pilot button{{background:var(--rust);color:#fbf8f2;border:none;border-radius:6px;padding:12px 18px;font-family:system-ui,-apple-system,sans-serif;font-size:15px;font-weight:700;cursor:pointer;min-height:44px}}
form.pilot button:hover{{background:var(--espresso)}}
.status-msg{{font-family:system-ui,-apple-system,sans-serif;font-size:14px;padding:10px 12px;border-radius:6px;background:var(--rust-soft);color:var(--espresso);display:none}}
.status-msg.show{{display:block}}
@media print{{header.bar,.no-print{{display:none!important}}body{{background:#fff}}.card,.tbl-wrap{{border-color:#999}}}}
</style>
</head>
<body>
<header class="bar">
  <div><strong>{_esc(name)}</strong> &middot; Lean &amp; Investor Brief</div>
  <nav style="display:flex;flex-wrap:wrap;gap:8px" aria-label="Startup links">
    <a href="{_esc(gateway_url)}">Open live tool</a>
    <a href="../decks/{_esc(slug)}.html">Slide deck</a>
    <a href="../papers/{_esc(slug)}.html">White paper</a>
    <a href="index.html">All 61 briefs</a>
    <a href="javascript:window.print()" class="no-print">Print / PDF</a>
  </nav>
</header>
<main>
  <div class="kicker">{_esc(kind_label)} &middot; {_esc(slug)}</div>
  <h1>{_esc(name)}</h1>
  <p class="lead">{_esc(summary)}</p>

  <h2>1. {_esc(name)} replaces manual spreadsheet checks with fail-closed verification and signed SHA-256 receipts</h2>
  <div class="grid">
    <div class="card">
      <h3>What breaks today</h3>
      <p>{_esc(today_cost)}. Teams often discover safety, billing, or compliance blockers only after spending months building.</p>
    </div>
    <div class="card">
      <h3>What our tool does</h3>
      <p>Takes real numbers through the browser or <code>POST {_esc(primary_post)}</code>, checks every limit fail-closed, blocks unsafe inputs with clear error messages, and outputs a signed SHA-256 receipt.</p>
    </div>
    <div class="card">
      <h3>Who pays for it</h3>
      <p>{_esc(buyer)}.</p>
    </div>
  </div>

  <h2>2. Fourteen-day buyer test validates demand with 10 real teams before writing extra features</h2>
  <div class="grid">
    <div class="card">
      <h3>Single riskiest assumption</h3>
      <p>{_esc(riskiest_assumption)}</p>
    </div>
    <div class="card">
      <h3>14-day buyer test</h3>
      <p>{_esc(discovery_test)}</p>
    </div>
    <div class="card">
      <h3>Stop or change rule</h3>
      <p>{_esc(stop_rule)}</p>
    </div>
  </div>

  <h2>3. Five-year planning model targets {_fmt_usd(fin[0]['acv'])} annual site contracts with break-even in {breakeven_yr} (Planning estimate)</h2>
  <div class="tbl-wrap">
    <table>
      <thead>
        <tr><th>Year</th><th>Paid sites</th><th>Annual price</th><th>Revenue</th><th>Operating cost</th><th>Net cash flow</th><th>Team</th></tr>
      </thead>
      <tbody>
        {fin_rows_html}
      </tbody>
    </table>
  </div>
  <p class="note">Planning estimate: illustrative planning model based on target contract size ({_fmt_usd(fin[0]['acv'])}/year) and estimated break-even in {breakeven_yr}. Replace with live pilot numbers after the first 10 buyer interviews.</p>

  <h2>4. Five concrete technical, regulatory, and adoption risks have fixed verification budgets to retire them</h2>
  <div class="tbl-wrap">
    <table>
      <thead>
        <tr><th>Risk area</th><th>What can go wrong</th><th>Exact check to retire it</th><th>Estimated cost &amp; time</th></tr>
      </thead>
      <tbody>
        {risk_rows_html}
      </tbody>
    </table>
  </div>

  <h2 id="pilot-intake">5. Start a 60-day pilot for {_esc(name)} with your own real device or trial numbers</h2>
  <form class="pilot" id="pilotForm" novalidate>
    <label>Work email (required)
      <input type="email" name="email" required placeholder="name@organization.org" autocomplete="email">
    </label>
    <label>Your name
      <input type="text" name="name" placeholder="Full name" autocomplete="name">
    </label>
    <label>Organization
      <input type="text" name="organization" placeholder="Hospital, lab, or company">
    </label>
    <label>Your role
      <select name="role">
        <option value="clinician">Clinician</option>
        <option value="engineer">Engineer</option>
        <option value="founder">Founder</option>
        <option value="investor">Investor</option>
        <option value="regulator">Regulatory / Quality</option>
        <option value="hospital_buyer">Hospital Buyer</option>
        <option value="researcher">Researcher</option>
        <option value="other">Other</option>
      </select>
    </label>
    <label class="full">What check or workflow do you want to test first?
      <textarea name="use_case" rows="2" placeholder="Describe the device, trial, or billing check you want to run."></textarea>
    </label>
    <label class="full" style="flex-direction:row;align-items:center;gap:10px;font-weight:400">
      <input type="checkbox" name="consent" checked style="min-height:20px;width:20px">
      <span>You may contact me about a 60-day pilot for {_esc(name)}.</span>
    </label>
    <div class="full" style="display:flex;flex-wrap:wrap;gap:12px;align-items:center">
      <button type="submit">Request pilot access</button>
      <span class="note" id="leadCount" style="margin:0"></span>
    </div>
    <div class="full status-msg" id="pilotStatus" role="status" aria-live="polite"></div>
  </form>
</main>
<script>
(function(){{
  var slug = {json.dumps(slug)};
  var form = document.getElementById("pilotForm");
  var status = document.getElementById("pilotStatus");
  var countEl = document.getElementById("leadCount");
  fetch("/api/leads/summary?startup_slug=" + encodeURIComponent(slug))
    .then(function(r){{ return r.ok ? r.json() : null; }})
    .then(function(d){{ if(d && typeof d.total_leads === "number") countEl.textContent = d.total_leads + " pilot requests recorded."; }})
    .catch(function(){{}});
  form.addEventListener("submit", function(ev){{
    ev.preventDefault();
    var fd = new FormData(form);
    var payload = {{
      startup_slug: slug,
      email: String(fd.get("email") || "").trim(),
      name: String(fd.get("name") || "").trim(),
      organization: String(fd.get("organization") || "").trim(),
      role: String(fd.get("role") || "other"),
      use_case: String(fd.get("use_case") || "").trim(),
      consent: Boolean(form.elements.consent && form.elements.consent.checked)
    }};
    fetch("/api/leads", {{ method: "POST", headers: {{"Content-Type":"application/json"}}, body: JSON.stringify(payload) }})
      .then(function(r){{ return r.json().then(function(d){{ return {{ok:r.ok, data:d}}; }}); }})
      .then(function(res){{
        status.className = "full status-msg show";
        if(res.ok){{
          status.textContent = "Pilot request saved (reference " + res.data.lead_id + "). We will follow up by email.";
          form.reset();
          fetch("/api/events", {{ method:"POST", headers:{{"Content-Type":"application/json"}}, body: JSON.stringify({{startup_slug:slug, event_type:"pilot_submit", step:"lean_brief"}}) }}).catch(function(){{}});
        }} else {{
          status.textContent = "Could not save request: " + (res.data.error || "check your email and consent box") + ".";
        }}
      }})
      .catch(function(){{
        status.className = "full status-msg show";
        status.textContent = "Could not reach the local server. Start gateway.py or this startup server to submit live pilot requests.";
      }});
  }});
}})();
</script>
</body>
</html>
"""


def _inject_landing_pilot_section(landing_path: Path, slug: str, name: str) -> bool:
    if not landing_path.is_file():
        return False
    text = landing_path.read_text(encoding="utf-8", errors="ignore")
    marker = "<!-- NF_PILOT_INTAKE_V1 -->"
    if marker in text:
        return False
    snippet = f"""
{marker}
<section id="pilot-intake" aria-label="Request a 60-day pilot" style="max-width:960px;margin:36px auto;padding:24px;background:#fbf8f2;border:1px solid #d8ccb9;border-radius:10px;color:#211a16">
  <h2 style="margin:0 0 8px;font-size:22px;color:#2a1f19">Request a 60-day pilot for {_esc(name)}</h2>
  <p style="margin:0 0 14px;font-size:15px;color:#5c4b40">Leave your work email to test this studio with your own device numbers, or read the <a href="/docs/lean/{_esc(slug)}.html" style="color:#9b4019">Lean Canvas and 5-year plan</a>.</p>
  <form id="nfPilotForm" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px" novalidate>
    <input type="email" name="email" required aria-label="Work email" placeholder="name@organization.org" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
    <input type="text" name="organization" aria-label="Organization" placeholder="Hospital, lab, or company" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
    <select name="role" aria-label="Role" style="padding:10px 12px;border:1px solid #d8ccb9;border-radius:6px;min-height:44px;background:#fff;color:#211a16">
      <option value="engineer">Engineer</option>
      <option value="clinician">Clinician</option>
      <option value="founder">Founder</option>
      <option value="investor">Investor</option>
      <option value="regulator">Regulatory / Quality</option>
      <option value="hospital_buyer">Hospital Buyer</option>
      <option value="researcher">Researcher</option>
    </select>
    <button type="submit" style="background:#9b4019;color:#fbf8f2;border:none;border-radius:6px;padding:10px 16px;font-weight:700;cursor:pointer;min-height:44px">Request pilot</button>
  </form>
  <p id="nfPilotMsg" role="status" aria-live="polite" style="margin:10px 0 0;font-size:14px;color:#2a1f19"></p>
</section>
<script>
(function(){{
  var f = document.getElementById("nfPilotForm");
  var m = document.getElementById("nfPilotMsg");
  if(!f) return;
  f.addEventListener("submit", function(e){{
    e.preventDefault();
    var fd = new FormData(f);
    var p = {{ startup_slug: {json.dumps(slug)}, email: String(fd.get("email")||"").trim(), organization: String(fd.get("organization")||"").trim(), role: String(fd.get("role")||"engineer"), consent: true }};
    fetch("/api/leads", {{ method:"POST", headers:{{"Content-Type":"application/json"}}, body: JSON.stringify(p) }})
      .then(function(r){{ return r.json().then(function(d){{ return {{ok:r.ok, data:d}}; }}); }})
      .then(function(res){{
        m.textContent = res.ok ? ("Pilot request recorded (" + res.data.lead_id + ").") : ("Please enter a valid work email (" + (res.data.error || "invalid") + ").");
        if(res.ok) f.reset();
      }})
      .catch(function(){{ m.textContent = "Start the local server to submit live pilot requests."; }});
  }});
}})();
</script>
"""
    if "</main>" in text:
        text = text.replace("</main>", snippet + "\n</main>", 1)
    elif "</body>" in text:
        text = text.replace("</body>", snippet + "\n</body>", 1)
    else:
        text += snippet
    landing_path.write_text(text, encoding="utf-8")
    return True


def main() -> None:
    LEAN_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    startups: List[Dict[str, Any]] = manifest["startups"]

    cards_html = []
    landing_updated = 0
    for idx, item in enumerate(startups):
        slug = item["slug"]
        page_html = _render_lean_page(item, idx)
        (LEAN_DIR / f"{slug}.html").write_text(page_html, encoding="utf-8")
        if item["kind"] == "hardware_studio":
            if _inject_landing_pilot_section(ROOT / "apps" / slug / "landing.html", slug, item["name"]):
                landing_updated += 1
        kind_tag = "Hardware Studio" if item["kind"] == "hardware_studio" else "Software Product"
        cards_html.append(
            f'<article class="card"><div class="kicker">{kind_tag}</div>'
            f'<h3><a href="{_esc(slug)}.html">{_esc(item["name"])}</a></h3>'
            f'<p>{_esc(item["summary"])}</p>'
            f'<div class="links"><a href="{_esc(slug)}.html">Lean &amp; Investor Brief</a> &middot; '
            f'<a href="../decks/{_esc(slug)}.html">Deck</a> &middot; '
            f'<a href="../papers/{_esc(slug)}.html">Paper</a></div></article>'
        )

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All 61 Startup Lean Canvases &amp; Investor Briefs</title>
<meta name="description" content="Plain-language Lean Startup plans, 5-year financial estimates, risk retirement tables, and live pilot intake forms for all 61 startups.">
<style>
:root{{--bg:#f4ede1;--card:#fbf8f2;--ink:#211a16;--espresso:#2a1f19;--muted:#5c4b40;--line:#d8ccb9;--rust:#9b4019}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:Georgia,"Times New Roman",serif;line-height:1.5}}
header{{background:var(--espresso);color:#fbf8f2;padding:18px 22px}}
main{{max-width:1120px;margin:0 auto;padding:28px 18px 64px}}
h1{{margin:0 0 8px;font-size:clamp(26px,4vw,36px);color:var(--espresso)}}
p.lead{{color:var(--muted);margin:0 0 22px;font-size:17px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}}
.kicker{{font-family:system-ui,sans-serif;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--rust);font-weight:700}}
.card h3{{margin:6px 0;font-size:18px}}
.card h3 a{{color:var(--espresso);text-decoration:none}}
.card p{{margin:0 0 10px;font-size:14px;color:var(--muted)}}
.links{{font-family:system-ui,sans-serif;font-size:13px}}
.links a{{color:var(--rust);text-decoration:none;font-weight:600}}
</style>
</head>
<body>
<header><strong>NeuroForge BCI Startup Factory</strong> &middot; 61 Lean Canvases &amp; Investor Briefs</header>
<main>
  <h1>All 61 Startup Lean Canvases and Investor Briefs</h1>
  <p class="lead">Every startup has a one-page problem and solution summary, a 14-day buyer test plan, a 5-year financial estimate, a top-5 risk table, and a live 60-day pilot request form.</p>
  <div class="grid">
    {"".join(cards_html)}
  </div>
</main>
</body>
</html>
"""
    (LEAN_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print(json.dumps({"status": "OK", "lean_pages_written": len(startups), "landing_pages_updated": landing_updated}, indent=2))


if __name__ == "__main__":
    main()
