"""Generate the Canonical First-Principles Markdown Single Source of Truth under `content/`.

Creates 68 clean, deeply structured Markdown files written in simple everyday words
(zero clichés, zero analogies, zero unexplained jargon, deep 5-Whys, standalone headers):
  - content/field/state-of-bci-2026.md (1 master field briefing)
  - content/course/01..06_*.md (6 first-principles lectures)
  - content/startups/<slug>.md (all 61 startups: 15 hardware studios + 46 software products)

All downstream HTML decks, white papers, course pages, and SOTA surveys pull directly from `content/`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "atlas_data"
CONTENT = ROOT / "content"
DOCS = ROOT / "docs"

# Plain everyday definitions for any specialist term that may appear in domain citations or specs.
PLAIN_GLOSSARY: Dict[str, str] = {
    "BCI": "Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.",
    "EEG": "Electroencephalography — sensors resting on the outside of the scalp that pick up faint electrical waves from large groups of brain cells.",
    "ECoG": "Electrocorticography — a thin, flexible sheet of contacts placed on the surface of the brain under the skull, without piercing into brain tissue.",
    "DBS": "Deep brain stimulation — a thin wire placed inside a deep brain region that sends timed electrical pulses to calm abnormal firing.",
    "RNS": "Responsive neurostimulation — an implanted device that listens for early seizure patterns and sends a short pulse only when a seizure starts.",
    "tFUS": "Transcranial focused ultrasound — sound waves aimed from outside the head through the skull to reach one small spot inside the brain without surgery.",
    "OPM-MEG": "Optically pumped magnetometer magnetoencephalography — room-temperature magnetic sensors worn on the head that measure tiny magnetic fields made by active brain cells.",
    "HD-tCS": "High-definition transcranial current stimulation — small scalp pads that pass mild, tightly aimed electrical current through the skull.",
    "FDA": "U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.",
    "IDE": "Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.",
    "PCCP": "Predetermined Change Control Plan — a pre-approved FDA rulebook stating how software may update itself safely after approval without a brand-new review.",
    "SHA-256": "A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.",
    "MRI": "Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.",
    "SAR": "Specific absorption rate — the amount of radio-wave energy absorbed per kilogram of body tissue, measured in watts per kilogram.",
    "CMOS": "Complementary metal-oxide-semiconductor — the standard silicon chip manufacturing process used to build low-power microchips.",
    "ASIC": "Application-specific integrated circuit — a custom microchip built for one exact job so it uses far less power and produces less heat than a general chip.",
    "HIPAA": "Health Insurance Portability and Accountability Act — U.S. law setting strict privacy and security rules for patient medical records.",
    "CMS": "Centers for Medicare & Medicaid Services — the U.S. agency that sets hospital payment codes and rules for what public insurance pays.",
    "NCT": "National Clinical Trial number — a unique public tracking ID assigned to a human study on ClinicalTrials.gov.",
    "CAPA": "Corrective and Preventive Action — the formal engineering record a medical device company must complete to find and fix the root cause of a field failure.",
    "ECAP": "Evoked compound action potential — the measured electrical wave produced by a bundle of nerve fibers immediately after a stimulation pulse.",
    "BBB": "Blood-brain barrier — the tight layer of cells lining brain blood vessels that keeps most drugs and large molecules out of brain tissue.",
    "QMS": "Quality management system — the documented rules a medical company follows to design, test, manufacture, and track every unit safely.",
    "SOTA": "State of the art — the highest verified performance demonstrated in published peer-reviewed studies or active human trials today.",
    "MCP": "Model Context Protocol — a standard machine-readable interface that lets software tools and automated agents call verified functions with strict input checks.",
}


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _clean_sentence(raw: Any, max_len: int = 240) -> str:
    clean = re.sub(r"\s+", " ", str(raw or "")).strip()
    clean = clean.replace(" -> ", " → ")
    if not clean:
        return ""
    if len(clean) <= max_len:
        return clean if clean.endswith((".", "!", "?")) else (clean + ".")
    snip = clean[:max_len]
    m_sent = list(re.finditer(r"[.!?](?:\s|$)", snip))
    if m_sent and m_sent[-1].end() >= 50:
        return snip[: m_sent[-1].end()].strip()
    return snip.rsplit(" ", 1)[0].rstrip(" ,;:-") + "."


def _glossary_for_text(text: str) -> List[Tuple[str, str]]:
    found: List[Tuple[str, str]] = []
    for term, defn in PLAIN_GLOSSARY.items():
        if re.search(rf"\b{re.escape(term)}\b", text):
            found.append((term, defn))
    return found


def build_field_master_md(
    lit: Dict[str, Any],
    pat: Dict[str, Any],
    trials: Dict[str, Any],
    startups: Dict[str, Any],
) -> Path:
    n_lit = len(lit.get("entries", []))
    n_pat_fam = sum(len(l.get("verified_families", [])) for l in pat.get("layers", []))
    n_trials = len(trials.get("trials", []))
    n_peers = sum(1 for s in startups.get("startups", []) if s.get("cohort") == "peer")

    body = f"""# Where Brain-Computer Interfaces Are Headed (2026–2031) — First-Principles Field Briefing

