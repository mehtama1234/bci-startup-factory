# CortiVision Guard

> **Summary:** Implants placed at the back of the brain can bypass damaged eyes and draw simple dots of light directly in a blind person's vision, but firing too many contacts at once or pushing too much electrical charge per pulse can trigger a seizure. CortiVision Guard checks four real-time stimulation limits on every frame before pulses are sent to the visual cortex.

## 1. Bypassing broken eyes works by sparking tiny dots of light in the back of the brain, yet the visual cortex is unusually prone to seizures

- **Why 1 — Why would doctors place a vision implant in the back of the brain instead of inside the eye?** Many causes of complete blindness—such as severe glaucoma, optic nerve damage, or eye injury—cut the cable between the eye and the brain. Even when the eye and optic nerve are gone, the visual cortex at the back of the head stays alive and still creates tiny spots of light, called phosphenes, whenever a tiny electrical pulse nudges it.
- **Why 2 — Why can't an implant just fire hundreds of contacts at the same time to draw a sharp picture?** Every electrical pulse excites a cluster of nearby brain cells, and those cells talk rapidly to their neighbors. When too many contacts fire in the exact same instant, their electrical waves collide and snowball into an uncontrolled chain reaction that can spread into a full seizure.
- **Why 3 — Why does a small increase in electrical charge per pulse risk hurting brain tissue?** Visual brain contacts are tiny—often smaller than the tip of a pin—so packing extra electrical charge onto such a small metal pad raises the local charge density sharply. Above well-studied tissue limits, the pulse triggers chemical changes at the metal surface and injures surrounding nerve cells.
- **Why 4 — Why do doctors watch so closely for lingering electrical echoes after a pulse?** Sometimes brain cells keep firing on their own for several seconds after the stimulator turns off, an event doctors call an after-discharge. An after-discharge is an early warning sign of a seizure, so any stimulation pattern with a measurable chance of sparking one must be stopped before it escalates.
- **Why 5 — Why does a slow image refresh rate make artificial vision almost unusable for walking around?** If a camera-to-brain system only updates its dots of light a few times per second, doorways, curbs, and moving people jump across the person's field of view with jarring lag. Keeping the visual refresh rate at 15 frames per second or faster lets a user sweep their head naturally and read simple outlines in real time.

## 2. Four electrical and timing limits keep cortical vision implants below the seizure threshold while preserving usable motion

Every stimulation frame verified by CortiVision Guard must stay inside four concrete safety and usability limits:

1. **Charge density per pulse — at most 30.0 uC/cm2.** The electrical charge delivered per square centimeter of contact surface stays at or below 30.0 uC/cm2, matching the classic Shannon tissue-safety boundary used across human brain stimulation studies to avoid electrochemical damage.
2. **Contacts firing at the exact same instant — at most 16 channels.** Even if an implant carries 60, 96, or 1,000 tiny contacts, no more than 16 may fire simultaneously. Staggering the remaining dots by a few milliseconds lets the brain blend them into one shape while preventing runaway electrical synchronization.
3. **Seizure after-discharge risk — at most 1.0%.** Each stimulation pattern is scored against the patient's recorded cortical excitability and EEG response, blocking any pulse train whose estimated chance of triggering an after-discharge exceeds 1.0%.
4. **Visual frame refresh floor — at least 15.0 Hz.** The light-dot map must update at 15.0 frames per second or faster. Dropping below 15.0 Hz introduces heavy flicker and motion blur that makes obstacle avoidance and letter tracing exhausting for the user.

## 3. Small human trials have traced letters and doorways with brain-drawn dots of light, while everyday high-resolution sight remains years away

Peer-reviewed clinical studies—including the Orion cortical implant trial from Second Sight and Cortigent, the CORTIVIS 96-electrode array study in Spain, and the Monash University Gennaris program—have shown that blind volunteers can detect light spots, locate bright doorways, and recognize simple high-contrast letters drawn directly in the visual cortex. Those trials also confirmed that carefully limited stimulation can be delivered safely over months to years under close clinical supervision.

At the same time, current cortical implants produce low-resolution patterns of tens of dots rather than natural eyesight, and no cortical visual prosthesis has yet received full FDA approval for routine commercial sale. Managing seizure risk as contact counts grow from dozens to hundreds remains one of the hardest open engineering problems in the field. CortiVision Guard is a pre-stimulation limit-checking software tool for research and trial teams, not an FDA-cleared medical device or implantable stimulator.

## Plain Definitions for Every Term Used in This Writeup

- **Phosphene:** A tiny spot or flash of light that a person perceives when the visual part of the brain is nudged by a small electrical pulse, even with their eyes closed.
- **uC/cm2 (microcoulombs per square centimeter):** A measure of how densely electrical charge is concentrated on the surface of a tiny brain contact during a single pulse.
- **Hz (Hertz):** Cycles or frames per second; 15 Hz means the visual pattern refreshes 15 times every second.
- **EEG (Electroencephalogram):** A recording of the brain's electrical waves used to spot abnormal spikes or lingering seizure activity.
- **FDA (Food and Drug Administration):** The United States government agency that reviews safety and clinical proof before medical devices can be sold to hospitals or patients.
