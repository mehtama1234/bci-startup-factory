# NeuroRehab & Mobility OS

> **Summary:** Checks response timing, recovery gains, and emergency-braking limits across stroke arm therapy, spinal walking stimulation, and brain-steered wheelchairs before teams build clinical hardware.

## 1. A brain-controlled limb only rewires a damaged nerve path when movement follows thought within one-fifth of a second

- **Why 1 — Why do brain-controlled rehab devices often fail to restore movement in human trials?** After a stroke or spinal cord injury, the brain only rebuilds weakened nerve connections when a person's attempt to move and the resulting physical motion happen almost together. If signal decoding and wireless relays add a half-second of lag, the nervous system stops linking the thought to the moving limb.
- **Why 2 — Why does a delay longer than 200 milliseconds weaken stroke arm recovery?** Surviving nerve cells in the brain's movement area strengthen their connections only when outgoing movement signals and returning touch feedback from the arm arrive within about 200 milliseconds. When muscle pulses fire too late, or fire by mistake while the person is resting, twelve weeks of therapy fail to produce meaningful hand and arm gains.
- **Why 3 — Why does spinal walking stimulation need an even tighter 80-millisecond deadline?** Walking requires leg muscles to turn on at exact moments in each stride so the foot clears the floor and supports body weight without buckling. If a spinal pulse trails the brain's step signal by more than 80 milliseconds, left and right steps fall out of rhythm, raising the risk of stumbling or sudden blood-pressure spikes.
- **Why 4 — Why must brain-steered wheelchairs pair brain commands with automatic obstacle brakes?** Brain signals read from the scalp or an implant can dip or jitter in busy hallways, so a decoder alone cannot guarantee an instant stop. Adding built-in obstacle sensors and a 250-millisecond emergency brake prevents wall collisions and stair drops whenever the brain signal gets noisy.
- **Why 5 — Why does testing arm therapy, walking, and wheelchair rules together catch flaws early?** Engineering teams often reuse the same brain-signal decoder across multiple rehab products. Checking speed limits, recovery thresholds, and emergency stops together exposes slow signal processing before anyone builds expensive patient hardware.

## 2. Three strict timing and safety limits decide whether stroke therapy, spinal walking, and brain-steered wheelchairs help or harm

NeuroRehab & Mobility OS checks three rehab modes side by side and approves a design only when every timing, recovery, and safety limit passes:

- **Stroke arm therapy:** Movement-to-muscle delay must stay at or below 200 milliseconds, and a 12-week therapy schedule must project at least a 5.25-point gain on the standard 66-point Fugl-Meyer arm movement scale. The design also checks that the system catches at least 80% of real movement attempts, triggers false muscle pulses no more than 10% of the time, and keeps session attendance at 80% or higher.
- **Spinal walking stimulation:** The gap from decoding a step command to firing the spinal pulse must stay at or below 80 milliseconds, and 10-meter walking speed must improve by at least 0.15 meters per second. Safety checks also cap left-to-right step mismatch at 5%, limit blood-pressure spikes to 20 millimeters of mercury to prevent dangerous pressure surges after spinal injury, and require an active harness fall cutoff.
- **Brain-steered wheelchair safety:** Emergency braking must engage within 250 milliseconds, and the chair must keep at least 0.35 meters of clearance from obstacles. Indoor top speed stays capped at 1.2 meters per second, unintended chair motion cannot exceed 0.05 events per hour, and a stair-and-curb drop sensor must stay active.

## 3. Lab computers can read movement signals well, yet real-world delays and missing therapist trials still hold back clinics

Many research teams measure how accurately their software reads prerecorded brain data without testing total hardware lag, blood-pressure spikes, or real wheelchair stopping distance. NeuroRehab & Mobility OS is an early design checker, not a cleared medical tool: nine of its fifteen checked limits still rely on fixed example numbers rather than live hardware measurements, and it has never been tested with patients or clinics.

Before hospitals can adopt any of these devices, teams must run supervised human trials with licensed physical and occupational therapists, measure real Fugl-Meyer arm scores and 10-meter walk speeds, monitor blood pressure during spinal pulses, and pass accredited ISO 7176 physical safety testing for powered wheelchairs.

## Plain Definitions for Every Term Used in This Writeup

- **Fugl-Meyer arm movement scale:** A standard 66-point clinical exam used by therapists to score shoulder, elbow, wrist, and hand recovery after a stroke.
- **ISO 7176:** The international set of physical safety, braking, and stability tests required for manual and powered wheelchairs.
- **OS (Operating System):** Software that coordinates and manages how a collection of tools or medical checks run together.
