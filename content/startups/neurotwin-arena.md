# NeuroTwin Arena

> **Category:** Clinical & Operations Software
> **Summary:** Runs a deterministic virtual patient cohort of 5 to 200 subjects across seven brain-computer interface modalities over 6 to 36 months to model glial scar impedance, signal-to-noise decay, and Kaplan-Meier safety survival.
> **Primary API Endpoint:** `POST /api/twin/simulate`
> **Live Path:** `/p/neurotwin-arena/`

## 1. Deep five-whys analysis of why early brain-implant teams pick the wrong modality or underpower chronic follow-up

- **Why 1 — Why do brain-implant programs look strong at month 1 yet fail clinical durability targets at month 12 or 24?** Acute bench and early post-operative recordings do not reflect chronic tissue encapsulation, micromotion signal drift, and cumulative surgical complications that erode decoder accuracy and patient retention over time.
- **Why 2 — Why does glial scarring degrade some implant classes far faster than others?** Penetrating intracortical needles trigger an immune cascade in which astrocytes and microglia wrap electrode tips in resistive scar tissue, driving electrical impedance up from roughly 180 kΩ toward 460 kΩ and pulling neurons away from recording contacts, whereas surface ECoG grids, endovascular stents, and non-invasive tFUS or fNIRS arrays experience lower or zero parenchymal encapsulation.
- **Why 3 — Why does signal drift force clinical teams to plan adaptive software recalibration before IDE submission?** Without automated decoder recalibration under an FDA Predetermined Change Control Plan (PCCP), daily firing-rate shifts require frequent manual clinic visits, increasing caregiver burden and pulling speech or cursor efficacy down even when the hardware remains intact.
- **Why 4 — Why is comparing modalities across published papers misleading for trial planners?** Published studies use different sample sizes, follow-up horizons, and outcome units—words per minute for intracortical and ECoG, bits per second for endovascular stents, percent symptom reduction for tFUS, AUROC for fNIRS, LogMAR gain for optogenetics, and ETDRS letters for retinal implants—making apples-to-apples risk trade-offs hard to evaluate.
- **Why 5 — How does NeuroTwin Arena standardize longitudinal trade-offs before a team commits to hardware?** It simulates the exact same deterministic virtual cohort across all seven modalities using explicit exponential impedance, SNR decay, and Kaplan-Meier hazard equations, enforcing fail-closed safety and signal-retention cutoffs on every run.

## 2. Exact limits and pass/hold rules verified by NeuroTwin Arena

- **Fail-closed request validation (`POST /api/twin/simulate`):** Rejects non-JSON objects, payloads exceeding 1 MiB (`1,048,576` bytes, HTTP 413), booleans passed as numbers, and non-finite JSON constants (`NaN`, `Infinity`). Accepts only seven modalities (`ecog`, `intracortical`, `endovascular`, `tfus`, `fnirs`, `optogenetics`, `retinal`), `cohort_size` from 5 to 200 (default 40), `follow_up_months` from 6 to 36 (default 12), `glial_rate_multiplier` from 0.3 to 3.0 (default 1.0), `pccp_auto_recalibration` boolean (default `true`), `inject_sae_burst` boolean (default `false`), and integer `seed` from 0 to 2,147,483,647 (default 2026).
- **Deterministic longitudinal biophysical equations:** Each virtual patient receives reproducible SHA-256 inter-subject variation (±20% glial rate and ±1.5 dB skull/tissue offset). Mean electrode impedance follows `Z(m) = Z_0 + (Z_asymp − Z_0) × (1 − exp(−m / τ))` with `τ = max(1.5, glial_tau_mo / glial_rate_multiplier)`. Signal decay follows `effective_SNR = SNR_0 − raw_drop × (1 − 0.45 × recal_gain)`, where `recal_gain` is `0.62` with PCCP auto-recalibration enabled and `0.0` when disabled.
- **Kaplan-Meier survival and stress-test burst mode:** Each patient's cumulative serious adverse event (SAE) probability equals `1 − exp(−monthly_sae_rate × months)`. Enabling `inject_sae_burst` multiplies the monthly SAE hazard by `2.6×` and assigns surgical explants to every third affected patient so teams can stress-test safety margins.
- **Dual pass/hold thresholds:** Every run verifies finite percentages in `[0, 100]` and a populated arena leaderboard. `twin_ready` requires 12-month Kaplan-Meier SAE-free survival `>= 80.0%`. `safety_gate_passed` requires 12-month SAE-free survival `>= 85.0%`, end-of-study SNR retention `>= 68.0%`, and verdict `COHORT_TWIN_STABLE`. Falling below 85.0% SAE-free survival returns `COHORT_TWIN_SAFETY_CONFLICT`; falling below 68.0% SNR retention returns `COHORT_TWIN_DRIFT_WARNING`.
- **Traceable run persistence:** Each accepted simulation stores its exact parameter vector, cohort summary, and top arena benchmark in SQLite and returns a `run_id` and 64-character `receipt_sha256`.

