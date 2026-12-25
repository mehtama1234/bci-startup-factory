# NeuroCochlear Hear

> **Category:** Clinical & Operations Software
> **Summary:** Design-check software that verifies cochlear implant insertion push force and cranial skin-pad stimulator current density against fixed safety bounds before bench testing.
> **Primary API Endpoint:** `POST /api/cochlear/verify`
> **Live Path:** `/p/neurocochlear-hear/`

## 1. Step-by-step questions behind cochlear insertion trauma and cranial skin-pad burn risk

- **Why 1 — Why do patients lose remaining natural hearing during cochlear implant surgery or stop using cranial nerve skin stimulators?**
  During cochlear implantation, the surgeon threads a thin electrode lead into the fluid-filled spiral chamber of the inner ear called the scala tympani. If the insertion push force spikes too high, the tip punctures the basilar membrane and crosses into the adjacent chamber, destroying surviving hair cells. Separately, in external trigeminal nerve stimulation (eTNS) and remote electrical neuromodulation (REN) for migraine or attention deficit hyperactivity disorder (ADHD), concentrating too much electrical current through a small skin pad causes painful erythema and chemical skin burns.
- **Why 2 — Why do these mechanical and electrical overloads reach late-stage prototypes?**
  Hardware teams often size electrode stiffness for easy surgical handling and raise stimulator current to reach deep nerve fibers, without checking the resulting insertion force or skin current density against hard ceilings early in design.
- **Why 3 — Why can't visual inspection or basic continuity tests catch the failure?**
  An electrode lead that looks straight and passes electrical continuity checks can still buckle against the spiral wall of the cochlea at forces above 30 millinewtons (mN). Likewise, a stimulator that delivers a valid milliamp (mA) pulse on an oscilloscope still burns skin if the pad contact area shrinks and pushes current density above 0.50 mA/cm².
- **Why 4 — Why does catching these limits before cadaver and clinical testing matter economically?**
  Temporal bone cadaver insertion studies, biocompatibility tests, and Food and Drug Administration (FDA) Class II 510(k) or Class III Premarket Approval (PMA) submissions cost hundreds of thousands of dollars per design iteration. Discovering scalar translocation or dermal irritation after tooling freeze forces a full lead or patch redesign and delays hospital launch by a year or more.
- **Why 5 — Why does NeuroCochlear Hear pair both checks under a single repeatable gate?**
  The server enforces strict hard-stop validation on both `insertion_peak_force_mn` and `peak_current_ma`, rejects missing, negative, or non-finite inputs with HTTP 400, computes skin current density over a 16 cm² pad, and records an immutable SHA-256 verification receipt for every run.

## 2. Exact limits and pass/hold rules verified by NeuroCochlear Hear

Every request to `POST /api/cochlear/verify` requires a non-empty `device_name` (1 to 80 characters) and positive finite numbers for `insertion_peak_force_mn` (default 18.5 mN) and `peak_current_ma` (default 4.2 mA). The gate returns `auditory_safe = true` only when every cochlear and cranial REN check passes simultaneously:

- **Cochlear insertion peak force (`insertion_peak_force_mn`):** Must be `<= 30.0 mN`. Values above 30.0 mN trigger `SCALAR_TRANSLOCATION_RISK` and hold the run.
- **Skin-pad pulsed current density (`pulsed_current_density_ma_cm2`):** Computed as `peak_current_ma / 16.0 cm²` and must be `<= 0.50 mA/cm²` (an effective ceiling of 8.0 mA on a 16 cm² pad). Values above 0.50 mA/cm² trigger `DERMAL_IRRITATION_RISK`.
- **Sound processing delay (`cis_processing_latency_ms`):** Fixed prototype baseline of `6.2 ms` against a ceiling of `<= 10.0 ms` (`AUDIO_SYNC_LAG`).
- **Electrode contact overlap (`channel_crosstalk_pct`):** Fixed prototype baseline of `14%` against a ceiling of `<= 25%` (`CURRENT_SPREAD_HIGH`).
- **Subcutaneous microphone signal-to-noise ratio (`subcutaneous_mic_snr_db`):** Fixed prototype baseline of `22 dB` against a floor of `>= 15 dB` (`MIC_SNR_LOW`).
- **Cranial REN adherence and response benchmarks:** Fixed prototype baselines of `86%` nightly use (`>= 70%` floor, `LOW_ADHERENCE`) and `64%` symptom responder rate (`>= 45%` floor, `RESPONDER_BELOW_BENCHMARK`).

## 3. Where current practice fails and what evidence reviewers require

Early acoustic and neuromodulation teams frequently track insertion force logs, sound-processor timing, and patch electrical calculations in disconnected design notes that do not enforce a hard stop when a single parameter drifts over limit. A software pre-check cannot substitute for physical verification. Before clinical use, FDA reviewers and institutional review boards (IRBs) require bench-top force-gauge measurements in human temporal bones, post-insertion micro-CT imaging confirming no scalar translocation, IEC 60601-2-10 electrical safety testing for skin stimulators, and prospective clinical efficacy data.

## Plain Definitions for Every Term Used in This Writeup

- **ADHD (Attention Deficit Hyperactivity Disorder):** A neurological condition involving persistent difficulty with attention, impulse control, or hyperactivity.
- **Basilar membrane:** The thin tissue floor inside the inner ear spiral that supports the sensory cells responsible for hearing.
- **Class II 510(k) / Class III PMA:** FDA clearance and approval pathways for medical devices; Class III Premarket Approval requires clinical evidence of safety and effectiveness for high-risk implants.
- **Cochlear implant:** A surgically implanted electronic hearing device that bypasses damaged inner-ear hair cells and directly stimulates the auditory nerve.
- **Current density (mA/cm²):** The amount of electrical current flowing through each square centimeter of skin contact area.
- **Decibel (dB):** A logarithmic unit measuring the strength of a desired signal relative to background noise.
- **Dermal irritation / erythema:** Redness, heat, or tissue injury on the skin caused by excessive electrical charge or chemical reactions under a pad.
- **eTNS (External Trigeminal Nerve Stimulation):** Mild electrical pulses delivered through a forehead skin pad to stimulate branches of the trigeminal nerve.
- **FDA (Food and Drug Administration):** The United States federal agency that regulates the safety and effectiveness of medical devices.
- **IEC 60601-2-10:** The international safety standard governing nerve and muscle electrical stimulators.
- **IRB (Institutional Review Board):** An independent ethics committee that reviews and approves human clinical studies before they begin.
- **Millinewton (mN):** One thousandth of a newton, a unit of mechanical push force used to measure delicate surgical insertion loads.
- **Micro-CT:** High-resolution X-ray tomography used to image tiny internal structures such as the inner ear after electrode insertion.
- **REN (Remote Electrical Neuromodulation):** Wearable skin-pad nerve stimulation used to trigger pain-blocking pathways for migraine relief.
- **Scala tympani:** The lower fluid-filled tunnel inside the spiral cochlea where a cochlear implant electrode array is placed.
- **Scalar translocation:** Surgical puncture of the inner-ear partition when an implant lead crosses from the scala tympani into the adjacent chamber.
- **SHA-256 receipt:** A 64-character tamper-proof fingerprint computed from a run's inputs and outputs so later edits to the saved record can be detected.
