# NeuroDecoder Cloud

> **Summary:** A brain-decoder verification tool that tests worst-case response delays at the 95th percentile alongside cursor accuracy, speech word errors, overnight learning stability, and new-user setup.

## 1. A brain decoder with a fast 18-millisecond average still feels broken to paralyzed users whenever the slowest 5% of delays cross 40 milliseconds

- **Why 1 — Why do brain decoders with impressive average speeds still feel clunky and frustrating to paralyzed patients?** A movement or speech decoder turns live brain signals into cursor motion or spoken words. Even if the average response delay is 18 ms, occasional slow hiccups past 40 ms break the user's real-time hand-eye or speech feedback, causing the cursor to overshoot targets and spoken rhythms to stumble.
- **Why 2 — Why do average test scores hide this problem during offline lab work?** Taking a simple average washes out the slowest 5% of trials. Single-day offline tests also miss gradual day-to-day signal shifts caused by microscopic wire movement or scar tissue forming around implanted contacts.
- **Why 3 — Why can overnight software retraining accidentally ruin skills the patient already mastered?** When engineers retrain a decoder overnight to follow signal drift, unrestricted updates can boost today's score while quietly erasing accuracy on older cursor motions or speech sounds that the patient did not practice that day.
- **Why 4 — Why do FDA regulators block automatic software updates on implanted brain decoders?** Under FDA guidance for pre-approved software update plans (PCCPs), a company cannot push new decoder weights to patients unless it proves ahead of time that every update stays inside strict limits on delay, accuracy, memory of older skills, and how far model weights can shift.
- **Why 5 — Why does NeuroDecoder Cloud gate releases on slowest-5% delay plus cursor, speech, overnight-learning, and new-user checks?** Sorting every trial to measure the 95th-percentile delay—while pairing it with target hit rate, word error rate, and overnight stability rules—catches rare slowdowns and hidden skill loss before an update reaches patients.

## 2. Four delay, accuracy, and overnight-update limits decide whether a brain decoder is safe to release to patients

- **Slowest-5% response delay ceiling:** The 95th-percentile delay across all logged trials must stay at or below 40.0 ms so real-time control never stutters.
- **Cursor target hit rate floor:** At least 85.0% of logged movement trials must hit the intended target, and missing hit records automatically fail rather than guessing a passing score.
- **Word error rate ceilings:** Uploaded trial logs must average 20.0% word error rate or lower, while the companion speech-sound gate requires 15.0% word error rate or lower alongside a 72-words-per-minute speaking pace and 110.0 ms streaming audio delay.
- **Overnight update and new-user transfer benchmarks:** Companion benchmark checks track neural signal clarity (default 14.5 dB), day-to-day signal drift (12.0%), fast on-device delay (18.0 ms), safe abstention when uncertain, accuracy before and after overnight adaptation (91.5% to 93.2%), retention of earlier skills (90.4%), how far updated weights shift from the prior version (0.08), day-zero new-user accuracy (78.4%), and 5-minute calibration accuracy (91.6%).

## 3. Speech and cursor decoders work in research clinics today, yet FDA rules still block unverified overnight software updates

Paralyzed volunteers in research clinics already type messages and speak through brain decoders at conversational speeds, yet many lab teams still judge algorithms on cherry-picked offline sessions using average accuracy alone. NeuroDecoder Cloud's upload check mixes real uploaded trial logs with fixed simulator baselines for overnight learning and new-user transfer, and warns explicitly if any optional columns are missing; a passing report is an engineering pre-check rather than clinical proof. Before approving adaptive updates under an FDA IDE or PCCP, regulators require locked clinical study plans, multi-day live human trials, medical software verification under IEC 62304, and independent proof that every automatic update stays inside safe bounds.

## Plain Definitions for Every Term Used in This Writeup

- **AI (Artificial Intelligence):** Software models that learn to translate patterns in brain signals into cursor motion or spoken words.
- **BCI (Brain-Computer Interface):** A medical system that reads brain signals and turns them into commands for computers or speech synthesizers.
- **bps (bits per second):** A measure of how much usable information a patient sends through a brain decoder every second.
- **CSV (Comma-Separated Values):** A simple plain-text table format used to store trial-by-trial timing and accuracy logs.
- **dB (decibel):** A standard unit measuring how clearly brain signals stand out above background electrical noise.
- **FDA (Food and Drug Administration):** The United States agency that reviews safety and patient evidence for medical devices and adaptive medical software.
- **IDE (Investigational Device Exemption):** Formal FDA permission allowing an unapproved medical device to be tested in a clinical study with human patients.
- **IEC 62304:** The international quality and testing standard for medical device software.
- **ms (millisecond):** One thousandth of a second, used to measure how fast a brain decoder responds.
- **PCCP (Predetermined Change Control Plan):** An FDA framework spelling out in advance how an AI medical device is allowed to update itself safely after approval.
- **WER (Word Error Rate):** The percentage of decoded words that are wrong, missing, or extra compared to what the person tried to say.
