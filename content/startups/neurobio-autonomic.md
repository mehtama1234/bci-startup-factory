# NeuroBio Autonomic

> **Category:** Clinical & Operations Software
> **Summary:** Dual-gate design checker for bioelectronic nerve implants that evaluates nerve duty cycle and cuff pressure alongside electromagnetic static and radio immunity limits in one pass.
> **Primary API Endpoint:** `POST /api/autonomic/verify`
> **Live Path:** `/p/neurobio-autonomic/`

## 1. Step-by-step questions on why bioelectronic nerve implants fail when biological dosing and electromagnetic immunity are checked separately

- **Why 1 — Why do bioelectronic medicine implants targeting autonomic nerves fail late in pre-clinical development?** An implantable nerve stimulator must operate safely inside two hostile environments at once: fragile peripheral nerve tissue that scars or loses blood flow under mechanical pressure, and everyday hospital or home environments filled with electrostatic sparks and radio-frequency fields.
- **Why 2 — Why can high stimulation duty cycles and tight nerve cuffs permanently damage the vagus or splenic nerve?** Driving electrical pulses for too high a fraction of each minute fatigues axons and alters local tissue chemistry, while wrapping a cuff too tightly around a peripheral nerve compresses the tiny blood vessels supplying the nerve (epineurial ischemia), causing chronic scarring and loss of signal conduction.
- **Why 3 — Why does electromagnetic interference pose an equally severe hazard to an autonomic nerve stimulator?** If an electrostatic discharge (ESD) spark or strong radio-frequency (RF) field couples into the implant's leads or pulse generator, the circuit can reset, lock up, or inject unintended stimulation bursts directly onto the vagus nerve, risking sudden bradycardia or airway spasm.
- **Why 4 — Why do early hardware teams discover conflicts between biological safety and electromagnetic immunity too late?** Biological dosing and cuff mechanics are typically reviewed by neuroscientists and surgeons, while `IEC 60601-1-2` electromagnetic compatibility (EMC) testing is outsourced months later to an external compliance lab; adding shielding or changing lead geometry to pass EMC often stiffens the cuff or alters stimulation behavior.
- **Why 5 — Why does NeuroBio Autonomic combine both nerve parameters and EMC test levels into a single hard-stop gate?** Evaluating duty cycle, cuff pressure, air-discharge static immunity, and radiated radio immunity together on `POST /api/autonomic/verify` prevents a design from advancing if either the biological side or the electromagnetic side misses its starting threshold.

## 2. Exact limits and pass/hold rules verified by NeuroBio Autonomic

Every call to `POST /api/autonomic/verify` executes `evaluate_autonomic_design`, which runs strict input parsing (`_parse_finite_nonneg_float`), calls `verify_autonomic_organ_bci` and `verify_iec60601_emc_esd`, and enforces a hard-stop dual-gate invariant before saving a run receipt to `SQLiteProjectStore`. Default values are `system_name = "VagoLoop-Bioelectronic"`, `stim_duty_cycle_pct = 12.0`, `nerve_cuff_pressure_mmhg = 8.5`, `air_esd_kv = 15.0`, and `rf_immunity_v_per_m = 10.0`.