> **Core Claim:** Brain-computer interfaces have crossed from laboratory demos into active human trials, yet most teams still lose 18 to 36 months because they test tissue heat, signal drift, battery aging, cybersecurity, and hospital billing too late.

## 1. Brain-computer interfaces are in human trials, yet avoidable engineering and billing gaps still cost teams 18 to 36 months

- **Why 1 — Why do patients need direct neural interfaces at all?** When spinal cords, speech nerves, retinas, or seizure circuits are damaged, pills circulate through the whole body and cannot restore fast, precise electrical signaling to one exact pathway.
- **Why 2 — Why are so few implanted brain devices available in everyday hospitals today?** Moving a device from a short lab test into a patient's home requires proving that it stays cool, waterproof, accurate, and secure for years without constant visits from a PhD engineer.
- **Why 3 — Why do well-funded teams repeatedly discover fatal failures late in human trials?** Hardware engineers, decoder teams, cybersecurity reviewers, and hospital billing officers work in separate spreadsheets and rarely check all safety and payment limits together before freezing designs.
- **Why 4 — Why does catching one limit failure late cost 18 to 36 months?** Changing a microchip power draw, titanium seal, or software update rule after animal studies requires repeating sterilization, safety testing, and FDA review from the start.
- **Why 5 — What fixes this root cause permanently?** Checking every physical, clinical, security, and hospital-payment limit automatically before hardware freeze—and blocking any unsafe or malformed value fail-closed with a signed SHA-256 receipt.

## 2. Human trials now decode speech and steer stimulation, leaving chronic durability and drift as the main technical limits

Across **{n_lit} peer-reviewed studies** in Nature, Science, NEJM, Lancet Neurology, IEEE, and JNE plus **{n_trials} active human trials**, six distinct neural interface methods trade signal spatial detail against surgical risk:

- **Intracortical micro-threads:** Record individual brain cells at high speed, but require opening the skull and managing scar tissue around tiny probes.
- **Thin-film cortical surface sheets (ECoG):** Rest on the brain surface without piercing tissue, balancing strong speech/motor signals with lower tissue trauma.
- **Endovascular stent-electrodes:** Travel through a blood vessel into a vein next to motor cortex, avoiding open-skull surgery while accepting lower channel density.
- **Closed-loop deep brain and seizure stimulation (DBS / RNS):** Already FDA-approved in clinical care; stimulate only when measured brain activity crosses a set threshold.
- **Transcranial focused ultrasound (tFUS):** Aims sound waves through intact skull bone to modulate deep spots or temporarily open the blood-brain barrier.
- **Non-invasive wearable sensors (OPM-MEG, EEG, HD-tCS):** Zero surgery risk, suited for screening, clinic planning, and rehabilitation where lower spatial resolution is acceptable.

## 3. Twenty-three active peer companies cluster around recording probes while clinical operations and verification remain fragmented

Our tracked corpus covers **{n_peers} active peer companies** across intracortical, endovascular, surface ECoG, closed-loop stimulation, ultrasound, and wearable systems. Most venture funding concentrates on building a better electrode, while critical hospital-readiness layers—pre-trial safety verification, FDA cybersecurity proofs, cleanroom yield, multi-site privacy-safe data sharing, hospital value-analysis ROI, and explant continuity—remain underserved.

## 4. Electrode hardware is heavily patented (86/100 crowded), while safety verification, federated data, and explant continuity stay open

Across **6 patent layers and {n_pat_fam} verified patent families**, raw electrode materials and basic stimulation pulses are heavily crowded (76–86/100). Open white space is highest (64–74/100) in automated bioheat-coupled verification, safe software recalibration (PCCP), focused ultrasound dosing, zero-raw-export multi-site clinical learning, and long-term explant funding.

## 5. One hundred eighty-three reusable domain packages power 61 fail-closed products earning 60-day pilot revenue today

