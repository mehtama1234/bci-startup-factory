# NeuroStim Closed-Loop

> **Category:** Clinical & Operations Software
> **Summary:** Pre-clinical closed-loop neuromodulation design gate checking biomarker accuracy, daily charge caps, pain-reduction floors, and pediatric skull-growth margins across mood DBS, chronic pain, and child epilepsy RNS.
> **Primary API Endpoint:** `POST /api/stim/audit`
> **Live Path:** `/p/neurostim-closedloop/`

## 1. Step-by-step questions: adaptive brain stimulators fail clinical translation when biomarker drift, overstimulation, and child anatomy are checked too late

- **Why 1:** Open-loop brain stimulators deliver constant electrical pulses regardless of a patient's symptoms, which drains implant batteries quickly, causes side effects during calm periods, and loses effectiveness as brain circuits adapt.
- **Why 2:** Switching to closed-loop stimulation solves continuous pulsing only if the onboard biomarker detector is accurate; a noisy mood detector fires false pulses that can trigger insomnia or hypomania, while an insensitive pain detector misses breakthrough pain episodes.
- **Why 3:** Psychiatric, chronic pain, and pediatric epilepsy teams face completely different failure modes: mood implants require daily charge limits and nighttime sleep lockouts, pain implants must reduce opioid reliance without uncomfortable tingling, and child epilepsy implants must fit thin developing skulls without tethering leads as the child grows.
- **Why 4:** Hardware engineers designing a single adaptive pulse generator often test one indication's electrical limits while leaving safety interlocks—such as circadian lockouts, hypomania watchdogs, or pediatric consent boards—to late-stage clinical protocol drafts.
- **Why 5:** Putting all three closed-loop therapy profiles behind one hard-stop audit forces design teams to check biomarker reliability, charge delivery, symptom responder floors, and anatomical margins before entering animal studies or FDA pre-submission meetings.

## 2. Exact limits and pass/hold rules verified by NeuroStim Closed-Loop

Calling `POST /api/stim/audit` validates all numeric inputs hard-stop (rejecting non-finite values, strings, or out-of-range numbers) and evaluates three therapy modules. The combined `therapy_safe` gate passes only when all three pass, and each run stores a SHA-256 receipt. In the web interface, a user edits one therapy at a time while the other two run on server defaults.

- **Psychiatric adaptive deep brain stimulation (`verify_psych_biomarker_dbs`):**
  - User-editable limits: personalized mood biomarker area under the curve (`biomarker_auc`, range `0.0` to `1.0`, default `0.87`) must be `>= 0.80`; cumulative daily electrical charge (`daily_charge_budget_mc`, range `0.0` to `100.0`, default `8.4`) must be `<= 15.0 mC/day`.
  - Fixed prototype guardrails: false-positive stimulation rate `<= 1.0` per hour (fixed at `0.35/hr`), circadian nighttime sleep lockout enabled (`True`), and independent hypomania/agitation clinician-alert watchdog active (`True`).
- **Chronic neuropathic pain closed-loop stimulator (`verify_pain_biomarker_bci`):**
  - User-editable limits: neural pain biomarker `pain_biomarker_auc` (range `0.0` to `1.0`, default `0.88`) must be `>= 0.82`; expected Numeric Rating Scale pain reduction (`nrs_pain_reduction_pct`, range `0.0` to `100.0`, default `46.0%`) must be `>= 30.0%`.
  - Fixed prototype guardrails: missed breakthrough pain rate `<= 10.0%` (fixed at `5.5%`), morphine milligram equivalent opioid reduction `>= 25.0%` (fixed at `38.0%`), and paresthesia-free sub-perception waveform verified (`True`).
- **Pediatric refractory epilepsy responsive neurostimulation (`verify_pediatric_rns_growth`):**
  - User-editable inputs: `patient_age_years` (integer `1` to `17`, default `9`, logged for context without a hard threshold) and `skull_thickness_mm` (range `0.5` to `15.0`, default `5.2 mm`), which must be `>= 4.0 mm` to seat a cranial ferrule safely.
  - Fixed prototype guardrails: lead strain-relief growth slack `>= 15.0 mm` (fixed at `22.0 mm`), seizure-onset detection latency `<= 1.5 s` (fixed at `0.85 s`), median seizure reduction `>= 50.0%` (fixed at `64.0%`), and FDA 21 CFR 50 Subpart D pediatric assent plus pediatric data safety monitoring board oversight active (`True`).

## 3. Where current practice fails and what evidence reviewers require

Stimulator startups routinely report offline classifier scores from short clinic recordings without proving that the biomarker stays above `0.80` AUC during everyday activities or that false triggers stay under one per hour. Pediatric programs also face delays when adult cranial hardware is proposed for children whose skull bone is thinner than `4.0 mm` without a chest-mounted alternative or documented lead growth slack.

This software prototype compares typed numbers against draft engineering limits and fixed sample values; it is not cleared by the FDA and never guides patient care. Before human trials, reviewers require institutional review board approval, prospective psychiatric or pain clinical trial protocols with independent safety monitoring boards, FDA Investigational Device Exemption (IDE) or Humanitarian Device Exemption (HDE) review, and documented Subpart D pediatric assent procedures for any study enrolling minors.

## Plain Definitions for Every Term Used in This Writeup

- **AUC (Area Under the Curve):** A `0` to `1` score measuring how reliably a detector separates true symptom states from normal background brain activity; `0.5` equals random guessing and `1.0` is perfect separation.
- **Biomarker:** A measurable electrical brain signal pattern that rises or falls reliably with a specific symptom, such as severe low mood, pain, or seizure onset.
- **Circadian sleep lockout:** A programmed nighttime schedule that pauses automatic stimulation during sleep hours to prevent insomnia or mood elevation.
- **Closed-loop stimulation:** A brain implant that continuously reads neural signals and delivers electrical pulses only when a symptom pattern is detected.
- **Cranial ferrule:** A recessed metal tray fitted into a cutout in the skull bone to hold a flush-mounted brain implant.
- **DBS (Deep Brain Stimulation):** Electrical pulses delivered through thin insulated leads placed into deep brain structures.
- **DSMB (Data Safety Monitoring Board):** An independent group of physicians and statisticians that reviews safety data during a clinical trial and can pause the study if harm appears.
- **FDA 21 CFR 50 Subpart D:** Federal regulations governing additional ethical protections, parental permission, and child assent required when clinical studies enroll children.
- **HDE (Humanitarian Device Exemption):** An FDA approval pathway for medical devices targeting rare conditions affecting small patient populations.
- **Hypomania:** A state of abnormally elevated mood, agitation, or reduced need for sleep that can be triggered by excessive psychiatric brain stimulation.
- **IDE (Investigational Device Exemption):** FDA permission to test an unapproved medical device in a supervised human clinical trial.
- **mC (Millicoulomb):** A unit of total electrical charge delivered to brain tissue over a full day of pulses.
- **Morphine milligram equivalent (MME):** A standardized unit used to compare daily doses across different opioid pain medications.
- **NRS (Numeric Rating Scale):** A standard `0` to `10` clinical pain rating scale used to track symptom reduction.
- **Paresthesia-free sub-perception mode:** A stimulation setting that relieves pain below the level where the patient feels tingling or buzzing.
- **RNS (Responsive Neurostimulation):** A skull-mounted closed-loop implant that detects abnormal seizure activity and delivers brief pulses to stop it.
- **SHA-256 receipt:** A 64-character digital fingerprint computed from a check's inputs and results to confirm the record has not been altered.
