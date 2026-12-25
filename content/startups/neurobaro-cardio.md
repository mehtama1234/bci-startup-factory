# NeuroBaro Cardio

> **Category:** Clinical & Operations Software
> **Summary:** Pre-clinical settings checker for carotid baroreflex and vagus nerve stimulators that screens expected blood pressure drops and minimum heart rates against hemodynamic safety limits.
> **Primary API Endpoint:** `POST /api/baro/verify`
> **Live Path:** `/p/neurobaro-cardio/`

## 1. Step-by-step questions on why autonomic cardiac stimulators require paired blood pressure and heart rate safety checks

- **Why 1 — Why do patients with drug-resistant hypertension or heart failure receive implanted carotid baroreflex or vagus nerve stimulators?** When oral blood pressure and heart failure medications fail to control chronic sympathetic overactivity, electrical pulses delivered to neck pressure receptors (carotid baroreceptors) or the vagus nerve can directly lower vascular resistance and calm heart workload.
- **Why 2 — Why can adjusting stimulation intensity to achieve stronger blood pressure reduction become immediately dangerous?** The same autonomic nerve pathways that lower blood pressure also slow the heart's natural pacemaker; pushing stimulation too hard can drop systolic blood pressure sharply enough to starve the brain of blood flow (orthostatic syncope) or slow the heart into severe bradycardia.
- **Why 3 — Why is checking blood pressure drop in isolation insufficient when designing combined baroreflex and vagus nerve therapy?** Carotid baroreflex activation lowers arterial pressure while efferent vagus nerve fibers directly slow sinoatrial node firing; a setting that looks acceptable on systolic blood pressure drop alone can still drive the patient's heart rate below a safe perfusion floor, or trigger off-target pain fibers and nerve fatigue.
- **Why 4 — Why do early bioelectronic engineering teams miss coupled autonomic limits during benchtop development?** Hardware engineers often test pulse generators, nerve cuffs, and closed-loop firmware in separate spreadsheets before animal studies, leaving breathing-phase timing errors, arrhythmia pause interlocks, and minimum heart-rate floors disconnected from the primary stimulation parameter sheet.
- **Why 5 — Why does NeuroBaro Cardio enforce a combined dual-module pass/hold gate with strict hard-stop validation?** Running both `verify_baroreflex_cardiac_pacing` and `verify_vagus_bioelectronic_therapy` in one atomic API call (`POST /api/baro/verify`) blocks any settings profile that crosses either the systolic drop ceiling or the heart-rate floor, while recording a `SHA-256` receipt for engineering review.

## 2. Exact limits and pass/hold rules verified by NeuroBaro Cardio

Every request to `POST /api/baro/verify` runs `_hardened_dispatch` (rejecting bodies above `2,000,000 bytes`, non-object JSON, and non-finite JSON constants) and calls `evaluate_neurobaro_cardio`. Default parameters are `device_name = "BaroSync-CPG"`, `systolic_bp_drop_mmhg = 18.0`, and `min_heart_rate_bpm = 56.0`.