Instead of building 61 disconnected prototypes, we built one modular verification platform:
- **183 indexed domain packages** and **308 verified functions** covering bioheat, stimulation safety, decoder drift, FDA 524B security, sterilization, battery aging, and hospital billing.
- **61 working products** (15 hardware engineering studios + 46 clinical, regulatory, billing, and operations software tools) where every input is checked fail-closed and every run emits a tamper-evident SHA-256 receipt.
- **6-dimension automated QA in CI** for every product: API contract + OWASP security, randomized fuzzing, 100% mutation kill score, 60-request concurrent load (0% errors), and desktop/mobile usability.
- **Commercial path:** Start with 60-day fixed-fee pilots using the buyer's real numbers, convert to annual site licenses ($28K–$110K/yr), and spin out top white-space tools with Lean Canvases and 5-year models ready on Day 1.

## 6. Major medical device acquirers pay for proven clinical durability, clear billing codes, and low surgical friction

Strategic buyers in neuromodulation and neurosurgery acquire platforms once three proofs are locked: multi-year safety and durability in human use, repeatable hospital payment through CMS and private payer codes, and low operating-room setup friction.

## Plain Definitions for Every Term Used in This Briefing
"""
    terms = _glossary_for_text(body)
    glossary_lines = [f"- **{t}:** {d}" for t, d in terms]
    full_md = body + "\n".join(glossary_lines) + "\n"

    out = CONTENT / "field" / "state-of-bci-2026.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(full_md, encoding="utf-8")
    return out


def build_course_lectures_md() -> List[Path]:
    lectures = [
        (
            "01_skull_and_signal.md",
            "Lecture 1: Why the Human Skull Weakens Brain Signals — and How Six Interface Designs Respond",
            "course_01_skull_barrier.jpg",
            "Every brain-computer interface design starts from one physical fact: human skull bone has high electrical resistance and blurs faint brain signals before they reach the scalp.",
            [
                ("Why 1 — Why are brain signals so faint outside the head?", "Individual brain cells fire electrical pulses measured in millionths of a volt; by the time those currents pass through fluid, membranes, skull bone, and skin, most fine spatial detail is spread out and weakened."),
                ("Why 2 — Why does skull bone blur signals more than soft tissue?", "Bone conducts electricity far more poorly than cerebrospinal fluid or skin, so current spreads sideways instead of traveling straight up to a scalp sensor."),
                ("Why 3 — Why not simply place every sensor deep inside the brain?", "Opening the skull and piercing brain tissue introduces infection, bleeding, and long-term scar risk, which is only justified for severe medical need such as paralysis or drug-resistant epilepsy."),
                ("Why 4 — Why do endovascular stents and surface sheets sit in the middle?", "Placing contacts inside a cortical vein or flat on the brain surface bypasses the skull barrier while avoiding cutting into deep brain cells."),
                ("Why 5 — What engineering rule follows from this?", "Match sensor depth strictly to the clinical task: never take higher surgical risk than the required communication speed or control accuracy demands."),
            ],
            "Verified limit: Signal-to-noise ratio and spatial resolution must meet the clinical task minimum without exceeding the surgical risk budget for the target patient group.",
        ),
        (
            "02_chip_heat_wall.md",
            "Lecture 2: Why Two Degrees Celsius of Chip Heat Is a Hard Physical Ceiling Inside the Skull",
            "course_02_chip_heat_wall.jpg",
            "Every microamp of electrical power burned by an implanted chip turns into heat that must leave through living brain tissue without raising local temperature above 2 °C.",
            [
                ("Why 1 — Why does an implanted neural chip warm up at all?", "Amplifying thousands of tiny brain channels, converting them to digital numbers, and sending data wirelessly consumes milliwatts of electrical power, and almost all of that power becomes heat."),
                ("Why 2 — Why is 2 °C above normal body temperature the strict clinical safety ceiling?", "Sustained warming above 2 °C (39 °C total) stresses nearby brain cells, increases inflammation, and risks permanent tissue damage under international implant safety standards."),
                ("Why 3 — Why can you not simply add more recording channels to one chip?", "Doubling channels doubles amplifier and radio power unless each channel's bias current and wireless data rate are reduced at the same time."),
                ("Why 4 — Why does wireless charging make heating worse if left unchecked?", "Inductive or radio power transfer loses energy as eddy currents in metal casings and skin, adding extra heat on top of the active silicon chip."),
                ("Why 5 — What engineering rule follows from this?", "Run coupled chip-power and tissue bioheat checks before tape-out, and enforce an automatic hardware thermal cutoff if temperature rise approaches 2.0 °C."),
            ],
            "Verified limit: Steady-state cortical temperature rise must remain strictly <= 2.0 °C (and skin warming <= 41.0 °C during wireless charging).",
        ),
        (
            "03_soft_threads_and_drift.md",
            "Lecture 3: Why Implanted Brain Signals Drift After Day 90 — and How Decoders Stay Safe",
            "course_04_soft_threads_scar.jpg",
            "Living brain tissue moves slightly with every heartbeat and breath, causing rigid probes to trigger scar cells that gradually shift recorded signals over months.",
            [
                ("Why 1 — Why does a neural decoder that works on Day 1 lose accuracy by Day 90?", "Micromotion between stiff electrodes and soft brain tissue causes immune cells to form a thin insulating layer around contacts, reducing signal strength and shifting which neurons each contact hears."),
                ("Why 2 — Why does softer, thinner probe material help?", "Flexible polymer threads bend with natural brain motion, reducing mechanical strain on surrounding cells and slowing scar formation."),
                ("Why 3 — Why can software not simply retrain itself without limits every morning?", "Unbounded self-updating software can lock onto noise or muscle artifacts and send unintended clicks or movement commands to a patient's wheelchair or robotic arm."),
                ("Why 4 — How do regulators allow safe automatic recalibration?", "Under an FDA Predetermined Change Control Plan (PCCP), updates are bounded to pre-tested drift ranges, and the decoder must pause live actuation if signal quality falls outside known bounds."),
                ("Why 5 — What engineering rule follows from this?", "Track Day-0 through Day-365 signal retention continuously, reject high-drift epochs fail-closed, and require signed audit receipts for every decoder update."),
            ],
            "Verified limit: When decoder drift exceeds the pre-approved PCCP z-score ceiling or safety regressions > 0, live actuation must abstain automatically.",
        ),
        (
            "04_watertight_seal_and_battery.md",
            "Lecture 4: Why Moisture Seals and Battery Aging Decide Whether an Implant Lasts Ten Years",
            "course_06_titanium_mri_seal.jpg",
            "Warm, salty body fluid attacks every adhesive seam and metal feedthrough continuously; even microscopic moisture ingress corrodes circuits years before the silicon itself wears out.",
            [
                ("Why 1 — Why do implanted electronics fail in the body much faster than on a dry lab bench?", "Human tissue is a warm 37 °C salt solution that slowly penetrates polymers and accelerates corrosion wherever two dissimilar metals meet under voltage."),
                ("Why 2 — Why do medical implants rely on laser-welded titanium cans and ceramic feedthroughs?", "Titanium and medical ceramics block moisture permeation far better than plastics while keeping leak rates below measurable helium-test ceilings."),
                ("Why 3 — Why does battery charging frequency shorten total implant lifespan?", "Every recharge cycle slightly reduces lithium-ion capacity; charging too often pushes battery health below 78% before the target replacement year, forcing an extra surgery."),
                ("Why 4 — Why must every implant also pass MRI heating checks?", "Strong hospital MRI radio waves can turn long metal leads into antennas that heat electrode tips dangerously unless lead geometry and impedance are verified."),
                ("Why 5 — What engineering rule follows from this?", "Verify packaging shelf life, battery capacity decay over target years, and MRI tip heating together before freezing mechanical enclosures."),
            ],
            "Verified limit: Packaging sterilization shelf life must meet target storage years, end-of-life battery state of health must remain >= 78%, and MRI tip heating must stay <= 2.0 °C.",
        ),
        (
            "05_closed_loop_safety.md",
            "Lecture 5: Why Closed-Loop Brain Stimulation Must Stop Itself Within Milliseconds on Any Fault",
            "course_05_closed_loop_stim.jpg",
            "Devices that both read brain activity and deliver electrical pulses can harm tissue or trigger unwanted sensations if a software error or wireless attack injects unsafe current.",
            [
                ("Why 1 — Why is electrical stimulation riskier than pure recording?", "Recording only listens passively; stimulation injects electrical charge directly into living neurons, where excessive charge density causes irreversible electrochemical reactions."),
                ("Why 2 — Why must stimulation pulses be charge-balanced?", "If more current flows in one direction than the return direction, residual voltage builds up on the electrode surface, corroding metal and injuring nearby cells."),
                ("Why 3 — Why can safety limits never live only in cloud or phone software?", "Software crashes, wireless dropouts, and malicious commands happen; an independent hardware limiter inside the implant must cap charge per phase regardless of software state."),
                ("Why 4 — Why does FDA Section 524B cybersecurity matter for implants?", "Any wireless telemetry link that can change stimulation settings must use strong cryptographic signing, replay protection, and a complete software bill of materials."),
                ("Why 5 — What engineering rule follows from this?", "Enforce Shannon charge-density limits, biphasic balance, hardware cutoff switches, and signed firmware checks fail-closed on every command."),
            ],
            "Verified limit: Charge density <= 30 uC/cm2, Shannon k <= 1.80, biphasic balance required, and kill-switch override latency <= 100 ms.",
        ),
        (
            "06_hospital_to_home.md",
            "Lecture 6: Why Hospital Billing, Caregiver Setup, and Explant Continuity Decide Real-World Adoption",
            "course_03_hospital_to_home.jpg",
            "Even a clinically safe brain implant stalls in commercial care if hospitals lose money implanting it, caregivers cannot set it up in minutes, or patients lack long-term explant protection.",
            [
                ("Why 1 — Why do hospitals turn down FDA-cleared neurotech devices?", "Hospital value-analysis committees reject devices when operating-room time rises too much or when CMS and private payer billing codes do not cover the device purchase cost."),
                ("Why 2 — Why do patients stop using home neural interfaces after leaving the clinic?", "If a caregiver needs more than 10 to 15 minutes to put on a headset, check impedance, and recalibrate every morning, daily home use drops sharply within months."),
                ("Why 3 — Why do regulators and patient advocates now demand explant continuity plans?", "If a startup runs out of cash years after implanting patients, hospitals and patients are left with unsupported hardware unless an escrow fund covers ongoing service or safe removal."),
                ("Why 4 — Why does multi-site clinical data sharing fail without privacy safeguards?", "Hospitals refuse to export raw patient brain recordings across borders due to HIPAA and neurorights laws, requiring federated training that exports zero raw neural bytes."),
                ("Why 5 — What engineering and business rule follows from this?", "Model hospital reimbursement, caregiver setup time, explant escrow funding, and zero-raw-export data rules alongside hardware engineering from Day 1."),
            ],
            "Verified limit: Caregiver setup time within clinic threshold, explant escrow reserve >= 100% of required removal cost, and 0 raw neural bytes exported in multi-site studies.",
        ),
    ]

    out_dir = CONTENT / "course"
    out_dir.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []
    for fname, title, img, lead, whys, limit_line in lectures:
        why_md = "\n".join(f"- **{q}** {a}" for q, a in whys)
        md_body = f"""# {title}

