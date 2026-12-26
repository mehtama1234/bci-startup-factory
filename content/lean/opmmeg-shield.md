# OPM-MEG Shield — Lean Startup Guide: Problems, Solutions & Honest Q&A

> **Core Bet:** Epilepsy centers want wearable magnetic brain scanners for children who cannot sit still in helium-cooled helmets, and they need an independent check on room magnetism, helmet warmth, motion tracking, and source accuracy before trusting any scan.

## 1. Four practical headaches stop clinics from running wearable magnetic brain scans every day

- **Problem 1 — Passing metal and power lines silently blind the scanner:** Hospital floors sit above elevators, subway lines, and power cables that shift the room's magnetic field every few seconds. When background magnetism rises above 1.0 nanotesla, the quantum sensors saturate and technicians lose minutes of seizure data without noticing right away.
- **Solution 1 — Continuous room-field checking before and during each scan:** OPM-MEG Shield checks the leftover magnetic field against the 1.0 nanotesla ceiling and flags room drift immediately so staff can rebalance the wall coils before starting a pediatric session.
- **Problem 2 — Heated glass sensor cells make the helmet uncomfortable for children:** Each tiny rubidium cell runs hot on the inside, and packing dozens of sensors onto a small child's cap traps heat near the scalp. If the lining warms past 41.0 degrees Celsius, the child pulls the cap off or risks skin irritation.
- **Solution 2 — Strict skin-side temperature verification on every check:** The tool verifies measured inner-helmet temperature against the 41.0 degrees Celsius ceiling so teams catch blocked vents or worn insulation pads before placing the cap on a patient.
- **Problem 3 — Natural head movement injects fake spikes into the recording:** Children blink, swallow, and turn toward parents during a 45-minute appointment. If the optical tracker slips by more than 2.0 millimeters, movement through leftover room magnetism mimics a seizure burst on the screen.
- **Solution 3 — Motion-tracking accuracy gate tied to each recording:** OPM-MEG Shield checks head-tracking error against the 2.0 millimeter limit, rejecting blurry sessions before a neurologist wastes time reading motion noise.
- **Problem 4 — Surgeons cannot act on a seizure map with unknown location drift:** Removing seizure tissue requires millimeter accuracy next to speech and movement regions. Without proof that the helmet places a known test signal within 5.0 millimeters, surgical teams fall back on invasive brain wires.
- **Solution 4 — Phantom calibration check before clinical review:** Teams run a test coil inside a head model and verify that localization error stays at or below 5.0 millimeters, producing a dated pass-or-fail record for quality assurance.

## 2. Six honest questions a hospital director or investor should ask before buying

- **Q1 — Is OPM-MEG Shield cleared by the FDA for patient diagnosis?**
  No. This is an early bench and quality-assurance verification tool for research sites and hardware makers. Any clinical diagnostic use requires full regulatory testing and formal clearance.
- **Q2 — Does this replace the metal-walled shielded room?**
  No. You still need a magnetically shielded room and active cancellation coils to push Earth's 50,000 nanotesla field down below 1.0 nanotesla. This software verifies that the room and helmet are staying inside safe limits.
- **Q3 — Who actually pays for this today?**
  Academic pediatric epilepsy centers, wearable MEG helmet manufacturers, and hospital physics teams who need repeatable daily checks when bringing new rooms online.
- **Q4 — Why wouldn't a helmet vendor just build these four checks into their own dashboard?**
  Vendors do build internal diagnostics, but hospital clinical engineers and multi-center trial sponsors prefer an independent check that logs identical pass-or-fail records across different helmet revisions and shielded rooms.
- **Q5 — What is the hardest unsolved physics problem in this market?**
  Keeping dozens of sensors closely packed on a small head while rejecting strong magnetic interference from nearby hospital equipment without making the cap heavy or hot.
- **Q6 — How could this business fail in the first two years?**
  If wearable OPM-MEG hardware adoption stays limited to a dozen research universities, the total number of installed rooms will be too small to support a standalone software company.
