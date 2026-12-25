# NeuroSleep

> **Category:** Clinical & Operations Software
> **Summary:** Evaluates hypoglossal nerve sleep-apnea stimulation results against clinical AHI reduction thresholds and checks REM-sleep staging accuracy alongside sleep-architecture and thermal guardrails.
> **Primary API Endpoint:** `POST /api/sleep/verify`
> **Live Path:** /p/neurosleep-dream/

## 1. Step-by-step questions behind dual apnea-efficacy and REM-staging checks for sleep neurostimulators

- **Why 1 — Why do many patients with obstructive sleep apnea stop using standard mask therapy?** Continuous positive airway pressure masks blow pressurized air all night to keep the throat open, but mask leaks, noise, and claustrophobia lead a large share of patients to abandon treatment. Implanted hypoglossal nerve stimulators offer an internal alternative by gently moving the tongue forward during each breath.
- **Why 2 — Why must a hypoglossal stimulator pass both a 50% AHI reduction and an under-20 residual ceiling?** Cutting severe sleep apnea in half from `60` breathing stops per hour down to `30` still leaves a patient with severe overnight oxygen drops, whereas dropping from `22` to `18` barely improves baseline sleep. The clinical Sher criteria used in pivotal apnea trials require both at least a `50%` drop and a treated score strictly below `20` events per hour.
- **Why 3 — Why does poor breath-trigger timing or high overnight duty cycle wake patients up?** If the electrical pulse to cranial nerve XII arrives more than `120` milliseconds after inspiration begins, the airway has already narrowed or collapsed. Conversely, stimulating the tongue muscles for more than `55%` of the night causes muscle fatigue, tongue soreness, and unwanted micro-arousals.
- **Why 4 — Why must sleep neurostimulators accurately detect REM sleep without disrupting dream architecture?** During rapid eye movement sleep, throat muscles naturally relax the most, making airway collapse worse while vivid dreaming and memory consolidation occur. If an onboard sleep-staging classifier drops below an `F1` score of `0.80`, the device mis-times stimulation and fragments REM sleep below the `85%` preservation target.
- **Why 5 — Why does checking apnea efficacy and REM staging together prevent incomplete bench evaluations?** Testing airway opening in isolation can hide fragmented dream sleep, submental heating, or heart-rate spikes. Combining both checks in one hard-stop pass/hold screen verifies that breathing improvement does not come at the expense of sleep quality or tissue safety.

## 2. Exact limits and pass/hold rules verified by NeuroSleep

NeuroSleep exposes `POST /api/sleep/verify`, which strictly validates `device_name` (`1` to `60` characters), `baseline_ahi` (`1.0` to `150.0` events/hr, default `34.0`), `treated_ahi` (`0.0` to `150.0` events/hr, default `9.5`), and `rem_classifier_f1` (`0.0` to `1.0`, default `0.88`), sets `sleep_ready` to true only when both gates pass, and logs a `receipt_sha256` digest in SQLite:

- **Hypoglossal nerve apnea check (`verify_hypoglossal_apnea_stim`):** Computes `ahi_reduction_pct = 100 * (baseline_ahi - treated_ahi) / baseline_ahi`. Passes only when `ahi_reduction_pct >= 50.0%` AND `treated_ahi < 20.0` events per hour (strict inequality; a treated AHI of exactly `20.0` fails).
- **REM sleep staging check (`verify_rem_sleep_bci_protocol`):** Passes only when `rem_classifier_f1 >= 0.80` (balancing missed REM epochs and false REM detections on a `0` to `1` scale).
- **Six fixed-sample physiology and safety rows reported alongside user inputs:** Inspiratory breath-trigger latency `<= 120` ms, tongue-nerve stimulation duty cycle `<= 55%` of the night (sample `38%`), submental tissue warming `<= 2.0 °C`, REM sleep architecture preserved `>= 85%` relative to an unstimulated night, plus tachycardia and parasomnia abort interlocks.

## 3. Where current practice fails and what evidence reviewers require

Sleep-device engineering teams often report average AHI reductions across a pilot cohort without verifying whether individual patients clear both halves of the Sher criteria or keep intact REM architecture. NeuroSleep is an early desk prototype, not a diagnostic tool: only two of its eight reported rows reflect user-typed numbers while the other six read fixed passing sample values, and it does not process real overnight sleep recordings or patient data. Regulatory approval for an implanted sleep apnea neurostimulator requires overnight in-laboratory polysomnography scored by registered sleep technologists, drug-induced sleep endoscopy screening to exclude complete concentric palatal collapse, multi-month follow-up safety data, and FDA Premarket Approval.

## Plain Definitions for Every Term Used in This Writeup

- **AHI (Apnea-Hypopnea Index):** The average number of complete breathing pauses (apneas) and shallow-breathing episodes (hypopneas) per hour of sleep.
- **Complete Concentric Palatal Collapse:** A circular closing of the soft palate during sleep that typically prevents hypoglossal nerve stimulation from opening the airway effectively.
- **Cranial Nerve XII (Hypoglossal Nerve):** The motor nerve controlling tongue muscles; stimulating it gently moves the tongue forward to keep the upper airway open during sleep.
- **DISE (Drug-Induced Sleep Endoscopy):** A brief sedated camera exam of the throat used to verify how a patient's airway collapses before implanting a sleep apnea stimulator.
- **Duty Cycle (%):** The share of total sleep time during which electrical stimulation pulses are actively turned on.
- **F1 Score:** A `0` to `1` accuracy score combining how many real REM sleep periods a detector catches with how rarely it raises false alarms.
- **Inspiratory Trigger Latency:** The delay in milliseconds between the start of a patient's inhale and the start of the nerve-stimulation pulse.
- **Parasomnia:** Abnormal physical behaviors during sleep, such as sleepwalking or acting out dreams, that require an automatic stimulation abort.
- **PMA (Premarket Approval):** The FDA's highest-level review pathway required before commercializing a Class III implantable medical device.
- **Polysomnography:** A full overnight sleep study recording brain waves, eye movement, airflow, oxygen levels, heart rate, and muscle tone.
- **REM (Rapid Eye Movement) Sleep:** The stage of sleep associated with vivid dreaming, rapid eye movements, and natural relaxation of throat and body muscles.
- **SHA-256:** A tamper-proof hash function that generates a 64-character fingerprint of a run record so later edits can be detected.
- **Sher Criteria:** The clinical success benchmark for sleep-apnea surgery and implants requiring at least a `50%` reduction in AHI and a final treated AHI below `20` events per hour.
- **SQLite:** A local single-file database used by the server to store verification runs and receipts.
- **Submental:** The anatomical area directly under the chin where hypoglossal stimulation leads and sensors are positioned.
- **Tachycardia:** An abnormally fast heart rate that triggers a safety abort in closed-loop sleep neurostimulators.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
