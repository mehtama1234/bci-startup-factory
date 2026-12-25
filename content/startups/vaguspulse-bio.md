# VagusPulse Bio

> **Category:** Hardware Engineering Studio
> **Summary:** Closed-loop vagus nerve stimulation safety studio verifying cuff sizing, cardiac bradycardia floors, and fiber-selectivity limits for rheumatoid arthritis.
> **Primary API Endpoint:** `POST /api/physics/evaluate` (paired with `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, and `GET /api/dataroom.zip`)
> **Live Path:** /apps/vaguspulse-bio

## 1. Step-by-step questions behind listening before dosing on the cervical vagus nerve

- **Why 1 — Why do many adults with rheumatoid arthritis seek an alternative after multiple biologic drugs fail?** Biologic immune drugs suppress systemic inflammation across the entire body, cost tens of thousands of dollars per year, carry serious infection risks, and still lose effectiveness in a substantial share of patients. Stimulating the cervical vagus nerve activates the inflammatory reflex, lowering inflammatory cytokines without systemic drug toxicity.
- **Why 2 — Why do fixed open-loop vagus nerve stimulation schedules cause side effects or inconsistent relief?** The cervical vagus nerve is a mixed cable carrying thousands of fibers that control heart rate, vocal cords, throat sensation, and immune organs. Because nerve contact impedance shifts as fibrous tissue grows around the cuff, a fixed current pulse can gradually become too weak to recruit target A- and B-fibers or too strong, spilling into nearby fibers that cause hoarseness, coughing, or throat pain.
- **Why 3 — Why does wrapping a cuff around a peripheral nerve introduce mechanical and cardiac hazards?** A cuff whose inner diameter is too close to the nerve diameter pinches the tiny blood vessels supplying the outer nerve sheath, causing epineural ischemia and permanent nerve damage. At the same time, excessive stimulation of cardiac-bound efferent vagal fibers can slow the heart dangerously into bradycardia.
- **Why 4 — Why must a closed-loop implant abstain from dosing when the nerve reply is unclear?** Reading the evoked compound action potential immediately after a test pulse confirms whether target fibers actually fired. If electrode motion or noise hides that reply, guessing a higher current risks recruiting painful unmyelinated C-fibers or slowing the heart without verified therapeutic engagement.
- **Why 5 — Why does VagusPulse Bio enforce cuff geometry, charge, C-fiber, duty-cycle, and heart-rate gates in one hard-stop server?** Every peripheral nerve implant must satisfy mechanical perfusion, electrochemical charge, autonomic cardiac, and chronic fatigue limits simultaneously. Locking those thresholds into a repeatable server gate lets engineers and rheumatologists verify dosing boundaries before hardware prototyping or animal studies begin.

## 2. Exact physical and regulatory limits verified by VagusPulse Bio

Every request to `POST /api/physics/evaluate` merges caller inputs with the default parameter set (`nerve_diameter_mm = 2.4`, `cuff_inner_diameter_mm = 3.1`, `stim_current_ma = 1.25`, `pulse_width_us = 250.0`, `min_heart_rate_bpm = 56.0`, `off_target_c_fiber_pct = 6.5`, `duty_cycle_pct = 10.0`). Non-finite values or non-positive diameters fail closed immediately with `BIOELECTRONIC_VNS_SAFETY_BLOCK`.

Valid inputs are evaluated across seven hard pass/hold rules combining `server.py` and `verify_vagus_bioelectronic_therapy`:

- **Epineural perfusion cuff ratio:** `cuff_to_nerve_ratio = cuff_inner_diameter_mm / max(nerve_diameter_mm, 0.2)` must sit between `1.15x` and `1.60x` inclusive (`CUFF_SIZING_HAZARD` outside that window).
- **Stimulation current cap:** `stim_current_ma` must stay within `(0.0, 3.5]` mA (`STIM_CURRENT_LIMIT`).
- **Pulse width cap:** `pulse_width_us` must stay within `(0.0, 1000.0]` µs (`PULSE_WIDTH_LIMIT`).
- **Charge per phase cap:** `charge_per_phase_uc = (stim_current_ma × pulse_width_us) / 1000.0` must stay at or below `2.5 µC` (`CHARGE_PER_PHASE_LIMIT`).
- **Cardiac bradycardia safety floor:** `min_heart_rate_bpm` must remain at or above `45.0 bpm` (`VAGAL_BRADYCARDIA_HALT`).
- **Unmyelinated pain-fiber spillover cap:** `off_target_c_fiber_pct` must stay at or below `15.0%` (`C_FIBER_PAIN_SPILLOVER`).
- **Chronic nerve-fatigue duty cycle cap:** `duty_cycle_pct` must stay at or below `35.0%` (`NERVE_FATIGUE_DUTY`).

Protocols passing all seven limits return `BIOELECTRONIC_VNS_SAFE_PASS`. Any violation triggers `bci-physics-fail-closed`, writes a SHA-256 ledger entry, and queues a high-severity clinician review item. Regulatory tracking targets Class III `FDA 21 CFR 812 (IDE / PMA)`, `ISO 14708-3`, `ISO 10993-6` (peripheral nerve biocompatibility), `IEC 62304 Class C`, and `CBraMod` under a Predetermined Change Control Plan.

## 3. Where current research stands and what still blocks clinical adoption

An FDA-approved vagus nerve implant already exists for rheumatoid arthritis, proving that bioelectronic stimulation of the cervical vagus nerve can reduce joint inflammation in patients who failed drug therapy. VagusPulse Bio is an untested software model and concept: no cuff, implanted pulse generator, or sensing circuit has been built or tested in animals or people, and no clinical superiority over existing open-loop implants has been shown.

Three technical gaps still limit closed-loop vagus nerve implants in practice: reliably isolating faint nerve replies from much larger neck-muscle electrical artifacts during everyday movement; mapping each patient's individual nerve fascicle layout so stimulation avoids vocal-cord fibers; and proving in controlled trials that closed-loop dose adjustment produces measurably better arthritis remission than fixed daily dosing.

## Plain Definitions for Every Term Used in This Writeup

- **A-fibers and B-fibers:** Insulated nerve fibers inside the vagus nerve that conduct electrical signals rapidly and are targeted for anti-inflammatory therapy.
- **Biologic drugs:** Engineered protein medications, typically injected or infused, that block specific immune signals driving rheumatoid arthritis.
- **Bradycardia:** An abnormally slow heart rate, which can cause dizziness or fainting if vagus nerve stimulation slows cardiac pacing too far.
- **C-fibers:** Thin, uninsulated nerve fibers that conduct pain and sensory irritation signals when stimulation current is too high.
- **Cervical vagus nerve:** The main parasympathetic nerve running down both sides of the neck between the brain and major internal organs.
- **Compound action potential:** The combined electrical reply produced by a group of nerve fibers firing together immediately after a stimulation pulse.
- **Cytokines:** Signaling proteins released by immune cells that drive swelling and joint damage in rheumatoid arthritis.
- **Duty cycle:** The percentage of total time during which electrical stimulation pulses are actively delivered to the nerve.
- **Epineural ischemia:** Restricted blood flow to the outer protective layer of a nerve caused by mechanical pressure from an overly tight cuff.
- **Fascicle:** A distinct sub-bundle of nerve fibers grouped inside a larger peripheral nerve trunk.
- **Inflammatory reflex:** A neural circuit in which vagus nerve signals instruct the spleen and immune system to lower inflammatory protein production.
- **ISO 10993-6:** The international standard for testing local biological tissue reactions after implanting a medical material next to living tissue or nerves.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators.
- **Open-loop stimulation:** Delivering pre-scheduled electrical pulses without measuring the nerve's live electrical reply to adjust the dose.
- **Rheumatoid arthritis:** A chronic autoimmune disorder in which the immune system attacks joint linings, causing pain, swelling, and cartilage erosion.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
