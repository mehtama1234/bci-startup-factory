# NeuroScale Bench

> **Category:** Clinical & Operations Software
> **Summary:** Evaluates preclinical large-animal study duration alongside five coupled implant engineering and economic gates—brain bioheat, wafer yield, wireless bandwidth, trial safety, and gross margin—in one readiness check.
> **Primary API Endpoint:** `POST /api/scale/codesign`
> **Live Path:** /p/neuroscale-bench/

## 1. Step-by-step questions behind coupled preclinical translation and five-domain implant co-design

- **Why 1 — Why do promising university brain-implant prototypes fail to earn permission for first-in-human clinical trials?** Moving from benchtop recordings to an FDA Investigational Device Exemption requires proving both biological stability in a large-animal brain and engineering feasibility across heat, radio bandwidth, manufacturing yield, and unit cost. Solving one engineering constraint in isolation frequently breaks two others.
- **Why 2 — Why do short animal studies trigger regulatory holds before human trials?** Brain tissue reactions—including astrocyte scarring, microglial activation, and electrode impedance drift—develop over months rather than days. A Good Laboratory Practice large-animal study shorter than 90 days leaves reviewers without chronic tissue-response evidence showing the implant stays safe after initial healing.
- **Why 3 — Why does adding more recording channels force trade-offs across heat, radio bandwidth, and chip yield?** Recording from thousands of intracortical channels increases raw bit rates and on-chip amplifier power. Without high on-chip data compression, the wireless link saturates past `4.0 Mbps`, while raising amplifier power warms adjacent brain tissue above the `2.0 °C` safety ceiling and larger silicon dies reduce wafer yield.
- **Why 4 — Why must unit manufacturing economics be coupled directly to hardware choices?** Even a thermally safe, high-channel implant fails commercially if low fabrication yield inflates manufacturing cost above what hospitals can pay. Tracking gross margin alongside silicon yield and selling price reveals whether an architecture can sustain a `65%` medical-device margin floor before tape-out.
- **Why 5 — Why does running all six coupled checks in one pass prevent late redesigns?** Linking study length, implant modality, channel count, chip power, compression ratio, and selling price in one repeatable evaluation lets engineering leads test design changes and inspect cross-domain consequences before committing capital to animal cohorts and wafer runs.

## 2. Exact limits and pass/hold rules verified by NeuroScale Bench

NeuroScale Bench exposes `POST /api/scale/codesign`, which strictly validates seven parameters (`species` in `ovine_sheep`, `porcine_pig`, or `nhp_macaque`; `modality` in `intracortical` or `ecog`; `glp_duration_days` from `1` to `10,000`; `channel_count` from `1` to `1,000,000`; `asic_power_mw` `> 0` to `10,000` mW; `compression_ratio` `> 0` to `100,000`; `asp_usd` `> 0` to `$100,000,000`), sets `scale_ready` to true only when all six gates pass, and logs a `receipt_sha256` digest in SQLite:

- **Preclinical GLP study duration (`GLP_MIN_DAYS`):** Requires `glp_duration_days >= 90` days (default `180` days) for chronic large-animal safety follow-up.
- **Brain tissue bioheat (`MAX_DELTA_T_C`):** Requires steady-state cortical tissue warming `delta_t_c <= 2.0 °C` (the interactive thermal simulator scales at `0.05 °C/mW`, capping intracortical ASIC power near `40 mW`; default `12.0 mW`).
- **MEMS and chip fabrication yield (`MIN_MEMS_YIELD_PCT`):** Requires `yield_pct >= 55.0%` using a fixed example die area of `48 mm²`.
- **Wireless live readings rate (`MAX_WIRELESS_MBPS`):** Requires compressed wireless throughput `compressed_mbps <= 4.0 Mbps` (default `1,024` channels at `120x` compression).
- **Projected 12-month IDE safety (`MIN_SAE_FREE_PCT`):** Requires `sae_free_12m_pct >= 85.0%` of subjects free from serious adverse events at 12 months (modeled over a fixed example cohort of `36` subjects, adjusted by implant modality).
- **Unit economics gross margin (`MIN_GROSS_MARGIN_PCT`):** Requires `gross_margin_pct >= 65.0%` after manufacturing cost (default selling price `$32,000`).

## 3. Where current practice fails and what evidence reviewers require

Hardware, preclinical, and finance teams typically maintain separate spreadsheets, allowing chip architects to raise channel counts without recalculating wireless power budgets or hospital gross margin. NeuroScale Bench is an early formula-based prototype, not regulatory advice: species selection does not yet change skull-thickness or cerebrospinal-fluid scaling, chip die area is fixed at `48 mm²`, and clinical safety is modeled on a fixed `36`-subject group rather than real trial data. Formal FDA Investigational Device Exemption approval still requires Good Laboratory Practice large-animal histopathology reports, ISO 10993 biocompatibility testing, bench thermal and wireless verification, and an approved human clinical protocol.

## Plain Definitions for Every Term Used in This Writeup

- **ASIC (Application-Specific Integrated Circuit):** A custom microchip designed to amplify, digitize, and compress brain signals inside an implant.
- **ASP (Average Selling Price):** The expected net price a hospital pays for one implanted device system.
- **Bioheat:** The temperature rise in living brain tissue caused by electrical power dissipated by an implanted chip.
- **ECoG (Electrocorticography):** A flat sheet of recording electrodes placed on the surface of the brain rather than inserted into brain tissue.
- **FIH (First-in-Human):** The initial clinical study in which an investigational medical device is implanted in human volunteers.
- **GLP (Good Laboratory Practice):** Federal quality rules governing how animal safety studies are conducted, documented, and audited for regulators.
- **Gross Margin (%):** The percentage of a device's selling price remaining after subtracting direct manufacturing costs.
- **IDE (Investigational Device Exemption):** Regulatory authorization from the FDA allowing an unapproved device to be tested in a human clinical trial.
- **Intracortical Array:** Tiny micro-needles inserted directly into the brain's outer layer to record electrical spikes from individual neurons.
- **ISO 10993:** The international series of tests evaluating whether implant materials are safe in contact with living tissue.
- **Mbps (Megabits per Second):** Millions of binary data bits transmitted wirelessly each second.
- **MEMS (Micro-Electro-Mechanical Systems):** Microscopic mechanical and electrical structures fabricated on silicon wafers for sensors and electrode arrays.
- **mW (Milliwatt):** One thousandth of a watt, used to measure low-power implant electronics.
- **SAE (Serious Adverse Event):** A major medical complication during a clinical trial, such as infection, bleeding, or device-related surgery.
- **SHA-256:** A tamper-proof hash function that produces a 64-character digital fingerprint of a run record so later edits can be detected.
- **SQLite:** A local single-file database used by the server to store evaluation runs and receipts.
- **Wafer Yield (%):** The percentage of fabricated microchips or electrode arrays on a silicon wafer that pass testing and can be used.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