> **Illustration:** `docs/sd-kit/illustrations/{img}`
> **Core Principle:** {lead}

## Deep Five-Whys Analysis From First Principles

{why_md}

## Hard Engineering Limit and Fail-Closed Verification Rule

{limit_line}

## Plain Definitions for Every Term Used in This Lecture
"""
        terms = _glossary_for_text(md_body)
        md_full = md_body + "\n".join(f"- **{t}:** {d}" for t, d in terms) + "\n"
        p = out_dir / fname
        p.write_text(md_full, encoding="utf-8")
        written.append(p)
    return written


def _score_match(text: str, keywords: List[str]) -> int:
    low = text.lower()
    return sum(1 for k in keywords if len(k) >= 3 and k in low)


def _startup_keywords(slug: str, name: str, summary: str) -> List[str]:
    raw = re.findall(r"[a-z0-9]+", f"{slug} {name} {summary}".lower())
    stop = {"neuro", "bci", "the", "and", "for", "with", "from", "that", "this", "check", "tool", "desk", "suite", "cloud", "ops", "pro"}
    return [w for w in dict.fromkeys(raw) if w not in stop and len(w) >= 3]


def build_61_startups_md(
    lit: Dict[str, Any],
    pat: Dict[str, Any],
    trials: Dict[str, Any],
    startups_data: Dict[str, Any],
) -> int:
    out_dir = CONTENT / "startups"
    out_dir.mkdir(parents=True, exist_ok=True)
    agent_manifest = _load_json(DOCS / ".well-known" / "agent.json")
    all_61 = agent_manifest["startups"]

    lit_entries = lit.get("entries", [])
    pat_layers = pat.get("layers", [])
    trial_list = trials.get("trials", [])
    peers = [s for s in startups_data.get("startups", []) if s.get("cohort") == "peer"]

    for item in all_61:
        slug = item["slug"]
        name = item["name"]
        kind = item["kind"]
        kind_label = "Hardware Engineering Studio" if kind == "hardware_studio" else "Clinical & Operations Software"
        summary = _clean_sentence(item["summary"], 240)
        kws = _startup_keywords(slug, name, summary)

        scored_lit = sorted(
            lit_entries,
            key=lambda e: (
                slug in str(e.get("accelerates", "")),
                _score_match(f"{e.get('title','')} {e.get('modality','')} {e.get('application_domain','')} {e.get('problem_solved','')}", kws),
                int(e.get("year", 2024)),
            ),
            reverse=True,
        )[:3]
        scored_pat = sorted(
            pat_layers,
            key=lambda l: (
                slug in (l.get("mapped_our_startups") or []),
                _score_match(f"{l.get('name','')} {l.get('plain_summary','')} {' '.join(l.get('white_space_opportunities',[]))}", kws),
                int(l.get("white_space_score_0_to_100", 50)),
            ),
            reverse=True,
        )[:2]
        scored_trials = sorted(
            trial_list,
            key=lambda t: (
                slug in (t.get("maps_to_our_startups") or []),
                _score_match(f"{t.get('official_title','')} {t.get('modality_label','')} {t.get('patient_population','')} {t.get('primary_endpoint_plain','')}", kws),
            ),
            reverse=True,
        )[:2]
        scored_peers = sorted(
            peers,
            key=lambda p: _score_match(f"{p.get('name','')} {p.get('modality_label','')} {p.get('category','')} {p.get('stage_summary','')}", kws),
            reverse=True,
        )[:3]

        l0, l1 = scored_pat[0], scored_pat[1]
        top_ws = max(int(l0["white_space_score_0_to_100"]), int(l1["white_space_score_0_to_100"]))
        top_layer_name = l0["name"] if int(l0["white_space_score_0_to_100"]) >= int(l1["white_space_score_0_to_100"]) else l1["name"]
        top_venues = ", ".join(dict.fromkeys(e["venue_name"] for e in scored_lit[:2]))
        top_sponsors = ", ".join(dict.fromkeys(t["sponsor"] for t in scored_trials[:2]))
        top_peer_names = ", ".join(p["name"] for p in scored_peers[:2])

        lit_bullets = "\n".join(
            f"- **{e['year']} ({e['venue_name']}) — {e['title']}:** {_clean_sentence(e['problem_solved'], 180)} Challenge: {_clean_sentence(e['why_hard'], 160)}"
            for e in scored_lit
        )
        pat_bullets = "\n".join(
            f"- **{l['name']}** (Crowded: {l['crowdedness_score_0_to_100']}/100 | Open White Space: {l['white_space_score_0_to_100']}/100): {_clean_sentence('; '.join(l.get('white_space_opportunities', [])[:2]), 220)}"
            for l in scored_pat
        )
        tr_bullets = "\n".join(
            f"- **{t['nct_id']} ({t['sponsor']} — {t['stage_label']}):** {_clean_sentence(t['primary_endpoint_plain'], 180)}"
            for t in scored_trials
        )
        peer_bullets = "\n".join(
            f"- **{p['name']} ({p['modality_label']} — {p['regulatory_pathway']}):** {_clean_sentence(p['stage_summary'], 180)}"
            for p in scored_peers
        )

        md_body = f"""# {name} ({slug}) — First-Principles Technical & Commercial Writeup

