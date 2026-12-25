# NeuroSurgical Sim

> **Category:** Clinical & Operations Software
> **Summary:** Pre-IDE robotic neurosurgery and human cadaver rehearsal gate checking optical-to-MRI registration error, cortical vessel clearance, surgeon cohort size, implant time, and skull flush-fit height.
> **Primary API Endpoint:** `POST /api/surgical/rehearse`
> **Live Path:** `/p/neurosurgical-sim/`

## 1. Step-by-step questions: cortical micro-thread implants stall before human trials when robot precision and surgical ergonomics are validated separately

- **Why 1:** Teams developing robotic brain-implant inserters often prove sub-millimeter positioning on a rigid plastic block, then encounter cortical bleeding, prolonged operating-room times, or broken leads during formal human cadaver studies.
- **Why 2:** The living brain surface is covered in fragile pial blood vessels and pulses continuously with every heartbeat and breath, so a rigid needle that lags behind brain motion or indents the surface too deeply can tear a vessel or puncture the dura.
- **Why 3:** Even when a robot places micro-threads accurately, the full clinical procedure still fails if only the founding surgeon can operate the system, if total surgery exceeds safe anesthesia windows, or if the cranial electronics housing protrudes high enough to erode the overlying scalp.
- **Why 4:** Regulatory reviewers also require proof that an implant can be removed cleanly if infection or device failure occurs; fragile leads that snap during explantation leave unretrievable fragments in brain tissue.
- **Why 5:** Combining robotic kinematics limits with multi-surgeon cadaver implantation and explantation rules in one hard-stop gate lets surgical research teams catch tight safety margins before booking expensive formal pre-IDE cadaver labs.

## 2. Exact limits and pass/hold rules verified by NeuroSurgical Sim

Calling `POST /api/surgical/rehearse` validates all inputs strictly (rejecting non-finite numbers, invalid strings, or out-of-range values) and runs both `verify_robotic_neurosurgery` and `verify_cadaver_rehearsal`, plus an independent server-side gate check. The `surgical_ready` flag returns `true` only when every typed and fixed limit holds, and each run stores a SHA-256 receipt.

- **Robotic neurosurgery navigation (`verify_robotic_neurosurgery`):**
  - User-editable limits: optical-to-MRI fiducial registration root mean square error (`registration_rmse_mm`, range `0.0` to `100.0`, default `0.28 mm`) must be `<= 0.50 mm`; minimum planned clearance from any thread to a surface pial blood vessel (`pial_vessel_clearance_mm`, range `0.0` to `100.0`, default `0.42 mm`) must be `>= 0.25 mm`. Planned thread count (`threads_planned`, integer `1` to `1024`, default `64`) is recorded for context.
  - Three fixed prototype limits also checked: real-time brain-pulsatility tracking latency `<= 12.0 ms` (fixed at `6.5 ms`), pial surface dimpling depth during insertion `<= 0.40 mm` (fixed at `0.22 mm`), and emergency needle retraction time `<= 50.0 ms` (fixed at `24.0 ms`).
- **Pre-IDE human cadaver rehearsal (`verify_cadaver_rehearsal`):**
  - User-editable limits: independent neurosurgeons completing rehearsal (`independent_surgeons_n`, integer `0` to `1000`, default `4`) must be `>= 3`; mean implantation time (`mean_implant_minutes`, `> 0.0` to `1440.0`, default `64.0 min`) must be `<= 90.0 min`; cranial canister protrusion above the outer skull table (`skull_protrusion_mm`, `0.0` to `100.0`, default `0.85 mm`) must be `<= 1.5 mm`.
  - Three fixed prototype limits covering two safety gates: dural or vascular tears must equal `0` (fixed at `0`), mean explantation time must be `<= 45.0 min` (fixed at `28.0 min`), and explant lead fragmentation events must equal `0` (fixed at `0`).

## 3. Where current practice fails and what evidence reviewers require

Early robotic surgery teams frequently test their platform with one or two internal engineers rather than three independent practicing neurosurgeons, masking usability flaws in sterile draping, camera line-of-sight, and emergency stop handling. Teams also underestimate how much a 2-millimeter ridge on the skull housing raises chronic scalp erosion risk over years of wear.

This software is an early rehearsal checklist comparing five typed numbers and six fixed stand-in values against working engineering limits; it is not cleared by the FDA and is never for patient care. Before authorizing a First-in-Human Investigational Device Exemption (IDE) trial, FDA reviewers require formal bench accuracy reports on anatomical phantoms, signed wet-lab human cadaver implantation and explantation reports from multiple independent neurosurgeons, and verified emergency-retraction hardware interlock test logs.

## Plain Definitions for Every Term Used in This Writeup

- **Brain pulsatility:** Rhythmic millimeter-scale movement of the brain surface driven by blood pulsing with each heartbeat and pressure changes during breathing.
- **Cadaver rehearsal:** Practice implantation and removal surgeries performed on donated human heads to verify tools, timing, and anatomy before testing in living patients.
- **Cranial flush-fit:** Seating an implanted electronics case into a recessed pocket in the skull so it sits nearly flat with the outer bone surface.
- **Dura:** The tough, fibrous outer membrane covering the brain inside the skull that holds in cerebrospinal fluid.
- **Explantation:** Surgical removal of an implanted device and its leads if the hardware fails, becomes infected, or is no longer needed.
- **FDA IDE (Investigational Device Exemption):** Authorization from the United States Food and Drug Administration to begin a clinical study of a new medical device in humans.
- **Fiducial registration:** Lining up a robot's optical camera coordinates with a patient's pre-operative MRI scan using fixed reference markers.
- **Micro-thread:** An ultra-thin, flexible polymer electrode strand inserted into the outer cortex to record or stimulate brain cells.
- **MRI (Magnetic Resonance Imaging):** A non-invasive medical scan that produces detailed three-dimensional images of soft brain tissue and blood vessels.
- **Phantom:** A physical head and brain model built from tissue-mimicking materials used for bench accuracy testing before cadaver studies.
- **Pial blood vessel:** A delicate surface artery or vein lying directly on the outer membrane of the brain (the pia mater) that must be avoided during insertion.
- **Pial dimpling:** Inward indentation of the soft brain surface as a needle presses against it before penetrating the outer membrane.
- **RMSE (Root Mean Square Error):** A standard statistical measure of average three-dimensional positioning error, in millimeters, between planned and actual locations.
- **Scalp erosion:** Thinning and breakdown of the skin over an implant caused by persistent outward pressure from a protruding hardware edge.
- **SHA-256 receipt:** A 64-character digital fingerprint computed from a run's inputs and outputs so later changes can be detected.
