# RapidEEG ICU

> **Category:** Hardware Engineering Studio
> **Summary:** Single-use dry-electrode headband and bedside hub designed for emergency and ICU nurses to start brainwave triage within minutes and route flagged traces to remote neurologists for non-convulsive seizure diagnosis.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/rapideeg-icu`

## 1. Step-by-step questions on why emergency departments miss hidden seizures and why rapid dry-EEG needs strict triage limits

- **Why 1 — Why do emergency and intensive care teams miss life-threatening seizures in comatose or altered patients?** Roughly 90% of seizures in critically ill ICU patients are non-convulsive status epilepticus (NCSE), meaning the brain fires continuously without any visible shaking or limb jerking, so bedside visual exams cannot detect them.
- **Why 2 — Why cannot community hospitals simply run a standard hospital EEG on every unresponsive patient within minutes?** Conventional 21-lead electroencephalography (EEG) requires a registered neurodiagnostic technologist to measure the scalp, abrade skin, apply conductive gel, and glue individual wires, a process that often takes 45 minutes to several hours and is unavailable overnight or on weekends at most community hospitals.
- **Why 3 — Why does waiting hours for a technologist or transferring patients to a tertiary center harm outcomes and hospital budgets?** Every hour of untreated non-convulsive status epilepticus increases permanent neuronal injury and mortality, while transferring unstable ICU patients by ambulance or helicopter solely for an EEG rules-out costs hospitals roughly `$14,500` per transfer and delays definitive care.
- **Why 4 — Why is swapping wet gel electrodes for a fast dry headband not sufficient by itself?** Dry electrodes contact skin without conductive gel, which raises electrode-skin impedance and makes traces vulnerable to muscle, ventilator, and bedside electrical noise; if the triage algorithm triggers frequent false alarms, overworked ICU nurses mute or ignore the device.
- **Why 5 — Why does RapidEEG ICU enforce setup speed, NCSE sensitivity, false-alarm fatigue, and nurse donning usability together in one hard-stop gate?** A point-of-care ICU brainwave system only improves clinical triage if a non-specialist nurse can place it in under 6 minutes with high first-try success, the detector catches at least 90% of non-convulsive seizures without exceeding nurse alarm-fatigue limits, and every flagged time window is signed off by a remote neurologist rather than issuing an automated "no seizure" clearance.

## 2. Exact physical and regulatory limits verified by RapidEEG ICU

`POST /api/physics/evaluate` validates bounded finite inputs (returning HTTP `400` on invalid values: `0 < setup_to_signal_minutes <= 10000.0`, `0 <= ncse_sensitivity_pct <= 100.0`, `0 <= false_alarms_per_hour <= 1000.0`, `0 <= nurse_usability_pass_pct <= 100.0`, and `0 <= avoided_icu_transfers_per_yr <= 100000`) and invokes `verify_rapid_icu_eeg_triage`. Studio defaults are `setup_to_signal_minutes = 4.2`, `ncse_sensitivity_pct = 94.0`, `false_alarms_per_hour = 0.25`, `nurse_usability_pass_pct = 96.0`, and `avoided_icu_transfers_per_yr = 42`.

- **Bedside setup-to-signal ceiling:** `setup_to_signal_minutes` must remain at or below `6.0 min` for emergency triage; slower setup triggers `SETUP_TOO_SLOW`.
- **Non-convulsive seizure capture floor:** `ncse_sensitivity_pct` must remain at or above `90.0%` to avoid missing status epilepticus; lower sensitivity triggers `NCSE_SENSITIVITY_LOW`.
- **ICU nurse alarm-fatigue cap:** `false_alarms_per_hour` must remain at or below `0.5` alerts per hour; higher rates trigger `ALARM_FATIGUE`.
- **Non-neurologist usability floor:** `nurse_usability_pass_pct` must remain at or above `90.0%` across bedside nurse donning tests; lower rates trigger `USABILITY_LOW`.
- **Transfer-avoidance hospital economics model:** Annual avoided transfer savings are modeled as `avoided_icu_transfers_per_yr * 14500` USD (`$609,000/yr` at the `42` transfers/yr planning default).
- **Hard-stop governance and Class II regulatory pathway:** Any threshold violation returns `RAPID_ICU_EEG_BLOCK`, trips `bci-physics-fail-closed`, enqueues a high-severity review item in `HitlQueue`, and logs a SHA-256 record in `AuditLedger`. The planned regulatory path is `Class II FDA 510(k) (21 CFR 882.1400)` referencing `IEC 60601-2-26`, `IEC 62304 Class B/C`, and `FDA Section 524B` cybersecurity, with `CBraMod` as the candidate triage model.

## 3. Where current research stands and what still blocks clinical adoption

Rapid point-of-care bedside EEG is an established clinical category: the FDA cleared the Ceribell Pocket EEG Device (`K170363`, May 2017), and multi-center ICU studies (including `NCT03534258`) have examined rapid headband triage for suspected non-convulsive seizures. RapidEEG ICU is an untested concept: no dry headband, bedside hub, or remote neurologist review interface has been manufactured, and no nurse timing or patient recordings exist. The main engineering and clinical hurdles ahead are proving that dry scalp contacts maintain clean low-noise EEG in electrically noisy ICUs with hair and diaphoresis, validating true NCSE sensitivity and false-alarm rates on multi-hospital ICU recordings, and establishing clear clinical daily steps boundaries so remote neurologists sign off promptly on each flagged recording window.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 882.1400:** The FDA regulatory classification covering electroencephalographs as Class II medical devices eligible for 510(k) clearance.
- **510(k) clearance:** An FDA review pathway demonstrating that a new Class II device is substantially equivalent in safety and effectiveness to a legally marketed predicate device.
- **Dry electrode:** A scalp sensor designed to pick up microvolt brainwaves without applying wet conductive gel or abrading the skin.
- **Electroencephalography (EEG):** Non-invasive recording of electrical voltage fluctuations generated by cortical neurons using sensors placed on the scalp.
- **FDA Section 524B:** Federal statutory cybersecurity requirements mandating a software bill of materials (SBOM), threat modeling, and vulnerability patching for connected medical devices.
- **IEC 60601-2-26:** The international electrical safety and essential performance standard specifically governing clinical electroencephalograph hardware.
- **IEC 62304 Class B/C:** International medical software lifecycle safety tiers covering software whose failure could cause non-serious injury (Class B) or death and serious injury (Class C).
- **Non-convulsive status epilepticus (NCSE):** Prolonged or continuous electrical seizure activity in the brain occurring without obvious physical convulsions, detectable only by EEG.
- **Predicate device:** A legally marketed medical device previously cleared by the FDA that serves as the safety and performance reference for a 510(k) submission.
- **Tertiary center:** A specialized regional hospital with 24/7 neurocritical care, neurodiagnostic technologists, and subspecialty neurologists.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