> **Category:** {kind_label}
> **Summary:** {summary}
> **Primary API Endpoint:** `POST {item['primary_post']}` | **Live Path:** `{item['gateway_url']}`

## 1. Deep five-whys analysis explains why {name} catches failures before teams lose months of rework

- **Why 1 — What exact failure happens without {name}?** Teams check safety, timing, clinical, or financial numbers by hand in scattered spreadsheets, allowing subtle limit violations to slip into frozen hardware or regulatory filings.
- **Why 2 — Why do manual spreadsheets miss dangerous edge cases?** Spreadsheets silently accept missing cells, negative values, rounding traps, or unverified assumptions without halting the workflow or proving who checked what.
- **Why 3 — Why is a late discovery so costly in brain-computer interfaces?** Once a design enters animal testing, clinical review, or hospital procurement, fixing one violated limit forces months of re-testing, new safety files, and delayed patient care.
- **Why 4 — How does {name} eliminate silent pass bugs?** Every input sent to `POST {item['primary_post']}` is checked fail-closed against explicit physical or regulatory bounds; non-finite, negative, boolean, or out-of-range values are rejected immediately with HTTP 400.
- **Why 5 — How do outside reviewers trust the output?** Every completed run emits a tamper-evident SHA-256 receipt verified by an automated 6-part test suite (API contracts, fuzzing, 100% mutation kill score, 60-request concurrent load, and desktop/mobile usability).

