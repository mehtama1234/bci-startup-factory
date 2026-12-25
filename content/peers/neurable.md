# Neurable (neurable) — Ground-Up Peer Profile & Benchmark

> **Category:** noninvasive | **Modality:** Consumer Wearable Dry-EEG Headphones
> **Regulatory Pathway:** Consumer Wellness Electronics (Non-Medical FCC/CE Hardware)
> **Current Stage:** Commercial consumer EEG headphone vendor; transitioned from Master & Dynamic MW75 Neuro ($699/$499) to in-house Neurable One ($499).
> **Peer Briefing Deck:** `docs/decks/neurable.html`

## 1. Step-by-step questions analysis of Neurable's dry-EEG headphone architecture and wearable signal limits

- **Why 1 — What everyday problem is Neurable solving, and why do clinical EEG caps fail there?** Knowledge workers experience cognitive fatigue, distraction, and burnout across long workdays, yet hospital-grade EEG caps require conductive wet gel, thirty-minute setup times, and exposed wires that nobody will wear in an office. Neurable embeds dry EEG sensors directly inside over-ear noise-canceling headphones so users can track attention and receive break prompts during normal desk work without changing their daily routine.
- **Why 2 — Why did Neurable place dry electrodes inside headphone ear-pads rather than across the top of the scalp?** Placing dry fabric electrodes around the ears removes hair interference, eliminates sticky gel cleanup, and hides the sensors inside a consumer form factor people already buy. That physical choice trades spatial resolution and signal bandwidth (scored 32 out of 100 in our atlas) for low invasiveness (4 out of 100) and fast daily wearability.
- **Why 3 — Why is extracting clean brain waves from moving headphone users physically hard?** Without conductive gel, dry electrodes resting on skin around the ears have high electrical contact resistance, making the microvolt brain signal vulnerable to much larger electrical artifacts. Jaw clenching, chewing, neck tension, eye blinks, and ear-pad fabric shifting during head movement generate muscle and motion signals that can overpower cortical rhythms unless filtered aggressively in firmware and companion software.
- **Why 4 — Why did Neurable stay on the non-medical FCC and CE electronics path instead of pursuing FDA clearance?** Selling as consumer wellness hardware lets Neurable ship directly to buyers at $499 (moving from the co-branded Master & Dynamic MW75 Neuro launched at $699 to its in-house Neurable One at $499) without multi-year clinical trials or hospital purchasing committees. However, staying outside FDA review prohibits medical diagnostic or treatment claims and excludes health-insurance reimbursement, keeping revenue tied to consumer electronics margins, companion app retention, and enterprise or defense human-performance SDK partnerships.
- **Why 5 — Why does Neurable's market position inform how neurotech teams choose between consumer wellness and regulated clinical EEG?** Neurable operates in a crowded non-clinical EEG hardware segment alongside Emotiv and OpenBCI where companies compete on consumer audio pricing, industrial design, and battery life rather than hospital outcomes. Benchmarking Neurable shows that consumer dry-EEG headphones optimize for zero-friction daily wear, whereas regulated point-of-care ICU EEG systems must justify disposable sensor economics through FDA 510(k) seizure-detection accuracy and hospital billing codes.

## 2. Clinical evidence, regulatory track, and open engineering questions for Neurable

- **Verified commercial and hardware stage:** Neurable is a commercial consumer electronics vendor that discontinued the co-branded Master & Dynamic MW75 Neuro ($699 launch, later $499) and transitioned to its in-house Neurable One dry-EEG headphones priced at $499 via direct-to-consumer e-commerce and enterprise or defense SDK channels.
- **Evidence boundary and regulatory status:** Neurable holds non-medical FCC and CE consumer electronics compliance rather than FDA medical-device clearance, and has no registered clinical trials in our ClinicalTrials.gov ledger. Its public technical validation includes a 2021 bioRxiv preprint on focus estimation with its earlier Enten prototype, which carries an explicit non-clinical boundary and does not establish medical diagnostic efficacy.
- **Open engineering and commercial questions:**
  - **Artifact rejection during real office motion:** Sustaining reliable focus-state classification when users talk on video calls, drink coffee, or adjust glasses remains difficult with periauricular dry electrodes.
  - **Long-term ear-pad sensor durability:** Sweat, skin oils, and repeated compression degrade conductive fabric over months of daily wear, requiring replacement pad economics that do not frustrate consumer buyers.
  - **Retention beyond novelty:** Consumer wellness wearables must prove that break coaching and focus scores deliver enough daily utility to keep users wearing the headphones and subscribing after the first 90 days.

## Plain Definitions for Every Term Used in This Peer Profile

- **510(k):** An FDA premarket submission showing that a new medical device is substantially equivalent in safety and performance to an already cleared device.
- **Artifact:** Unwanted electrical noise from muscles, jaw movement, eye blinks, or shifting cables that mixes into a brain-wave recording.
- **CE:** Conformité Européenne — a mandatory conformity mark indicating that an electronic product meets European Union safety, health, and environmental rules.
- **EEG:** Electroencephalography — sensors resting on the outside of the head that measure faint microvolt electrical waves produced by large groups of brain cells.
- **FCC:** Federal Communications Commission — the U.S. agency that certifies consumer wireless and electronic devices for radio-frequency safety and interference limits.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews safety and clinical evidence before a medical device can be marketed for diagnosis or treatment in the United States.
- **ICU:** Intensive Care Unit — a specialized hospital ward providing continuous monitoring and life support for critically ill patients.
- **Impedance:** Electrical resistance at the contact point between skin and a sensor; higher resistance weakens brain-wave pickup and increases background noise.
- **Periauricular:** Located immediately around the outer ear, where headphone ear-pads press against the side of the head.
- **Preprint:** A scientific manuscript posted publicly (such as on bioRxiv) before undergoing formal peer review by an academic journal.
- **SDK:** Software Development Kit — a package of code libraries and tools that lets outside developers build their own applications on top of a hardware device.
