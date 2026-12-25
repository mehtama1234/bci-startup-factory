# SignalQC Cloud

> **Summary:** Inspects uploaded scalp brain-wave recordings channel by channel for flat sensors, overloaded amplifiers, and wall-power hum so technicians can fix bad contacts before the patient leaves the chair.

## 1. Multi-hospital brain studies lose up to 30% of recordings because loose sensors and wall-power hum go unnoticed until weeks later

- **Why 1 — Why do multi-hospital EEG studies throw out 15% to 30% of collected brain recordings during central review?** Loose scalp contacts, dried gel, clipped amplifiers, or ungrounded power cables quietly ruin individual channels during the clinic visit. Because files are not audited until weeks later at a central lab, the damage is discovered long after the patient has gone home.
- **Why 2 — Why do clinic technicians miss bad channels while the patient is still sitting in the chair?** Scrolling through 16 to 64 live brain-wave lines under tight clinic schedules makes it easy to miss a single flat sensor, brief amplifier overload, or strong wall-power hum hidden underneath normal slow drift.
- **Why 3 — Why is catching bad recordings weeks later so costly for drug trials and brain-interface studies?** Calling a patient back for a repeat clinic visit costs over $1,000 per session, breaks pre-drug baseline timing, and shrinks the statistical reliability of mid- and late-stage clinical trials.
- **Why 4 — Why do standard hospital recording exports alone fail to guarantee usable study data?** Standard brain-recording files can be saved with cut-off headers or uncalibrated channels, and multi-hospital studies also struggle with day-to-day signal drift and hardware differences across clinics.
- **Why 5 — Why does scoring every channel within seconds at the clinic chair save entire trial visits?** Checking signal flatness, amplifier overload, and wall-power hum immediately upon upload tells the technician exactly which scalp sensors to re-seat before the patient walks out the door.

## 2. Four chair-side signal limits and two study-level quality bars separate clean brain recordings from unusable visits

SignalQC Cloud checks uploaded brain-wave tables and standard hospital recording files against concrete electrical limits, alongside simulated cross-day drift and drug-trial consistency checks:

- **Chair-side channel quality limits:**
  - **Flatline sensor rule:** Any channel whose average electrical fluctuation drops below 0.05 microvolts—or contains no readable numbers—is flagged as flat.
  - **Amplifier overload rule:** Any channel whose peak swing climbs above 5,000 microvolts is flagged as overloaded.
  - **Wall-power hum rule:** In standard hospital recording files, 50-hertz (Europe and Asia) or 60-hertz (North America) wall-power interference exceeding 45% of a channel's total signal variance fails the channel (checked whenever sampling speed exceeds 100 samples per second for 50-hertz power or 120 samples per second for 60-hertz power).
  - **Session pass floor:** At least 85.0% of all channels must pass for the recording to clear.
- **Cross-day drift and drug-trial consistency limits (modeled with fixed defaults during upload):**
  - **Daily signal retuning:** After geometric alignment, accuracy must stay at or above 85.0%, daily retuning time at or below 3.0 minutes, dropped channels at or below 20.0%, and contact-resistance creep at or below 100.0%.
  - **Drug-trial biomarker readiness:** Repeat-test reliability must reach at least 0.80, hospital-to-hospital scatter must stay at or below 8.0%, blinded central-reader usable recording yield must reach at least 95.0%, patient-selection effect lift must reach at least 1.5 times, and federal electronic-record audit trails must be active.

## 3. Site-by-site lab scripts still leave gaps that only full-recording specialist review can close

Many research clinics rely on informal local scripts that vary from hospital to hospital and leave no clear record of why a session passed or failed. In this prototype, SignalQC Cloud inspects only the first 4 data blocks of a standard hospital recording file, assumes stored units are in microvolts, and evaluates the cross-day drift and drug-trial biomarker panels using fixed stand-in numbers rather than the uploaded recording itself.

Before relying on brain-wave markers in regulated drug trials, sponsors and the FDA still require full-recording artifact review by a trained brain-signal specialist, validated federal electronic-record audit trails, prospective multi-hospital calibration studies, and formal FDA biomarker qualification.

## Plain Definitions for Every Term Used in This Writeup

- **EEG:** Electroencephalography, recording faint electrical brain waves through sensors placed on the outside of the scalp.
- **FDA:** U.S. Food and Drug Administration, the federal agency that reviews safety, electronic trial records, and clinical biomarkers in the United States.
- **Microvolt:** One millionth of a volt, the tiny electrical unit used to measure brain waves on the scalp.
- **QC:** Quality control, checking recordings for broken sensors, amplifier overload, or wall-power noise before using them in a study.
