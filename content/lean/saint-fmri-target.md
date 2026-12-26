# SAINT fMRI Target — Lean Startup Guide: Problems, Solutions & Honest Q&A

> **Core Bet:** Outpatient psychiatric clinics adopting five-day accelerated magnetic stimulation cannot afford targeting drift, rushed breaks, or overdosed pulse counts; a simple pre-session safety check keeps every patient inside the proven Stanford boundaries.

## 1. Outpatient clinics adopting five-day magnetic stimulation run into four practical operational failures

- **Problem 1 — Scalp-measurement coil placement misses the mood target.** Technicians who rely on manual ruler marks or loose head caps routinely drift 8 to 15 millimeters off the functional MRI target, wasting five full days of clinic chair time.
- **Solution 1 — Hard 4.0 mm coil-to-target check.** SAINT fMRI Target requires measured optical or MRI-guided registration error at or below 4.0 mm before signing off on a session.

- **Problem 2 — Busy clinic schedules squeeze the rest window between sessions.** When a patient arrives late or a chair falls behind, staff are tempted to run sessions 25 or 30 minutes apart to finish before closing time, undermining brain recovery and raising seizure risk.
- **Solution 2 — Enforced 50.0-minute minimum break.** The checker blocks any session plan with less than 50.0 minutes between consecutive runs so clinic throughput pressure never overrides patient safety.

- **Problem 3 — Technicians turn up pulse intensity to "make it stronger."** Because standard once-daily TMS protocols often run at 120% of motor threshold, staff transitioning to five-day accelerated therapy can accidentally set the machine too high.
- **Solution 3 — Strict 90.0% MT intensity cap.** Every session check verifies that pulse strength stays at or below 90.0% of the patient's measured motor threshold.

- **Problem 4 — Double-logged or repeated blocks push daily pulse counts too high.** Across ten sessions a day, a miscounted restart after a coil overheat can silently push a patient past the safe daily pulse total.
- **Solution 4 — Fixed 18,000 daily pulse ceiling.** Tracking cumulative daily pulses against a hard 18,000-pulse cap stops accidental overdosing before the next block begins.

## 2. Six blunt questions every clinic director, psychiatrist, and hospital buyer asks

- **Q1 — Who buys SAINT fMRI Target?** Interventional psychiatry clinics, academic depression centers, and clinical trial sites running five-day accelerated TMS protocols who want an independent safety log for every treatment block.
- **Q2 — Does this software replace an MRI scanner or a TMS machine?** No. Clinics still acquire the functional MRI scan, compute the individualized target coordinate, and deliver pulses with their cleared TMS stimulator and coil tracker; SAINT fMRI Target verifies the four numerical safety limits and saves a signed session record.
- **Q3 — Why can't a TMS machine already enforce all four limits by itself?** Many clinics mix an external optical neuronavigation camera, a separate MRI targeting report, a front-desk scheduling sheet, and a standalone TMS console that do not share one unified safety check. Checking all four numbers together closes the gaps between those separate tools.
- **Q4 — Can clinics use this for standard six-week TMS protocols too?** The default limits match the five-day accelerated schedule (4.0 mm error, 50.0-minute rest, 90.0% MT, 18,000 daily pulses). Standard six-week protocols use different single-session rules, so clinics should only apply this checker to five-day accelerated sessions.
- **Q5 — Is SAINT fMRI Target an FDA-cleared medical device?** No. It is a pre-session verification and audit-record software tool, not an FDA-cleared targeting or stimulation device, and does not replace physician judgment.
- **Q6 — What is the biggest risk to this product's adoption?** If large TMS hardware vendors bundle native fMRI targeting, break timers, and pulse caps directly inside their own closed consoles, independent clinics may have less need for a separate verification layer.