## 3. Where current practice fails and what evidence reviewers require

- **Static pitch-deck averages hide tail risk:** Early feasibility decks typically quote peak acute decoding speed at month 1 rather than 12-month or 36-month Kaplan-Meier survival and chronic SNR retention, leaving investors and clinical advisors blind to how quickly intracortical drift or an SAE cluster breaks trial assumptions.
- **Required real-world evidence beyond this prototype:** NeuroTwin Arena uses builder-configured biophysical priors in an in-silico computer model, not measured human trial records. Regulatory reviewers at the FDA require benchtop accelerated aging, Good Laboratory Practice (GLP) large-animal chronic histology confirming glial capsule thickness, human Investigational Device Exemption (IDE) safety data, and a validated PCCP protocol before granting clinical clearance.

## Plain Definitions for Every Term Used in This Writeup

- **AUROC:** Area Under the Receiver Operating Characteristic curve — a 0% to 100% score measuring how reliably a classifier separates two brain states, where 50% is random guessing and 100% is perfect separation.
- **ECoG:** Electrocorticography — a thin, flexible sheet of recording contacts placed directly on the surface of the brain without piercing brain tissue.
- **ETDRS Letters:** Early Treatment Diabetic Retinopathy Study eye-chart letters — a standardized clinical count of how many additional letters a vision-implant patient can read.
- **fNIRS:** Functional Near-Infrared Spectroscopy — wearable scalp sensors that measure blood-oxygen changes in outer brain tissue using safe near-infrared light.
- **Glial Scarring (Encapsulation):** The brain's immune response to an implanted foreign body, in which support cells wrap around electrodes and increase electrical resistance.
- **GLP:** Good Laboratory Practice — federal quality and record-keeping rules required for non-clinical animal safety studies submitted to the FDA.
- **IDE:** Investigational Device Exemption — formal FDA authorization required before testing a high-risk medical device in human participants.
- **Impedance (kΩ):** Electrical resistance to alternating current at the electrode-tissue boundary, measured in kilo-ohms; rising impedance weakens recorded brain signals.
- **In-Silico:** Performed solely through computer simulation rather than in living animals or human patients.
- **Kaplan-Meier Survival Curve:** A statistical step curve tracking the percentage of patients who remain free of a serious complication or device removal over time.
- **LogMAR:** Logarithm of the Minimum Angle of Resolution — a clinical vision scale where a 0.1 reduction equals roughly one additional line read on an eye chart.
- **PCCP:** Predetermined Change Control Plan — an FDA regulatory framework specifying in advance how an AI or decoder software algorithm may recalibrate itself safely without a new filing.
- **SAE:** Serious Adverse Event — a device- or procedure-related complication causing death, life-threatening injury, hospitalization, permanent disability, or explant surgery.
- **SHA-256:** A 64-character mathematical fingerprint computed from a simulation record to detect any post-run alteration.
- **SNR:** Signal-to-Noise Ratio — the strength of the usable brain signal compared to background electrical noise, measured in decibels (dB).
- **tFUS:** Transcranial Focused Ultrasound — acoustic waves aimed through the intact skull to modulate a small deep-brain target without surgery.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
