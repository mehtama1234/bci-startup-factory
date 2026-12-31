# Fixing the 90% Failure Rate in Brain Drug Trials: Why Selling Brain Biomarkers to Pharma Beats Selling Consumer Headsets

> **Summary:** Roughly nine out of ten psychiatric and neurological drugs fail in human trials—not always because the molecules are useless, but because symptom checklists lump completely different brain disorders into the same test group. By using scalp EEG, wearable magnetic sensors, and fMRI to select the right patients and measure real brain-circuit changes, neurotechnology companies can sell high-margin software and clinical-trial endpoints to pharmaceutical buyers years before consumer or surgical brain devices reach scale.

## 1. The Real Human and Clinical Problem

Walk into a depression clinic today and two patients can receive the exact same diagnosis of Major Depressive Disorder after answering a 10-question interview such as the Montgomery-Åsberg Depression Rating Scale (MADRS). Yet inside their skulls, one patient may have an overactive threat-detection circuit while the other has blunted reward processing and disrupted slow-wave sleep. When a pharmaceutical company tests a new antidepressant across 400 patients selected only by questionnaire scores, the drug may work strongly for one biological subgroup and do nothing for the other three. Averaged across all 400 volunteers, the benefit washes out—especially when 30% to 40% of the placebo group also reports feeling better after weekly nurse check-ins.

Published clinical-trial analyses (including Wong et al. in *Biostatistics* and industry benchmarks from BIO) show that central-nervous-system (CNS) drugs succeed from Phase 1 to FDA approval only 6% to 10% of the time—far lower than infectious disease or oncology drugs, where genetic tests match each patient to the right medicine. For families living with treatment-resistant depression, schizophrenia, or Alzheimer's disease, that 90% failure rate means decades of trial-and-error prescribing and billions of dollars lost on late-stage Phase 3 collapses.

## 2. Why This Problem Is Physically, Biologically, or Commercially Hard

Measuring a brain drug's effect objectively is far harder than drawing blood to check cholesterol or sequencing a tumor biopsy. Four technical and commercial limits explain why psychiatric and Alzheimer's trials still rely on subjective interviews.

First, **the skull blurs electrical signals**. Scalp electroencephalography (EEG) records microvolt brainwaves at millisecond speed, but the skull and scalp smear electrical currents across centimeters of cortex. Distinguishing genuine drug-induced brain-wave shifts from jaw clenching, eye blinks, or loose dry electrodes requires heavy signal cleaning and strict sensor-placement control.

Second, **multi-site trial drift ruins small statistical gains**. A Phase 2 or Phase 3 Alzheimer's or depression study runs across 30 to 80 clinics in multiple countries. If Clinic A uses a 32-channel gel cap at 500 Hz while Clinic B uses a dry headband with different amplifier filters, machine-learning models trained on one clinic's recordings often collapse when tested on another.

Third, **biological replication in psychiatry is unforgiving**. Even carefully selected brain signatures can fail to replicate in larger, noisier multi-center cohorts. A vivid real-world reminder occurred in October 2024, when Alto Neuroscience's lead depression drug candidate (ALTO-100) missed its primary endpoint in a 301-patient Phase 2b trial despite using cognitive and brain-based stratification—showing that a biomarker must survive independent out-of-sample replication before pharmaceutical companies trust it for Phase 3 go/no-go decisions.

Fourth, **regulatory qualification takes years**. Pharmaceutical sponsors can use exploratory brain biomarkers right away for internal dosing decisions, but using an EEG or imaging readout as a primary FDA-accepted drug-approval endpoint requires clearing the FDA's Biomarker Qualification Program (BQP) or proving clinical utility inside pivotal Phase 3 trials—a multi-year validation effort.

## 3. Today's Leading Approaches and Published Results

Four distinct technical and business models are now competing to supply objective brain biomarkers to pharmaceutical drug developers.

**1. Quantitative EEG and sleep-architecture analytics for pharma (Beacon Biosignals).** Beacon Biosignals built FDA-cleared machine-learning software for clinical EEG review alongside the wireless Dreem 3S home sleep headband. Rather than selling directly to consumers, Beacon partners with pharmaceutical companies including **Takeda, Roche, and UCB** to measure objective brain endpoints—such as slow-wave sleep power, sleep spindles, and epileptiform spike-wave burden—during Phase 1b and Phase 2 neurology and psychiatry trials. Because sleep disruption is tightly linked to synaptic health and drug target engagement, quantitative sleep EEG gives drugmakers an objective signal within days of dosing.

**2. Biomarker-guided psychiatric drug development (Alto Neuroscience).** Alto Neuroscience—which raised $128.6 million in its February 2024 New York Stock Exchange initial public offering (NYSE: ANRO)—pairs resting-state and task EEG markers (such as frontal theta power and event-related potentials) with cognitive tests to match specific depression drugs (including ALTO-300 and ALTO-101) to responsive patient subgroups. Even after ALTO-100's 2024 Phase 2b setback, Alto's model demonstrated that institutional investors will fund precision-psychiatry programs that use low-cost scalp EEG to cut trial heterogeneity.