- **Input validation bounds:** `system_name` must be a non-empty string of `1` to `120` characters. `stim_duty_cycle_pct` must be a finite number from `0.0` to `100.0`. `nerve_cuff_pressure_mmhg`, `air_esd_kv`, and `rf_immunity_v_per_m` must be finite non-negative numbers up to `1,000,000`. Non-object JSON, booleans, nulls, blanks, negative values, `NaN`, and `Infinity` fail with HTTP `400`.
- **Nerve stimulation duty cycle ceiling:** `stim_duty_cycle_pct` must be at or below `25.0%`. Values above `25.0%` fail the nerve gate.
- **Nerve cuff mechanical pressure ceiling:** `nerve_cuff_pressure_mmhg` must be at or below `15.0 mmHg` to stay below chronic nerve-compression injury thresholds. Values above `15.0 mmHg` fail the nerve gate.
- **Air electrostatic discharge (ESD) immunity floor:** `air_esd_kv` must be at or above `15.0 kV`, reflecting the `IEC 60601-1-2` air-discharge immunity level for home healthcare environments. Values below `15.0 kV` fail the interference gate.
- **Radiated radio-frequency (RF) immunity floor:** `rf_immunity_v_per_m` must be at or above `10.0 V/m`, reflecting the `IEC 60601-1-2` home-use radiated field immunity level. Values below `10.0 V/m` fail the interference gate.
- **Six fixed baseline assumptions:** The underlying check packages also hold six fixed passing values not yet editable on screen: heart-rate drop (`4.5 bpm`, limit `<= 10 bpm`), voice or cough side effects (`2%`, limit `<= 5%`), closed-loop dosing enabled, contact ESD immunity (`8 kV`, limit `>= 8 kV`), defibrillator and surgical cautery protection assumed present, and radio emissions margin (`4.5 dB`, limit `>= 3 dB`).
- **Hard-stop dual-gate rule (`bioelec_safe`):** The API returns `bioelec_safe = true` only when `autonomic_bci["passed"] is True`, `emc_iec60601["passed"] is True`, `stim_duty_cycle_pct <= 25.0`, `nerve_cuff_pressure_mmhg <= 15.0`, `air_esd_kv >= 15.0`, and `rf_immunity_v_per_m >= 10.0`.

## 3. Where current practice fails and what evidence reviewers require

Bioelectronic startups frequently clear benchtop animal feasibility only to fail accredited EMC lab testing on radiated immunity or electrostatic discharge, forcing expensive printed circuit board and lead redesigns that invalidate earlier animal safety data. NeuroBio Autonomic is an early software prototype that checks four user-entered numbers plus six fixed assumptions; it is not an accredited `IEC 60601-1-2` test, does not verify actual hardware shielding, and has not been validated on real implants or patients. Before regulatory submission, reviewers require full accredited EMC laboratory test reports (including contact ESD, radiated emissions, and defibrillator protection), chronic large-animal nerve histopathology confirming absence of cuff-induced ischemia, and human clinical safety data.

## Plain Definitions for Every Term Used in This Writeup

- **Air discharge ESD (kV):** An electrostatic spark that jumps through the air to a device, measured in kilovolts (thousands of volts).
- **Autonomic nerve:** A nerve that controls involuntary organ functions such as heart rate, digestion, or immune signaling.
- **Axon:** The long conductive fiber of a nerve cell that carries electrical impulses.
- **Bioelectronic medicine:** Medical therapy that uses implanted electrical stimulation of nerves rather than drugs to treat disease.
- **Bradycardia:** An abnormally slow heart rate.
- **Closed-loop dosing:** Automatic adjustment of electrical stimulation based on live measurements taken from the body, such as heart rate.
- **Decibel (dB):** A logarithmic unit used here to measure how far a device's own radio noise stays below the legal emissions ceiling.
- **Duty cycle:** The percentage of time that electrical stimulation pulses are actively delivered.
- **Electromagnetic compatibility (EMC):** A medical device's ability to keep working safely in the presence of static electricity and radio signals without emitting interfering radio noise itself.
- **Epineurial ischemia:** Loss of blood flow in the outer blood vessels of a nerve caused by excessive mechanical squeezing from a cuff.
- **IEC 60601-1-2:** The international standard published by the International Electrotechnical Commission governing electromagnetic safety for medical electrical equipment.
- **Millimeters of mercury (mmHg):** A unit of mechanical pressure used here to measure how tightly a cuff presses against a nerve.
- **Radiated RF immunity (V/m):** The strength of surrounding radio waves, measured in volts per meter, that an electronic device must withstand without malfunctioning.
- **SHA-256:** A tamper-proof hash function that turns a run record into a 64-character fingerprint to identify that exact check.
- **Surgical cautery:** High-frequency electrical tools used in operating rooms to cut tissue or stop bleeding, which emit strong electromagnetic interference.
