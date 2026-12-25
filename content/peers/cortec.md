# CorTec (`cortec`) — Ground-Up Peer Profile & Benchmark

> **Category:** Implant
> **Modality:** Bidirectional Implantable Cortical BCI (Brain Interchange)
> **Regulatory Pathway:** FDA IDE Approved (UW/Harborview and UCLA Stroke Rehab Trial, `NCT06506279`); FDA Breakthrough Device Designation; FDA TAP Program
> **Current Stage:** Freiburg and U.S. neurotech company conducting an NIH-funded first-in-human FDA IDE study of its fully implantable 32-channel Brain Interchange system for chronic stroke recovery, alongside B2B OEM sales of custom AirRay cortical electrodes.
> **Peer Briefing Deck:** `docs/decks/cortec.html`

## 1. Step-by-step questions analysis of CorTec's bidirectional cortical implant and OEM platform strategy

- **Why 1 — What exact patient problem is CorTec solving?** Millions of survivors of ischemic or hemorrhagic stroke plateau in recovery months after physical therapy, leaving them with chronic upper-limb weakness or paralysis. Standard rehabilitation alone rarely restarts neural rewiring once spontaneous post-stroke recovery slows. CorTec's Brain Interchange system aims to sense a patient's real-time electrical movement intent from motor cortex and immediately deliver timed cortical stimulation pulses to strengthen surviving motor pathways through activity-dependent plasticity.
- **Why 2 — Why did CorTec choose a cortical surface ECoG grid instead of penetrating needles or scalp EEG?** Scalp EEG is heavily blurred by skull bone and cannot deliver focal electrical pulses to a millimeter-scale motor region. Penetrating needle arrays offer single-neuron spikes but pierce brain tissue and trigger dense local scar formation. CorTec's flexible AirRay cortical grids rest on the brain surface, preserving high-resolution motor recording and targeted bidirectional stimulation without penetrating neural parenchyma.
- **Why 3 — Why is chronic bidirectional sensing and stimulation inside a fully sealed head implant so difficult to engineer?** Sensing microvolt brain signals milliseconds after firing millivolt electrical stimulation pulses on the same 32-channel array creates severe amplifier saturation and electrical artifact recovery delays. In addition, eliminating skin-penetrating skull cables requires sealing all active recording, stimulation, and wireless live readings electronics inside a biocompatible ceramic-encased housing that passes radio-frequency power and data through intact scalp without exceeding tissue heating limits or allowing body fluids to leak inside over years of use.
- **Why 4 — Why did CorTec combine B2B OEM electrode manufacturing with NIH-funded academic IDE trials and FDA TAP?** Bringing a Class III bidirectional brain implant to commercial PMA approval takes years of preclinical testing and expensive human trials. CorTec offsets cash burn by selling custom medical-grade AirRay electrodes to outside research and neurotech OEM partners while partnering with the University of Washington, Harborview Medical Center, and UCLA on an NIH-funded stroke rehabilitation IDE trial (`NCT06506279`). Acceptance into the FDA Total Product Life Cycle Advisory Program (TAP) gives CorTec early alignment with FDA reviewers, clinicians, and payers on trial endpoints and reimbursement evidence before pivotal spending begins.
- **Why 5 — What strategic boundary does CorTec highlight between platform suppliers and therapy owners?** Supplying custom implantable electrodes generates near-term revenue and manufacturing discipline, while owning a chronic stroke-plasticity indication requires proving durable functional arm recovery against strict rehabilitation controls. CorTec's dual model tests whether a single 32-channel closed-loop hardware backbone can power multiple academic and commercial neurological therapies without redesigning the implant for every disease.

## 2. Clinical evidence, regulatory track, and open engineering questions for CorTec

