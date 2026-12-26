# CortiVision Guard — Lean Startup Guide: Problems, Solutions & Honest Q&A

> **Core Bet:** Cortical vision teams scaling from 60 contacts to hundreds cannot risk a single stimulation-induced seizure derailing a human blindness trial; a strict frame-level safety gate keeps every pulse pattern below tissue and seizure thresholds.

## 1. Visual cortex implant teams hit four hard safety and usability walls as they scale up dot counts

- **Problem 1 — Turning up pulse charge to make dim dots brighter.** When a contact sits slightly farther from active visual cells, engineers are tempted to raise pulse current until the patient sees a bright flash, accidentally crossing tissue-damage limits.
- **Solution 1 — Hard 30.0 uC/cm2 charge-density ceiling.** CortiVision Guard blocks any pulse recipe above 30.0 uC/cm2 so brightness tuning never trades away long-term brain tissue safety.

- **Problem 2 — Firing too many electrodes in the same millisecond.** Drawing a complex shape by pulsing dozens of neighboring contacts at once synchronizes a wide patch of visual cortex and can spark a spreading seizure.
- **Solution 2 — Maximum 16 simultaneous active contacts.** Limiting concurrent firing to 16 channels forces frame planners to stagger pulses by a few milliseconds, preserving perceived shapes while keeping instantaneous electrical load bounded.

- **Problem 3 — Missing early electrical echoes before a clinical seizure occurs.** Cortical excitability shifts with fatigue, medication, and repeated stimulation; an after-discharge warning can be missed if trial software does not check risk before every block.
- **Solution 3 — Strict 1.0% after-discharge risk gate.** Any stimulation plan whose measured or modeled after-discharge risk rises above 1.0% is automatically rejected before pulses reach the implant.

- **Problem 4 — Over-throttling frames until the picture freezes.** Aggressive safety delays can slow the camera-to-brain update rate down to 5 or 8 frames per second, making walking and head turning disorienting for blind participants.
- **Solution 4 — Hard 15.0 Hz visual refresh floor.** Every frame schedule must stay at or above 15.0 Hz so pulse staggering still delivers smooth, usable motion perception while walking or scanning a room.

## 2. Six blunt questions every trial neurosurgeon, safety board, and hardware lead asks

- **Q1 — Who actually buys CortiVision Guard?** Clinical-stage cortical vision startups, university neuro-ophthalmology labs, and investigational trial centers building stimulation planners for blind volunteers.
- **Q2 — Does this software directly drive the implanted stimulator hardware?** No. It acts as an independent verification gate and audit logger for stimulation frame plans; the hardware firmware and clinical stimulator still enforce low-level electrical current limits on the chip itself.
- **Q3 — Why keep a separate software checker if the implant chip already has hardware current limits?** Hardware fuses stop catastrophic electrical shorts, but they usually do not know the combined simultaneous channel count, the patient's session-specific after-discharge risk score, or whether staggered timing dropped the visual refresh rate below 15.0 Hz.
- **Q4 — Why is the simultaneous contact cap set at 16 when future implants aim for 1,000 contacts?** Human eyes blend flashes separated by a few milliseconds into one steady image. Even a 1,000-contact implant can cycle through groups of 16 contacts in rapid micro-steps so the user sees a full pattern while the brain never absorbs a massive simultaneous jolt.
- **Q5 — Is CortiVision Guard cleared by the FDA?** No. It is a research and trial-verification software tool, not an FDA-cleared medical device, and must never be used as the sole safety mechanism on a human implant.
- **Q6 — What could stall this market?** Cortical visual implants currently enroll very small cohorts of blind volunteers worldwide, so a standalone safety tool only becomes a large business if cortical blindness trials expand into multi-center studies or if the same checker is adopted by other multi-channel brain stimulation programs.
