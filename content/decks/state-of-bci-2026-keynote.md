# State of Brain-Computer Interfaces (2026–2031) — 12-Slide Keynote Script & Spoken Notes

> **HTML Deck:** `docs/decks/state-of-bci-2026-keynote.html`
> **Companion Briefing:** `content/field/state-of-bci-2026.md`
> **Pacing:** 5-minute investor pitch (~25 seconds per slide) or 20-minute conference talk (~95 seconds per slide).

---

## Slide 01: Where Brain-Computer Interfaces Are Headed — and Why Most Teams Stall

- **On the slide:** 61 verified products (15 hardware studios + 46 clinical and ops tools), 30 peer-reviewed studies, 27 patent families across 6 layers, and 183 reusable engineering building blocks.
- **What to say:** Brain-computer interfaces are no longer lab science fiction. Paralyzed patients are already typing and speaking through implants in human trials. The hard question in 2026 is why almost no hospital can offer them yet—and what has to change so they reach everyday care over the next five years.

## Slide 02: Millions of patients face daily limits where pills stop working

- **On the slide:** Addressable US and EU patient counts across paralysis and ALS (320K+), drug-resistant epilepsy (1.1M), treatment-resistant depression (2.8M), chronic spinal and stroke motor loss (1.9M), profound blindness (480K), and acute ICU coma/seizures (650K/year).
- **What to say:** Start with the patient, not the silicon. Pills travel through the whole bloodstream; they cannot restore a severed spinal signal or stop a seizure fifty milliseconds after it begins. Every bar on this chart is a clinical population where specialist doctors are already waiting for reliable, reimbursable devices.

## Slide 03: Six neural interface methods trade signal detail against surgery risk

- **On the slide:** 2.5D anatomical cutaway of all six methods side-by-side with the signal-detail vs. surgery-risk chart.
- **What to say:** Every brain interface sits on one physical trade-off. Skull bone blurs electrical signals, so scalp wearables have zero surgical risk but low spatial detail. Intracortical threads sit right next to single neurons for fast typing and speech, but require opening the skull. Endovascular stents and thin-film surface sheets aim directly at the middle—strong signals with lower surgical trauma.

## Slide 04: Five concrete engineering shifts will decide which devices reach home use by 2031

- **On the slide:** (1) Drift-resistant decoders with automatic safety pause, (2) cooler chips and battery-free wireless power under 2 °C, (3) lower-risk endovascular and surface placement, (4) closed-loop psychiatric and pain biomarkers, and (5) pre-trial digital verification.
- **What to say:** The next five years are an engineering and clinical-operations race, not a basic-physics mystery. The teams that win home use will be the ones that stay accurate past Day 90 without daily clinic visits, stay strictly below 2 °C of tissue heating, and pass hospital procurement cleanly.

## Slide 05: Twenty-three active peer companies cluster around recording probes while ops stays fragmented

- **On the slide:** Landscape map plotting 23 active companies by surgical depth and clinical/FDA maturity.
- **What to say:** Notice the cluster. NeuroPace and Saluda already have commercial FDA approvals in closed-loop stimulation. Synchron, Neuralink, Precision, and Paradromics are pushing hard through human trials. Almost all venture money goes into the probe itself, while verification, cybersecurity, hospital billing, and long-term patient support stay fragmented.

## Slide 06: Six predictable bottlenecks cost strong teams 18 to 36 months of rework

- **On the slide:** Months lost when caught late—tissue heating > 2 °C (+14 mo), hermetic seal and battery fade (+18 mo), Day-90 signal drift (+12 mo), FDA 524B security and update rules (+10 mo), hospital billing and committee rejection (+16 mo), and explant liability (+9 mo).
- **What to say:** None of these six failures are surprises. Teams hit them because hardware engineers, decoder teams, security reviewers, and hospital billing leads check their numbers in separate spreadsheets—and only discover a broken limit after spending millions on animal studies or FDA filings.

