# NeuroShield RNS

> **Category:** Hardware Engineering Studio
> **Summary:** Closed-loop cranial responsive neurostimulation (RNS) system designed to detect focal seizure onset and deliver a short interrupting pulse while targeting 3-tesla MRI safety and an 8-to-10-year primary battery.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/neuroshield-rns`

## 1. Step-by-step questions on why drug-resistant focal epilepsy needs closed-loop cranial pulses with 3-tesla MRI safety

- **Why 1 — Why do roughly one in three adults with focal epilepsy still have disabling seizures despite trying multiple antiseizure drugs?** Antiseizure medications flood the entire brain with chemicals that dampen neuron firing globally, which causes severe cognitive and physical side effects before reaching concentrations high enough to stop an abnormal electrical focus deep in one lobe.
- **Why 2 — Why cannot neurosurgeons simply cut out the seizure-generating brain tissue for every drug-resistant patient?** In many patients, seizures originate inside or directly adjacent to cortical areas controlling speech, memory, or limb movement, or from two independent foci, making surgical resection carry an unacceptable risk of permanent neurological disability.
- **Why 3 — Why does responsive stimulation outperform continuous open-loop stimulation for focal cortical seizures?** Delivering electrical pulses only when abnormal electrographic activity begins interrupts seizure propagation before it spreads while sparing surrounding neurons from constant stimulation and cutting average power draw down to single-digit microamps.
- **Why 4 — Why do existing cranial seizure implants still leave a major clinical gap around hospital imaging and battery replacement?** An approved cranial responsive stimulator (the NeuroPace RNS System) received FDA clearance on March 9, 2020 for MR Conditional scanning only in 1.5-tesla MRI scanners, leaving patients excluded from standard 3-tesla hospital scanners that neurosurgeons rely on for high-resolution brain imaging, while high false-alarm rates drain sealed skull batteries early and force repeat skull surgeries.
- **Why 5 — Why does NeuroShield RNS enforce coupled detection latency, sensitivity, false-stimulation, and battery longevity limits in a single hard-stop gate?** A cranial implant only justifies neurosurgery if four physical and algorithmic conditions hold together: seizure detection must fire fast enough to interrupt early ictal onset, sensitivity must catch nearly all true seizures, false alarms must stay low enough to avoid uncomfortable pulses and wasted charge, and total current draw must keep the sealed primary cell running for at least 8 years.

## 2. Exact physical and regulatory limits verified by NeuroShield RNS

`POST /api/physics/evaluate` validates finite numeric inputs (returning HTTP `400` on non-numeric or non-finite payloads) and rejects out-of-domain values (`detection_latency_ms <= 0`, `seizure_sensitivity_pct` outside `[0, 100]`, `false_stim_per_day < 0`, `battery_capacity_mah <= 0`, `quiescent_current_ua <= 0`, or `stim_avg_current_ua < 0`). Valid payloads are verified by `verify_closed_loop_seizure_rns` using studio defaults of `detection_latency_ms = 62.0`, `seizure_sensitivity_pct = 95.4`, `false_stim_per_day = 0.8`, `battery_capacity_mah = 1200.0`, `quiescent_current_ua = 9.5`, and `stim_avg_current_ua = 4.2`.

- **Ictal onset detection latency ceiling:** `detection_latency_ms` must remain at or below `100.0 ms` to interrupt a seizure before it recruits neighboring cortex; slower values trigger `DETECTION_TOO_SLOW`.
- **Clinical seizure capture floor:** `seizure_sensitivity_pct` must remain at or above `92.0%`; lower detection rates trigger `SENSITIVITY_LOW`.
- **False-positive stimulation cap:** `false_stim_per_day` must remain at or below `2.0` pulses per day to protect patient comfort and prevent battery drain; higher rates trigger `FALSE_STIM_EXCESSIVE`.
- **Primary-cell battery longevity floor:** Total average current draw is `total_ua = max(1.0, quiescent_current_ua + stim_avg_current_ua)` (`13.7 uA` at defaults), and projected lifespan is `((battery_capacity_mah * 1000.0) / total_ua) / (24.0 * 365.25)` (`9.99 years` at defaults). Lifespan must reach at least `8.0 years` to avoid premature cranial explant surgery; shorter values trigger `BATTERY_LIFE_SHORT`.
- **Hard-stop governance and Class III regulatory standards:** Any violation sets verdict `RESPONSIVE_RNS_SAFETY_BLOCK`, trips `bci-physics-fail-closed`, enqueues a high-severity review item in `HitlQueue`, and appends a SHA-256 record to `AuditLedger`. The regulatory plan targets `Class III (21 CFR 812 IDE / PMA)` alongside `ASTM F2182` (3-tesla MRI radiofrequency lead-tip heating at or below `2.0 °C`), `ASTM F2052` (magnetic deflection at or below `45 deg`), and `IEC 62304 Class C`, with `CBraMod` configured as the planned neural decoder architecture.

## 3. Where current research stands and what still blocks clinical adoption

Closed-loop responsive neurostimulation is clinically proven in adults with drug-resistant focal epilepsy, where multi-year follow-up of implanted cranial systems shows sustained median seizure reductions after an initial listening-only period used to calibrate patient-specific detectors. NeuroShield RNS itself is an untested concept: no titanium skull housing, porous graphene cortical strip, depth lead, or implantable battery has been fabricated, and no animal or human testing has occurred. The primary barriers before any first-in-human study are validating the seizure detector on real intracranial recordings to measure true false-alarm rates, passing physical `ASTM F2182` radiofrequency heating tests in a 3-tesla MRI phantom rather than relying on simplified estimates, and proving multi-year hermetic seal reliability and chronic electrode impedance stability in vivo.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 812 IDE / PMA:** United States Food and Drug Administration (FDA) regulations governing an Investigational Device Exemption (IDE) needed to run human clinical trials and Premarket Approval (PMA) required to sell a high-risk Class III implant.
- **ASTM F2052:** A laboratory test standard that measures the pulling force and deflection angle on a metal medical implant inside a magnetic resonance imaging (MRI) scanner, capped at 45 degrees.
- **ASTM F2182:** A laboratory test standard that measures radiofrequency-induced heating at the tip of an implanted wire or lead inside an MRI scanner, with a safety cap of 2.0 degrees Celsius.
- **AuditLedger:** A tamper-evident logbook that links each engineering check with a SHA-256 tamper-proof hash so later edits cannot go undetected.
- **CBraMod:** A neural foundation model architecture trained on brainwave recordings, referenced in this studio as the candidate seizure-detection model.
- **Closed-loop responsive neurostimulation (RNS):** An implanted system that continuously monitors brain electrical signals and delivers a brief electrical pulse only when it detects the start of a seizure.
- **Focal epilepsy:** A form of epilepsy in which seizures originate in one localized region of one brain hemisphere rather than starting simultaneously across the whole brain.
- **HitlQueue:** A human-in-the-loop review queue that holds any blocked safety check until a qualified engineer or clinician inspects and signs off on it.
- **Ictal onset:** The earliest electrographic moment when abnormal rhythmic neuron firing begins to organize into a seizure.
- **IEC 62304 Class C:** The strictest international safety classification for medical device software, applied when a software failure could cause death or serious injury.
- **MR Conditional:** A regulatory label stating that an implanted device has been demonstrated safe inside an MRI scanner only under specific magnetic field strength and scan energy limits.
- **Quiescent current:** The continuous baseline electrical current (measured in microamps, `uA`) drawn by an implant's sensing and computing circuits while listening between stimulation pulses.
- **Resection:** Surgical removal of a targeted section of brain tissue.
- **Tesla (T):** The standard unit of magnetic field strength used to classify MRI scanners; 3-tesla hospital scanners produce higher-resolution brain images than 1.5-tesla scanners but induce stronger radiofrequency heating in metal leads.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