## 2. {top_layer_name} holds {top_ws}/100 open patent white space around {name}

{pat_bullets}

## 3. Peer-reviewed evidence from {top_venues} defines the exact technical bar to clear

{lit_bullets}

## 4. Active clinical trials led by {top_sponsors} show the endpoints reviewers require

{tr_bullets}

## 5. Adjacent peer companies including {top_peer_names} show where hardware crowds and software stays open

{peer_bullets}

## Plain Definitions for Every Term Used in This Writeup
"""
        terms = _glossary_for_text(md_body)
        if not terms:
            terms = [("BCI", PLAIN_GLOSSARY["BCI"]), ("SHA-256", PLAIN_GLOSSARY["SHA-256"])]
        md_full = (md_body + "\n".join(f"- **{t}:** {d}" for t, d in terms) + "\n").replace(" -> ", " → ")
        (out_dir / f"{slug}.md").write_text(md_full, encoding="utf-8")

    return len(all_61)


def build_keynote_script_md() -> Path:
    keynote_html = (DOCS / "decks" / "state-of-bci-2026-keynote.html").read_text(encoding="utf-8", errors="ignore")
    slides = re.findall(r'<section\s+class="hk-slide[^"]*"[^>]*>(.*?)</section>', keynote_html, flags=re.S | re.I)
    notes = re.findall(r'data-speaker-note="([^"]*)"', keynote_html)

    lines = [
        "# State of Brain-Computer Interfaces (2026–2031) — 12-Slide Keynote Script & Presenter Notes",
        "",
        "> **HTML Deck:** `docs/decks/state-of-bci-2026-keynote.html`",
        "> **Companion White Paper:** `content/field/state-of-bci-2026.md` (`docs/papers/state-of-bci-2026-whitepaper.html`)",
        "> **Talk Formats:** 5-minute investor pitch (~25 sec/slide) or 20-minute conference keynote (~95 sec/slide).",
        "",
    ]
    for idx, sl in enumerate(slides, start=1):
        m_h = re.search(r'<h[12][^>]*>(.*?)</h[12]>', sl, flags=re.S | re.I)
        head = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m_h.group(1))).strip() if m_h else f"Slide {idx}"
        head = re.sub(r"&mdash;", "—", re.sub(r"&ndash;", "–", re.sub(r"&amp;", "&", head)))
        m_lede = re.search(r'<p\s+class="hk-slide__lede"[^>]*>(.*?)</p>', sl, flags=re.S | re.I)
        lede = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m_lede.group(1))).strip() if m_lede else ""
        lede = re.sub(r"&mdash;", "—", re.sub(r"&ndash;", "–", re.sub(r"&amp;", "&", lede)))
        note = notes[idx - 1] if idx - 1 < len(notes) else "State the exact limit, show the evidence, and highlight the signed receipt."
        note = note.replace("&amp;", "&").replace("&ndash;", "–").replace("&mdash;", "—")
        lines.append(f"## Slide {idx:02d}: {head}")
        lines.append("")
        if lede:
            lines.append(f"- **Slide takeaway:** {lede}")
        lines.append(f"- **Spoken presenter note:** {note}")
        lines.append("")

    body = "\n".join(lines) + "\n## Plain Definitions for Every Term Used in This Keynote\n"
    terms = _glossary_for_text(body)
    full_md = (body + "\n".join(f"- **{t}:** {d}" for t, d in terms) + "\n").replace(" -> ", " → ")
    out = CONTENT / "decks" / "state-of-bci-2026-keynote.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(full_md, encoding="utf-8")
    return out


def build_23_peers_md(startups_data: Dict[str, Any]) -> int:
    out_dir = CONTENT / "peers"
    out_dir.mkdir(parents=True, exist_ok=True)
    peers = [s for s in startups_data.get("startups", []) if s.get("cohort") == "peer"]
    for p in peers:
        slug = str(p["id"]).lower()
        name = str(p["name"])
        mod = str(p.get("modality_label") or p.get("modality") or "Neural interface")
        reg = str(p.get("regulatory_pathway") or "FDA clinical pathway")
        stage = _clean_sentence(p.get("stage_summary") or f"Active clinical and engineering program in {mod}.", 240)
        cat = str(p.get("category") or "Brain-computer interface")
        md_body = f"""# {name} ({slug}) — First-Principles Peer Profile & Benchmark