- **Brain Interchange Stroke Rehab EFS (`NCT06506279`):** Titled "Motor Recovery Through Plasticity-Inducing Cortical Stimulation," this active NIH-funded FDA IDE feasibility study is run with the University of Washington, Harborview Medical Center, and UCLA. It enrolls adults with chronic upper-limb weakness after ischemic or hemorrhagic stroke to test whether a fully implantable closed-loop cortical strip can safely detect movement intent and trigger timed pulses to promote motor recovery.
- **Regulatory and commercial status:** CorTec holds FDA IDE approval for the chronic stroke study, FDA Breakthrough Device designation, and acceptance into the FDA TAP advisory program. Its Brain Interchange therapy remains investigational and is not FDA PMA-approved; current commercial revenue comes from B2B OEM manufacturing of custom implantable AirRay cortical electrodes and research hardware components.
- **Open engineering questions:** Key remaining questions include minimizing stimulation blanking windows so closed-loop detection stays accurate during rapid pulse trains, proving that induced motor plasticity persists months after stimulation sessions end, and establishing surgical and payer economics that justify an open-skull implant for chronic post-stroke rehabilitation.

## Plain Definitions for Every Term Used in This Peer Profile

- **Activity-dependent plasticity:** The brain's ability to strengthen or rewire connections between neurons when electrical stimulation is timed precisely with the patient's own movement signals.
- **AirRay:** CorTec's proprietary laser-micromachined flexible silicone and metal electrode grids designed for cortical surface recording and stimulation.
- **Amplifier saturation:** Temporary overloading of a sensitive neural recording circuit caused by a much larger electrical stimulation pulse occurring nearby.
- **BCI:** Brain-computer interface — hardware and software that reads signals from the nervous system, delivers controlled pulses back, or does both in a closed loop.
- **Bidirectional:** Capable of both reading electrical signals from the brain and sending controlled electrical stimulation pulses back to the brain.
- **Class III:** The highest-risk FDA medical device category, covering permanent active implants that require clinical proof of safety and efficacy before commercial sale.
- **Closed-loop:** A system that continuously reads a biological signal and automatically adjusts or triggers stimulation in real time based on what it detects.
- **ECoG:** Electrocorticography — recording and stimulating electrical brain activity using flat electrodes placed on the surface of the brain.
- **EEG:** Electroencephalography — recording brain electrical activity through sensors placed on the outside of the scalp.
- **EFS:** Early Feasibility Study — a small initial FDA-authorized clinical study evaluating early human safety and basic function of an investigational device.
- **FDA:** U.S. Food and Drug Administration — the federal agency that regulates medical device safety, clinical trials, and marketing approval in the United States.
- **FDA Breakthrough Device Designation:** An FDA program offering prioritized review interaction for devices addressing severe, irreversibly debilitating conditions.
- **FDA TAP:** Total Product Life Cycle Advisory Program — an FDA pilot program that connects Breakthrough Device developers early with regulators, patients, providers, and payers to speed safe adoption.
- **Hemorrhagic stroke:** A stroke caused by a ruptured blood vessel bleeding into or around brain tissue.
- **Hermeticity:** The ability of an implant's sealed casing to block moisture and body fluids from reaching internal electronics over years inside the body.
- **IDE:** Investigational Device Exemption — FDA permission allowing an unapproved medical device to be tested in a human clinical trial.
- **Ischemic stroke:** A stroke caused by a blood clot or blockage cutting off blood flow to part of the brain.
- **NCT:** National Clinical Trial identifier — the unique public registry number assigned to a human study on ClinicalTrials.gov.
- **NIH:** National Institutes of Health — the primary U.S. federal agency funding biomedical and clinical research.
- **OEM:** Original Equipment Manufacturer — a company that manufactures specialized components or subsystems sold to other medical device companies.
- **Parenchyma:** The functional internal tissue of the brain containing neurons and support cells, beneath the outer surface membranes.
- **PMA:** Premarket Approval — the strictest FDA approval pathway for Class III medical devices, requiring clinical trial evidence of safety and effectiveness.
