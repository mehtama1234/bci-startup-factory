# Kernel — Peer Company Profile

> **Category:** Non-Invasive (Wearable Optical Brain Imaging)
> **Modality:** Time-Domain Functional Near-Infrared Spectroscopy (TD-fNIRS) plus Electroencephalography (EEG)
> **Regulatory Pathway:** Commercial Research Hardware & Pharma Biomarker Platform (Non-Diagnostic Research / Clinical Trials)
> **Current Stage:** Deploying commercial 52-module Kernel Flow2 TD-fNIRS + EEG headsets across multi-site central nervous system (CNS) trials, including the PREDICT depression study, mild cognitive impairment (MCI) biomarker work (AUC = 0.92), ketamine imaging, and public OpenNeuro datasets (`ds005927`, `ds006545`).
> **Peer Briefing Deck:** `docs/decks/kernel.html`

## 1. Step-by-step questions breakdown of why Kernel miniaturized picosecond laser brain imaging for pharma trials

- **Why 1 — What clinical and research problem is Kernel trying to solve?** Central nervous system (CNS) drug trials for depression, dementia, and psychiatric conditions still depend heavily on subjective patient questionnaires and clinician rating scales that vary widely from visit to visit. Hospital functional magnetic resonance imaging (fMRI) provides objective blood-oxygenation maps, but a $3 million MRI suite cannot be placed inside routine outpatient trial clinics or used repeatedly across hundreds of study visits without extreme cost and scheduling friction.
- **Why 2 — Why does Kernel use time-domain near-infrared spectroscopy (TD-fNIRS) instead of standard continuous-wave optical sensors?** Standard continuous-wave near-infrared sensors shine steady light onto the scalp and measure how much light comes back. Because light scatters heavily through hair, skin, and skull bone, most returning light only passes through shallow scalp blood vessels, contaminating brain readings with pulse and skin-blush noise. TD-fNIRS fires ultra-short picosecond laser pulses and times each returning photon individually: early-arriving photons traveled only through the scalp, while late-arriving photons penetrated deeper into the cerebral cortex, allowing the headset to mathematically separate true brain oxygenation from scalp flow.
- **Why 3 — Why was shrinking TD-fNIRS into a wearable helmet so hard to engineer?** Historically, time-domain optical brain scanners filled an entire laboratory optical bench with bulky benchtop lasers, heavy fiber-optic bundles, and expensive photon-counting electronics. Kernel had to design custom single-photon avalanche diode (SPAD) silicon detector arrays and miniaturized pulsed laser drivers packed into 52 modular headset pods that stay comfortable on the head while maintaining consistent optical coupling across different hair densities, hair colors, and skin tones.
- **Why 4 — Why does Kernel sell to CNS biopharma sponsors and academic labs rather than pursuing immediate hospital ICU diagnosis?** Winning FDA 510(k) clearance or De Novo authorization for clinical bedside diagnosis requires multi-year prospective hospital outcome trials and hospital Value Analysis Committee procurement cycles. By selling B2B hardware leasing, Neurotech Operator site services, and quantitative biomarker analytics to pharmaceutical trial sponsors and academic neuroimaging centers, Kernel generates commercial deployments and multi-site human datasets today without waiting for clinical diagnostic reimbursement.
- **Why 5 — Why do wearable optical brain biomarkers still face hurdles before becoming standard clinical endpoints?** Near-infrared photons physically reach only the outer cortical layers (roughly 1.5 to 2.5 centimeters beneath the scalp) and cannot directly image deep subcortical structures such as the amygdala or hippocampus. In addition, pharmaceutical regulators require multi-center replication, standardized calibration across clinics, and proof that optical hemodynamic shifts reliably predict long-term clinical improvement before accepting TD-fNIRS as a primary drug-approval endpoint.

## 2. Clinical evidence, regulatory track, and open engineering questions for Kernel