**3. Longitudinal at-home dry EEG in Alzheimer's trials (Cumulus Neuroscience).** In Alzheimer's disease, cognitive scores swing wildly from a patient's good days to bad days, forcing trials to enroll hundreds of extra patients. Backed by a pharmaceutical consortium including Takeda, Biogen, Eli Lilly, Johnson & Johnson, Bristol Myers Squibb, and Boehringer Ingelheim, Cumulus Neuroscience developed a dry-sensor home EEG headset paired with tablet memory tasks (tested in the CNS-101 real-world study). Recording brain activity repeatedly in the patient's living room reduces single-day clinic noise and tracks subtle changes in neural processing speed over months.

**4. High-precision neuroimaging: fMRI biotypes and wearable OPM-MEG.** On the high-resolution end, researchers at Stanford University (Williams et al., *Nature Medicine*, 2024) used functional MRI (fMRI) across over 800 participants to classify depression and anxiety into six distinct brain-circuit biotypes that predict differential treatment response. Meanwhile, room-temperature Optically Pumped Magnetometer Magnetoencephalography (OPM-MEG) systems from companies like Cerca Magnetics and FieldLine Medical measure millisecond magnetic brain activity with millimeter precision without liquid-helium tanks. Both fMRI and OPM-MEG excel at deep-brain target engagement in early Phase 1b studies, though scanner cost ($600 to $1,200 per fMRI scan) and clinic availability limit their use in large 500-patient Phase 3 studies.

## 4. Head-to-Head Comparison of Competing Approaches

| Brain Biomarker Modality | Cost per Patient Session | Spatial / Temporal Strength | Best Trial Use Case | Main Practical Limit |
| :--- | :--- | :--- | :--- | :--- |
| **At-Home Dry / Sleep EEG** (e.g., Beacon, Cumulus) | $50–$200 (after hardware) | Millisecond speed; broad cortical view | Repeated home dosing, sleep &amp; Alzheimer's tracking | Motion artifacts and dry-contact impedance noise |
| **Clinic High-Density EEG** (e.g., Alto Neuroscience) | $300–$800 | Millisecond speed; moderate source localization | Patient selection &amp; pharmacodynamic response | Requires trained technicians; cross-site calibration drift |
| **Wearable OPM-MEG** (e.g., Cerca, FieldLine) | $800–$1,500 | Millisecond speed + millimeter cortical precision | Early Phase 1b synaptic target engagement &amp; epilepsy | Needs magnetically shielded room; few trial sites today |
| **Task / Resting fMRI** (e.g., Stanford biotypes) | $600–$1,200 | 1–2 mm deep-brain precision; slow (1–2 sec) | Deep-circuit biotype mapping in depression | Expensive; hard to repeat weekly across 50 global sites |

## 5. What Still Breaks Today and Where Real Commercial Opportunity Sits

Compare the unit economics of two neurotechnology startups using the exact same dry-EEG sensor board. A consumer wellness startup sells a $299 headband on social media, spends $140 per buyer on ads, deals with retail returns, and watches over 60% of users stop wearing the device within 90 days. A pharma-facing brain-biomarker company sells validated endpoint software and trial hardware to Takeda, Roche, or UCB for **$1 million to $15 million per Phase 2 or Phase 3 contract**, enjoys 70% to 85% software margins, and solves a $200 million financial pain point: preventing a failed late-stage drug trial.

Yet huge gaps remain. Current pharma biomarker platforms still struggle with automated quality rejection of noisy home EEG recordings, harmonized data standards across mixed hospital amplifiers, and prospective multi-site replication of psychiatric signatures. The clearest commercial opportunity sits in three areas: automated, FDA 21 CFR Part 11-compliant EEG quality-control and artifact-scoring software; standardized multi-center biomarker registries that test whether a brain signature survives across ten independent hospitals before Phase 3 begins; and companion-diagnostic software paired directly with psychiatric and Alzheimer's drugs so insurers reimburse the brain scan alongside the prescription.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR Part 11:** U.S. FDA rules requiring electronic clinical-trial records and software signatures to be tamper-evident and auditable.
- **Biomarker:** An objective biological measurement—such as a specific brainwave rhythm, sleep pattern, or MRI circuit map—that reveals disease activity or drug response.
- **Central Nervous System (CNS):** The brain and spinal cord, which are targeted by psychiatric, epilepsy, sleep, and neurodegenerative drugs.
- **Companion Diagnostic:** A medical test or software score approved alongside a specific drug to identify which patients are most likely to benefit from that medicine.
- **Electroencephalography (EEG):** Recording tiny microvolt electrical rhythms produced by brain cells using sensors placed on the scalp.
- **Event-Related Potential (ERP):** A timed electrical brainwave response triggered milliseconds after a person sees an image, hears a tone, or makes a decision.
- **FDA Biomarker Qualification Program (BQP):** A formal FDA review process confirming that a specific biological measurement is dependable enough to guide drug-approval decisions across multiple clinical trials.
- **Functional MRI (fMRI):** A brain scanner that tracks blood-oxygen changes to map which deep brain regions are active, with millimeter spatial detail.
- **MADRS (Montgomery-Åsberg Depression Rating Scale):** A standard 10-item clinician interview questionnaire used to score depression severity in drug trials.
- **OPM-MEG (Optically Pumped Magnetometer MEG):** Wearable, room-temperature magnetic sensors that detect faint magnetic fields created by firing brain cells without needing liquid-helium cooling.
- **Placebo Response:** Symptom improvement reported by patients taking an inactive sugar pill, often driven by clinical attention and expectations, which makes psychiatric drug trials hard to read.
- **Target Engagement:** Proof that an experimental drug actually crossed into the brain and changed the electrical or chemical activity of its intended brain circuit.
