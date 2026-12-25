# PulseDot Neuro

> **Category:** Hardware Engineering Studio
> **Summary:** Battery-free pea-sized epidural brain implant powered wirelessly through the skull by a wearable cap for outpatient treatment-resistant major depressive disorder.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/pulsedot-neuro`

## 1. Step-by-step questions on why outpatient depression neuromodulation needs battery-free magnetoelectric power

- **Why 1 — Why do millions of adults with treatment-resistant major depressive disorder (TRD) remain untreated even when implanted brain stimulation can help?** Conventional deep brain stimulation (DBS) requires an inpatient neurosurgical operation to insert deep brain leads, tunnel extension wires down the neck, and implant a large battery pack in the chest, which most patients and psychiatrists reject for a psychiatric indication.
- **Why 2 — Why do chest batteries and tunneled neck wires create high long-term surgical burden?** Tunneled wires fracture or erode under skin over time, chest pulse generators require repeat surgeries every few years to replace depleted batteries, and every added incision raises infection risk.
- **Why 3 — Why not simply place a miniature rechargeable battery inside a skull-mounted implant?** Even small lithium-ion cells dominate implant volume, carry strict thermal and swelling safety risks inside the cranial vault, and still force eventual explant surgery when cell capacity degrades over years of charge cycles.
- **Why 4 — Why does magnetoelectric wireless power outperform standard inductive coils for small implants beneath the skull?** Standard magnetic inductive coils lose efficiency sharply when shrunk to millimeter scale and when displaced laterally by a few millimeters, whereas a magnetoelectric transducer converts a low-frequency external magnetic field into mechanical strain and then electrical voltage with gentler depth attenuation and higher tolerance to cap misalignment.
- **Why 5 — Why does PulseDot Neuro couple wireless power margin, head SAR, tissue heating, and multi-node timing jitter in one hard-stop gate?** A battery-free epidural implant only functions safely if the external cap delivers enough surplus power through bone and slight misalignment to run the stimulator without exceeding federal radiofrequency absorption limits, heating adjacent brain tissue past `2.0 °C`, or losing phase lock across distributed stimulation nodes.

## 2. Exact physical and regulatory limits verified by PulseDot Neuro

`POST /api/physics/evaluate` parses and bounds all inputs (`link_modality` in `{"magnetoelectric", "inductive", "ultrasonic"}`, `0 < tx_power_mw <= 100000.0`, `0 <= implant_depth_mm <= 500.0`, `0 <= lateral_misalignment_mm <= 500.0`, `0 < implant_load_mw <= 10000.0`, `1 <= distributed_nodes <= 1024`, and `0 <= tdma_sync_jitter_us <= 1000000.0`) before invoking `verify_battery_free_wireless_power`. Studio defaults are `link_modality = "magnetoelectric"`, `tx_power_mw = 120.0`, `implant_depth_mm = 12.0`, `lateral_misalignment_mm = 3.0`, `implant_load_mw = 4.5`, `distributed_nodes = 4`, and `tdma_sync_jitter_us = 45.0`.

- **Wireless link efficiency and power margin floor:** Efficiency is modeled as `link_eff = base_eff * exp(-depth_decay * implant_depth_mm) * exp(-(lateral_misalignment_mm / 8.0)^2)`, where magnetoelectric coupling uses `base_eff = 0.24` and `depth_decay = 0.08/mm` (compared to `0.38` and `0.14/mm` for inductive, or `0.18` and `0.06/mm` for ultrasonic). Delivered power `rx_power_mw = tx_power_mw * link_eff` (`9.59 mW` at defaults, `7.99%` efficiency) must achieve a `power_margin_ratio` (`rx_power_mw / max(implant_load_mw, 0.1)`) of at least `1.25x` (`2.13x` at defaults); lower margins trigger `INSUFFICIENT_LINK_POWER`.
- **Head Specific Absorption Rate (SAR) ceiling:** Estimated scalp SAR is `(tx_power_mw / 1000.0) * 6.5` (`0.78 W/kg` at defaults) and must remain at or below `1.6 W/kg` per `FCC 47 CFR 2.1093`; higher values trigger `SAR_LIMIT_EXCEEDED`.
- **Implant and tissue thermal rise ceiling:** Local temperature rise is modeled as `(tx_power_mw * 0.005) + (implant_load_mw * 0.04)` (`0.78 °C` at defaults) and must remain at or below `2.0 °C` per `ISO 14708-3`; higher values trigger `ISO14708_THERMAL_EXCEEDED`.
- **Multi-node TDMA synchronization ceiling:** Inter-node time-division multiple access jitter `tdma_sync_jitter_us` must remain at or below `200.0 us` to preserve phase-locked multi-site stimulation; higher jitter triggers `MULTI_NODE_SYNC_DRIFT`.
- **Hard-stop governance and Class III regulatory standards:** Any violation returns `BATTERY_FREE_POWER_LINK_BLOCK`, trips `bci-physics-fail-closed`, creates a high-severity item in `HitlQueue`, and records a SHA-256 entry in `AuditLedger`. The regulatory plan covers `Class III (21 CFR 812 IDE / PMA)`, `ISO 14708-3`, `MIL-STD-883` hermetic helium leak testing, and `FCC 47 CFR 2.1093`, with `CBraMod` as the planned neural decoder.

## 3. Where current research stands and what still blocks clinical adoption

Battery-free magnetoelectric epidural stimulators have advanced into early human feasibility testing in the broader neurotechnology field (notably Motif Neurotech's DOT platform), confirming that millimeter-scale implants placed above the dura can deliver cortical pulses without an internal battery or neck wires. PulseDot Neuro is an untested concept: no magnetoelectric laminate, hermetic ceramic package, or wearable transmitter cap has been built, and the exact cortical target for depression remains unselected. Major hurdles before clinical adoption include passing `MIL-STD-883` hermetic helium leak tests on a pea-sized ceramic enclosure that does not shield magnetic fields, proving reliable cap alignment by patients at home when hair thickness and head geometry vary, and demonstrating durable antidepressant efficacy over sham stimulation in randomized pivotal trials.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 812 IDE / PMA:** FDA regulations governing clinical trial authorization (IDE) and commercial approval (PMA) for high-risk Class III medical implants.
- **Dura (dura mater):** The tough, fibrous outer membrane that encloses the brain and spinal cord beneath the skull bone.
- **Epidural:** Positioned between the inner surface of the skull bone and the outer surface of the dura, without entering brain tissue.
- **FCC 47 CFR 2.1093:** The Federal Communications Commission rule setting the United States safety limit for radiofrequency energy absorbed by human head tissue at `1.6 W/kg`.
- **Hermetic seal:** An airtight, moisture-proof package enclosure verified against microscopic leaks so body fluids cannot corrode implanted electronics.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, which caps outer housing temperature rise in tissue at `2.0 °C`.
- **Magnetoelectric transducer:** A thin composite film that changes shape in a magnetic field (magnetostriction) and converts that mechanical strain into electrical voltage (piezoelectricity).
- **MIL-STD-883:** A microelectronics reliability standard whose fine-leak helium test verifies long-term hermeticity of sealed medical implant enclosures.
- **Power margin ratio:** The ratio of wireless power delivered to the implant divided by the electrical power required to run its circuits and stimulation pulses.
- **Specific Absorption Rate (SAR):** The rate at which human tissue absorbs radiofrequency electromagnetic energy, measured in watts per kilogram (`W/kg`).
- **Time-division multiple access (TDMA):** A scheduling method that assigns separate microsecond time slots to multiple implanted nodes so they synchronize pulses without interfering.
- **Treatment-resistant major depressive disorder (TRD):** Severe clinical depression that fails to respond to at least two adequate trials of standard antidepressant therapies.
- **DBS:** Deep brain stimulation — a thin wire placed inside a deep brain region that sends timed electrical pulses to calm abnormal firing.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
