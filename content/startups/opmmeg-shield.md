# OPM-MEG Shield

> **Summary:** Wearable room-temperature magnetic brain scanners can sit directly on a child's head without liquid helium, but they stop working if room magnetism drifts above 1 nanotesla or the helmet warms the scalp past 41 degrees Celsius. OPM-MEG Shield checks the four physical safety and accuracy limits before an epilepsy clinic trusts a scan.

## 1. Brain magnetic signals are a billion times weaker than Earth's field, so a wearable cap needs quiet magnetism and cool skin contact

- **Why 1 — Why measure magnetic fields from the brain instead of electrical voltage on the scalp?** Electrical brain waves recorded by EEG smear out as they pass through the skull bone, making it hard to tell the exact millimeter where a seizure begins. Magnetic fields pass straight through bone and skin without bending, giving epilepsy surgeons a sharper map of deep brain activity.
- **Why 2 — Why can't hospitals just use older helium-cooled brain scanners for young children?** Older MEG machines use superconducting sensors cooled with liquid helium inside a heavy, rigid helmet built for adult heads. A young child's head sits several centimeters away from those sensors, which weakens the signal, and the child must stay completely frozen or the scan turns blurry.
- **Why 3 — How do room-temperature quantum sensors fit into a lightweight wearable cap?** Each OPM sensor holds a tiny glass cell filled with rubidium gas and a low-power laser beam. Because the sensor needs no liquid helium tank, doctors can place dozens of them directly against a flexible cap that moves with the child's head.
- **Why 4 — Why does a passing elevator or a slight head turn blind these wearable sensors?** The rubidium atoms only measure faint brain fields when the surrounding magnetic field is nearly zero. If a nearby elevator shifts the room field by more than 1 nanotesla, or if the head turns through uneven background magnetism, the sensor hits its ceiling and stops reading brain activity.
- **Why 5 — Why does a room-temperature sensor still risk warming a patient's scalp?** Although the outside of the helmet operates at room temperature without cryogens, the tiny glass cell inside each sensor must be heated to roughly 150 degrees Celsius to turn rubidium metal into gas. If heat shielding or airflow fails, the side touching the hair and skin can climb past safe medical warmth limits.

## 2. Four physical limits decide whether a wearable magnetic brain scan is safe and accurate

- **Residual room magnetic field at or below 1.0 nT:** Earth's natural magnetic field is roughly 50,000 nT, so the exam room needs layered metal walls and active cancellation coils. Keeping leftover magnetic drift at or below 1.0 nT prevents the quantum sensors from saturating during a scan.
- **Helmet skin-side temperature at or below 41.0 C:** Medical skin-contact rules cap prolonged surface warmth so patients do not suffer redness or low-temperature burns. Holding the inner helmet lining at or below 41.0 C lets children wear the cap comfortably for a full 45-minute epilepsy recording.
- **Head-motion tracking error at or below 2.0 mm:** Even inside a shielded room, small magnetic pockets remain near the walls. Tracking the helmet's position within 2.0 mm lets the scanner separate real brain waves from false signals caused by nodding or fidgeting.
- **Seizure source localization error at or below 5.0 mm:** Neurosurgeons use the final magnetic map alongside an MRI scan to decide which tissue causes drug-resistant seizures. Keeping location error at or below 5.0 mm helps doctors target the seizure focus while sparing nearby speech and movement zones.

## 3. University labs can already scan moving children, yet routine hospital approval still needs larger trials

Academic groups in the United Kingdom and the United States have built wearable OPM helmets that record clear brain waves while volunteers nod, drink water, or play simple games. Early hospital studies have also mapped seizure spikes in children with epilepsy who could not tolerate older helium-cooled scanners.

Even with those encouraging studies, OPM-MEG Shield is an early verification tool and is not cleared by the FDA for clinical diagnosis or surgical planning. Hospitals still face three open hurdles before wide adoption: installing affordable magnetic shielding in standard clinic rooms, keeping dozens of heated sensors cool for hour-long pediatric sessions, and proving in multi-hospital trials that wearable maps match or beat older helium scanners on surgical outcomes.

## Plain Definitions for Every Term Used in This Writeup

- **OPM:** Optically pumped magnetometer, a tiny sensor that uses laser light and warm rubidium gas to detect faint magnetic fields without liquid helium.
- **MEG:** Magnetoencephalography, a non-invasive brain scan that maps the tiny magnetic fields made when brain cells fire.
- **EEG:** Electroencephalography, a brain recording taken with small metal disks on the scalp that measure electrical voltage.
- **MRI:** Magnetic resonance imaging, a hospital scan that takes detailed pictures of brain structure using strong magnets and radio waves.
- **FDA:** The United States Food and Drug Administration, the government agency that reviews medical devices for safety and effectiveness before hospitals can use them on patients.
- **nT:** Nanotesla, a unit of magnetic field strength equal to one billionth of a tesla.
- **mm:** Millimeter, one thousandth of a meter, about the thickness of a credit card.
- **C:** Degrees Celsius, the standard metric temperature scale where normal human body temperature is 37 C.
- **OPM-MEG (Optically Pumped Magnetometer Magnetoencephalography):** A wearable room-temperature quantum helmet that measures tiny magnetic fields from brain cells without liquid helium.
