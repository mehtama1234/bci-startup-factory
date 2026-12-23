"""Premium visual pass for the master decks with static slide markup.

Gives every text-only slide a purpose-picked visual (data chart, flow diagram or 2.5D illustration) built from
docs/atlas_data/*.json, plus speaker notes revealed with N. Idempotent (<!-- pw:NAME --> markers).

Usage:  python scripts/enhance_master_decks.py
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import premium_svg as P  # noqa: E402
import build_premium_visuals as V  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
D = lambda n: json.loads((DOCS / "atlas_data" / n).read_text(encoding="utf-8"))  # noqa: E731


def art(img: str, cap: str) -> tuple:
    return (f'<img class="pw-slide-art" src="../sd-kit/illustrations/{img}" alt="{P.esc(cap)}" width="1344" height="756" loading="lazy" decoding="async" />', cap)


def visuals() -> dict:
    S = D("startups.json")["startups"]
    reg = D("regulatory_reimbursement.json")
    cap = D("capital_ma.json")
    sup = D("supply_chain_sites.json")
    tri = D("clinical_trials.json")["trials"]
    lit = D("literature.json")["entries"]
    pat = D("patents.json")["layers"]
    names = {s["id"]: s["name"] for s in S}
    V_ = {}
    V_["platform"] = art("platform_01_shared_core.jpg", "One shared engineering core feeds chip design, surgery planning, hospital billing and the evidence file.")
    V_["skull"] = art("course_01_skull_barrier.jpg", "The layers between the outside world and the brain decide how much surgery a device needs.")
    V_["chip"] = art("course_02_chip_heat_wall.jpg", "A coin-sized sealed implant: every milliwatt the chip uses turns into heat next to brain tissue.")
    V_["home"] = art("course_03_hospital_to_home.jpg", "From lab to living room: a device has to work for nurses and family caregivers, not only engineers.")
    V_["scar"] = art("course_04_soft_threads_scar.jpg", "Scar tissue around stiff electrodes is one reason brain signals drift week to week.")
    V_["seal"] = art("course_06_titanium_mri_seal.jpg", "The sealed titanium and ceramic capsule has to survive MRIs, falls, fever and years in body fluid.")
    V_["gantt"] = (V.gantt_svg(reg, S) + V.GANTT_LEGEND, "Starting in 2026: typical years to FDA clearance and first insurer payment on each path.")
    V_["ladder"] = (V.ladder_svg(), "Three waves: fast-cash tools reach revenue first and help fund the long implant programs.")
    V_["scatter"] = (P.scatter_2x2(S, link_prefix="../", link_dir="memos/", width=620, height=400, svg_id="pw-dk-sc")
                     + '<ul class="pw-legend"><li><span class="pw-key pw-key--ours"></span>15 studio concepts</li><li><span class="pw-key pw-key--peer"></span>23 real-world companies</li></ul>',
                     "All 38 companies by surgical depth and signal clarity. Click a dot to open its memo.")
    V_["stage"] = (V.mix_charts(S).replace('<div class="pw-grid" style="margin-top:14px;">', '<div class="pw-grid">'), "What kind of device each company makes, and how far along the evidence is.")
    V_["thermal"] = (V.thermal_svg(), "A 1,024-channel implant: raw radio fails the ~35 mW heat limit; compressing on the chip passes.")
    for cid in ("icu", "vein"):
        c = next(c for c in V.HOSPITAL_CASES if c["id"] == cid)
        V_[f"wf-{cid}"] = (V.waterfall_svg(c), f"{c['name']}: what the hospital keeps per patient ({c['codes']}). Example numbers, not real sales.")
    rows = sorted(((l["name"], l["crowdedness_score_0_to_100"], f'{l["white_space_score_0_to_100"]}/100 open room') for l in pat), key=lambda r: -r[1])
    V_["patents"] = (P.hbar(rows, "Patent crowding by technology layer", fmt=lambda v: f"{v:g}/100", accent=0), "How crowded each technology area is with other companies' patents (0 to 100). The most crowded is marked.")
    mods = Counter(t.get("modality_label") or t["modality"] for t in tri)
    rows = [(k, v, "") for k, v in mods.most_common(8)]
    V_["trials"] = (P.hbar(rows, "Verified human trials by device type", accent=0), f"{len(tri)} real human trials from the US government trial register, grouped by kind of device.")
    rd = Counter(e.get("translation_readiness", "unknown") for e in lit)
    rows = [(k.replace("_", " ").capitalize(), v, "") for k, v in rd.most_common()]
    V_["science"] = (P.hbar(rows, "Science readiness of linked papers", accent=0), f"{len(lit)} linked papers by how close they are to the clinic.")
    comps = [(c["name"], P.money_amount(c.get("headline_capital", "")), c.get("market_status", "")) for c in cap["public_and_private_comps"]]
    comps = sorted([c for c in comps if c[1]], key=lambda r: -r[1])
    V_["comps"] = (P.hbar(comps, "Headline capital raised by real-world peers ($M)", fmt=lambda v: f"${v:,.0f}M" if v < 1000 else f"${v / 1000:.1f}B", label_w=200),
                   "Headline capital at real-world peers (public records). Bigger rounds follow hospital revenue.")
    acq = [(a["name"], P.money_amount(a.get("verified_ma_benchmark", "")), a.get("core_franchise", "")[:46]) for a in cap["strategic_acquirers"]]
    acq = sorted([a for a in acq if a[1]], key=lambda r: -r[1])
    V_["acquirers"] = (P.hbar(acq, "Verified neurotech acquisition benchmarks ($M)", fmt=lambda v: f"${v:,.0f}M" if v < 1000 else f"${v / 1000:.1f}B", accent=0, label_w=200),
                       "Largest verified neurotech deal per strategic buyer (public records).")
    rows = sorted(((n["name"][:38], n["typical_lead_time_weeks"], f'bottleneck risk {n["bottleneck_risk_0_to_100"]}/100') for n in sup["supply_chain_nodes"]), key=lambda r: -r[1])
    V_["supply"] = (P.hbar(rows, "Supply-chain lead times (weeks)", fmt=lambda v: f"{v:g} wk", accent=0, label_w=260), "Typical lead time for each critical supplier. Plan the longest first.")
    sites = [(s["name"][:40], 1, s.get("location", "")) for s in sup["clinical_trial_sites"]]
    V_["sites"] = (P.flow([(s[0].split("(")[0].strip()[:18], s[2]) for s in sites[:4]], "Anchor neurosurgery trial sites"), "Four of the six anchor trial sites in the atlas (supply_chain_sites.json).")
    pths = Counter((reg_p.get("fda_pathway_id")) for reg_p in reg["startup_regulatory_profiles"])
    rows = [(P.PATH_PLAIN.get(k, k).split(":")[0], v, "") for k, v in pths.most_common()]
    V_["paths"] = (P.hbar(rows, "Studio concepts per FDA path", accent=len(rows) - 1 if rows else -1), "Each of the 15 studio concepts mapped to one FDA path and one hospital payment rail.")
    codes = [(c["code"][:34], len(c.get("maps_to_our_startups", [])) + len(c.get("active_users", [])), ", ".join(c.get("active_users", [])[:2])) for c in reg["reimbursement_codes"]]
    codes.sort(key=lambda r: -r[1])
    V_["codes"] = (P.hbar(codes[:7], "Existing billing codes and how many companies use them", accent=0, label_w=250), "Existing US billing codes, by how many atlas companies already use or plan to use each.")
    tiers = Counter(p["evidence_tier"] for s in S for p in s.get("provenance", []))
    TIER_PLAIN = {"verified_primary_public": "Public records", "verified_local_repo": "Checked in our own files",
                  "in_silico_engineering_model": "Computer model", "illustrative_commercial_model": "Example business numbers"}
    V_["tiers"] = (P.hbar([(TIER_PLAIN.get(k, k), v, "") for k, v in tiers.most_common()], "Evidence records by tier", accent=-1, label_w=260), "Every record in the atlas carries one evidence tier, so facts and models never mix.")
    V_["sdk"] = (P.flow([("9 JSON files", "atlas_data: companies, trials, patents, pay"), ("Python SDK", "zero-dependency CLI and library"), ("MCP server", "8 JSON-RPC tools for AI agents"), ("111 pages", "decks, memos, labs and papers")], "How the data reaches every page and tool"),
                "One set of data files feeds the CLI, the MCP server and every page.")
    V_["hash"] = (P.flow([("Edit data", "a change to any atlas JSON file"), ("SHA-256", "hash recorded in atlas_manifest.json"), ("verify", "CLI recomputes every hash"), ("Pass or stop", "any mismatch blocks the release")], "How silent data drift is caught", accent=3),
                 "Any edit that is not re-hashed fails verification before release.")
    V_["gates"] = (P.flow([("Release audit", "111 pages, links, clichés, CLI"), ("Atlas E2E", "data, MCP, contrast checks"), ("Full-stack E2E", "backend, sharing, audit log"), ("DPR-2 visual", "desktop and phone screenshots")], "Four gates every commit passes", accent=3),
                  "Four automated gates run before anything ships.")
    V_["security"] = (P.flow([("Implant", "signs every packet"), ("Encrypted radio", "rejects unknown senders"), ("Patient phone", "keys stay on the device"), ("Clinic cloud", "patient owns the brain data")], "How brain data stays protected", accent=1),
                     "Each hop checks who is talking before any data or command moves.")
    V_["escrow"] = (V.limits_strip("The removal fund check", [("Removal fund per patient", "≥ $15,000", 30, 15, "min", "$k", "No money set aside to take the device out safely.", "briefcase")]).replace('sd-kit/icons', '../sd-kit/icons'),
                   "If a startup shuts down, a funded removal plan protects implanted patients.")
    V_["drift"] = (V.limits_strip("The decoder floor", [("Accuracy on day 365", "≥ 75%", 100, 75, "min", "%", "Patients cannot rely on it at home.", "line-chart")]).replace('sd-kit/icons', '../sd-kit/icons'),
                  "A decoder has to stay above 75% accuracy a year after surgery to be usable at home.")
    return V_


PLAN = {
    "studio-investor-deck.html": {1: "platform", 2: "gantt", 5: "comps", 6: "patents", 7: "science", 8: "trials", 9: "paths", 10: "acquirers", 11: "supply", 12: "ladder"},
    "hospital-acquirer-deck.html": {1: "home", 2: "wf-icu", 3: "codes", 4: "wf-vein", 5: "stage", 6: "trials", 7: "sites", 8: "acquirers", 9: "comps", 10: "platform"},
    "technical-regulatory-deck.html": {1: "platform", 2: "thermal", 3: "seal", 4: "chip", 6: "supply", 7: "sdk", 8: "hash", 9: "tiers", 10: "gates"},
    "real-world-hard-questions-deck.html": {1: "skull", 4: "home", 5: "drift", 6: "seal", 7: "security", 8: "escrow", 9: "platform", 10: "scatter"},
}

DECK_CSS = """
.pw-slide-vis { margin-top: 14px; }
.pw-slide-vis .pw-card { background: var(--sand); }
.pw-slide-vis .pw-card { max-width: 760px; }
.pw-slide-art { display: block; width: 100%; max-width: 760px; max-height: 250px; object-fit: cover; border-radius: 6px; border: 1px solid var(--line); background: var(--sand); }
.pw-slide-cap { margin: 6px 0 0; font-size: 12.5px; color: var(--muted); }
.slide--cover .pw-slide-cap { color: var(--on-espresso-muted); }
.slide--cover .pw-slide-vis .pw-card { background: rgba(251,247,240,0.06); border-color: rgba(227,185,143,0.3); }
body.stage-mode .pw-slide-vis .pw-svg { max-height: 240px; }
.pw-slide-vis .pw-grid .pw-svg { max-height: 220px; }
body.grid-mode .pw-slide-vis, body.grid-mode .pw-notes { display: none !important; }
.pw-notes { display: none; margin-top: 12px; padding: 12px 14px; border-left: 3px solid var(--rust); background: var(--paper); border-radius: 4px; font-size: 14px; color: var(--ink); }
.pw-notes b { font-family: var(--font-mono); font-size: 11px; letter-spacing: .1em; color: var(--muted); display: block; margin-bottom: 3px; }
body.pw-show-notes .slide.is-active .pw-notes { display: block; }
@media print { .pw-notes { display: none !important; } .pw-slide-vis { break-inside: avoid; } }
"""

NOTES_JS = """<script>(function(){var b=document.createElement('button');b.type='button';b.className='pub-btn';b.id='pwNotesBtn';b.textContent='Notes (N)';
var bar=document.querySelector('.pub-top div:last-child');if(bar)bar.insertBefore(b,bar.firstChild);
function t(){var on=document.body.classList.toggle('pw-show-notes');b.setAttribute('aria-pressed',on?'true':'false');}
b.addEventListener('click',t);document.addEventListener('keydown',function(e){if(e.target&&/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;if(e.key==='n'||e.key==='N')t();});})();</script>"""


def _plain(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("  ", " ").strip()


def notes_for(sec: str, cap: str) -> str:
    h = re.search(r"<h[12][^>]*>(.*?)</h[12]>", sec, flags=re.S)
    head = _plain(h.group(1)) if h else ""
    paras = [_plain(p) for p in re.findall(r"<p(?![^>]*slide-kicker)[^>]*>(.*?)</p>", sec, flags=re.S)]
    paras = [p for p in paras if len(p) > 40 and "pw-slide-cap" not in p]
    first = re.split(r"(?<=[.!?])\s", paras[0])[0] if paras else ""
    parts = [f"Main point: {head}."] + ([f"Say it plainly: {first}"] if first else []) + ([f"Point at the figure: {cap}"] if cap else [])
    return '<aside class="pw-notes"><b>SPEAKER NOTES</b>' + P.esc(" ".join(parts)) + "</aside>"


def enhance(name: str, plan: dict, lib: dict) -> int:
    p = DOCS / "decks" / name
    txt = p.read_text(encoding="utf-8")
    for n in ("vis", "notes", "notes-js"):
        txt = V._strip(txt, n)
    txt = V._strip(txt, "deck-css")
    if "premium-wow.css" not in txt:
        txt = txt.replace('<link rel="stylesheet" href="../sd-kit/bci-sense-board.css" />', '<link rel="stylesheet" href="../sd-kit/bci-sense-board.css" />\n  <link rel="stylesheet" href="../sd-kit/premium-wow.css" />', 1)
    i = txt.rindex("</style>")
    txt = txt[:i].rstrip() + "\n" + V._css_block("deck-css", DECK_CSS) + "\n  " + txt[i:]
    out, pos, idx, added = [], 0, 0, 0
    for m in re.finditer(r'<section class="slide[^"]*"[^>]*>(.*?)</section>', txt, flags=re.S):
        idx += 1
        sec = m.group(1)
        key = plan.get(idx)
        cap = ""
        inject = ""
        dense = len(_plain(sec)) > 1000  # already a 4-6 card comparison grid: leave room on the stage
        if key and not dense and not any(k in sec for k in ("<svg", "<img", "<table")):
            body, cap = lib[key]
            inner = body if body.startswith("<img") else '<div class="pw-card">' + body + "</div>"
            inject = V._block("vis", '<div class="pw-slide-vis">' + inner + '<p class="pw-slide-cap">' + P.esc(cap) + "</p></div>")
            added += 1
        notes = V._block("notes", notes_for(sec, cap))
        foot = sec.rfind('<div class="slide-foot"')
        new_sec = (sec[:foot] + inject + notes + sec[foot:]) if foot != -1 else (sec + inject + notes)
        out.append(txt[pos:m.start(1)] + new_sec)
        pos = m.end(1)
    out.append(txt[pos:])
    txt = "".join(out)
    k = txt.rindex("</body>")
    txt = txt[:k].rstrip() + "\n" + V._block("notes-js", NOTES_JS) + "\n" + txt[k:]
    txt = re.sub(r"(columns\.svg'\);\" aria-hidden=\"true\"></span>) All 19 Decks</a>", r"\1 All 44 Decks</a>", txt)
    p.write_text(txt, encoding="utf-8")
    return added


def main() -> int:
    lib = visuals()
    report = {name: enhance(name, plan, lib) for name, plan in PLAN.items()}
    print(json.dumps({"status": "PASS", "visuals_added": report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
