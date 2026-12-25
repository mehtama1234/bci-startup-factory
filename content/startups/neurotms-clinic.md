# NeuroTMS Clinic

> **Category:** Clinical & Operations Software
> **Summary:** Dual-setting stimulation plan checker verifying clinic accelerated TMS seizure, neuronavigation, and coil thermal bounds alongside home tDCS scalp current density, impedance, and overnight acoustic limits.
> **Primary API Endpoint:** `POST /api/tms/verify`
> **Live Path:** `/p/neurotms-clinic/`

## 1. Step-by-step questions: hybrid clinic-and-home brain stimulation fails when accelerated TMS protocols and unsupervised home tDCS lack unified safety gates

- **Why 1:** Interventional psychiatry clinics increasingly pair accelerated in-clinic transcranial magnetic stimulation (TMS)—such as ten daily sessions of intermittent theta-burst stimulation—with take-home transcranial direct current stimulation (tDCS) devices to extend remission, yet staff check each modality on disconnected paper forms.
- **Why 2:** Accelerated TMS compresses weeks of pulses into five days; if stimulation strength exceeds resting motor threshold ceilings or sessions are packed too closely together, seizure risk rises sharply, while an overheated coil can burn the scalp.
- **Why 3:** Targeting the dorsolateral prefrontal cortex based on functional MRI requires tight head-to-scan alignment; a registration drift larger than two millimeters shifts the magnetic field off the intended subgenual cingulate circuit and weakens clinical response.
- **Why 4:** Once a patient goes home with a sponge-electrode tDCS headset, no technician is present to catch dry sponges, high skin impedance, or excessive current density that causes electrochemical skin burns, nor to verify that an overnight acoustic sleep device stays within safe loudness limits.
- **Why 5:** Evaluating both the clinic room and the home room inside one hard-stop plan check with JSON export forces clinical operations teams to verify seizure spacing, targeting accuracy, coil heat, and dermal current density before a treatment schedule is finalized.

## 2. Exact limits and pass/hold rules verified by NeuroTMS Clinic

Calling `POST /api/tms/verify` (or `POST /api/tms/export` to download a sanitized JSON file) rejects non-finite numbers, payloads over 1 MiB, or out-of-range values, then evaluates both `verify_saint_tms_protocol` and `verify_home_tdcs_and_acoustic`. The combined `clinic_ready` gate passes only when both modules pass, and every verification run logs a SHA-256 receipt.

- **Clinic room: accelerated fMRI-guided TMS (`verify_saint_tms_protocol`):**
  - Calculates `daily_pulses = pulses_per_session * sessions_per_day` (defaults: `1,800 * 10 = 18,000` pulses/day).
  - Stimulation intensity (`intensity_pct_rmt`, range `1.0` to `300.0`, default `90.0%`) must stay `<= 120.0%` of resting motor threshold (Rossi/IFCN ceiling).
  - Inter-session refractory gap (`inter_session_minutes`, default `50.0 min`) must be `>= 40.0 min` whenever `sessions_per_day >= 5`.
  - Functional MRI neuronavigation registration error (`fmri_nav_error_mm`, range `0.0` to `100.0`, default `1.2 mm`) must be `<= 2.0 mm`.
  - Coil surface temperature (`coil_surface_temp_c`, default `38.5 °C`) must stay `<= 41.0 °C` per IEC 60601-1 scalp-contact limits.
- **Home room: unsupervised tDCS and overnight acoustic cues (`verify_home_tdcs_and_acoustic`):**
  - Calculates scalp current density as `current_ma / max(sponge_area_cm2, 1.0)` (default `2.0 mA / 35.0 cm² = 0.0571 mA/cm²`), which must stay `<= 0.08 mA/cm²` to prevent dermal burns.
  - Total unsupervised home current (`current_ma`, range `0.0` to `50.0`, default `2.0 mA`) must stay `<= 2.5 mA`.
  - Electrode-to-skin contact impedance (`contact_impedance_kohm`, default `8.5 kΩ`) must stay `<= 20.0 kΩ`, automatic ramp-down on electrode lift-off (`auto_ramp_down_enabled`, default `True`) must be enabled, and overnight acoustic sound pressure level (`acoustic_spl_dba`, default `52.0 dB(A)`) must stay `<= 65.0 dB(A)`.

## 3. Where current practice fails and what evidence reviewers require

Many outpatient TMS clinics rely on manual tape-measure skull landmarks rather than MRI neuronavigation, or allow technicians to shorten inter-session breaks during busy clinic afternoons without checking cumulative daily pulse spacing. At home, patients using consumer tDCS kits frequently re-wet sponges unevenly, driving local contact impedance past `20 kΩ` and concentrating current at the sponge edges.

This software is a rule-checking prototype and is not cleared by the FDA or intended for live patient care; in the web form, only three clinic/home numbers are typed while the remaining session, thermal, sponge, and acoustic values use fixed defaults unless passed directly to the API. For clinical deployment, regulators and hospital risk committees require FDA-cleared TMS and home tDCS hardware, verified IEC 60601-1 thermal and electrical-isolation test reports, clinician-supervised motor threshold calibration, and documented telehealth prescription daily steps.

## Plain Definitions for Every Term Used in This Writeup

- **Auto-ramp-down:** A safety circuit that smoothly reduces electrical current to zero if a scalp electrode slips off, preventing sudden shock or visual flashes (phosphenes).
- **Contact impedance:** Electrical resistance between a saline sponge electrode and the scalp, measured in kilo-ohms (kΩ); dry sponges raise resistance and increase burn risk.
- **Current density:** Electrical current divided by the contact area of the sponge electrode, measured in milliamps per square centimeter (mA/cm²).
- **dB(A):** A-weighted decibels, a loudness scale adjusted to match human hearing sensitivity, used to cap overnight sound levels.
- **DLPFC-sgACC circuit:** The brain pathway linking the dorsolateral prefrontal cortex to the subgenual anterior cingulate cortex, commonly targeted in depression treatment.
- **fMRI (Functional Magnetic Resonance Imaging):** A brain scan that maps blood-flow patterns to locate individualized functional targets before TMS sessions.
- **IEC 60601-1:** The international safety standard for medical electrical equipment, including the `41.0 °C` continuous skin-contact temperature ceiling.
- **IFCN:** International Federation of Clinical Neurophysiology, the clinical society that publishes widely used TMS seizure-safety guidelines.
- **iTBS (Intermittent Theta-Burst Stimulation):** A rapid pattern of magnetic pulses delivered in short bursts that shortens each TMS session to a few minutes.
- **mA (Milliamp):** One thousandth of an ampere, the unit used to measure weak direct electrical current in tDCS.
- **Neuronavigation:** Optical camera tracking that aligns a TMS coil in real time with a patient's MRI brain scan.
- **Resting motor threshold (RMT):** The lowest magnetic pulse strength over the motor cortex that reliably causes a small twitch in a relaxed hand muscle.
- **SHA-256 receipt:** A 64-character digital fingerprint computed from a plan check's inputs and outputs to confirm record integrity.
- **tDCS (Transcranial Direct Current Stimulation):** A wearable headband that sends a weak, steady electrical current between saline sponges on the scalp.
- **TMS (Transcranial Magnetic Stimulation):** A non-invasive treatment that uses brief magnetic pulses from a coil held over the head to activate targeted brain regions.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
