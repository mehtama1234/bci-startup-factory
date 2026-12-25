# Lecture 3: Why Implanted Brain Signals Drift After Day 90 — and How Decoders Stay Safe

> **Illustration:** `docs/sd-kit/illustrations/course_04_soft_threads_scar.jpg`
> **Core Principle:** Living brain tissue moves slightly with every heartbeat and breath, causing rigid probes to trigger scar cells that gradually shift recorded signals over months.

## Deep Five-Whys Analysis From First Principles

- **Why 1 — Why does a neural decoder that works on Day 1 lose accuracy by Day 90?** Micromotion between stiff electrodes and soft brain tissue causes immune cells to form a thin insulating layer around contacts, reducing signal strength and shifting which neurons each contact hears.
- **Why 2 — Why does softer, thinner probe material help?** Flexible polymer threads bend with natural brain motion, reducing mechanical strain on surrounding cells and slowing scar formation.
- **Why 3 — Why can software not simply retrain itself without limits every morning?** Unbounded self-updating software can lock onto noise or muscle artifacts and send unintended clicks or movement commands to a patient's wheelchair or robotic arm.
- **Why 4 — How do regulators allow safe automatic recalibration?** Under an FDA Predetermined Change Control Plan (PCCP), updates are bounded to pre-tested drift ranges, and the decoder must pause live actuation if signal quality falls outside known bounds.
- **Why 5 — What engineering rule follows from this?** Track Day-0 through Day-365 signal retention continuously, reject high-drift epochs fail-closed, and require signed audit receipts for every decoder update.

## Hard Engineering Limit and Fail-Closed Verification Rule

Verified limit: When decoder drift exceeds the pre-approved PCCP z-score ceiling or safety regressions > 0, live actuation must abstain automatically.

## Plain Definitions for Every Term Used in This Lecture
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **PCCP:** Predetermined Change Control Plan — a pre-approved FDA rulebook stating how software may update itself safely after approval without a brand-new review.