## Slide 07: Electrode hardware is heavily patented (86/100); verification, ops, and continuity stay wide open

- **On the slide:** 6-layer patent crowdedness vs. white-space chart paired with the 2.5D four-stage clinical lifecycle (cleanroom → operating room → home desk → explant archive).
- **What to say:** Look at the patent filings across 27 verified families. Raw electrode materials are 86 out of 100 crowded. Meanwhile, automated thermal-and-power verification, zero-raw-export multi-site learning, focused ultrasound dosing, hospital value-analysis ROI, and funded explant continuity sit at 64 to 74 out of 100 open white space.

## Slide 08: One shared verification platform powering 61 fail-closed products

- **On the slide:** 2.5D modular verification workbench + four proof points (fail-closed math, signed SHA-256 receipts, 6-part automated QA on all 61 products, human + AI agent native).
- **What to say:** Instead of building one brittle point tool, we built one shared verification platform. Every single one of our 61 products checks real inputs fail-closed—rejecting bad or missing values with HTTP 400—and emits a signed SHA-256 receipt that any regulator, hospital committee, or investor can verify.

## Slide 09: Modular building blocks let us assemble and verify startup #62 in minutes

- **On the slide:** Four-stage architecture flow (`startup.json` → `BlockComposer` across 183 packages / 308 verified functions → hardened House UI + OpenAPI + MCP → automated 6-dimension QA gate).
- **What to say:** This is why the platform compounds. Because our validation, security headers, rate limits, UI shell, and 6-part test harness are reusable building blocks, assembling and verifying startup #62 takes minutes instead of six months of boilerplate.

## Slide 10: Fast software revenue from 60-day pilots funds disciplined clinical milestones

- **On the slide:** Typical FDA clearance years and evidence cost by pathway paired with our three commercial engines (60-day fixed-fee pilots, enterprise/hospital site licenses, shared-core venture spin-outs).
- **What to say:** We do not wait seven years for a Class III implant approval to earn revenue. Device makers, clinical trial sites, payers, and diligence funds can start a 60-day paid pilot with their own CSV or JSON files this week and convert to annual site licenses.

## Slide 11: Eighteen-month execution roadmap governed by strict stop-or-change rules

- **On the slide:** Months 1–3 (10 live buyer sessions per priority tool, 30% pilot bar), Months 4–6 (paid 60-day pilots + self-hosted Docker), Months 7–12 (independent pen-test, SOC 2 Type I, 25+ clinical dataset benchmarks), Months 13–18 (multi-site hospital rollout + top 3 spin-outs).
- **What to say:** Every step has a measurable stop-or-change rule. If fewer than 3 out of 10 qualified buyers export a signed receipt or request a pilot in 14 days, we fix or narrow the workflow before writing another line of feature code.

## Slide 12: Test the live tools today with your own real numbers

- **On the slide:** Direct next steps for device makers, investors, hospital buyers/payers, and developers/AI agents.
- **What to say:** Do not take a slide's word for it. Upload one real device or trial file into any of the 61 live tools, inspect the signed SHA-256 receipt, read the companion executive white paper, or sign up for a 60-day pilot today.

---

## Plain Definitions for Every Term Used in This Keynote

- **BCI (Brain-computer interface):** A device or software that reads electrical or optical signals from the brain or delivers controlled pulses back to the nervous system.
- **ECoG (Electrocorticography):** A thin, flexible sheet of contacts placed on the brain surface under the skull without piercing tissue.
- **FDA:** U.S. Food and Drug Administration — the agency that evaluates safety and clinical evidence before a medical device can be tested in people or sold in the United States.
- **FDA Section 524B:** U.S. cybersecurity law requiring connected medical devices to include threat modeling, secure updates, and software component tracking.
- **MCP (Model Context Protocol):** A standard machine-readable interface allowing software tools and AI agents to call verified checks with strict input rules.
- **SHA-256:** A 64-character mathematical fingerprint computed from a record; changing even one digit changes the entire fingerprint.
