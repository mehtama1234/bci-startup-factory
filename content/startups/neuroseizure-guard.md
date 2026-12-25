# NeuroSeizure Guard

> **Category:** Clinical & Operations Software
> **Summary:** Verifies closed-loop epilepsy seizure-detection latency and battery longevity alongside paired vagus nerve stimulation timing and hand-brace force limits for stroke rehabilitation.
> **Primary API Endpoint:** `POST /api/seizure/verify`
> **Live Path:** /p/neuroseizure-guard/

## 1. Step-by-step questions behind millisecond closed-loop timing checks for epilepsy and stroke

- **Why 1 — Why do closed-loop epilepsy implants miss the chance to stop a seizure early?** Focal epileptic seizures begin as localized abnormal electrical bursts and spread rapidly across surrounding brain networks within fractions of a second. If an implanted detector takes too long to recognize the onset pattern, the responsive stimulation pulse arrives after seizure activity has already generalized.
- **Why 2 — Why must responsive neurostimulation balance fast detection against daily false triggers and battery life?** Lowering a seizure detector's threshold speeds up detection but causes unnecessary stimulation bursts during normal brain activity. Excessive false stimulation drains the sealed primary battery prematurely, forcing patients into avoidable skull-implant replacement surgeries before the 8-year service target.
- **Why 3 — Why does paired vagus nerve stimulation for stroke recovery depend on a 500-millisecond window?** Brief electrical pulses to the neck's vagus nerve trigger neuromodulator release in the brain that strengthens active motor circuits. To reinforce arm recovery during therapy, the nerve pulse must arrive within `500` milliseconds of the patient's arm movement; later pulses fail to drive targeted synaptic strengthening.
- **Why 4 — Why must a powered rehabilitation hand brace enforce strict grip-force and emergency-release caps?** Stroke survivors often experience muscle spasticity and fragile finger joints. A motorized brace that applies excessive grip force or fails to release within `300` milliseconds during a spasm or fault can injure the hand and halt outpatient therapy.
- **Why 5 — Why does checking both timing windows and physical safety bounds together catch system-level failures?** Implant firmware teams often tune detection filters and wireless triggers independently of mechanical braces and battery budgets. Enforcing all nine numeric limits in a single hard-stop check exposes latency drift, battery shortfalls, and actuator hazards before clinical verification.

## 2. Exact limits and pass/hold rules verified by NeuroSeizure Guard

NeuroSeizure Guard exposes `POST /api/seizure/verify`, which validates `device_name` and eleven numeric parameters, requires both sub-suites to pass with zero violations to set `seizure_ready` to true, and logs a `receipt_sha256` digest in SQLite:

- **Closed-loop epilepsy RNS check (`verify_closed_loop_seizure_rns`):**
  - `detection_latency_ms <= 100.0` ms (`DETECTION_LIMIT_MS`, default `62.0` ms, allowed `> 0` to `60,000` ms; fail code `DETECTION_TOO_SLOW`).
  - `seizure_sensitivity_pct >= 92.0%` (default `95.4%`, allowed `0` to `100%`).
  - `false_stim_per_day <= 2.0` unnecessary pulses per day (default `0.8`, allowed `0` to `1,000`).
  - Battery longevity `>= 8.0` years derived from `battery_capacity_mah` (default `1,200.0` mAh), `quiescent_current_ua` (default `9.5` uA), and `stim_avg_current_ua` (default `4.2` uA).
- **Paired-VNS stroke plasticity check (`verify_paired_stroke_plasticity`):**
  - `vns_movement_pairing_ms <= 500.0` ms (`PAIRING_LIMIT_MS`, default `240.0` ms, allowed `> 0` to `60,000` ms; fail code `PLASTICITY_WINDOW_MISS`).
  - `exoskeleton_max_force_n <= 25.0` N maximum hand-brace grip force (default `16.0` N, allowed `0` to `500` N).
  - `rehab_repetitions_per_session >= 150` movements per session (default `320`, integer `0` to `10,000`).
  - `projected_fma_ue_gain_pts >= 5.0` points on the Fugl-Meyer arm score (default `6.4`, allowed `-66` to `66`).
  - `emergency_release_ms <= 300.0` ms emergency brace release time (default `150.0` ms, allowed `> 0` to `60,000` ms).

## 3. Where current practice fails and what evidence reviewers require

Device teams frequently report offline seizure-detection accuracy without measuring real-time embedded latency, or test vagus nerve timing without logging powered-brace release speed. NeuroSeizure Guard is an engineering prototype, not a clinical test: its web interface only lets users edit the two timing sliders (`detection_latency_ms` and `vns_movement_pairing_ms`) while filling the other seven limits with fixed example values, and all thresholds are prototype targets rather than clinical standards. Formal FDA Premarket Approval requires prospective randomized human clinical trials, long-term intracranial electroencephalography validation, battery-depletion bench testing, and physician-supervised safety monitoring.

## Plain Definitions for Every Term Used in This Writeup

- **Exoskeleton / Hand Brace:** A wearable motorized frame placed over the hand and fingers to assist movement during stroke rehabilitation.
- **FMA-UE (Fugl-Meyer Assessment for Upper Extremity):** A standard 66-point clinical rating scale used to measure arm and hand motor recovery after stroke.
- **Intracranial Electroencephalography:** Recording electrical brain waves directly from electrodes placed inside the skull to detect seizure onset.
- **mAh (Milliampere-Hour):** A unit measuring how much total electrical charge a battery stores.
- **ms (Millisecond):** One thousandth of a second (`1,000` ms equals `1` second).
- **N (Newton):** The standard metric unit of physical force; `25` newtons is roughly the downward force of a `2.5`-kilogram weight.
- **Neuromodulator:** A chemical messenger released in the brain (such as acetylcholine or norepinephrine) that helps strengthen active nerve connections during learning.
- **PMA (Premarket Approval):** The FDA's strictest review pathway required for high-risk Class III implantable medical devices before commercial sale.
- **Quiescent Current (uA):** The tiny continuous electrical current, measured in microamperes (millionths of an ampere), that an implant draws while listening for seizures between pulses.
- **RNS (Responsive Neurostimulation):** An implanted brain device that monitors electrical brain activity continuously and delivers a brief counter-pulse only when abnormal seizure patterns begin.
- **SHA-256:** A tamper-proof hash function that generates a 64-character digital fingerprint of a run record so later edits can be detected.
- **SQLite:** A local single-file database used by the server to store verification runs and receipts.
- **VNS (Vagus Nerve Stimulation):** Mild electrical pulses delivered to the vagus nerve in the neck to support epilepsy control or paired stroke rehabilitation.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
