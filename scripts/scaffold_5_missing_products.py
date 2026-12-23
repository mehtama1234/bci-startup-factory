"""Scaffold and deepen the 5 house-style software product apps & backends to full reference UX depth:
- neurocaregiver-ops
- neurodata-coop
- neuroexplant-chain
- neuroinsure-risk
- neurovbc-outcomes

Matches `products/neurobaro-cardio/index.html` House Style:
- Exact House design tokens (light & dark), hand-drawn SVG mark, single-rust `.where` stepper
- Custom inline SVG threshold/margin gauge with diagonal-hatched danger/unclear zone & live redraw
- Two 1-click domain presets (passing example vs. flagged example)
- Interactive clickable row strip + mobile-responsive row-by-row Server vs. Screen breakdown table
- Honest limits & background `<details class="fold">` + standalone `_shared_saas` server.py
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
        "lede": "For study coordinators and research nurses running a home brain-device study. Paste one week of tasks, tap any missed tile to see how one task shifts the week, and spot overload early.",
        "fold_q": "What happens at the kitchen table in a home study?",
        "fold_a": "A family member charges, fits, and reconnects the brain headset every day. When small tasks pile up, caregivers quietly drop out of the study. Counting tasks against an 85% line gives the study nurse an early prompt to call and help—never a grade.",
        "cannot_show": "A week can sit at 100% while the caregiver is exhausted. This check counts completed tasks only; it does not measure stress, sleep loss, or how hard each fitting felt.",
        "rule_label": "85% line",
        "threshold": 85.0,
        "block_any": False,
        "sample_pass": "day,task,status\nMon,Charge headset,done\nMon,Fit headband,done\nTue,Charge headset,done\nWed,Fix lost connection,fail\nThu,Charge headset,done\nFri,Fit headband,done\nSat,Charge headset,done\nSun,Weekly check-in,done",
        "sample_fail": "day,task,status\nMon,Charge headset,done\nMon,Fit headband,fail\nTue,Charge headset,done\nWed,Fix lost connection,fail\nThu,Charge headset,pending\nFri,Fit headband,done\nSat,Charge headset,done\nSun,Weekly check-in,fail",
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
        "lede": "For research data managers pooling brain recordings across labs. Four words block on the server (fail, error, rejected, denied). Withdrawn and blank rows are flagged here as check needed.",
        "fold_q": "Why does one row hold the entire recording batch?",
        "fold_a": "Sharing even one brain recording after a donor withdrew consent violates hospital ethics board (IRB) rules. The server blocks on four explicit words, while this screen also catches withdrawn, revoked, and blank cells before files leave.",
        "cannot_show": "This check reads only the status column. It does not inspect raw EEG/neural files, verify donor signatures, or check consent expiry dates.",
        "rule_label": "Zero blocking rows",
        "threshold": 100.0,
        "block_any": True,
        "sample_pass": "donor_id,recording_batch,status\nD-101,EEG-2026-A,pass\nD-102,EEG-2026-A,pass\nD-103,EEG-2026-A,pass\nD-104,EEG-2026-A,pass\nD-105,EEG-2026-A,pass",
        "sample_fail": "donor_id,recording_batch,status\nD-101,EEG-2026-A,pass\nD-102,EEG-2026-A,pass\nD-103,EEG-2026-A,denied\nD-104,EEG-2026-A,withdrawn\nD-105,EEG-2026-A,",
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
        "lede": "For quality engineers receiving a removed brain implant at the failure lab. Compare what the server saved against what this screen flags before opening the sterile package.",
        "fold_q": "Why does chain of custody matter for a removed implant?",
        "fold_a": "A removed implant travels from the operating room through sterile packing and courier handoffs to the failure lab. If a seal breaks or a temperature logger fails in transit, lab findings on why the device stopped working become unreliable.",
        "cannot_show": "This check does not validate timestamps, courier signatures, or biological contamination swabs. It checks the status column of each handling link only.",
        "rule_label": "Zero broken links",
        "threshold": 100.0,
        "block_any": True,
        "sample_pass": "step,handling_stage,status\n1,OR removal & saline rinse,pass\n2,Double sterile pouch seal,pass\n3,Biohazard courier handoff,pass\n4,Temperature logger check,pass\n5,Seal checked on arrival,pass\n6,Failure lab intake,pass",
        "sample_fail": "step,handling_stage,status\n1,OR removal & saline rinse,pass\n2,Double sterile pouch seal,pass\n3,Biohazard courier handoff,pass\n4,Temperature logger check,pending\n5,Seal checked on arrival,fail\n6,Failure lab intake,failed",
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
        "lede": "For clinical-trial underwriters reviewing a new implant's bench-test spreadsheet. The 90% line is fixed in code—not set by an insurer or actuary—and unclear rows are never counted as clean passes.",
        "fold_q": "Why check unclear words separately from failures?",
        "fold_a": "Simple scripts only fail rows containing fail, error, rejected, or denied. A spreadsheet full of blank cells or 'pending' rows could falsely appear above 90%. This screen separates strict passes from unclear rows so an actuary sees what the 90% pass actually rests on.",
        "cannot_show": "This tool gives no insurance quote, premium, or underwriting advice. A licensed actuary and medical engineer must review the underlying test protocols.",
        "rule_label": "90% line",
        "threshold": 90.0,
        "block_any": False,
        "sample_pass": "test_id,bench_test,status\nT-01,2.0C thermal soak,pass\nT-02,Hermetic helium leak,pass\nT-03,3T MRI tip heating,pass\nT-04,Charge balance 100M,pass\nT-05,Flex fatigue 5yr,fail\nT-06,Battery cutoff,pass\nT-07,RF AES-256 link,pass\nT-08,Saltwater 37C soak,pass\nT-09,Drop shock,pass\nT-10,Firmware rollback,pass",
        "sample_fail": "test_id,bench_test,status\nT-01,2.0C thermal soak,pass\nT-02,Hermetic helium leak,fail\nT-03,3T MRI tip heating,pending\nT-04,Charge balance 100M,pass\nT-05,Flex fatigue 5yr,fail\nT-06,Battery cutoff,pass\nT-07,RF AES-256 link,\nT-08,Saltwater 37C soak,pass\nT-09,Drop shock,pass\nT-10,Firmware rollback,pass",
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
        "lede": "For market-access and clinical-ops leads preparing for value-based care contracts (where part of payment depends on patients hitting agreed rehab goals). Inspect every row and see rows to spare or rows short.",
        "fold_q": "What is a value-based care (VBC) milestone batch?",
        "fold_a": "In outcomes-based hospital or payer agreements, payment can depend on a share of patients reaching functional milestones—such as independent typing or daily home use at 90 days. This check counts clean passes, explicit fails, and unclear rows side by side.",
        "cannot_show": "This check counts status rows only. It does not calculate contract payouts, verify clinical notes, or replace payer auditing.",
        "rule_label": "85% line",
        "threshold": 85.0,
        "block_any": False,
        "sample_pass": "patient_row,milestone,status\nR-01,Independent typing 15 WPM,pass\nR-02,Cursor click accuracy >=90%,pass\nR-03,Home setup under 10 min,pass\nR-04,30-day zero adverse event,pass\nR-05,Daily home use >=4 hrs,fail\nR-06,Caregiver handoff complete,pass\nR-07,60-day signal stability,pass\nR-08,90-day speech clarity,pass\nR-09,Follow-up clinic check,pass\nR-10,90-day retention,pass",
        "sample_fail": "patient_row,milestone,status\nR-01,Independent typing 15 WPM,pass\nR-02,Cursor click accuracy >=90%,fail\nR-03,Home setup under 10 min,pass\nR-04,30-day zero adverse event,pass\nR-05,Daily home use >=4 hrs,fail\nR-06,Caregiver handoff complete,pending\nR-07,60-day signal stability,pass\nR-08,90-day speech clarity,fail\nR-09,Follow-up clinic check,pass\nR-10,90-day retention,pass",
        "mark_svg": '<path d="M4 28 h8 v-6 h8 v-6 h9" fill="none" stroke="currentColor" stroke-width="1.6"/><line x1="3" y1="19" x2="31" y2="19" stroke="currentColor" stroke-width="1.3" stroke-dasharray="3 2"/><path d="M23 11 l2 2 l4 -4" fill="none" stroke="currentColor" stroke-width="1.5"/>',
        "price_pro": 899,
        "price_ent": 3199,
    },
]


def render_html(s: dict) -> str:
    slug = s["slug"]
    pass_js = s["sample_pass"].replace("\n", "\\n")
    fail_js = s["sample_fail"].replace("\n", "\\n")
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
      --t-label:.875rem;--t-body:1rem;--t-read:1.125rem;--t-h3:1.375rem;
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
    .sr{{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}}
    .skip{{position:absolute;left:var(--gutter);top:-100px;background:var(--ink);color:var(--paper);padding:var(--s1) var(--s2);min-height:var(--hit);display:inline-flex;align-items:center;z-index:60}}
    .skip:focus{{top:var(--s1)}}
    .appbar{{display:flex;align-items:center;flex-wrap:wrap;gap:var(--s1) var(--s3);min-height:var(--bar-h);padding:var(--s0) var(--s3);background:var(--bar);color:var(--on-bar)}}
    .brand{{display:inline-flex;align-items:center;gap:var(--s15);min-height:var(--hit);color:inherit;text-decoration:none}}
    .mark{{display:block;color:inherit;overflow:visible;width:252px;height:40px}}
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
    .steps li[data-state=done] .n{{background:var(--ink);color:var(--paper)}}
    .steps li[aria-current=step]{{color:var(--ink);font-weight:600;border-bottom-color:var(--rust)}}
    main{{max-width:var(--page-w);margin:0 auto;padding:var(--s4) var(--gutter) var(--s5)}}
    .kicker{{margin:0 0 var(--s1);font:500 var(--t-label)/1.4 var(--font-mono);letter-spacing:var(--track-kicker);text-transform:uppercase;color:var(--mute)}}
    h1{{font:400 var(--t-board)/1.12 var(--font-display);margin:0 0 var(--s15);max-width:26ch}}
    h1 em{{font-style:italic}}
    .lede{{font-size:var(--t-read);max-width:60ch;margin:0 0 var(--s15);color:var(--mute)}}
    .fold{{border-top:1px solid var(--line);border-bottom:1px solid var(--line);max-width:var(--measure);margin:var(--s2) 0 0}}
    .fold>summary{{list-style:none;cursor:pointer;display:flex;align-items:center;gap:var(--s1);min-height:var(--hit);font:500 var(--t-body)/1.3 var(--font-ui)}}
    .fold>summary::-webkit-details-marker{{display:none}}
    .fold>summary::before{{content:"[+";color:var(--quiet)}}
    .fold>summary::after{{content:"]";color:var(--quiet);margin-left:auto}}
    .fold[open]>summary::before{{content:"[\\2212"}}
    .fold__body{{padding:0 0 var(--s2);color:var(--mute)}}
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
    .panel h2{{font:400 var(--t-panel)/1.15 var(--font-display);margin:0 0 var(--s1)}}
    .panel__sub{{font:400 var(--t-label)/1.45 var(--font-ui);color:var(--mute);margin:0 0 var(--s15)}}
    label{{display:block;font:600 var(--t-body)/1.35 var(--font-ui);margin-bottom:var(--s0)}}
    textarea{{width:100%;padding:var(--s15);font:400 .9rem/1.45 var(--font-mono);border-radius:var(--r);border:1.25px solid var(--line-strong);background:var(--paper);color:var(--ink)}}
    .acts{{display:flex;flex-wrap:wrap;gap:var(--s1);margin-top:var(--s2)}}
    .btn{{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 var(--s2);border-radius:0;font:600 var(--t-label)/1.1 var(--font-ui);background:var(--ink);color:var(--paper);border:1.25px solid var(--ink);cursor:pointer;box-shadow:0 2px 0 0 color-mix(in srgb,var(--ink) 35%,transparent)}}
    .btn:active{{transform:translateY(2px);box-shadow:none}}
    .btn--ghost{{background:transparent;color:var(--ink);box-shadow:0 2px 0 0 var(--hair-2)}}
    .btn--ghost:hover{{background:var(--sand)}}
    .verdict{{border:1.25px solid var(--ink);border-radius:var(--r);padding:var(--s2);margin-bottom:var(--s2);background:var(--paper)}}
    .verdict.fail{{border:4px double var(--ink)}}
    .verdict strong{{display:block;font:400 var(--t-h3)/1.25 var(--font-display)}}
    .verdict p{{margin:var(--s0) 0 0}}
    .gauge{{margin:0 0 var(--s2);padding:var(--s15) 0 0;border-top:1px solid var(--line)}}
    .gauge__head{{display:flex;justify-content:space-between;align-items:baseline;gap:var(--s1);flex-wrap:wrap}}
    .gauge svg{{display:block;width:100%;height:auto;margin:var(--s1) 0}}
    .pill{{display:inline-flex;align-items:center;padding:2px var(--s15);border:1px solid var(--hair-2);border-radius:999px;font:500 .8rem/1.5 var(--font-ui);background:var(--card);color:var(--ink)}}
    .pill--past{{border:3px double var(--ink);font-weight:700}}
    .pill--check{{border-style:dashed;background:var(--hatch-ground);color:var(--mute)}}
    .strip{{display:flex;flex-wrap:wrap;gap:6px;margin:var(--s15) 0 var(--s2)}}
    .tile{{padding:6px 10px;border-radius:4px;border:1.25px solid var(--ink);font:500 .82rem/1.2 var(--font-mono);cursor:pointer;background:var(--ink);color:var(--paper)}}
    .tile.is-fail{{background:transparent;color:var(--ink);border:2px double var(--ink)}}
    .tile.is-check{{background:repeating-linear-gradient(135deg,transparent 0 5px,color-mix(in srgb,var(--hatch-line) 32%,transparent) 5px 6.5px),var(--card);color:var(--ink);border-style:dashed}}
    table{{width:100%;border-collapse:collapse;font:400 .92rem/1.4 var(--font-ui)}}
    th,td{{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}}
    th{{font:500 .78rem/1.3 var(--font-mono);letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}}
    .notice{{border:1.25px dashed var(--hair-2);background:var(--sand);border-radius:var(--r);padding:var(--s15) var(--s2);font:400 var(--t-label)/1.5 var(--font-ui);color:var(--mute)}}
    .note{{font:400 var(--t-label)/1.45 var(--font-ui);color:var(--mute);margin:var(--s1) 0 0}}
    @media print{{.appbar,.where,.no-print{{display:none!important}}body{{background:#fff;color:#000}}.panel{{box-shadow:none}}}}
  </style>
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <svg width="0" height="0" class="sr" aria-hidden="true" focusable="false"><defs><pattern id="hk-hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="5" stroke="currentColor" stroke-width="1.2"></line></pattern></defs></svg>

  <header class="appbar no-print">
    <a class="brand" href="/products/{slug}">
      <svg class="mark" viewBox="0 0 252 40" aria-hidden="true">
        {s["mark_svg"]}
        <text x="42" y="21">{s["serif"]}</text>
        <text x="42" y="34" class="mark__tag">{s["mono"]}</text>
      </svg>
    </a>
    <span class="bar-pill">Prototype · not tested with users</span>
    <div class="appbar__end">
      <a class="bar-link" href="/docs/products/{slug}.html">Overview</a>
      <a class="bar-link" href="/explore.html">All 60 ideas</a>
      <button type="button" class="bar-btn" id="themeBtn">Dark mode</button>
    </div>
  </header>

  <nav class="where no-print" aria-label="Steps">
    <span class="where__k">You are at</span>
    <b class="where__now">{s["name"]}</b>
    <ol class="steps" id="steps">
      <li data-st="1" aria-current="step"><span class="n">1</span>Load or paste CSV</li>
      <li data-st="2"><span class="n">2</span>Inspect gauge &amp; tiles</li>
      <li data-st="3"><span class="n">3</span>Review server vs. screen</li>
      <li data-st="4"><span class="n">4</span>Download or print</li>
    </ol>
  </nav>

  <main id="main">
    <p class="kicker">{s["kicker"]}</p>
    <h1>{s["h1"]}</h1>
    <p class="lede">{s["lede"]}</p>
    <details class="fold">
      <summary>{s["fold_q"]}</summary>
      <div class="fold__body"><p>{s["fold_a"]}</p></div>
    </details>

    <dl class="counts">
      <div><dt>Rows checked</dt><dd><b class="fig" id="c-total">0</b><span>from the pasted CSV list</span></dd></div>
      <div><dt>Strict pass share</dt><dd><b class="fig" id="c-pct">0%</b><span>against {s["rule_label"]}</span></dd></div>
      <div><dt>Unclear / blank</dt><dd><b class="fig" id="c-unclear">0</b><span>never auto-cleared</span></dd></div>
      <div data-state="notrun"><dt>Real-world trials</dt><dd><b class="fig">None</b><span>prototype only; not approved</span></dd></div>
    </dl>

    <div class="grid">
      <section class="panel">
        <h2>1. Load an example or paste CSV</h2>
        <p class="panel__sub">Use made-up rows only. Blocking words: <code>fail</code>, <code>error</code>, <code>rejected</code>, <code>denied</code>.</p>
        <label for="csv-in">CSV rows (must include a <code>status</code> column)</label>
        <textarea id="csv-in" rows="12">{s["sample_pass"]}</textarea>
        <div class="acts no-print">
          <button type="button" class="btn" id="btn-run">Run check</button>
          <button type="button" class="btn btn--ghost" id="btn-ex-pass">Use passing example</button>
          <button type="button" class="btn btn--ghost" id="btn-ex-fail">Use flagged example</button>
        </div>
        <div class="acts no-print">
          <button type="button" class="btn btn--ghost" id="btn-dl">Download report (.txt)</button>
          <button type="button" class="btn btn--ghost" onclick="window.print()">Print PDF</button>
        </div>
      </section>

      <section class="panel">
        <h2>2. Live gauge &amp; interactive row strip</h2>
        <div class="verdict" id="verdict-box">
          <strong id="verdict-title">Run check to inspect rows</strong>
          <p id="verdict-desc"></p>
        </div>

        <div class="gauge">
          <div class="gauge__head"><b>Position against {s["rule_label"]}</b><span class="pill" id="gauge-pill">Checking</span></div>
          <svg id="gauge-svg" viewBox="0 0 360 96" role="img" aria-label="Horizontal pass rate gauge against threshold line"></svg>
          <p class="note" id="gauge-room"></p>
        </div>

        <p class="note">Tap any tile below to cycle its status (<code>pass</code> &rarr; <code>fail</code> &rarr; <code>pending</code> &rarr; <code>pass</code>) and watch the verdict and gauge redraw immediately:</p>
        <div class="strip" id="row-strip"></div>
        <p class="note" id="server-receipt"></p>
      </section>
    </div>

    <section class="panel">
      <h2>3. Row-by-row breakdown: server rule vs. this screen</h2>
      <p class="panel__sub">Notice the honest difference: the server blocks only on four explicit words, while this screen also flags blank or unclear words so nothing passes silently.</p>
      <table>
        <thead><tr><th>Row</th><th>Item</th><th>Raw status</th><th>Server rule</th><th>This screen</th></tr></thead>
        <tbody id="row-table"></tbody>
      </table>
    </section>

    <section class="notice">
      <strong>What this check cannot show:</strong> {s["cannot_show"]}
    </section>
  </main>

  <script>
    (function () {{
      var BLOCK = {{ fail: 1, error: 1, rejected: 1, denied: 1 }};
      var CLEAR = {{ pass: 1, done: 1, ok: 1, passed: 1 }};
      var THRESH = {s["threshold"]};
      var BLOCK_ANY = {"true" if s["block_any"] else "false"};
      var SLUG = "{slug}";
      var SAMPLE_PASS = "{pass_js}";
      var SAMPLE_FAIL = "{fail_js}";
      var csvEl = document.getElementById("csv-in");

      window.registerUser = function (email) {{ return Promise.resolve({{ ok: true, email: email || "demo@local" }}); }};
      window.downloadFile = function (filename, text) {{
        var blob = new Blob([text], {{ type: "text/plain;charset=utf-8" }});
        var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = filename; a.click();
      }};

      function setStep(n) {{
        document.querySelectorAll("#steps li").forEach(function (li) {{
          var s = parseInt(li.getAttribute("data-st"), 10);
          li.removeAttribute("aria-current");
          li.removeAttribute("data-state");
          if (s < n) li.setAttribute("data-state", "done");
          if (s === n) li.setAttribute("aria-current", "step");
        }});
      }}

      function esc(t) {{ return String(t || "").replace(/[&<>"]/g, function (c) {{ return ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }})[c]; }}); }}

      function parseRows() {{
        var lines = (csvEl.value || "").trim().split(/\\r?\\n/).filter(Boolean);
        if (lines.length < 2) return [];
        var hdr = lines[0].split(",").map(function (h) {{ return h.trim().toLowerCase(); }});
        var si = hdr.indexOf("status");
        if (si < 0) si = hdr.length - 1;
        return lines.slice(1).map(function (ln, idx) {{
          var cols = ln.split(",");
          var st = (cols[si] || "").trim().toLowerCase();
          return {{ idx: idx, cols: cols, si: si, id: (cols[0] || ("Row " + (idx + 1))).trim(), item: (cols[1] || "").trim(), status: st }};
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

      function drawGauge(total, passed, unclear, blocked, pct) {{
        var svg = document.getElementById("gauge-svg");
        var W = 336, X0 = 12;
        var passW = total ? (passed / total) * W : 0;
        var uncW = total ? (unclear / total) * W : 0;
        var blkW = total ? (blocked / total) * W : 0;
        var limX = X0 + (Math.min(99, THRESH) / 100) * W;
        svg.innerHTML =
          '<rect x="' + X0 + '" y="22" width="' + W + '" height="34" rx="4" fill="var(--sand)" stroke="var(--line-strong)" stroke-width="1"/>'
          + '<rect x="' + X0 + '" y="22" width="' + passW.toFixed(1) + '" height="34" fill="var(--ink)"/>'
          + '<rect x="' + (X0 + passW).toFixed(1) + '" y="22" width="' + uncW.toFixed(1) + '" height="34" fill="url(#hk-hatch)" stroke="var(--ink)" stroke-width="0.9" stroke-dasharray="3 2"/>'
          + '<rect x="' + (X0 + passW + uncW).toFixed(1) + '" y="22" width="' + blkW.toFixed(1) + '" height="34" fill="var(--card)" stroke="var(--ink)" stroke-width="1.4"/>'
          + '<line x1="' + limX.toFixed(1) + '" y1="10" x2="' + limX.toFixed(1) + '" y2="68" stroke="var(--rust)" stroke-width="2" stroke-dasharray="4 3"/>'
          + '<text x="' + Math.min(272, limX - 18).toFixed(1) + '" y="84" font-family="var(--font-mono)" font-size="10.5" font-weight="700" fill="var(--rust)">' + (BLOCK_ANY ? '100% CLEAN LINE' : THRESH + '% LINE') + '</text>'
          + '<text x="' + X0 + '" y="14" font-family="var(--font-mono)" font-size="10" fill="var(--mute)">Solid = clear (' + passed + ') · Hatched = unclear (' + unclear + ') · Open = blocked (' + blocked + ')</text>';

        var needed = BLOCK_ANY ? total : Math.ceil((THRESH / 100) * total);
        var diff = passed - needed;
        document.getElementById("gauge-room").innerHTML = diff >= 0 && unclear === 0 && blocked === 0
          ? '<strong>' + diff + ' row' + (diff === 1 ? '' : 's') + ' to spare</strong> above the required ' + needed + ' of ' + total + ' clean rows.'
          : '<strong>Short by ' + Math.max(1, needed - passed) + ' clean row' + (Math.max(1, needed - passed) === 1 ? '' : 's') + '</strong> (need ' + needed + ' of ' + total + ' explicitly clear rows with zero unclear words).';
      }}

      function evaluate() {{
        var rows = parseRows();
        var total = rows.length, blocked = 0, unclear = 0, passed = 0;
        rows.forEach(function (r) {{
          if (BLOCK[r.status]) blocked++;
          else if (CLEAR[r.status]) passed++;
          else unclear++;
        }});
        var pct = total ? Math.round((passed / total) * 1000) / 10 : 0;
        var ok = BLOCK_ANY ? (blocked === 0 && unclear === 0 && total > 0) : (pct >= THRESH && unclear === 0 && total > 0);
        document.getElementById("c-total").textContent = String(total);
        document.getElementById("c-pct").textContent = pct.toFixed(1) + "%";
        document.getElementById("c-unclear").textContent = String(unclear);

        var vb = document.getElementById("verdict-box");
        vb.classList.toggle("fail", !ok);
        var gp = document.getElementById("gauge-pill");
        gp.className = "pill " + (ok ? "" : (blocked > 0 ? "pill--past" : "pill--check"));
        gp.textContent = ok ? "Meets line" : (blocked > 0 ? "Held / Flagged" : "Check needed");

        document.getElementById("verdict-title").textContent = ok
          ? (BLOCK_ANY ? "No blocking or unclear rows found" : "Meets the " + THRESH + "% line (" + pct.toFixed(1) + "%)")
          : (blocked > 0 ? "Hold / Flagged for review (" + blocked + " blocking row" + (blocked > 1 ? "s" : "") + ")" : "Not sure yet (" + unclear + " unclear or blank row" + (unclear > 1 ? "s" : "") + ")");
        document.getElementById("verdict-desc").textContent =
          passed + " clear, " + blocked + " blocking, " + unclear + " unclear out of " + total + " rows.";

        drawGauge(total, passed, unclear, blocked, pct);

        document.getElementById("row-strip").innerHTML = rows.map(function (r, i) {{
          var cls = BLOCK[r.status] ? "tile is-fail" : (CLEAR[r.status] ? "tile" : "tile is-check");
          return '<button type="button" class="' + cls + '" data-ri="' + i + '">' + esc(r.id) + ': ' + esc(r.status || "blank") + '</button>';
        }}).join("");

        document.getElementById("row-table").innerHTML = rows.map(function (r) {{
          var srv = BLOCK[r.status] ? "Blocked" : "Passed (non-blocking word)";
          var scr = BLOCK[r.status] ? "Blocked" : (CLEAR[r.status] ? "Clear" : "Check needed (held)");
          return '<tr><td><code>' + esc(r.id) + '</code></td><td>' + esc(r.item) + '</td><td><code>' + esc(r.status || "(blank)") + '</code></td><td>' + srv + '</td><td><strong>' + scr + '</strong></td></tr>';
        }}).join("");

        setStep(2);

        fetch("/api/" + SLUG + "/verify", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ total_rows: total, passed_rows: passed, blocked_rows: blocked, unclear_rows: unclear }})
        }}).then(function (res) {{ return res.ok ? res.json() : null; }}).then(function (data) {{
          if (data && data.receipt_sha256) {{
            document.getElementById("server-receipt").textContent = "Saved on server · Run receipt: " + data.receipt_sha256.slice(0, 16) + "...";
            setStep(3);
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
      document.getElementById("btn-ex-pass").addEventListener("click", function () {{ csvEl.value = SAMPLE_PASS; evaluate(); }});
      document.getElementById("btn-ex-fail").addEventListener("click", function () {{ csvEl.value = SAMPLE_FAIL; evaluate(); }});
      document.getElementById("btn-dl").addEventListener("click", function () {{
        setStep(4);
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
    {{"id": "{slug}_pro", "name": "{s["name"]} Team", "price_usd_mo": {s["price_pro"]}, "seats": 10, "features": ["Row-by-row CSV verification", "Interactive status strip & threshold gauge", "SHA-256 run receipt (example price, not live)"]}},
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
    print(f"Upgraded {len(SPECS)} house-style software product apps & backends to full reference UX depth.")


if __name__ == "__main__":
    main()