- **Input validation bounds:** `device_name` must be a non-empty string of `1` to `120` characters. `systolic_bp_drop_mmhg` must be a finite number between `0.0` and `300.0 mmHg` (`MAX_INPUT_BP_DROP_MMHG`). `min_heart_rate_bpm` must be a finite number between `0.0` and `300.0 bpm` (`MAX_INPUT_HR_BPM`). Booleans, nulls, blanks, and non-finite numbers fail with HTTP `400`.
- **Systolic blood pressure drop ceiling:** Expected systolic pressure drop must stay at or below `35.0 mmHg` (`MAX_SYSTOLIC_BP_DROP_MMHG`). Exceeding `35.0 mmHg` fails the baroreflex check with `ORTHOSTATIC_SYNCOPE_RISK`.
- **Minimum heart rate floor:** Lowest expected heart rate during stimulation must stay at or above `45.0 bpm` (`MIN_HEART_RATE_BPM_FLOOR`). Dropping below `45.0 bpm` fails the vagus check with `VAGAL_BRADYCARDIA_HALT`.
- **Six fixed baseline rules evaluated alongside user inputs:** The paired verifier modules also check six fixed reference parameters in this prototype: minimum systolic blood pressure floor (`104 mmHg`, limit `>= 90 mmHg`, code `HYPOTENSION_FLOOR_BREACH`), respiratory sinus arrhythmia timing error (`28 ms`, limit `<= 80 ms`, code `RSA_PHASE_DESYNC`), dangerous heart rhythm pause interlock (must be on, code `ARRHYTHMIA_INTERLOCK_MISSING`), nerve cuff-to-nerve diameter ratio (`1.29x`, allowed `1.15` to `1.60`, code `CUFF_SIZING_HAZARD`), C-fiber pain spillover (`6.5%`, limit `<= 15%`, code `C_FIBER_PAIN_SPILLOVER`), and stimulation duty cycle (`10%`, limit `<= 35%`, code `NERVE_FATIGUE_DUTY`).
- **Combined pass/hold rule (`cardio_safe`):** The response returns `cardio_safe = true` only when `baroreflex["passed"]` is true, `vagus["passed"]` is true, `systolic_bp_drop_mmhg <= 35.0`, and `min_heart_rate_bpm >= 45.0`. Every evaluated run is saved to `SQLiteProjectStore` with a `receipt_sha256`.

## 3. Where current practice fails and what evidence reviewers require

Clinical trials of baroreflex activation therapy and vagus nerve stimulation for heart failure have shown that autonomic implants can fail late-stage endpoints or require surgical revision when stimulation parameters are poorly titrated or cuff sizing compresses nerve tissue. Current early-stage engineering checks often evaluate electrical output without tying predicted hemodynamic drops to regulatory safety floors. NeuroBaro Cardio is an untested software prototype that compares two user-typed predictions against fixed example limits while holding six other parameters constant (for example, a large typed blood pressure drop does not yet subtract from the fixed `104 mmHg` floor). Before any human study, FDA reviewers and cardiologists require benchtop waveform verification, large-animal hemodynamic and histopathology studies, and formal clinical protocol approval under an Investigational Device Exemption (IDE).

## Plain Definitions for Every Term Used in This Writeup

- **Arrhythmia:** An abnormal, irregular, or dangerous heartbeat rhythm.
- **Autonomic nervous system:** The part of the nervous system that automatically regulates involuntary body functions such as heart rate and blood pressure.
- **Baroreflex:** The body's natural feedback loop using pressure sensors in neck arteries to keep blood pressure stable.
- **Bradycardia:** An abnormally slow heart rate that can reduce blood flow to the brain and vital organs.
- **C-fiber:** A small, unmyelinated nerve fiber that carries pain signals; unwanted electrical activation of these fibers causes discomfort during nerve stimulation.
- **Duty cycle:** The percentage of total time that electrical stimulation pulses are actively turned on.
- **Hemodynamic:** Relating to the physical flow and pressure of blood inside the heart and blood vessels.
- **Histopathology:** Microscopic examination of tissue samples to check for nerve compression, scarring, or cell damage.
- **Hypertension:** Chronically elevated arterial blood pressure.
- **Investigational Device Exemption (IDE):** Formal FDA authorization allowing an unapproved medical device to be evaluated in a human clinical study.
- **Millimeters of mercury (mmHg):** The standard clinical unit used to measure blood pressure.
- **Orthostatic syncope:** Fainting caused by a sudden drop in blood pressure, especially when standing up.
- **Perfusion:** The delivery of oxygen-rich blood through capillaries to biological tissue.
- **Respiratory sinus arrhythmia (RSA):** The normal slight speeding and slowing of heart rate synchronized with breathing in and out.
- **SHA-256:** A mathematical hash function that generates a unique 64-character fingerprint for a saved data record.
- **Sinoatrial node:** The small cluster of cells in the upper heart that sets the natural heartbeat pace.
- **Systolic blood pressure:** The top number in a blood pressure reading, measuring peak artery pressure when the heart contracts.
- **Vagus nerve:** A major nerve running from the brainstem through the neck to the heart and internal organs that helps slow heart rate and calm inflammation.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
