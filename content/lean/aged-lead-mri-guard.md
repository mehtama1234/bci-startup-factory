# AgedLead MRI Guard — Lean Startup Guide: Problems, Solutions & Honest Q&A

> **Core Bet:** Hospitals cancel or delay thousands of needed MRI scans every year because older brain and nerve wires lack a fast, consistent pre-scan safety check; a shared four-limit clearance checker lets radiology teams catch cracked, kinked, or high-power scan setups before the patient enters the magnet room.

## 1. Radiology departments hit four recurring safety gaps whenever a patient with an older nerve implant needs an MRI

- **Problem 1 — Scanning an aged wire with standard high-power MRI settings.** Technologists pressed for time sometimes run a default brain or spine scan sequence whose radio-wave energy pushes an older wire tip past safe heat limits.
- **Solution 1 — Hard 2.0 °C peak tip-heating gate.** AgedLead MRI Guard blocks scan clearance whenever the predicted lead-tip temperature rise exceeds 2.0 °C, preventing thermal injury to nearby brain or nerve cells.

- **Problem 2 — Missing silent wire fractures hidden under the skin.** A patient can feel fine even when an implanted wire has a partial break or a leaking seal that turns radio waves into a hot spot.
- **Solution 2 — Mandatory 20.0% electrical impedance drift check.** Before a scan is approved, the software compares the latest wire resistance reading against the original post-surgery baseline and rejects any lead that has drifted by more than 20.0%.

- **Problem 3 — Confusing scanner power numbers across different MRI machines.** Older safety sheets used body-weight heating estimates that vary wildly between scanner brands, making it easy to pick an unsafe radio power setting.
- **Solution 3 — Strict 2.0 µT B1+rms radio-power cap.** AgedLead MRI Guard enforces a clear 2.0 µT ceiling on the scanner's B1+rms setting so technologists use the same measurable radio-power limit on every machine.

- **Problem 4 — Overlooking tight wire kinks on prior X-rays.** A wire looped sharply behind the ear or near the collarbone can look harmless at a glance, yet tight bends focus radio-wave heating and split the outer insulation.
- **Solution 4 — Verified 4.0 mm minimum bend-radius check.** The pre-scan checklist requires measuring the tightest curve on X-ray or CT imaging and blocks clearance if any bend radius is tighter than 4.0 mm.

## 2. Six blunt questions every hospital physicist, radiologist, and regulator asks about aged-lead MRI checks

- **Q1 — Who actually pays for AgedLead MRI Guard?** Primary buyers are hospital radiology departments, academic medical centers with large deep-brain stimulation and spinal-cord stimulation clinics, and outpatient MRI networks that handle complex implanted-device patients.
- **Q2 — Does this software measure wire resistance or read X-rays by itself?** No. A clinic nurse or technician still reads the wire impedance from the implant programmer, a radiologist or technologist measures the tightest wire bend on X-ray or CT, and the scanner console reports B1+rms; AgedLead MRI Guard checks all four numbers against fixed safety ceilings and saves a permanent sign-off record.
- **Q3 — Why not just use a paper checklist or a shared PDF form?** Paper forms let staff skip baseline comparisons, misread units, or approve a scan with a borderline impedance jump during a busy evening shift. A dedicated checker refuses missing baselines, flags out-of-range measurements immediately, and records which physicist or radiologist signed off.
- **Q4 — What if an implant maker's own MRI label sets a stricter limit than 2.0 µT or 4.0 mm?** The device maker's official labeling always takes priority when it is stricter. AgedLead MRI Guard is meant to catch unsafe aged-lead conditions and enforce baseline ceilings, never to override a manufacturer's tighter warning or contraindication.
- **Q5 — Is AgedLead MRI Guard cleared by the FDA?** No. It is a pre-scan documentation and safety-verification aid for hospital staff, not an FDA-cleared clinical diagnostic device and not a replacement for an MRI medical physicist.
- **Q6 — What could kill this business?** If major implant makers build automatic aged-lead MRI clearance directly into their own clinician programmers and electronic health record alerts, hospitals may not pay for a standalone safety checker unless it covers mixed-brand and abandoned wires that single vendors will not support.