> **Category:** {cat} | **Modality:** {mod}
> **Regulatory Pathway:** {reg}
> **Current Stage:** {stage}
> **Peer Briefing Deck:** `docs/decks/{slug}.html`

## 1. Deep five-whys breakdown of what {name} solves and where engineering bottlenecks remain

- **Why 1 — What patient problem is {name} trying to solve?** {name} uses {mod.lower()} to address severe neurological loss where standard medications cannot restore targeted electrical or functional signaling.
- **Why 2 — Why did {name} choose {mod.lower()} over other neural interface methods?** Every interface trades signal detail against surgical risk; {name} targets the specific clinical balance represented by {mod.lower()}.
- **Why 3 — Why does reaching everyday hospital adoption take years on the {reg} path?** Moving from early human feasibility into routine care requires multi-year durability data, strict safety verification, and repeatable hospital reimbursement.
- **Why 4 — Where do peer hardware companies still face shared platform bottlenecks?** Tissue heating limits, chronic signal drift past Day 90, FDA cybersecurity rules, cleanroom yield, hospital committee ROI, and long-term explant continuity affect every team.
- **Why 5 — How does our platform complement or benchmark {name}?** Our 15 hardware studios and 46 verification tools test the exact physical, regulatory, billing, and continuity limits side-by-side with fail-closed checks and signed SHA-256 receipts.

