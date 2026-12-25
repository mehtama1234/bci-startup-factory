# Ceribell (`ceribell`) — Ground-Up Peer Profile & Benchmark

> **Category:** Non-Invasive
> **Modality:** Point-of-Care Rapid ICU EEG System
> **Regulatory Pathway:** Multiple FDA 510(k) Clearances; ClarityPro FDA Breakthrough Device Designation; CMS NTAP Reimbursement Support
> **Current Stage:** Commercial acute-care EEG leader with FDA 510(k)-cleared Clarity and ClarityPro seizure detection across pre-term neonates, pediatrics, and adults plus quantitative EEG (qEEG) trends.
> **Peer Briefing Deck:** `docs/decks/ceribell.html`

## 1. Step-by-step questions analysis of Ceribell's 5-minute ICU seizure headband and hospital adoption model

- **Why 1 — What exact patient problem is Ceribell solving?** Critically ill patients in intensive care units (ICUs), neonatal intensive care units (NICUs), and emergency departments frequently suffer silent nonconvulsive seizures or electrographic status epilepticus (ESE) with no visible body shaking. Standard hospital EEG requires a specialist technologist to measure the head and glue 21 wired electrodes, creating multi-hour delays overnight or at community hospitals. Without rapid EEG confirmation, doctors either miss ongoing seizure damage or administer heavy sedatives and intubate patients unnecessarily.
- **Why 2 — Why did Ceribell choose an 8-channel circumferential headband instead of a full 21-electrode clinical cap?** Conventional 10-20 EEG caps must part hair across the top of the scalp and maintain low skin-electrode impedance across 21 sites, a task that takes 30 to 45 minutes of trained technologist labor. Ceribell places 10 electrodes (forming 8 bipolar channels) in a single-use circumferential headband around the hairline where hair is thinner and contact gel dispenses cleanly with a twist. That mechanical tradeoff lets any bedside nurse start recording in roughly 5 minutes while still covering the lateral frontal, temporal, and occipital regions where most generalized and acute ICU seizures appear.
- **Why 3 — Why is bedside AI triage necessary even after the headband simplifies physical setup?** Recording raw brain waves in 5 minutes still fails to help an emergency physician at 2:00 a.m. if an on-call neurologist takes hours to read the trace. Ceribell pairs its handheld recorder with FDA 510(k)-cleared Clarity and ClarityPro software that computes real-time seizure burden alerts at the bedside and converts complex waveforms into quantitative EEG (qEEG) trends while simultaneously streaming full traces to a remote neurologist over the hospital network.
- **Why 4 — Why did Ceribell win rapid hospital adoption where many non-invasive EEG startups stall?** Consumer EEG companies sell into crowded wellness markets with no insurance billing, whereas Ceribell anchored its commercial model on acute-care hospital economics. By clearing Class II FDA 510(k) pathways across adults, pediatrics, and pre-term neonates, earning CMS New Technology Add-on Payment (NTAP) support, and proving faster treatment accuracy in the DECIDE trial (`NCT03534258`), Ceribell gave Hospital Value Analysis Committees measurable justification tied to avoided ambulance transfers, fewer unnecessary intubations, and shorter ICU stays.
- **Why 5 — What physical and clinical boundaries remain for rapid point-of-care ICU EEG?** A circumferential 8-channel montage has lower spatial coverage over the top midline (vertex) of the brain than a 21-electrode conventional EEG, meaning subtle focal midline discharges can still require full follow-up EEG once a technologist arrives. In addition, ICU beds sit surrounded by ventilators, infusion pumps, and muscle-shivering artifacts that continuously test electrode contact stability and automated false-alarm rejection.

## 2. Clinical evidence, regulatory track, and open engineering questions for Ceribell

