"""Plain-language pass: headings that stand on their own, in everyday words.

1. Collapses doubled words left behind by the older acronym scrubber (e.g. "Existing existing").
2. Rewrites jargon-heavy headings on the landing page, platform guide and all six master decks.
   Each heading should make sense read alone, with no acronyms, insider terms or clichés.

Idempotent: rewrites match the old wording only, so a second run changes nothing.
Usage:  python scripts/plain_headings_pass.py
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

DOUBLED = [
    ("Low-Power low-power", "Low-power"), ("Low-power low-power", "Low-power"), ("low-power low-power", "low-power"),
    ("Existing existing", "Existing"), ("existing existing", "existing"),
    ("Hospital hospital", "Hospital"), ("hospital hospital", "hospital"),
    ("inside-the-brain brain–computer interfaces", "brain–computer interfaces placed inside the brain"),
    ("Inside-the-brain brain–computer interfaces", "Brain–computer interfaces placed inside the brain"),
    ("electric-charge charge-density", "electric-charge density"),
    ("certified certified", "certified"), ("5-Year 5-year", "5-year"),
    ("low-power silicon Silicon", "low-power silicon"), ("Pivotal Pivotal", "Pivotal"),
    ("Shared certified lab safety Lab Contracts", "Shared Safety Lab Contracts"),
]

HEADINGS = {
    # landing page
    "Every Brain-Device Company, Safety Limit, Human Trial & Hospital Cost — Explained From Zero":
        "Every Brain-Device Company, Safety Limit, Human Trial and Hospital Cost, Explained Simply",
    "1. Compare All 5 Brain Layers": "1. Compare the Five Ways to Reach the Brain",
    "2. Stress-Test Silicon & 2.0 °C Heat": "2. Check Whether a Chip Stays Under the 2 °C Heat Limit",
    "3. Prove Hospital Margin Before Spending": "3. See Whether Hospitals Make Money Before You Spend",
    "Interactive Venture Workbench · Pick Where the Sensor Sits & Test Chip Heat": "Try It: Pick Where the Sensor Sits and See If the Chip Overheats",
    "Explore All 26 Workbenches & Hubs by Pillar": "Every Tool and Guide on the Site, Sorted by Topic",
    "7-Layer Intelligence Atlas": "Atlas of All 38 Companies",
    "Head-to-Head Comparator": "Compare Any Two Companies",
    "Hospital CFO & Fund ROI": "Does the Hospital Make Money?",
    "FDA & Trial Site Planner": "FDA Route and Trial Hospitals",
    "IP Design-Around & Science": "Patents and Research Papers",
    "4-Column Knowledge Graph": "Map of How Everything Connects",
    "15-Chapter White Paper": "The Full Written Report",
    "44 Decks & 38 Memos": "44 Slide Decks and 38 Company Briefs",
    "Live MCP, Python SDK & SHA-256": "Data for AI Assistants and Programmers",
    "15-Startup Executive Scorecard": "Scorecard for Our 15 Companies",
    "M&A Exit & Acquirer Matchmaker": "Who Might Buy Each Company",
    "7-Layer Pitch Grader": "Grade a Pitch Against Seven Checks",
    "4-Law Hardware Physics Bench": "Heat, Charge and Radio Safety Checks",
    "Decoder & 365-Day Drift Lab": "Does Brain Reading Still Work After a Year?",
    "FDA 524B Security & Privacy": "Hacking and Privacy Checks",
    "Clinical OR & Explant Safety": "Surgery and Device Removal Checks",
    "CMOS Neural ASIC Floorplanner": "Design a Brain-Recording Chip",
    "CMS Reimbursement & Payer Lab": "Will Insurers Pay?",
    "First-Principles BCI Master Course": "Brain Devices From Scratch: The Course",
    "First-Principles SOTA White Paper": "What Physics Allows: The Second Report",
    "Conference Keynote Deck (18 Slides)": "The 18-Slide Conference Talk",
    "All 18 Core Rules & 38 Companies": "18 Core Rules and 38 Companies in One List",
    "Our Platform & Solution Guide": "What Our Platform Does",
    "Community & Team Workspaces": "Team Workspaces",
    "Pricing, Pilots & Seed Pitch": "Prices, Pilots and Our Funding Ask",
    "Instant Cross-Atlas Finder (All 38 Startups)": "Search All 38 Companies",
    # platform guide
    "Why Most Brain-Device Startups Stall—And How Our Platform Fixes It": "Why Most Brain-Device Companies Stall, and How Our Platform Helps",
    "The Old Way (Every New Company Starts From Zero)": "The Old Way: Every New Company Starts From Zero",
    "Our Solution (Test Every Limit First + Reuse One Shared Set of Core Parts)": "The New Way: Test Every Limit First and Reuse Shared Parts",
    "From a Plain-English Medical Idea to a Verified Blueprint in Four Steps": "From a Medical Idea to a Checked Design in Four Steps",
    "Four Complete Toolkits Working Together in One Place": "Four Sets of Tools in One Place",
    "Concrete Everyday Value for Four Types of Readers": "What Each of Four Kinds of Reader Gets",
    "Honest Boundary: What Is Verified Public Data vs. Simulation": "What Is Public Fact and What Is a Computer Model",
    # NeuroForge white paper
    "One verified safety core for every brain-interface startup": "One Set of Safety Checks Every Brain-Device Company Can Share",
    "Interactive Cranial & Implant Cutaway": "Look Inside the Skull and the Implant",
    "1. The 2026 BCI Landscape & The 80/20 Factory Thesis": "1. Most of Every Brain Device Is the Same, So Build That Part Once",
    "2. Four-Layer Composed Architecture": "2. The Four Layers the Platform Is Built From",
    "3. Fail-Closed Biophysical, Silicon & Cleanroom Safety Envelopes": "3. Safety Limits for the Body, the Chip and the Factory That Stop Unsafe Designs",
    "4. Neural Foundation Models, Edge-ASIC Compilation & FDA pre-approved software update rules": "4. Brain-Reading Software, Running It on the Implant's Chip, and Updating It Safely",
    "5. Full Lifecycle: Benchtop HIL → certified lab safety → SIV → Post-Market MDR": "5. From the Lab Bench to Safety Testing to Patients, and Watching After Launch",
    "6. Hospital purchasing committee Contribution Margin, Payer health-value & Strategic Exits": "6. Does the Hospital Make Money, Will Insurers Pay, and Who Might Buy the Company?",
    # Atlas white paper
    "The State of Brain-Computer Interfaces: Science, Patents, Trials & Hospital Economics": "Where Brain Devices Stand Today: Science, Patents, Human Trials and Hospital Money",
    "Before Chapter 1: The Only 6 Basic Facts You Need": "Six Basic Facts to Know Before You Start",
    "1. What Problem Brain Devices Solve — And Why Most Fail": "1. What Brain Devices Fix, and Why Most of Them Fail",
    "Heat & Tissue Limits": "Implants Can Only Warm the Brain by 2 °C",
    "Body Fluid vs. Electronics": "Body Fluid Slowly Gets Into Electronics",
    "The Skull Blocks Signals": "The Skull Blurs Brain Signals",
    "FDA Approval Is Not Payment": "FDA Approval Does Not Mean Anyone Pays",
    "2. Where the Market Is Crowded vs. Where Open Wedges Exist": "2. Where the Market Is Crowded and Where There Is Still Room",
    "3. What Patents Block — And Where You Can Still Build": "3. What Patents Block, and Where You Can Still Build",
    "4. What Science Proved in Clinics vs. What Is Still Lab-Only": "4. What Has Worked in Patients and What Has Only Worked in the Lab",
    "Clinic-Ready Today (12 Verified Tracks)": "12 Kinds of Research Already Working in Patients",
    "Still Lab-Only (18 Verified Tracks)": "18 Kinds of Research Still Only in the Lab",
    "5. The Real Human-Data Bar (22 Verified NCT Studies)": "5. The Results 22 Real Human Trials Have Set",
    "6. How Devices Clear the FDA — And How Hospitals Actually Get Paid": "6. How Devices Get FDA Approval, and How Hospitals Actually Get Paid",
    "7. The 3-Wave Portfolio Ladder & Why Shared Factories Win": "7. Earning in Three Waves, and Why Sharing Factories Saves Money",
    "Who Acquires Successful BCI Companies": "Who Buys Successful Brain-Device Companies",
    "Physical Supply-Chain Pooling Across Our Fleet": "Buying Parts Together Across All Our Companies",
    "8. Live Software Verification & Cryptographic Integrity": "8. How We Check the Software and Catch Hidden Data Changes",
    "Safe Removal & Upgrade": "Taking the Device Out or Upgrading It Safely",
    "Bankruptcy Protection": "Protecting Patients If the Company Closes",
    "11. Who Runs the Device at 7:00 AM?": "11. Who Looks After the Device at 7:00 in the Morning?",
    "13. MRIs, Falls, Heat & Security Scanners Outside the Lab": "13. Will It Survive MRI Scans, Falls, Heat and Airport Scanners?",
    "14. Wireless Attack Surface & Who Owns Your Brain Data": "14. How Hackers Could Get In, and Who Owns Your Brain Data",
    '15. The "Keep-It-Running" Compact': "15. Our Promise to Keep Every Patient's Device Working",
    # First Principles white paper
    "Brain-Computer Interfaces from First Principles: Physics, Biology, Silicon, AI & Hospital Economics": "Brain Devices From the Ground Up: Physics, Biology, Chips, Software and Hospital Money",
    "1. Executive Summary: Zero Background Assumed": "1. The Short Version, No Background Needed",
    "2. The Five Real Brain Layers (Why Depth Dictates Everything)": "2. The Five Ways to Reach the Brain, and Why Depth Decides Everything",
    "3. Eight Bedrock Laws Uncovered by Deep 5-Whys Analysis": "3. Eight Rules No Brain Device Can Break",
    "4. From Lab to Living Room: The 3-Wave Venture Strategy": "4. From Lab to Living Room in Three Waves",
    "5. Where the Field Is Headed: The Next 3 to 5 Years (2026–2031) & Commercial Opportunities": "5. Where Brain Devices Are Headed From 2026 to 2031, and Where the Money Is",
    "6. Truth-in-Evidence & Companion Resources": "6. How We Label Facts and Models, and Where to Read More",
    # hospital deck
    "Why Hospitals Buy Our Tools — And Why Medtech Majors Acquire Them": "Hospitals Buy Tools That Save Money, and Big Device Makers Buy the Companies Behind Them",
    "Three Expensive Daily Problems Inside Every Neuro Hospital": "Three Costly Problems Brain Hospitals Face Every Day",
    "Existing hospital billing code & fixed Medicare surgery payment Codes Protect Hospital Margin on Day 1": "Billing Codes That Already Exist Let Hospitals Get Paid From Day One",
    "High-Value Inpatient & Outpatient Neurosurgical Payment Rails": "What Medicare Already Pays Hospitals for Brain Surgery",
    "Real 2024-2026 FDA Clearances De-Risk Every Modality": "Recent FDA Approvals Show Each Kind of Device Can Get Through",
    "Built to Match or Beat Verified ClinicalTrials.gov Safety Bars": "Our Safety Targets Match or Beat Those in Real Human Trials",
    "Six Premier US Neurosurgery & Neuro-ICU Trial Partners": "Six US Hospitals Where Our Trials Could Run",
    "Natural Bolt-On Acquisitions for Boston Scientific, Medtronic & Stryker": "Why Boston Scientific, Medtronic and Stryker Would Want to Buy Us",
    "Natural Bolt-On Acquisitions for Abbott, LivaNova & Integra/Natus": "Why Abbott, LivaNova and Integra/Natus Would Want to Buy Us",
    "Three Ways Hospitals & Strategic Buyers Work With Us Today": "Three Ways Hospitals and Device Makers Can Work With Us Now",
    # hard-questions deck
    "The 7 Hard Real-World Questions Every Brain Startup Must Answer": "Seven Hard Questions Every Brain-Device Company Has to Answer",
    "What Happens When Scar Tissue Forms & Batteries Wear Out?": "What Happens When Scar Tissue Grows and Batteries Wear Out?",
    "Why '1 Million Patients' Shrinks to ~10,000 in Years 1 to 3": "Why a Million Possible Patients Becomes About 10,000 in the First Three Years",
    "Can a Tired Nurse or Family Caregiver Run It Without a PhD?": "Can a Tired Nurse or Family Member Use It Without Special Training?",
    "How Do You Handle Brain Signals That Shift Every Week?": "How Do You Keep Up When Brain Signals Change Every Week?",
    "MRIs, Falls, Fever & Airport Scanners in Everyday Life": "Will the Implant Survive MRI Scans, Falls, Fevers and Airport Scanners?",
    "Stopping Bad Radio Signals & Protecting Brain-Data Ownership": "How Do You Block Hackers and Keep Patients in Charge of Their Brain Data?",
    "Built Into Our Shared Platform Before First-in-Human Surgery": "Our Platform Checks All Seven Answers Before Anyone Has Surgery",
    "Read the Full 15-Chapter White Paper & Live 7-Layer Atlas": "Where to Read the Full Story and Check the Numbers Yourself",
    # studio investor deck
    "One Shared Brain-Device Factory Beats 15 Standalone Startups": "Building 15 Brain-Device Companies Together Costs Less Than Building Them Apart",
    "Why Building a Brain Startup Usually Takes 7 to 10 Years": "Why a Brain-Device Company Usually Takes 7 to 10 Years to Build",
    "Fast-Cash Class II Tools First, High-Upside Implants Second": "Simpler Tools Earn Money First and Pay for the Harder Implants",
    "Five Wave 1 Companies Reach Revenue in 6 to 22 Months": "Five Companies Can Start Earning in 6 to 22 Months",
    "Real-World Investors & Public Markets Already Price This Ladder": "Investors Already Pay More for Companies That Earn Hospital Revenue",
    "Where Patents Are Crowded vs. Where We Have Clear Room": "Where Other Companies' Patents Crowd Us Out, and Where There Is Room",
    "Separating Clinic-Ready Science from Lab-Only Hype": "Which Research Is Ready for Patients and Which Is Still in the Lab",
    "22 Verified ClinicalTrials.gov Studies Define the Target Endpoints": "22 Real Human Trials Set the Results We Have to Match",
    "Every Startup Maps to a Real FDA Path & Hospital Payment Rail": "Each Company Has a Clear Route to FDA Approval and Hospital Payment",
    "Six Medtech Majors Actively Acquire Proven Neurotech Franchises": "Six Large Device Makers Regularly Buy Proven Brain-Device Businesses",
    "Shared Factories, Shared Chips & Shared Safety Lab Contracts": "Sharing Factories, Chips and Safety Labs Cuts Costs for Every Company",
    "A $120M Studio Envelope Funds 7 Startups Through First Revenue": "$120 Million Carries Seven Companies to Their First Sales",
    # technical deck
    "Inside the 7-Layer Verification OS & Engineering Guardrails": "How Our Platform Checks a Brain Device Before It Is Built",
    "188 Deterministic Physics, Signal & Regulatory Tools": "188 Calculators for Heat, Signals and FDA Rules That Always Give the Same Answer",
    "Electrodes, Watertight Packaging & Wireless Power Boundaries": "The Limits on Electrodes, Sealed Cases and Wireless Power",
    "Low-power brain recording chip & Neural Decoders": "Recording Chips and Brain-Reading Software",
    "low-power silicon Chips, Closed-Loop Stimulation & Focused Ultrasound": "The Limits on Chips, Brain Stimulation and Focused Ultrasound",
    "Matching Each Hardware Class to the Fastest Valid FDA Lane": "Picking the Fastest Safe FDA Route for Each Kind of Device",
    "Six Physical Supply-Chain Lead Times We Plan Around Early": "Six Parts That Take Months to Arrive, So We Order Them Early",
    "8-Tool JSON-RPC 2.0 MCP Server & Zero-Dependency Python SDK": "AI Assistants and Python Programs Can Use the Same Data We Do",
    "SHA-256 Provenance Manifest Prevents Silent Data Drift": "Every Data File Is Fingerprinted, So Hidden Changes Get Caught",
    "Clear Boundaries Between Public Facts and Engineering Models": "We Always Label What Is Public Fact and What Is a Computer Model",
    "Every Commit Passes 57 Factory Suites + Playwright DPR-2": "Every Change Must Pass 57 Automatic Test Sets Before It Ships",
}

JS_TITLES = {
    # fundraising deck
    "The Operating System for Building & Funding Brain-Device Companies": "One Place to Design, Test and Fund Brain-Device Companies",
    "Every Brain-Device Team Wastes 2–3 Years Reinventing the Same Core": "Every Brain-Device Team Spends 2 to 3 Years Rebuilding the Same Basics",
    "One Shared Engineering, Safety & Hospital-Payment Platform": "One Shared Set of Tools for Engineering, Safety and Hospital Payment",
    "2026–2030 Is the Commercial Inflection Point for Brain Devices": "Brain Devices Start Selling for Real Between 2026 and 2030",
    "Two Compounding Revenue Engines (SaaS Cash + Studio Equity)": "Two Ways We Earn: Software Subscriptions and Shares in the Companies We Start",
    "How We Acquire Our First 50 Paying Teams & 10 Enterprise Accounts": "How We Win Our First 50 Paying Teams and 10 Large Customers",
    "Production Engineering Discipline From Day 1": "Every Change Is Tested Before It Reaches Customers",
    "From Live Software Launch to $1.5M ARR & First Studio Spinout": "From Launch to $1.5 Million a Year and Our First Spin-Out Company",
    "Raising $2.5M Seed to Scale the Platform & Launch Wave 1": "We Are Raising $2.5 Million to Grow the Platform and Start the First Companies",
    # conference deck
    "Inside the Brain-Computer Interface Field": "How Devices That Read and Talk to the Brain Work Today",
    "Why 2026–2030 Is the Real Inflection Point": "Why 2026 to 2030 Is When Brain Devices Reach Real Patients",
    "The Five Real Places to Listen to a Human Brain": "The Five Places a Device Can Listen to the Brain",
    "Why a Headband Cannot Read Single-Cell Speech": "Why a Headband Cannot Pick Up the Words You Want to Say",
    "Why Going Inside Causes Scars & Signal Drift": "Why Implants Cause Scar Tissue and Signals That Fade",
    "Inside the Coin Implant & The 2.0 °C Heat Wall": "Why a Coin-Sized Implant Must Stay Under 2 °C of Warming",
    "Why Wireless Raw Data Overheats the Skull": "Why Sending Raw Brain Data by Radio Heats the Head Too Much",
    "Why Writing Back Requires Zero Net DC Charge": "Why Signals Sent Into the Brain Must Leave No Leftover Charge",
    "Why Brain AI Breaks Over Months (And the 150 ms Loop)": "Why Brain-Reading Software Slips Over Months and Must Answer in 150 ms",
    "Surviving 37 °C Saltwater, 3T MRI & US medical cybersecurity law": "Surviving Body Heat, Salt Water, MRI Scans and Hackers",
    "Five Rooms Every Surviving BCI Must Cross": "Five Rooms Every Brain Device Has to Get Through, From Lab to Living Room",
    "Who Is Leading Across All Five Brain Layers Today": "Who Leads in Each of the Five Ways to Reach the Brain",
    "Where the Real Uncrowded Opportunities Sit": "Where There Is Still Room for New Companies",
    "The 3-Wave Cash Ladder (Funding 7-Year Implants Safely)": "Earn Money in Three Waves to Pay for 7-Year Implant Programs",
    "NeuroForge OS: One Shared Core, Zero Guesswork": "NeuroForge: One Shared Set of Tools, Every Limit Checked First",
    "Where Brain-Computer Interfaces Are Headed Next": "Where Brain Devices Are Headed Next",
    "Where Real Commercial Money Is Made Across All Layers": "Where Brain-Device Companies Actually Make Money",
    "Eight Bedrock Laws on One Screen": "The Eight Rules of Physics and Biology No Device Can Break",
    "Build from First Principles. Ship to Real Patients.": "Start With What Physics Allows. Finish With Real Patients.",
}

RAW_ALL = [
    (">surgical film. Clear 1-to-2-year US safety review fast<", ">surgical film. Quick FDA review, fast<"),
    (">WAVE 3 · CLASS III permanent-implant approval (58-96 MO)<", ">WAVE 3 · PERMANENT IMPLANTS (58-96 MO)<"),
    (">WAVE 2 · DE NOVO / HDE (34-54 MO)<", ">WAVE 2 · NEW-DEVICE REVIEW (34-54 MO)<"),
]

RAW = {
    "BCI_FIRST_PRINCIPLES_WHITEPAPER.html": [
        ('<a href="#sec-abstract">1. Executive Summary</a>', '<a href="#sec-abstract">1. The Short Version</a>'),
        ('<a href="#sec-modalities">2. Five Brain Layers</a>', '<a href="#sec-modalities">2. Five Ways In</a>'),
        ('<a href="#sec-laws">3. Eight Bedrock Laws</a>', '<a href="#sec-laws">3. Eight Rules</a>'),
        ('<a href="#sec-strategy">4. 3-Wave Strategy &amp; Platform</a>', '<a href="#sec-strategy">4. Three Waves</a>'),
        ('<a href="#sec-horizon">5. Next 3–5 Years (2026–2031)</a>', '<a href="#sec-horizon">5. 2026 to 2031</a>'),
    ],
}

PAGES = ["index.html", "BCI_PLATFORM_SOLUTION.html", "NEUROFORGE_WHITEPAPER.html", "BCI_ATLAS_WHITEPAPER.html", "BCI_FIRST_PRINCIPLES_WHITEPAPER.html"] + [f"decks/{n}" for n in (
    "hospital-acquirer-deck.html", "real-world-hard-questions-deck.html", "studio-investor-deck.html",
    "technical-regulatory-deck.html", "platform-fundraising-deck.html", "conference-big-picture-deck.html")]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def rewrite_headings(txt: str, counter: list) -> str:
    def sub(m):
        inner = m.group(3)
        plain = _norm(inner)
        new = HEADINGS.get(plain)
        if not new:
            return m.group(0)
        counter[0] += 1
        lead = re.match(r"^(\s*(?:<span[^>]*>\s*</span>|<span class=\"sd-ico[^>]*></span>)\s*)", inner)
        return f"{m.group(1)}{lead.group(1) if lead else ''}{html.escape(new, quote=False)}{m.group(4)}"
    return re.sub(r"(<h([1-3])[^>]*>)(.*?)(</h\2>)", sub, txt, flags=re.S)


SUB_FIXES = [
    (r"^existing hospital billing code (\d)", r"Billing code \1"),
    (r" (?:&amp;|&) fixed Medicare surgery payment (0\d)", r" and Medicare surgery groups \1"),
    (r"^fixed Medicare surgery payment (0\d)", r"Medicare surgery group \1"),
    (r"^extra Medicare new-technology hospital payment", "Extra Medicare payment for new technology"),
    (r"^existing ", "Existing "), (r"^extra ", "Extra "), (r"^fixed ", "Fixed "),
]


SUB_EXACT = {
    "1. Pilot Fast Class II Tools": "1. Try Our Simpler, Faster-to-Approve Tools",
    "2. Co-Sponsor early human safety study / human safety trial Trials": "2. Help Run Early Human Safety Trials",
    "3. License Shared Silicon &amp; QMS": "3. License Our Shared Chips and Quality System",
    "1. Every Team Rebuilds the Same Safety Plumbing": "1. Every Team Rebuilds the Same Safety Basics",
    "Automated government human safety trial Evidence": "Human Trial Paperwork, Prepared Automatically",
    "Class II Fast Clearances": "Faster Approvals (About 1 to 2 Years)",
    "Class III Full Approvals": "Full Approvals for Permanent Implants (5 to 7 Years)",
    "Focused Ultrasound &amp; BBB Opening": "Focused Ultrasound and Briefly Opening the Brain's Protective Barrier",
    "Hardware Safety Clamps (US medical cybersecurity law)": "Built-In Hardware Limits Hackers Cannot Override",
    "Hospital-Grade Disposable EEG / Optical Sensor Caps (ISO 13485)": "Hospital-Grade Single-Use Sensor Caps",
    "ISO 10993 CNS Biocompatibility &amp; Large-Animal certified lab safety clinical trial contractor": "Outside Labs That Test Body Safety in Animals",
    "ISO 10993 CNS Biocompatibility &amp; Large-Animal certified lab safety clinical trial contractor (22 wks)": "Outside Labs That Test Body Safety in Animals (22 weeks)",
    "Live MCP Endpoint (POST /atlas/mcp)": "A Live Link AI Assistants Can Ask Questions Through",
    "Live Verification via GET /atlas/manifest": "A Live Check Anyone Can Run on the Data Files",
    "Low-Noise Implantable low-power silicon ASIC Foundry Shuttle (180nm / 65nm)": "Shared Chip-Making Runs for Implant Chips",
    "Low-Noise Implantable low-power silicon ASIC Foundry Shuttle (180nm / 65nm) (24 wks)": "Shared Chip-Making Runs for Implant Chips (24 weeks)",
    "Low-power brain recording chip &amp; Neural Decoders": "Recording Chips and Brain-Reading Software",
    "Medical Piezoelectric / CMUT Ultrasound Transducer Arrays": "Medical Ultrasound Emitters",
    "Safe Auto-Tuning (FDA pre-approved software update rules)": "Safe Automatic Tuning Under FDA-Approved Update Rules",
    "Thin-Film Polyimide / Parylene Micro-Array Foundry": "Makers of Thin, Flexible Electrode Films",
    "Thin-Film Polyimide / Parylene Micro-Array Foundry (18 wks)": "Makers of Thin, Flexible Electrode Films (18 weeks)",
    "Watertight Titanium / Ceramic High-Density Feedthroughs (26 wks)": "Sealed Titanium and Ceramic Wire Passages (26 weeks)",
    "Watertight Titanium / Ceramic High-Density Feedthroughs": "Sealed Titanium and Ceramic Wire Passages",
    "Watertight Packaging &amp; Feedthroughs": "Sealed Cases and Wire Passages",
    "Wireless Power &amp; SAR Safety": "Wireless Power and Body-Heating Safety",
    "Typed Python SDK (packages/atlas_sdk)": "A Python Library for Programmers",
    "Truth-in-Evidence &amp; Live Diligence Room": "Every Fact Labelled, With a Live Room to Check It",
    "Neurosurgeon (Zero Extra OR Drag)": "Neurosurgeon (No Extra Time in Surgery)",
    "Platform-Wide Guardrails": "Safety Limits Built Into the Whole Platform",
    "Still Lab-Only (Needs Longer Horizon)": "Still Only in the Lab (Needs More Years)",
    "Immediate Wave 1 + Wave 2 Deployment ($98.5M)": "Starting the First Two Waves Now ($98.5M)",
    "7 Verified Data Layers": "7 Checked Data Layers",
}


def fix_subheads(txt: str) -> str:
    def sub(m):
        inner = m.group(3)
        if "<" in inner:
            return m.group(0)
        new = SUB_EXACT.get(inner.strip(), inner)
        for pat, rep in SUB_FIXES:
            new = re.sub(pat, rep, new)
        return m.group(1) + new + m.group(4)
    return re.sub(r"(<h([3-4])[^>]*>)([^<]*)(</h\2>)", sub, txt)


def rewrite_js(txt: str, counter: list) -> str:
    for old, new in JS_TITLES.items():
        pat = 'title: ' + json.dumps(old, ensure_ascii=False)
        if pat in txt:
            txt = txt.replace(pat, 'title: ' + json.dumps(new, ensure_ascii=False))
            counter[0] += 1
    return txt


sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_scope  # noqa: E402


def main() -> int:
    changed, heads, dbl = [], [0], 0
    only = page_scope.only_arg(sys.argv[1:])
    pages = DOCS.rglob("*.html") if only is None else page_scope.scoped_pages(only)
    for p in pages:
        t0 = p.read_text(encoding="utf-8")
        t = t0
        for old, new in DOUBLED:
            dbl += t.count(old)
            t = t.replace(old, new)
        rel = p.relative_to(DOCS).as_posix()
        for old, new in RAW_ALL + RAW.get(rel, []):
            t = t.replace(old, new)
        if rel in PAGES:
            t = fix_subheads(rewrite_js(rewrite_headings(t, heads), heads))
        if t != t0:
            p.write_text(t, encoding="utf-8")
            changed.append(rel)
    print(json.dumps({"status": "PASS", "doubled_words_fixed": dbl, "headings_rewritten": heads[0], "files_changed": len(changed)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
