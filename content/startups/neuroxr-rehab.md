# NeuroXR Rehab

> **Category:** Clinical & Operations Software
> **Summary:** Checks augmented-reality brain-controlled speech boards for seizure-safe blink rates, typing speed, and Medicare margin alongside virtual-reality clinic latency and staffing ratios.
> **Primary API Endpoint:** `POST /api/xr/verify`
> **Live Path:** `/p/neuroxr-rehab/`

## 1. Step-by-step questions behind joint safety and clinic-economics checks for XR neurorehabilitation

- **Why 1 — Why do augmented-reality speech boards and virtual-reality stroke rehab headsets fail to move from research demos into hospital clinics?** Because engineering teams tune visual flicker and headset graphics for decoding accuracy without checking patient seizure safety, motion sickness limits, or whether clinic billing covers therapist time.
- **Why 2 — Why can a visual brain-interface keyboard harm a patient?** Because steady-state visual evoked potential (SSVEP) speech boards blink on-screen letters at fixed frequencies to evoke a matching brain signal, and high-contrast flashing between 14 and 26 blinks per second sits directly in the peak danger band for photosensitive epileptic seizures.
- **Why 3 — Why do virtual-reality rehabilitation sessions lose patient adherence and corrupt brain recordings?** Because head-tracking lag above 20 milliseconds triggers nausea and dizziness (cybersickness), while functional electrical stimulation (FES) pulses applied to paralyzed limbs flood nearby scalp EEG electrodes with large electrical artifacts unless strongly blanked.
- **Why 4 — Why do hospitals reject clinically effective XR rehab systems during purchasing review?** Because one-on-one therapist supervision rarely pays for itself under standard outpatient session rates, and speech-generating devices must clear Medicare durable medical equipment reimbursement margins to stay financially viable.
- **Why 5 — Why does NeuroXR Rehab evaluate AR speech-board safety, VR motion delay, FES noise rejection, and clinic staffing in one pass/hold call?** Because a system must clear patient safety, signal cleanliness, and clinic unit economics at the same time before a hospital or manufacturer invests in clinical trials or supplier enrollment.

## 2. Exact limits and pass/hold rules verified by NeuroXR Rehab

`POST /api/xr/verify` validates a JSON object (maximum 1 MB, rejecting non-finite numbers and control characters) and sets `xr_ready = true` only when both `verify_xr_aac_bci_system` and `verify_vr_fes_clinic_fleet` pass:

- **AR spatial speech board (`verify_xr_aac_bci_system`):**
  - Photosensitive seizure hazard rule: fails with `IEEE_1789_PHOTOSENSITIVE_RISK` if `14.0 Hz <= ssvep_flicker_hz <= 26.0 Hz` AND `flicker_modulation_pct > 30.0%` (defaults `34.0 Hz`, `22.0%`; valid ranges `1.0–100.0 Hz`, `0.0–100.0%`).
  - Multimodal eye-gaze plus EEG fusion latency `<= 120.0 ms` (default `85.0 ms`, valid range `1.0–2000.0 ms`).
  - Spelling throughput `>= 12.0 WPM` (words per minute; default `24.0 WPM`, valid range `0.0–60.0 WPM`).
  - Medicare DMEPOS HCPCS E2510 speech-generating device gross margin: `((medicare_e2510_reimbursement_usd - unit_cogs_usd) / medicare_e2510_reimbursement_usd) * 100 >= 60.0%` (defaults `$8,400.00` reimbursement and `$1,950.00` unit COGS, yielding `76.8%`).
- **VR and FES rehab clinic fleet (`verify_vr_fes_clinic_fleet`):**
  - VR motion-to-photon latency `<= 20.0 ms` (default `14.5 ms`, valid range `1.0–100.0 ms`).
  - FES-to-EEG stimulation artifact rejection `>= 18.0 dB` (default `26.0 dB`, valid range `0.0–120.0 dB`).
  - Concurrent patients supervised per therapist `>= 2` whole patients (default `4`, valid range `1–20`).
  - Clinic session margin reported from `((session_reimbursement_usd - clinic_cost_per_session_usd) / session_reimbursement_usd) * 100` (fixed defaults `$185.00` and `$72.00`, yielding `61.1%`).

## 3. Where current practice fails and what evidence reviewers require

Hardware groups frequently test blink rates and headset latency on healthy engineers rather than stroke or ALS patients, and they treat Medicare coding as an afterthought. Notice one key limit of this prototype: when flicker modulation is kept at its default 22%, any blink rate passes the backend rule even inside the 14–26 Hz warning band, so the check does not prove seizure safety on its own. Real deployment requires optical flicker measurement against IEEE 1789 on physical headsets, clinical usability and safety trials with speech-impaired and post-stroke patients, FDA medical-device clearance, and formal Medicare DMEPOS supplier accreditation.

## Plain Definitions for Every Term Used in This Writeup

- **AR (Augmented Reality):** See-through glasses that overlay digital letters or controls onto the real room.
- **VR (Virtual Reality):** A closed headset that replaces the user's view with a simulated environment for guided motor therapy.
- **AAC (Augmentative and Alternative Communication):** Devices and software that help people who cannot speak communicate through text or synthesized speech.
- **SSVEP (Steady-State Visual Evoked Potential):** A brain-wave rhythm produced in the visual cortex that matches the exact blink rate of a light the user is staring at.
- **Flicker Modulation Depth:** How strongly a blinking target dims and brightens on each cycle, expressed as a percentage.
- **IEEE 1789:** An engineering recommended practice that defines safe LED and display flicker limits to reduce eyestrain and photosensitive seizure risk.
- **Motion-to-Photon Latency:** The time in milliseconds from a user turning their head to the updated image reaching their eyes on the headset display.
- **FES (Functional Electrical Stimulation):** Controlled electrical pulses delivered through skin pads to contract weakened or paralyzed muscles during rehabilitation.
- **Artifact Rejection (dB):** How strongly a recording system blocks unwanted electrical noise (measured in decibels; higher numbers mean cleaner brain signals).
- **Medicare DMEPOS / HCPCS E2510:** The U.S. Medicare Durable Medical Equipment program and the specific billing code (`E2510`) covering speech-generating devices.
- **Unit COGS (Cost of Goods Sold):** The direct manufacturing cost to build one hardware unit.
- **ALS (Amyotrophic Lateral Sclerosis):** A progressive nerve disease that causes loss of voluntary muscle control, including speech.
- **EEG:** Electroencephalography — sensors resting on the outside of the scalp that pick up faint electrical waves from large groups of brain cells.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