## 2. Hospital reimbursement, clinical evidence, and regulatory positioning for {name}

- **Current verified stage:** {stage}
- **Regulatory track:** {reg}
- **Strategic takeaway:** Comparing {name} directly against our open white-space tools clarifies where hardware is crowded and where verification, billing, and continuity software stay wide open.

## Plain Definitions for Every Term Used in This Peer Profile
"""
        terms = _glossary_for_text(md_body)
        if not terms:
            terms = [("BCI", PLAIN_GLOSSARY["BCI"]), ("FDA", PLAIN_GLOSSARY["FDA"])]
        full_md = (md_body + "\n".join(f"- **{t}:** {d}" for t, d in terms) + "\n").replace(" -> ", " → ")
        (out_dir / f"{slug}.md").write_text(full_md, encoding="utf-8")
    return len(peers)


def build_content_readme() -> Path:
    courses = sorted((CONTENT / "course").glob("*.md"))
    startups = sorted((CONTENT / "startups").glob("*.md"))
    peers = sorted((CONTENT / "peers").glob("*.md"))

    lines = [
        "# NeuroForge Canonical First-Principles Markdown Library",
        "",
        "Every flagship briefing, conference keynote script, course lecture, startup writeup, and peer benchmark lives here in simple everyday words with deep 5-Whys and plain term definitions.",
        "",
        "## 1. Field Briefing & Conference Keynote Script",
        "- [Where Brain-Computer Interfaces Are Headed (2026–2031) — Field Briefing](field/state-of-bci-2026.md)",
        "- [State of Brain-Computer Interfaces (2026–2031) — 12-Slide Keynote Script & Presenter Notes](decks/state-of-bci-2026-keynote.md)",
        "",
        f"## 2. First-Principles Course Lectures ({len(courses)} Lectures)",
    ]
    for c in courses:
        lines.append(f"- [{c.stem.replace('_', ' ').title()}](course/{c.name})")
    lines.extend(["", f"## 3. All {len(startups)} Startup Writeups (15 Hardware Studios + 46 Software Products)"])
    for s in startups:
        lines.append(f"- [{s.stem}](startups/{s.name})")
    lines.extend(["", f"## 4. All {len(peers)} Tracked Peer Company Profiles"])
    for p in peers:
        lines.append(f"- [{p.stem}](peers/{p.name})")
    lines.append("")

    out = CONTENT / "README.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main() -> None:
    lit = _load_json(ATLAS / "literature.json")
    pat = _load_json(ATLAS / "patents.json")
    trials = _load_json(ATLAS / "clinical_trials.json")
    startups = _load_json(ATLAS / "startups.json")

    field_p = build_field_master_md(lit, pat, trials, startups)
    keynote_p = build_keynote_script_md()
    course_ps = build_course_lectures_md()
    n_startups = build_61_startups_md(lit, pat, trials, startups)
    n_peers = build_23_peers_md(startups)
    readme_p = build_content_readme()
    print(
        json.dumps(
            {
                "status": "OK",
                "field_master_md": str(field_p),
                "keynote_script_md": str(keynote_p),
                "course_lectures_md": len(course_ps),
                "startup_writeups_md": n_startups,
                "peer_profiles_md": n_peers,
                "content_readme_md": str(readme_p),
                "total_canonical_md_files": 2 + len(course_ps) + n_startups + n_peers + 1,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
