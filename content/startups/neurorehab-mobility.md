# NeuroRehab & Mobility OS

> **Category:** Clinical & Operations Software
> **Summary:** Checks closed-loop timing, functional gain, and emergency-braking thresholds across stroke arm therapy, epidural spinal walking assistance, and brain-steered wheelchairs in one pass/hold evaluation.
> **Primary API Endpoint:** `POST /api/rehab/evaluate`
> **Live Path:** /p/neurorehab-mobility/

## 1. Step-by-step questions behind closed-loop timing and safety checks for neural rehabilitation

- **Why 1 — Why do brain-controlled rehabilitation prototypes fail to improve movement in human trials?** Motor recovery after stroke or spinal cord injury depends on tight timing between a person's movement attempt and the resulting muscle or spinal pulse. When signal decoding and wireless transmission add hundreds of milliseconds of delay, the nervous system does not link the intention to the physical movement.
- **Why 2 — Why does a delay longer than 200 milliseconds weaken stroke arm recovery?** Strengthening spared nerve connections in the motor cortex relies on Hebbian plasticity, where brain activity and sensory feedback from the moving limb must arrive together within roughly 200 milliseconds. If functional electrical stimulation fires too late or triggers falsely when the patient is resting, therapy sessions fail to produce measurable arm-score gains.
- **Why 3 — Why does spinal walking stimulation require an even tighter 80-millisecond deadline?** During a human stride, leg muscles must activate at exact phases of the gait cycle to lift the foot and bear weight safely. If epidural electrical stimulation lags the decoded step command by more than 80 milliseconds, left-right step asymmetry rises and the user risks stumbling or triggering dangerous blood-pressure spikes.
- **Why 4 — Why must brain-steered wheelchairs combine neural steering with automatic braking?** Non-invasive or implanted brain decoders cannot guarantee instant, error-free stop commands in crowded indoor hallways. Pairing brain steering with onboard obstacle sensors and a 250-millisecond emergency brake path prevents collisions and stair drops when neural signal quality dips.
- **Why 5 — Why does evaluating all three rehabilitation pathways together catch design flaws before clinical builds?** Teams building modular neural decoders often reuse the same signal-processing check sequence across arm therapy, gait stimulation, and wheelchair control. Checking latency, functional gain, and safety interlocks against explicit numeric ceilings early exposes processing main blockers before hardware enters patient trials.

## 2. Exact limits and pass/hold rules verified by NeuroRehab & Mobility OS

NeuroRehab & Mobility OS exposes `POST /api/rehab/evaluate`, which validates six numeric inputs plus `system_name`, runs three sub-models, sets `rehab_ready` to true only when all three pass, and records a `receipt_sha256` digest in SQLite:

- **Stroke arm therapy (`model_stroke_neuroplasticity`):** Accepts `intent_to_actuation_ms` (default `125.0` ms, allowed `> 0` to `60,000` ms) and `sessions_per_week` (default `5`, integer `1` to `21`, modeling a 12-week plan). Holds the run if `intent_to_actuation_ms > 200` ms (`HEBBIAN_WINDOW_MISSED`) or if projected Fugl-Meyer arm-score gain falls below `5.25` points (`FMA_UE_BELOW_MCID`). Also checks three fixed server-side example limits: real movement-intent sensitivity `>= 80%`, false muscle pulses `<= 10%`, and session attendance `>= 80%`.
- **Epidural spinal walking assistance (`verify_ees_gait_bridge`):** Accepts `decode_to_ees_latency_ms` (default `48.0` ms, allowed `> 0` to `60,000` ms) and `walk_10m_speed_gain_m_s` (default `0.24` m/s, allowed `0` to `20` m/s). Holds the run if stimulation delay exceeds `80` ms (`GAIT_LATENCY_HIGH`) or 10-meter walking speed gain is below `0.15` m/s (`WALK_GAIN_BELOW_MCID`). Also checks three fixed example limits: left-right step difference `<= 5%`, blood pressure rise `<= 20` mmHg to guard against autonomic dysreflexia, and an active harness-linked fall cut-off.
- **Brain-steered wheelchair safety (`verify_bci_wheelchair_safety`):** Accepts `emergency_stop_latency_ms` (default `140.0` ms, allowed `> 0` to `60,000` ms) and `min_obstacle_clearance_m` (default `0.45` m, allowed `0` to `100` m). Holds the run if braking latency exceeds `250` ms (`ESTOP_LATENCY_SLOW`) or minimum obstacle clearance drops below `0.35` m (`COLLISION_MARGIN_LOW`). Also checks three fixed example limits: indoor top speed `<= 1.2` m/s, unintended chair movement `<= 0.05` events per hour, and an active stair-and-kerb drop sensor.

## 3. Where current practice fails and what evidence reviewers require

Rehabilitation device teams often measure decoder accuracy offline on prerecorded datasets without measuring end-to-end hardware actuation delay, blood-pressure safety, or wheelchair stopping distance. NeuroRehab & Mobility OS is a software prototype, not a clinical system: nine of its fifteen checked limits use fixed example numbers rather than user measurements, and no patients, physical hardware, or clinics have been tested with it. Regulatory clearance and clinical adoption require supervised human trials led by licensed physical or occupational therapists, measured Fugl-Meyer and 10-meter walk outcomes, autonomic blood-pressure monitoring during spinal stimulation, and accredited ISO 7176 powered-wheelchair safety testing.

## Plain Definitions for Every Term Used in This Writeup

- **Autonomic Dysreflexia:** A sudden, dangerous rise in blood pressure that can occur after spinal cord injury in response to strong physical or electrical stimulation below the injury level.
- **BCI (Brain-Computer Interface):** Hardware and software that reads electrical brain signals and translates them into commands for an external device.
- **EES (Epidural Electrical Stimulation):** Small electrical pulses delivered to the outer covering of the spinal cord to help activate leg muscles for standing and stepping.
- **FES (Functional Electrical Stimulation):** Mild electrical pulses applied to muscles or peripheral nerves to produce coordinated limb movement during rehabilitation.
- **FMA-UE (Fugl-Meyer Assessment for Upper Extremity):** A standard 66-point clinical score measuring arm, wrist, and hand movement after a stroke.
- **Gait Cycle:** The repeating sequence of stance and swing phases a leg goes through during one complete step.
- **Hebbian Plasticity:** The biological process by which repeated, tightly timed brain activity and physical limb feedback strengthen surviving neural pathways.
- **ISO 7176:** The international series of physical safety and performance standards for manual and powered wheelchairs.
- **MCID (Minimal Clinically Important Difference):** The smallest change in a clinical score, such as arm movement or walking speed, that patients and clinicians recognize as meaningful.
- **mmHg (Millimeters of Mercury):** The standard unit used to measure blood pressure.
- **Motor Cortex:** The region of the brain's outer layer that plans and initiates voluntary movement.
- **ms (Millisecond):** One thousandth of a second (`1,000` ms equals `1` second).
- **SHA-256:** A tamper-proof hash function that produces a 64-character digital fingerprint of a run record so later edits can be detected.
- **SQLite:** A local single-file database used by the server to store evaluation runs and receipts.
