# NeuroDrug BBB

> **Category:** Clinical & Operations Software
> **Summary:** Pre-session rule-check software for focused-ultrasound blood-brain barrier opening and companion EEG biomarker reliability before central nervous system drug delivery.
> **Primary API Endpoint:** `POST /api/bbb/verify`
> **Live Path:** `/p/neurodrug-bbb/`

## 1. Step-by-step questions behind acoustic window and cavitation gating for brain drug delivery

- **Why 1 — Why do most drugs for brain tumors, Alzheimer's disease, and Parkinson's disease fail to reach therapeutic levels in brain tissue?**
  Blood vessels inside the brain are lined with tightly sealed endothelial cells forming the blood-brain barrier (BBB). This barrier blocks almost all large-molecule drugs and many small-molecule therapies from crossing out of the bloodstream into brain tissue.
- **Why 2 — Why can focused ultrasound with microbubbles either fail to open the barrier or injure brain vessels?**
  Clinicians inject microscopic gas bubbles intravenously and aim low-intensity focused ultrasound (FUS) through the skull so the bubbles expand and contract gently against vessel walls, temporarily widening the tight junctions. If the acoustic strength, measured by the mechanical index (MI), is too low, the barrier never opens. If the MI is too high, the bubbles collapse violently in a process called inertial cavitation, which ruptures capillary walls and causes microhemorrhages.
- **Why 3 — Why is acoustic strength alone not enough to predict vessel safety?**
  Skull bone thickness and density vary widely across patients and brain regions, changing how much ultrasound energy actually reaches the target vessel. Teams therefore listen during a short low-power test shot with a passive cavitation detector (PCD) to measure broadband acoustic noise in decibels (dB) above background; rising broadband noise signals that bubbles are collapsing rather than oscillating stably.
- **Why 4 — Why do pharmaceutical central nervous system (CNS) trials also gate on a companion brain-signal test score?**
  When a drug trial uses scalp electroencephalography (EEG) as a companion diagnostic (CDx) biomarker to select likely responders or confirm target engagement, an inconsistent test with low intraclass correlation (ICC) adds statistical noise that can sink a multi-million-dollar Phase II or Phase III trial.
- **Why 5 — Why does NeuroDrug BBB enforce a hard-stop check across MI, PCD noise, dose, reclosure time, and optional EEG ICC?**
  `POST /api/bbb/verify` rejects non-finite or out-of-range inputs with HTTP 400, verifies every acoustic and biomarker bound independently of upstream packages so no fail-open regression can pass, lets non-EEG trials set `skip_eeg = true`, and logs a SHA-256 verification receipt.

## 2. Exact limits and pass/hold rules verified by NeuroDrug BBB

Requests to `POST /api/bbb/verify` are capped at `1,048,576` bytes (`1 MiB`) and strictly reject `NaN` or `Infinity` JSON constants. The server returns `bbb_ready = true` only when all active limits are satisfied:

- **Acoustic strength window (`mechanical_index_mi`):** Must be inside `0.30 <= MI <= 0.80` (default `0.55`). Values below `0.30` fail with `INSUFFICIENT_CAVITATION`; values above `0.80` fail with `INERTIAL_CAVITATION_HEMORRHAGE`.
- **Broadband bubble noise ceiling (`pcd_broadband_emission_db`):** Must be `0.0 <= PCD <= 3.5 dB` (default `1.8 dB`). Readings above `3.5 dB` trigger `PCD_BROADBAND_TRIP`.
- **Microbubble dose ceiling (`microbubble_dose_ul_kg`):** Must be `0.0 <= dose <= 20.0 µL/kg` (default `10.0 µL/kg`). Values above `20.0 µL/kg` trigger `MICROBUBBLE_OVERDOSE`.
- **Expected barrier reclosure time (`expected_reclosure_hours`):** Must be `0.0 <= hours <= 24.0 hours` (default `12.0 hours`). Longer predicted opening times trigger `PROLONGED_BBB_OPENING`.
- **Ultrasound on-time (`sonication_duration_s`):** Accepted between `0.0` and `3600.0 seconds` (default `120.0 seconds`) and stored with the run record.
- **Companion EEG test-retest reliability (`test_retest_icc`):** Must be `0.80 <= ICC <= 1.0` (default `0.88`) unless `skip_eeg` is explicitly `true`. Values below `0.80` trigger `BIOMARKER_ICC_LOW`.

## 3. Where current practice fails and what evidence reviewers require

Clinical research coordinators often transcribe test-shot MI, cavitation noise, and biomarker quality numbers into paper checklists the day before a session without automated boundary enforcement or tamper-evident logging. NeuroDrug BBB is a software rule checker on typed numbers and does not connect to live ultrasound transducers or scanners. Before treating patients, trial physicists, study physicians, and Food and Drug Administration (FDA) reviewers require real-time closed-loop acoustic feedback on the clinical FUS console, contrast-enhanced magnetic resonance imaging (MRI) verifying both barrier opening and absence of hemorrhage, and formal analytical validation of any companion EEG biomarker.

## Plain Definitions for Every Term Used in This Writeup

- **BBB (Blood-Brain Barrier):** The tightly sealed cellular lining of blood vessels in the brain that blocks most drugs and toxins from entering brain tissue.
- **CDx (Companion Diagnostic):** A medical test used alongside a specific drug to identify patients most likely to benefit or to measure biological response.
- **CNS (Central Nervous System):** The brain and spinal cord.
- **dB (Decibel):** A logarithmic unit used to express how loud a measured acoustic signal is above background noise.
- **EEG (Electroencephalography):** A non-invasive test that records electrical brain activity from electrodes placed on the scalp.
- **FDA (Food and Drug Administration):** The United States federal agency that regulates drugs, medical devices, and clinical trials.
- **FUS (Focused Ultrasound):** Sound waves aimed from outside the skull to converge on a small target region inside the brain.
- **ICC (Intraclass Correlation):** A score from 0 to 1 measuring how consistently a test gives the same result when repeated on the same subjects.
- **Inertial cavitation:** Violent collapse of gas microbubbles under strong ultrasound pressure, capable of damaging nearby blood vessel walls.
- **MI (Mechanical Index):** A dimensionless acoustic metric estimating the peak mechanical force exerted by an ultrasound wave on tissue and microbubbles.
- **Microbubbles:** Tiny gas-filled spheres injected into the bloodstream that oscillate when struck by focused ultrasound waves.
- **Microhemorrhage:** Microscopic bleeding from damaged tiny blood vessels in brain tissue.
- **MRI (Magnetic Resonance Imaging):** A medical imaging scan used to confirm blood-brain barrier opening and check for brain bleeding.
- **PCD (Passive Cavitation Detector):** An acoustic sensor that listens to sound emitted by oscillating or collapsing microbubbles during ultrasound delivery.
- **SHA-256 receipt:** A 64-character tamper-proof hash of the inputs and verdict stored with each check.
