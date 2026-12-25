# Paradromics (paradromics) — Ground-Up Peer Profile & Benchmark

> **Category:** Implant
> **Modality:** High-Data-Rate Intracortical Microwire BCI
> **Regulatory Pathway:** Class III IDE (Connect-One EFS); FDA Breakthrough Device Designation; Not FDA Approved
> **Current Stage:** Completed first-in-human Connexus BCI implantation and real-time speech demonstration; FDA approved recruitment expansion across three U.S. academic centers.
> **Peer Briefing Deck:** `docs/decks/paradromics.html`

## 1. Step-by-step questions breakdown of why Paradromics uses rigid microwires and a chest transceiver for speech

- **Why 1 — What patient problem is Paradromics built to solve?** People who lose intelligible speech from ALS, brainstem stroke, or high spinal cord injury cannot hold normal conversations using eye trackers or binary switches. Eye-gaze keyboards require constant visual focus, tire the eyes, and output text far slower than natural human speech.
- **Why 2 — Why penetrate the speech-motor cortex with microwires instead of placing sensors on the brain surface or inside a blood vessel?** Spoken words depend on rapid, overlapping movements of the tongue, lips, jaw, and vocal cords. Neurons in the speech-motor cortex encode those fine movements through fast electrical impulses called action potentials. Penetrating microwires sit within tens of micrometers of individual cells so they can separate high-rate signals that average together across the brain surface or across a vein wall.
- **Why 3 — Why choose rigid platinum-iridium microwires and a chest transceiver instead of flexible polymer threads or a skull-mounted battery?** Rigid platinum-iridium microwires resist chemical breakdown in warm body fluid and stay anchored in brain tissue without retracting out of position after surgery. Routing the electrical cable under the skin to a hermetically sealed transceiver in the chest moves power-receiving and radio-transmission heat away from the brain, helping keep cortical tissue temperature safely below the 2.0 degrees C thermal ceiling while supporting high-bandwidth wireless data transfer.
- **Why 4 — Why does the Class III IDE pathway require years of evidence before commercial hospital approval?** The Connect-One Early Feasibility Study (`NCT07357428`) tracks 12-month safety and real-time speech synthesis in a small group of U.S. patients across three academic centers. Winning full FDA PMA requires proving that brain scar tissue (gliosis) does not silence the microwires past year one, confirming that ceramic-metal feedthroughs remain watertight over multi-year use, and passing a larger pivotal trial.
- **Why 5 — Why do hospital billing and surgical daily steps remain a separate barrier even if speech decoding succeeds?** Open-skull craniotomy requires a specialized neurosurgical operating room, inpatient recovery, and ongoing home decoder support. Without dedicated Medicare MS-DRG surgical payment rates or temporary NTAP add-on funding, hospitals cannot cover the cost of the implant kit, surgical team, and multi-year patient follow-up.

## 2. Clinical evidence, regulatory track, and open engineering questions for Paradromics

- **Verified clinical evidence:** Paradromics completed first-in-human implantation of the Connexus Direct Data Interface and demonstrated real-time speech synthesis. Prior to human enrollment, the company validated chronic microwire durability and safety in large-animal GLP sheep studies. Under `NCT07357428` (Connect-One EFS), the FDA approved expanding enrollment across three U.S. academic medical centers for adults with severe speech loss and paralysis from ALS, brainstem stroke, or spinal cord injury.
- **Regulatory and commercial status:** Connexus holds FDA Breakthrough Device designation and operates under an active Class III IDE. It is investigational and not FDA approved for commercial sale; no commercial pricing has been published, and a multi-center pivotal trial followed by PMA approval is still required.
- **Open engineering and clinical questions:**
  - **Multi-year human signal longevity:** Whether rigid platinum-iridium microwires maintain stable electrical impedance and decodable speech units past 12 months in human cortex after chronic gliosis matures.
  - **Tunneled lead mechanical durability:** Whether the subcutaneous wire connecting the cranial microwire array to the chest transceiver resists fracture or skin erosion during years of normal neck movement.
  - **Zero-technician daily calibration:** Whether speech-decoding software can adapt automatically to day-to-day neural drift so patients and caregivers can use the system at home without an engineer present.
  - **Long-term explant and continuity planning:** How surgical centers will safely remove or upgrade the cranial array and ceramic-metal transceiver if hardware fails or a patient leaves a trial.

## Plain Definitions for Every Term Used in This Peer Profile

- **Action potential:** A brief electrical impulse fired by a single neuron to send information to other cells.
- **ALS:** Amyotrophic lateral sclerosis — a progressive disease that destroys nerve cells controlling voluntary muscles, including speech and breathing.
- **BCI:** Brain-computer interface — a device and software system that reads signals from the nervous system or delivers controlled electrical pulses to restore lost function.
- **Brainstem stroke:** A blocked or ruptured blood vessel in the base of the brain that can cut off speech and limb movement while leaving awareness intact.
- **Ceramic-metal feedthrough:** A tightly sealed electrical pass-through made of fused ceramic and metal that lets hundreds of wires cross an implant casing without letting body fluid leak inside.
- **Class III:** The highest-risk FDA medical device category, covering permanent life-sustaining or brain-implanted devices that require strict human clinical trials before sale.
- **Craniotomy:** A surgical procedure in which a neurosurgeon temporarily removes a section of skull bone to access the brain surface or cortex.
- **EFS:** Early Feasibility Study — a small first-in-human FDA clinical trial used to test basic device safety and early function before designing a larger approval trial.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews safety and clinical evidence before medical devices can be tested or sold in the United States.
- **Gliosis:** The brain's natural scar-tissue response, in which support cells wrap around a foreign object and gradually push neurons farther away from the sensor.
- **GLP:** Good Laboratory Practice — a strict federal quality standard governing animal safety studies submitted to the FDA before human trials begin.
- **Hermetic seal:** An airtight, watertight enclosure that prevents warm salty body fluids from corroding internal microelectronics.
- **IDE:** Investigational Device Exemption — formal FDA permission required before an unapproved high-risk medical device can be implanted in human trial participants.
- **Impedance:** A measure of electrical resistance at the contact point between an electrode and brain tissue; rising impedance makes weak neural signals harder to detect.
- **Inductive transceiver:** A wireless implant module that receives power and transmits data through intact skin using magnetic fields rather than a physical plug.
- **Intracortical:** Placed directly inside the outer layer of brain tissue (the cortex) rather than resting on its surface.
- **Microwire:** An extremely thin metal wire, narrower than a human hair, engineered to record electrical impulses from nearby neurons.
- **MS-DRG:** Medicare Severity Diagnosis-Related Group — the bundled payment category Medicare uses to pay hospitals for an inpatient surgical admission.
- **NCT07357428:** The public ClinicalTrials.gov registry identifier for Paradromics' Connect-One Early Feasibility Study.
- **NTAP:** New Technology Add-on Payment — a temporary extra Medicare payment that helps hospitals cover the cost of newly approved medical devices before permanent billing codes catch up.
- **Platinum-iridium:** A chemically stable, corrosion-resistant metal alloy widely used for long-term medical implant electrodes.
- **PMA:** Premarket Approval — the strictest FDA scientific review required before a Class III medical device can be sold commercially in the United States.
- **Spinal cord injury:** Physical damage to the nerve bundle inside the spine that blocks movement and sensation signals between the brain and body.
- **Subcutaneous:** Positioned directly beneath the skin rather than deep inside muscle or bone.
