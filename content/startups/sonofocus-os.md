# SonoFocus OS

> **Category:** Hardware Engineering Studio
> **Summary:** Acoustic safety planner and hard-stop verification studio for non-invasive transcranial focused ultrasound aimed at deep brain circuits without surgery.
> **Primary API Endpoint:** `POST /api/physics/evaluate` (paired with `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, and `GET /api/dataroom.zip`)
> **Live Path:** /apps/sonofocus-os

## 1. Step-by-step questions behind personalized skull-corrected focused ultrasound

- **Why 1 — Why do patients with chronic pain, essential tremor, or severe depression still wait years for deep-brain treatment?** Deep brain nuclei that drive tremor and refractory pain sit 4 to 7 centimeters below the scalp, out of reach of surface electric or magnetic coils. Reaching them today requires drilling holes through the skull to implant permanent electrodes, which most eligible patients decline because of surgical risk and lifelong hardware maintenance.
- **Why 2 — Why can a standard ultrasound headset not simply aim sound waves into those deep targets?** Human skull bone absorbs and bends sound waves far more strongly than soft brain tissue, and skull thickness and density vary widely from person to person. Without correcting for each individual skull, the focal point shifts off target by several millimeters and loses most of its acoustic energy before reaching the intended nucleus.
- **Why 3 — Why does turning up the transmitter power to overcome skull loss create a safety hazard?** Increasing acoustic pressure to push through thick cortical bone raises two competing physical risks: tearing microbubbles open inside brain tissue (inertial cavitation) and heating the skull bone itself, which conducts heat directly onto the outer brain surface.
- **Why 4 — Why do research prototypes fail to cross from academic labs into routine hospital clinics?** Academic ultrasound setups rely on manual parameter spreadsheets and offline acoustic simulations that do not enforce hard hardware or software stops when a patient has an unusually thin or thick skull. A single decimal error in duty cycle or pulse length can exceed thermal or mechanical limits before a clinician notices.
- **Why 5 — Why does SonoFocus OS build a hard-stop acoustic verification server before any headset hardware exists?** Regulators require repeatable proof that every planned ultrasound dose stays inside cranial thermal and cavitation limits for a specific skull thickness before granting permission for a human feasibility study. Encoding the attenuation, cavitation, and heating equations in an auditable software gate catches unsafe doses automatically and logs every blocked protocol for clinician review.

## 2. Exact physical and regulatory limits verified by SonoFocus OS

Every call to `POST /api/physics/evaluate` merges caller parameters with default test values (`frequency_mhz = 0.5`, `free_field_pnp_mpa = 0.85`, `duty_cycle_pct = 5.0`, `skull_thickness_mm = 6.5`, `pulse_duration_s = 0.5`) and rejects non-finite or out-of-range inputs (`frequency_mhz` in `(0, 50]`, `free_field_pnp_mpa` in `(0, 1000]`, `duty_cycle_pct` in `(0, 100]`, `skull_thickness_mm` in `[0, 50]`, `pulse_duration_s` in `(0, 3600]`).

The acoustic engine computes cortical bone attenuation as `13.0 × (skull_thickness_mm / 10.0) × (frequency_mhz ^ 1.1)` in decibels, converts that loss into a transmission ratio `10 ^ (-attenuation_db / 20.0)`, and computes the derated peak negative pressure inside the brain (`derated_pnp_mpa`). Using brain acoustic impedance of `1.54 MRayl`, it evaluates three mandatory pass/hold thresholds:

- **Cavitation ceiling (Mechanical Index):** `MI = derated_pnp_mpa / sqrt(frequency_mhz)` must stay at or below `1.9`. Any higher value blocks the protocol to prevent bubble-driven tissue damage.
- **Average intensity ceiling (`I_SPTA`):** Spatial-peak pulse-average intensity (`I_SPPA = derated_pnp_mpa² / (2 × 1.54) × 100` W/cm²) multiplied by the duty cycle must stay at or below `720.0 mW/cm²`.
- **Skull heating ceiling (`delta_T`):** Absorbed acoustic energy over the pulse duration (capped at 10 seconds in the analytical model, scaled by cortical bone thermal mass factor `0.42`) must keep estimated skull temperature rise at or below `2.0 °C`.

The server also computes the spatial grid spacing required for full three-dimensional acoustic wave simulation (`wavelength_mm / 6.0`, equal to `0.5 mm` at `0.5 MHz`). Any failed limit triggers the `bci-physics-fail-closed` policy gate, appends a SHA-256 audit entry, and creates a high-severity item in the human-in-the-loop review queue. Regulatory tracking targets Class II/III pathways (`NSR/SR IDE → De Novo`), `FDA 21 CFR 812`, `IEC 62304 Class C`, and `CBraMod` decoder change control under a Predetermined Change Control Plan.

## 3. Where current research stands and what still blocks clinical adoption

Low-intensity transcranial focused ultrasound has modulated deep human brain regions such as the thalamus and amygdala in small university studies without opening the skull. However, SonoFocus OS is an untested software studio: no headset, gel coupling pad, or clinical console has been built, and no animal or human testing has occurred.

Three unresolved main blockers still block routine clinical deployment across the field: fast, low-radiation skull density mapping that avoids a full computed tomography scan; reliable real-time confirmation that the acoustic focus actually landed on the millimeter-scale target; and durable clinical proof that brief non-invasive sessions produce symptom relief lasting weeks rather than minutes.

## Plain Definitions for Every Term Used in This Writeup

- **Attenuation:** The weakening of a sound wave as bone or tissue absorbs and scatters its energy.
- **CBraMod:** A neural foundation software model referenced by the studio for decoding brain signal changes.
- **Cortical bone:** The dense, hard outer layer of the skull that absorbs most of the incoming ultrasound energy.
- **De Novo:** An FDA regulatory pathway for granting marketing authorization to a new type of low-to-moderate-risk medical device that has no existing equivalent.
- **Derated peak negative pressure (`derated_pnp_mpa`):** The estimated maximum pulling pressure of the sound wave after it loses energy passing through the skull, measured in megapascals.
- **Duty cycle:** The percentage of time the ultrasound transducer is actively emitting sound during a pulsed session.
- **Essential tremor:** A neurological movement disorder that causes involuntary rhythmic shaking, most commonly in the hands.
- **FDA 21 CFR 812 (IDE):** The United States Food and Drug Administration regulation governing Investigational Device Exemptions, which allow clinical testing of unapproved devices.
- **Human-in-the-loop review queue:** A mandatory software holding list where blocked protocols wait for a qualified clinician or engineer to inspect and sign off.
- **IEC 62304 Class C:** The highest international safety classification for medical device software where a software failure could cause death or serious injury.
- **Inertial cavitation:** The rapid formation and violent collapse of microscopic gas bubbles in tissue caused by strong negative sound pressure.
- **I_SPPA (Spatial-peak pulse-average intensity):** The peak sound power per square centimeter averaged over the duration of a single ultrasound pulse.
- **I_SPTA (Spatial-peak temporal-average intensity):** The peak sound power per square centimeter averaged over both the active pulses and the quiet gaps between them.
- **Mechanical Index (MI):** A standard ultrasound safety number that estimates the risk of mechanical bubble damage based on peak negative pressure and sound frequency.
- **MRayl (Megarayl):** A unit of acoustic impedance describing how strongly a material resists the motion of sound waves.
- **NSR/SR IDE:** Non-Significant Risk or Significant Risk Investigational Device Exemption, determining whether a hospital ethics board alone or the FDA must approve a human study.
- **Predetermined Change Control Plan (PCCP):** An FDA-reviewed plan that sets strict performance and safety boundaries for future software or model updates.
- **SHA-256 audit entry:** A tamper-proof fingerprint stored in a tamper-evident log so reviewers can verify that safety records were not altered.
- **Transcranial focused ultrasound (tFUS):** High-frequency sound waves aimed from outside the head so that multiple beams meet at one small point deep inside the brain.
