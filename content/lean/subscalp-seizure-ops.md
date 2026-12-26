# SubScalp Seizure Ops — Lean Startup Guide: Problems, Solutions & Honest Q&A

> **Core Bet:** Epilepsy clinics will only adopt under-the-skin seizure monitors if software proves each patient's stream stays accurate, quiet on false alerts, long-lasting, and fast enough for a doctor to review in under fifteen minutes a month.

## 1. Four everyday clinic failures that turn long-term seizure trackers into unused drawers of data

- **Problem 1 — Missing real seizures hides dangerous nights:** When a home sensor catches fewer than 85% of true seizures, doctors cannot trust a quiet report and still worry about sudden night events.
- **Solution 1 — Clear detection floor before clinic rollout:** SubScalp Seizure Ops requires every device check to show at least an 85% true seizure capture rate before a clinic clears it for routine patient tracking.

- **Problem 2 — Daily false alarms burn out epilepsy nurses:** Chewing, tooth brushing, and pillow movement look noisy on two-channel scalp wires, flooding clinic inboxes with dozens of fake alerts every week.
- **Solution 2 — Hard cap of one false alert per day:** The software flags any tuning profile that crosses 1.0 false alert per day so engineering teams tighten noise filters before handing the unit to doctors.

- **Problem 3 — Short battery life interrupts drug trials:** Replacing an under-the-skin unit after eight or ten months cuts right through the middle of a medication adjustment and adds cost and discomfort.
- **Solution 3 — Eighteen-month minimum service life check:** Every hardware release is checked against an 18-month minimum operating life so clinics know one placement will span a full care cycle.

- **Problem 4 — Raw brain traces take too long for doctors to read:** Neurologists only get reimbursed for short monthly review blocks; spending forty minutes per patient makes remote monitoring lose money for the clinic.
- **Solution 4 — Fifteen-minute monthly review budget:** The tool checks that summarized clips and event counts keep total monthly neurologist review at or under 15 minutes per patient.

## 2. Six blunt questions a hospital buyer will ask before paying for seizure monitoring software

- **Q1 — Why would a hospital pay for this instead of just using the hardware maker's built-in portal?**
  Hospitals often run pilots with more than one monitoring device and need one neutral quality gate that checks alert noise, battery longevity, and doctor review minutes across every unit before expanding a program.

- **Q2 — Can a two-channel under-the-skin wire really catch seizures deep in the brain?**
  No. Under-the-skin wires read best when placed near the side of the head where a patient's known seizures start. Deep or very brief focal seizures can still hide from a thin scalp strip, so doctors must pick the right patients first.

- **Q3 — How do clinics get paid for the fifteen minutes a doctor spends reviewing data each month?**
  In the United States, remote physiologic monitoring and long-term EEG review billing rules require clear documentation of active recording days and timed physician review. Keeping review time under 15 minutes helps clinics stay within practical staffing limits.

- **Q4 — What happens if the patient forgets to wear the tiny external power puck?**
  Many under-the-skin strips rely on a small magnetic disk clipped behind the ear to power the wire and store data. If the patient leaves it on the nightstand, recording stops until they put it back on, which is why real-world wear comfort matters as much as battery chemistry.

- **Q5 — Is SubScalp Seizure Ops cleared by the FDA to diagnose epilepsy?**
  No. It is an early verification tool for device teams and clinic pilots, not a cleared diagnostic medical device. Real patient decisions still require a licensed neurologist and cleared clinical hardware.

- **Q6 — What is the biggest risk that could stall this business?**
  If hardware makers solve false-alert filtering inside their own portals and bundle free review dashboards with every strip, clinics may not want to pay for a separate verification layer.
