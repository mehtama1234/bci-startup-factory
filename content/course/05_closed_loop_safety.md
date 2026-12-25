# Lecture 5: Why Closed-Loop Brain Stimulation Must Stop Itself Within Milliseconds on Any Fault

> **Illustration:** `docs/sd-kit/illustrations/course_05_closed_loop_stim.jpg`
> **Core Principle:** Devices that both read brain activity and deliver electrical pulses can harm tissue or trigger unwanted sensations if a software error or wireless attack injects unsafe current.

## Deep Five-Whys Analysis From First Principles

- **Why 1 — Why is electrical stimulation riskier than pure recording?** Recording only listens passively; stimulation injects electrical charge directly into living neurons, where excessive charge density causes irreversible electrochemical reactions.
- **Why 2 — Why must stimulation pulses be charge-balanced?** If more current flows in one direction than the return direction, residual voltage builds up on the electrode surface, corroding metal and injuring nearby cells.
- **Why 3 — Why can safety limits never live only in cloud or phone software?** Software crashes, wireless dropouts, and malicious commands happen; an independent hardware limiter inside the implant must cap charge per phase regardless of software state.
- **Why 4 — Why does FDA Section 524B cybersecurity matter for implants?** Any wireless telemetry link that can change stimulation settings must use strong cryptographic signing, replay protection, and a complete software bill of materials.
- **Why 5 — What engineering rule follows from this?** Enforce Shannon charge-density limits, biphasic balance, hardware cutoff switches, and signed firmware checks fail-closed on every command.

## Hard Engineering Limit and Fail-Closed Verification Rule

Verified limit: Charge density <= 30 uC/cm2, Shannon k <= 1.80, biphasic balance required, and kill-switch override latency <= 100 ms.

## Plain Definitions for Every Term Used in This Lecture
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
