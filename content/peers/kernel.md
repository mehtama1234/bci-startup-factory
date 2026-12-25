# Kernel

> **Summary:** Kernel shrunk room-sized picosecond laser brain scanners into a 52-module wearable helmet that tracks blood oxygen and brain waves during 30-minute clinic visits for brain-drug trials.

## 1. Timing individual laser photons to the trillionth of a second lets a wearable helmet separate deep brain blood flow from scalp pulse

- **Why 1 — What exact research problem is Kernel trying to solve?** Drug trials for depression, memory loss, and other CNS disorders still rely heavily on patient questionnaires and clinician interviews that swing widely from visit to visit. Hospital fMRI scanners give objective brain blood-oxygen maps, but a $3 million MRI suite cannot sit inside ordinary outpatient trial clinics or scan patients over and over across hundreds of study visits without huge cost and scheduling delays.
- **Why 2 — Why does Kernel use time-domain laser imaging (TD-fNIRS) instead of ordinary steady near-infrared light?** Ordinary steady optical sensors shine continuous light onto the scalp and measure how much bounces back. Because hair, skin, and bone scatter light heavily, most returning light only passes through shallow scalp blood vessels, mixing skin pulse noise into brain readings. TD-fNIRS fires trillionth-of-a-second laser pulses and times each returning particle of light individually: early arrivals only passed through the scalp, while late arrivals traveled deeper into the outer brain layer, letting the helmet separate true brain blood oxygen from scalp flow.
- **Why 3 — Why was shrinking TD-fNIRS into a wearable helmet so hard to engineer?** For decades, time-domain optical brain scanners filled an entire lab table with heavy lasers, thick fiber-optic cables, and costly photon counters. Kernel had to build custom single-photon silicon light detectors (SPAD) and miniature pulsed laser drivers packed inside 52 modular headset pods that stay comfortable on the head while keeping steady light contact across different hair thicknesses, hair colors, and skin tones.
- **Why 4 — Why does Kernel sell to brain-drug trial sponsors and universities instead of chasing immediate hospital diagnosis?** Earning FDA 510(k) clearance or De Novo authorization for bedside hospital diagnosis takes years of clinical outcome trials and slow hospital purchasing reviews. By leasing Flow2 headsets, supplying trained clinic operators, and selling quantitative brain-measure reports B2B to pharmaceutical trial sponsors and universities, Kernel generates paid multi-site human deployments today without waiting for hospital insurance reimbursement.
- **Why 5 — Why do wearable optical brain measurements still face limits before becoming standard drug-approval endpoints?** Near-infrared light physically reaches only the outer brain layers—roughly 1.5 to 2.5 centimeters beneath the scalp—and cannot directly see deep emotion or memory hubs. In addition, drug regulators require repeatable multi-site results, tight cross-clinic calibration, and solid proof that blood-oxygen shifts predict real long-term symptom improvement before accepting wearable optical scans as primary drug-approval proof.

## 2. Published depression and dementia studies prove clinic repeatability, yet wearable optical scans cannot reach deep brain centers

- **Peer-reviewed hardware validation:** Ban et al. (2022, *Journal of Biomedical Optics*, PMID: 35043610) published the design and testing of the 52-module Kernel Flow TD-fNIRS system, confirming repeatable visit-to-visit brain measurements outside a dark optical lab.
- **Published clinical studies and open data:** Kernel's Flow and Flow2 headsets (which combine TD-fNIRS with dry EEG) have been used in published peer-reviewed studies, including a ketamine brain blood-flow study (*Scientific Reports*, 2023) and a mild cognitive impairment (MCI) classification study (*npj Dementia*, 2025) reporting an AUC score of 0.92. Kernel also runs the multi-site PREDICT study in major depressive disorder (MDD) and shares public brain datasets on OpenNeuro (`ds005927` and `ds006545`).
- **Regulatory boundary:** Kernel Flow2 is sold strictly as non-diagnostic research and clinical-trial hardware. It is not FDA-cleared to diagnose depression, Alzheimer's disease, stroke, or acute brain injury in routine hospital care.
- **Open engineering questions:** Key ongoing challenges include keeping strong, even photon counts through thick, dark, or tightly coiled hair without uncomfortable pressure, cutting the manufacturing cost of custom SPAD detectors and laser modules, and proving that combined optical and EEG patterns hold up reliably across diverse patient groups and drug classes.

## Plain Definitions for Every Term Used in This Peer Profile

- **AUC:** Area under the curve — a score from 0.50 (random guessing) to 1.00 (perfect separation) showing how well a test tells two patient groups apart.
- **B2B:** Business-to-business — leasing hardware and analytics services directly to pharmaceutical companies and universities rather than individual consumers.
- **CNS:** Central nervous system — the brain and spinal cord.
- **De Novo:** A U.S. FDA clearance pathway for new low-to-moderate-risk medical devices that have no already cleared device to compare against.
- **EEG:** Electroencephalography — recording electrical brain-wave activity using sensors placed on the outside of the scalp.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews safety and clinical evidence before medical devices can be sold in the United States.
- **FDA 510(k):** A U.S. clearance process showing that a moderate-risk medical device is just as safe and effective as an already cleared device.
- **fMRI:** Functional magnetic resonance imaging — a large hospital scanner using strong magnets to map blood-oxygen changes throughout the brain.
- **MCI:** Mild cognitive impairment — an early stage of memory or thinking decline sitting between normal aging and dementia.
- **MDD:** Major depressive disorder — clinical depression marked by lasting low mood and loss of interest that disrupts everyday life.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves to take detailed pictures inside the body.
- **PMID:** PubMed Identifier — the unique public reference number assigned to a peer-reviewed biomedical paper in the U.S. National Library of Medicine database.
- **SPAD:** Single-photon avalanche diode — an ultra-sensitive silicon light detector capable of timing individual arriving light particles to the trillionth of a second.
- **TD-fNIRS:** Time-domain functional near-infrared spectroscopy — an optical brain-imaging method that fires trillionth-of-a-second near-infrared laser pulses and times returning light to separate brain blood oxygen from shallow scalp flow.
