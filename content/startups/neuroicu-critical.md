# NeuroICU & Home Care Desk

> **Category:** Clinical & Operations Software
> **Summary:** Evaluates rapid bedside brain-wave kits across three operational settings—intensive care setup, shift-long nurse workload, and home caregiver fitting—against fixed hard-stop planning limits.
> **Primary API Endpoint:** `POST /api/care/audit`
> **Live Path:** /p/neuroicu-critical/

## 1. Step-by-step questions behind rapid ICU EEG triage and home-care readiness

- **Why 1 — Why do intensive care teams miss silent seizures in critically ill patients?** Between 10% and 30% of comatose or brain-injured intensive care patients experience nonconvulsive status epilepticus, where continuous seizure firing damages neurons without any visible shaking. Standard 21-lead electroencephalography requires a trained technologist to measure the scalp, abrade skin, and glue electrodes, which often takes 45 to 120 minutes during night or weekend shifts.
- **Why 2 — Why does a delay of one hour change patient survival?** Every 30 minutes of untreated continuous seizure activity increases metabolic oxygen demand, exhausts cellular energy stores, and accelerates irreversible hippocampal and cortical cell death. Rapid headband kits cut setup to a few minutes, but only if bedside nurses can apply them reliably under time pressure.
- **Why 3 — Why do technically accurate rapid brain-wave kits fail after hospital purchase?** A headset that catches seizures in a quiet engineering lab frequently generates false alarms or loses scalp contact when placed on a sweating, restless patient by an exhausted nurse. When false alarms climb, staff silence alerts or stop applying the headset altogether.
- **Why 4 — Why does hospital discharge break continuity of brain monitoring and home BCI use?** Once a patient leaves the hospital, no trained technologist is present. Family caregivers must position the headset, confirm clean contact, and troubleshoot dropped wireless connections alone every morning; if fitting takes more than a few minutes or fails frequently, families abandon the device within weeks.
- **Why 5 — Why must one operational gate check bedside speed, seizure detection, nurse workload, and caregiver fitting together?** Buying or deploying a kit based on laboratory sensitivity alone hides daily steps main blockers that cause clinical abandonment. Checking all four metrics together before a hospital pilot exposes whether a device will fail at the bed, during a 12-hour shift, or in a patient's living room.

## 2. Exact limits and pass/hold rules verified by NeuroICU & Home Care Desk

`POST /api/care/audit` validates all numeric fields hard-stop (rejecting non-finite values, payloads over 1 MiB, and control characters in `device_name`) and sets `care_ready` to `true` only when all three care environments pass simultaneously:

- **Bedside setup time (`setup_to_signal_minutes`):** Must be `<= 6.0` minutes from opening the kit to acquiring a usable brain-wave signal (accepted input range `0.5` to `60.0` minutes).
- **Silent seizure sensitivity (`ncse_sensitivity_pct`):** Must be `>= 90.0%` detection of nonconvulsive status epilepticus compared against full neurologist review (accepted input range `0.0` to `100.0%`).
- **Staff cognitive workload (`nasa_tlx_score_0_100`):** Must be `<= 65.0` on the 0–100 NASA Task Load Index scale (accepted input range `0.0` to `100.0`).
- **Home caregiver fitting time (`caregiver_donning_minutes`):** Must be `<= 5.0` minutes for an untrained family caregiver to put the headset on and reach clean contact (accepted input range `0.5` to `60.0` minutes).
- **Fixed background checks and tamper-evident receipt:** The backend suites also check 10 default planning parameters (including false alarms `<= 0.5` per hour, nurse first-time fit `>= 90%`, 4-hour performance drop `<= 10%`, caregiver first-time fit `>= 95%`, headset slip tolerance `>= 8 mm`, 30-day uptime `>= 97%`, and remote support resolution `<= 15` minutes) and log every evaluation with a `receipt_sha256` digest in SQLite.

## 3. Where current practice fails and what evidence reviewers require

Hospital value-analysis committees and clinical trial leads typically evaluate bedside monitors using vendor brochures that report ideal laboratory sensitivity while omitting nurse setup times, alarm fatigue rates, and post-discharge caregiver dropout. This software screen is an early planning gate, not a cleared medical device; its thresholds are planning assumptions rather than binding clinical standards. Before clinical adoption or regulatory clearance, manufacturers and hospitals must produce prospective human-factors usability studies with real intensive care nurses and family caregivers, neurologist-adjudicated electroencephalography sensitivity trials, and accredited IEC 60601-1-11 home-healthcare electrical safety test reports.

## Plain Definitions for Every Term Used in This Writeup

- **BCI (Brain-Computer Interface):** Hardware and software that reads electrical brain signals or delivers targeted stimulation to restore communication, movement, or monitoring.
- **EEG (Electroencephalography):** Recording the brain's electrical voltage fluctuations through metal electrodes placed on the scalp.
- **Hard-stop:** A software safety design where missing, malformed, or out-of-bounds inputs automatically trigger a hold instead of a pass.
- **ICU (Intensive Care Unit):** A specialized hospital ward providing continuous life support and organ monitoring for critically ill patients.
- **IEC 60601-1-11:** The international electrical and mechanical safety standard governing medical devices operated by laypeople in home environments.
- **NASA-TLX (NASA Task Load Index):** A standardized 0-to-100 survey measuring mental demand, physical effort, time pressure, and frustration during a task.
- **NCSE (Nonconvulsive Status Epilepticus):** Continuous, damaging electrical seizure activity in the brain that occurs without visible muscle jerking or convulsions.
- **SHA-256:** A tamper-proof hash function that produces a fixed 64-character fingerprint of a record so any later alteration changes the fingerprint.
- **SQLite:** A self-contained relational database stored in a single local file used here to log audit runs and receipts.
