# NeuroSonic Non-Invasive Frontier Suite

> **Category:** Clinical & Operations Software
> **Summary:** Pre-clinical design gate checking six adjustable numbers and nine fixed physical bounds across transcranial focused ultrasound, wearable optically pumped magnetometers, and closed-loop slow-wave sleep sound cues.
> **Primary API Endpoint:** `POST /api/noninvasive/verify`
> **Live Path:** `/p/neurosonic-noninvasive/`

## 1. Step-by-step questions: non-invasive brain tools fail silently when skull physics, room fields, and sleep timing drift

- **Why 1:** Teams building non-surgical brain devices often finish hardware prototypes only to discover during water-tank or human pilot testing that ultrasound beams miss deep targets, magnetic sensors saturate when a person turns their head, or sleep tones wake the sleeper instead of strengthening memory.
- **Why 2:** Each of those three non-invasive methods is governed by a steep physical cliff. Skull bone absorbs and bends sound waves unevenly, Earth's magnetic field is millions of times stronger than brain fields, and a sound played during the wrong phase of a slow brain wave disrupts sleep rather than consolidating it.
- **Why 3:** Acoustic, magnetic, and sleep-neuroscience engineers usually track their limits in separate lab notebooks and spreadsheets, checking one parameter at a time while treating thermal rise, magnetic field nulling, and dream-sleep preservation as afterthoughts.
- **Why 4:** Regulatory guidance for non-invasive brain stimulation is uneven—for example, no standalone FDA acoustic limit exists for brain neuromodulation with ultrasound, so teams fall back on diagnostic imaging ultrasound ceilings and risk overlooking intracranial standing waves or inner-skull heating.
- **Why 5:** Putting all three non-invasive subsystems behind one hard-stop gate forces engineers to verify acoustic pressure, sensor noise, head-motion tolerance, and sleep-stage preservation together before spending months on water-tank phantom mapping or institutional review board trials.

## 2. Exact limits and pass/hold rules verified by NeuroSonic Non-Invasive Frontier Suite

Submitting a JSON payload to `POST /api/noninvasive/verify` rejects non-finite numbers (`NaN` or `Infinity`), payloads over 1 MiB, or out-of-range entries, then evaluates three subsystems. The overall `noninvasive_ready` gate passes only when all three pass, and every run stores a SHA-256 receipt.

- **Transcranial focused ultrasound (`verify_phased_tfus_aberration`):**
  - Mechanical index `<= 1.9` (user input range `0.0` to `5.0`; default `0.95`) and derated spatial-peak time-average intensity `I_SPTA <= 720.0 mW/cm²` (user input range `0.0` to `5000.0`; default `420.0`). Both mirror diagnostic imaging ultrasound ceilings.
  - Four fixed prototype bounds also checked on every run: residual skull phase error `<= 0.15` wavelengths (fixed at `0.08`), deep-brain focal targeting error `<= 1.5 mm` (fixed at `0.85 mm`), intracranial standing-wave pressure ratio `<= 0.35` (fixed at `0.18`), and inner-skull temperature rise `<= 2.0 °C` (fixed at `1.15 °C`).
- **Wearable optically pumped magnetometer helmet (`verify_opm_spintronic_meg`):**
  - Magnetic sensor noise floor `<= 15.0 fT/√Hz` (user input range `0.0` to `200.0`; default `9.5`) and free head-rotation tolerance `>= 30.0°` (user input range `0.0` to `180.0`; default `42.0°`).
  - Three fixed prototype bounds also checked: active-coil residual background magnetic field `<= 2.0 nT` (fixed at `0.85 nT`), cortical source signal-to-noise ratio `>= 12.0 dB` (fixed at `16.4 dB`), and helmet mass `<= 1.20 kg` (fixed at `0.78 kg`).