- **Peer-reviewed hardware specification:** Ban et al. (2022, *Journal of Biomedical Optics*, PMID: 35043610 / PMC8765296) published the technical architecture and performance validation of the 52-module Kernel Flow TD-fNIRS system, establishing visit-to-visit measurement repeatability outside an optical laboratory.
- **Published clinical biomarker studies and open datasets:** Kernel's Flow and Flow2 platforms have been used in published peer-reviewed CNS biomarker studies, including a ketamine hemodynamic response study (*Scientific Reports*, 2023) and a mild cognitive impairment (MCI) classification study (*npj Dementia*, 2025) reporting an area under the curve (AUC) of 0.92. Kernel also runs the multi-site PREDICT major depressive disorder (MDD) trial program and has released public neuroimaging datasets on OpenNeuro (`ds005927` and `ds006545`).
- **Evidence boundary:** Kernel Flow2 is marketed as non-diagnostic commercial research and clinical-trial biomarker hardware. It is not FDA-cleared to diagnose depression, Alzheimer's disease, stroke, or acute brain injury in routine hospital care.
- **2x2 modality position:** In our atlas, Kernel sits at very low invasiveness (10 out of 100) and moderate cortical bandwidth (56 out of 100), combining whole-head optical blood-oxygen tracking with integrated dry EEG in a 30-minute outpatient office visit.
- **Open engineering questions:** Key ongoing challenges include maintaining uniform photon count rates through thick, dark, or tightly coiled hair without uncomfortable mechanical pressure, lowering per-headset SPAD silicon and laser module cost for broad clinic scaling, and validating whether combined TD-fNIRS plus EEG signatures generalize cleanly across diverse patient populations and drug classes.
- **Benchmarking against internal studio concepts:** Kernel proves that wearable picosecond TD-fNIRS hardware can operate reliably outside research labs, while leaving a clear clinical wedge open for OptiNeuro ICU: Kernel focuses on scheduled 30-minute outpatient pharma trial visits rather than continuous 24-hour bedside neuro-ICU monitoring for silent stroke or delayed cerebral ischemia.

## Plain Definitions for Every Term Used in This Peer Profile

- **510(k):** A U.S. FDA clearance pathway for moderate-risk medical devices shown to be substantially equivalent to an already cleared device.
- **AUC:** Area under the receiver operating characteristic curve — a score from 0.50 (random guessing) to 1.00 (perfect separation) measuring how accurately a test distinguishes two patient groups.
- **B2B:** Business-to-business — selling hardware or services to companies and institutions rather than individual consumers.
- **Biomarker:** An objective, measurable physical signal—such as cortical blood oxygenation—that tracks a biological state or response to a drug.
- **CNS:** Central nervous system — the brain and spinal cord.
- **De Novo:** A U.S. FDA regulatory pathway for novel low-to-moderate-risk medical devices that have no existing cleared predicate device.
- **EEG:** Electroencephalography — recording electrical brain activity from sensors placed on the scalp.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews medical devices for safety and effectiveness in the United States.
- **fMRI:** Functional magnetic resonance imaging — a hospital scanner that uses strong magnetic fields to map blood-oxygen changes throughout the brain.
- **Hemodynamic:** Relating to the flow and oxygenation of blood through blood vessels.
- **ICU:** Intensive care unit — a specialized hospital ward providing continuous monitoring and life support for critically ill patients.
- **MCI:** Mild cognitive impairment — an early stage of memory or thinking decline that sits between normal aging and dementia.
- **MDD:** Major depressive disorder — clinical depression marked by persistent low mood and loss of interest that interferes with daily life.
- **OpenNeuro:** A public, free online repository where researchers share standardized brain imaging datasets for independent verification.
- **Picosecond:** One-trillionth of a second; light travels about 0.3 millimeters in a single picosecond.
- **SPAD:** Single-photon avalanche diode — an ultra-sensitive silicon light detector capable of timing the arrival of individual photons with picosecond precision.
- **TD-fNIRS:** Time-domain functional near-infrared spectroscopy — an optical brain-imaging method that fires picosecond near-infrared laser pulses and measures photon travel time to separate deep brain blood-oxygen signals from shallow scalp noise.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