- **DECIDE Multi-Center ICU Utility Trial (`NCT03534258`):** Sponsored by Ceribell, this prospective multi-center ICU study evaluated critically ill and emergency patients suspected of silent nonconvulsive seizures. Use of the rapid-response headband cut median time-to-EEG from hours to roughly 5 minutes and improved physician diagnostic sensitivity and anti-seizure treatment accuracy compared with standard clinical assessment alone.
- **Regulatory clearances and commercial traction:** Ceribell holds multiple FDA 510(k) clearances covering its bedside EEG recorder, single-use headband, quantitative EEG (qEEG) trend displays, and Clarity/ClarityPro seizure detection algorithms across adults (including electrographic status epilepticus), pediatrics, and pre-term neonates, backed by FDA Breakthrough Device designation for ClarityPro and CMS NTAP hospital payment support.
- **Commercial monetization model:** Ceribell operates a recurring acute-care hospital business combining bedside recorder and cloud software subscriptions with high-volume single-use disposable headbands billed per patient scan, sold through a direct U.S. critical-care sales force.
- **Open engineering questions:** Ongoing technical challenges include reducing artifact-driven false alerts during nursing care and mechanical ventilation, expanding cleared algorithmic detection to broader acute brain states such as delirium or delayed cerebral ischemia, and maintaining sub-5-minute setup reliability across diverse neonatal and adult head geometries.

## Plain Definitions for Every Term Used in This Peer Profile

- **10-20 EEG system:** The standard clinical method for spacing 21 scalp electrodes at fixed percentage intervals across the head to map whole-brain electrical activity.
- **Artifact:** Non-brain electrical noise in an EEG recording caused by jaw clenching, shivering, ventilator vibration, or nearby hospital power lines.
- **Bipolar channel:** An EEG measurement channel that records the electrical voltage difference between two adjacent scalp electrodes.
- **Class II:** An FDA moderate-risk medical device category typically cleared through the 510(k) or De Novo pathways rather than full Class III Premarket Approval.
- **CMS:** Centers for Medicare and Medicaid Services — the U.S. federal agency that sets Medicare hospital payment rules and add-on reimbursement policies.
- **EEG:** Electroencephalography — recording electrical brain wave activity through sensors placed on the scalp.
- **ESE:** Electrographic status epilepticus — continuous or nearly continuous electrical seizure activity lasting long enough to risk permanent brain injury, even when the patient shows no physical convulsions.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews safety and performance evidence before medical devices can be sold in the United States.
- **FDA 510(k):** A premarket clearance pathway demonstrating that a new medical device is substantially equivalent in safety and function to an already legally marketed device.
- **FDA Breakthrough Device Designation:** An FDA program that expedites review communication for devices addressing life-threatening or irreversibly debilitating conditions.
- **ICU:** Intensive Care Unit — a specialized hospital department providing continuous monitoring and life support for critically ill adult patients.
- **Impedance:** Electrical resistance at the contact point between an electrode and the skin; high impedance degrades EEG signal clarity and increases noise.
- **Intubation:** Inserting a breathing tube into a patient's airway to connect them to a mechanical ventilator, often required when heavy anti-seizure sedatives suppress natural breathing.
- **Montage:** The specific geometric arrangement and pairing of scalp electrodes used to record EEG channels.
- **NCT:** National Clinical Trial identifier — the unique public registry number assigned to a human study on ClinicalTrials.gov.
- **NICU:** Neonatal Intensive Care Unit — a hospital intensive care unit dedicated to critically ill or premature newborn infants.
- **Nonconvulsive seizure:** A brain seizure detectable on EEG that produces confusion, unresponsiveness, or coma without visible jerking or shaking of the limbs.
- **NTAP:** New Technology Add-on Payment — a temporary extra Medicare hospital payment designed to help hospitals adopt high-value new medical technologies before standard billing rates adjust.
- **qEEG:** Quantitative electroencephalography — mathematical summaries and visual trend graphs of raw EEG wave frequencies and seizure burden over time.
- **Value Analysis Committee:** A hospital committee of physicians, nurses, and finance leaders that approves or rejects new medical devices based on clinical outcomes and total hospital cost.