- **Closed-loop slow-wave sleep sound cues (`verify_sws_memory_bci`):**
  - Up-state phase-locking accuracy `>= 80.0%` within `±30°` of the `0.5–1.5 Hz` slow-wave peak (user input range `0.0` to `100.0`; default `86.5%`) and rapid eye movement (REM) sleep preservation `>= 92.0%` of baseline (user input range `0.0` to `100.0`; default `96.0%`).
  - Two fixed prototype bounds also checked: sleep spindle power boost `>= 12.0%` (fixed at `18.0%`) and induced micro-arousals `<= 3.0` per hour (fixed at `1.4/hr`).

## 3. Where current practice fails and what evidence reviewers require

Early non-invasive device teams routinely report best-case bench numbers—such as ultrasound intensity measured in open water rather than derated through skull bone, or magnetometer noise recorded on a stationary table rather than during a 30-degree head turn. When those unadjusted figures reach an institutional review board or the FDA, reviewers halt the study and demand physical measurements that match human anatomy and movement.

This software check is a pre-lab screening gate, not a cleared medical tool or a substitute for bench measurements. Before human trials, reviewers require hydrophone water-tank mapping through ex-vivo human skulls for ultrasound, magnetically shielded room phantom tests under active head rotation for wearable MEG helmets, and overnight polysomnography studies confirming that acoustic cues do not fragment sleep or suppress REM stages.

## Plain Definitions for Every Term Used in This Writeup

- **Cortical source SNR:** Signal-to-noise ratio of brain activity traced back to the outer layer of the brain, measured in decibels (dB).
- **Derated intensity:** Ultrasound strength adjusted downward to account for sound energy absorbed by skin, skull, and brain tissue.
- **Hard-stop:** A rule where any missing, invalid, or out-of-range value blocks approval rather than letting the check pass by default.
- **FDA:** United States Food and Drug Administration, the federal agency that reviews medical devices for safety and effectiveness.
- **fT/√Hz:** Femtotesla per square root hertz, a unit measuring the background magnetic noise floor of an ultra-sensitive brain sensor.
- **Hydrophone:** A small underwater microphone used in a water tank to measure ultrasound pressure and beam focus.
- **I_SPTA:** Spatial-peak, time-average intensity, the highest time-averaged ultrasound power delivered at the focal spot, measured in milliwatts per square centimeter (mW/cm²).
- **Institutional review board (IRB):** An independent ethics committee that approves and monitors studies involving human volunteers.
- **Mechanical index (MI):** A unitless number estimating the likelihood that an ultrasound pulse will create microscopic gas bubbles in tissue.
- **Micro-arousal:** A brief, partial wake-up during sleep that breaks rest even if the sleeper does not remember waking.
- **nT:** Nanotesla, a unit of magnetic field strength used to measure leftover background magnetism inside a shielded room.
- **OPM-MEG:** Optically pumped magnetometer magnetoencephalography, a wearable helmet of room-temperature magnetic sensors that records brain activity without liquid helium cooling.
- **Phase aberration:** Distortion of an ultrasound wave caused by uneven skull thickness and density, which shifts or smears the focus.
- **Phase-locking:** Timing a sound cue so it arrives at the exact rising peak (up-state) of a slow brain wave during deep sleep.
- **Polysomnography (PSG):** An overnight clinical sleep study that records brain waves, eye movements, breathing, and muscle tone.
- **REM sleep:** Rapid eye movement sleep, the sleep stage associated with dreaming and emotional memory processing.
- **SHA-256 receipt:** A unique 64-character digital fingerprint computed from a check's inputs and outputs so later edits can be detected.
- **Sleep spindle:** A short burst of fast brain waves during deep sleep linked to transferring new memories into long-term storage.
- **Standing wave:** A stationary pattern of high and low sound pressure created when ultrasound waves bounce off the inside of the skull, risking unintended hot spots.
- **SWS:** Slow-wave sleep, the deepest stage of non-dreaming sleep marked by slow `0.5–1.5 Hz` brain waves.
- **tFUS:** Transcranial focused ultrasound, a method that aims sound waves through the intact skull to modulate a small region of the brain.
