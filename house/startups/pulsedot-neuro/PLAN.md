# PulseDot Neuro: end-to-end plan

This is our untested idea. PulseDot Neuro is a made-up working name. Nothing has been built or tested in people.
We plan brain-device companies and raise money for our ideas, so we are not a neutral judge of this one.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or the public list of tests in people.
- **Our calculation**: our own design targets and scores, from computer models or our own analysis. None has been checked on a real device.
- **Teaching picture**: example figures for planning, such as prices and wait times. They are not sales or quotes.

Sources used: our data files in `docs/atlas_data/`, plus the idea's notes and slide show (`docs/memos/pulsedot-neuro.html`,
`docs/decks/pulsedot-neuro.html`). Anything they do not say is marked "not known yet".

## 1. What it is, in one line

A pea-sized brain implant, powered through the skull by a wearable cap, with no neck wires or chest battery.

## 2. Who it is for, and the problem

**The problem.** Today's brain stimulators run wires under the skin of the neck to a battery in the chest. Those wires
can break or get infected. The battery needs repeat surgery to replace.

**Patients.** Our notes name people with severe depression as the first group. The exact patient group, and how they
are chosen, is not known yet.

**Clinicians.**

- Functional neurosurgeons: surgeons who place devices that change how brain circuits work. They place the node.
- Psychiatrists who treat severe depression with devices. They refer patients and set the therapy.

**Buyers.** University neurosurgery centres, outpatient surgery centres (clinics where patients go home the same day),
and networks of psychiatrists who use device treatments.

**Why a buyer would care.** Less operating-room time, and no chest-battery wires that fracture. These are our claims
from the plan. None has been measured.

## 3. The product

**Device.**

- **The node.** A pea-sized sealed implant. It would sit in the skull above the dura, the brain's tough outer cover. It would send
  small electrical pulses to a chosen area on the brain's surface. It would have no battery and no wires into the brain.
- **The wearable cap.** It would send power to the node through the skull, using a magnetic field. The node would turn that field
  into electricity with a magnetoelectric layer (a material that makes a voltage when a magnetic field squeezes it).
  The cap would have built-in limits on how much heat the head absorbs.
- **Placement.** Our plan is a 20-minute outpatient procedure. This time is a goal from our plan, never measured.

**Software (all planned, none built).**

- **Cap software.** Keeps power within heat limits, and handles timing so the cap and node take turns to talk
  (time slots, called TDMA).
- **Clinic software.** Lets the psychiatrist set and change the therapy, and see whether the cap is worn and working.
- **A hardware safety cut-off.** Our patent notes suggest a separate circuit that cuts power if anything goes wrong.
  Whether we build it is not known yet.
- **Test records software.** Signed records of every visit and side effect, for tests in people.

**How it is used.** A surgeon places the node in a short procedure. The patient wears the cap at home for sessions the
psychiatrist sets. How long, how often and what pulses are used is not known yet.

## 4. Product UX: what each person sees

Every screen has one main action. Text is large, works with screen readers, and never relies on colour alone.
Patients with severe depression may have low energy, so patient steps are few and short. A failure screen always says
what happened and what to do next, in plain words.

### Patient

| Step | What it shows | The one action |
|---|---|---|
| 1. Hear about it | a short leaflet from the psychiatrist: what it is, that it is being tested, risks | ask for an assessment |
| 2. Agree to take part | plain consent pages, read aloud on request | sign or say no |
| 3. First fitting of the cap | a picture of where the cap sits and a check light; a voice confirms it reaches the node | press "start" |
| 4. Daily session | time left, battery level of the cap, and "working" in words | start or stop a session |
| 5. Weekly check-in | a few mood questions set by the psychiatrist | send answers |
| Failure: cap cannot reach the node | "The cap cannot reach the implant. Move it as shown, then try again." | retry, or call the clinic |
| Failure: heat limit reached | "The session paused to keep your head cool. It will restart by itself." | none needed; call if it repeats |
| Failure: crisis words in answers | a clear message with the clinic's and an emergency phone number | call now |

### Psychiatrist

| Step | What it shows | The one action |
|---|---|---|
| 1. Patient fit screen | history, past treatments and the checklist for taking part | mark as suitable or not, and refer |
| 2. First settings visit | allowed pulse settings, kept inside safety limits | save the starting settings |
| 3. Progress screen | sessions done, cap wear time, mood answers over time | change settings or book a visit |
| Failure: setting out of range | the screen refuses it and names the limit | pick an allowed setting |
| Failure: no sessions for days | a flag on the patient list | contact the patient |

### Neurosurgeon

| Step | What it shows | The one action |
|---|---|---|
| 1. Planning screen | brain scan with the target area and the planned node spot | approve the plan |
| 2. Surgery-day check | node batch number, expiry date, seal test record | confirm it matches the record |
| 3. Check before closing | a live test that the cap reaches the node | mark the placement done |
| Failure: record mismatch | the screen stops and names the mismatch before surgery | swap the node or stop |
| Failure: node does not answer | the check fails in words, with steps to try | retry or remove |

### Hospital or clinic buyer

| Step | What it shows | The one action |
|---|---|---|
| 1. Cost screen | example prices and operating-room time, labelled as examples | ask for a quote |
| 2. Care plan screen | patients on the yearly care plan and renewal dates | renew |

### Test monitor (for tests in people)

| Step | What it shows | The one action |
|---|---|---|
| 1. Records screen | every visit, side effect and signed change | sign and lock a record |
| Failure: signature fails | the record stays open and flagged; nothing is lost | sign again |

## 5. First version scope

**In:**

- Our computer models: wireless power margin, heat in the head, seal tests and cap-node timing.
- A bench model of the cap and a sample node, to test power and heat in a lab dish.
- Plans for the clinic software and the safety cut-off, on paper and as clickable screens.

**Out:**

- Any test in animals or people.
- Our own chip (made in a shared chip run).
- The full clinic software and the yearly care plan.

## 6. Path to approval, in plain words

The node is a permanent brain implant. The US regulator (FDA) puts these in its highest-risk group, called Class III.

1. **Early meeting with the US regulator (FDA).** Show our plan and models; ask what proof they want.
2. **Bench tests.** Prove the power margin, heat limits, seal and timing on real parts.
3. **Body-safety and animal tests.** Prove the materials are safe next to the brain (a standard called ISO 10993),
   and test in large animals.
4. **Permission to test in people.** The US regulator (FDA) must allow a test in people first. This permission is
   called an investigational device exemption (IDE).
5. **A small early test in people.** At university hospitals, mainly to check safety.
6. **A larger test in people.** It would compare real treatment with a fake one (a sham) to show that it helps
   depression. Our notes name this as the hardest step.
7. **Premarket approval.** The full US route for high-risk devices. Our notes guess this would come after 2031. That is a guess, not a forecast.

**Payment.** Our notes name existing hospital payment groups for brain implant surgery. Whether they would cover this
is not known yet. A treatment insurers already pay for would need to be shown to fit.

**A real company for comparison.** Motif Neurotech has a similar wireless implant over the dura for depression. The
US regulator (FDA) allowed it to start an early test in people, called RESONATE. It is still being tested and is not
allowed for sale. **Public record**

## 7. Known vs not known yet

**Known:**

- A real, similar implant is in an early test in people: Motif Neurotech's RESONATE study. **Public record**
- A 2019 published study reported that a wireless implant over the dura let one man with paralysis of all four limbs control
  a powered body frame (an exoskeleton). **Public record**
- A 2022 published study showed a tiny magnetoelectric implant stimulating nerves, at lab stage. **Public record**

**Our design targets (lines we set, not results):**

- Power margin line: at least 1.25 times the power the node needs. **Our calculation**
- Head heat line: at most 1.6 watts absorbed per kilogram of tissue, the US limit set for phones. **Our calculation**
- Brain warming line: under 2.0 °C. **Our calculation**

**Our patent scores (our own analysis of public patents):**

- Patent crowding: our score of 78 out of 100 in the busiest area; 100 is most crowded. **Our calculation**
- Room to design around patents: our score of 64 out of 100, in the wireless power area. **Our calculation**

**Wait times (planning estimates, not supplier quotes):**

- Wait for sealed wire passages through the case: about 26 weeks. **Teaching picture**
- Wait for a shared chip run: about 24 weeks. **Teaching picture**
- Wait for an animal-safety lab: about 22 weeks. **Teaching picture**

**Not known yet:**

- Whether our node helps anyone. Never tested.
- The exact patient group and the brain area to stimulate.
- The pulse settings, session length and how often.
- Node size in millimetres and how deep it sits.
- How far the cap can slip before power drops too low.
- Battery life of the cap.
- Price of the yearly care plan.
- Which hospitals would take part.

**Money (Teaching picture; examples, not sales):**

- $28,000 for the implant, an example price. **Teaching picture**
- $3,500 for the wearable cap, an example price. **Teaching picture**
- $64 million needed before the first sale, an example. **Teaching picture**
- 70 months before any money comes in, an example. **Teaching picture**

We have no customers, sales, partners or measured results. We have no supplier quotes either.

## 8. Top risks, and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| Not enough power reaches the node when the cap slips | bench test: a coil and sample node in salt water, moved step by step |
| The scalp or bone gets too warm | our heat model, checked by an outside expert, then a bench test in a tissue-like gel |
| Body fluid gets into the node | soak sample sealed cases in warm salt water and watch for leaks |
| Patents block the power method | a patent search; our notes name other power methods (copper or gold coils, sound, light) |
| It does not help depression more than a fake treatment | read published results; talk with psychiatrists before any test |
| Non-surgical rivals (focused sound through the skull) catch up | follow published studies every quarter |
| Psychiatrists do not refer to surgeons | interview psychiatrists and surgeons about how referrals work |
| Parts take too long to arrive | ask two suppliers for quotes and wait times |

## 9. Milestones, 0 to 18 months (plans, not promises)

Months count from the start of work. The start date is not known yet.

- **0 to 3:** talk with surgeons, psychiatrists and patients; run a patent search.
- **3 to 6:** finish our power, heat, seal and timing models; get an outside review.
- **6 to 9:** bench model of the cap and a sample node; test in salt water and gel.
- **9 to 12:** clickable screens for the patient and clinic; try them with clinicians.
- **12 to 18:** supplier quotes; early meeting with the US regulator (FDA), date not known yet.

## 10. Open questions for the owner

1. Is severe depression the first use, or another condition?
2. Do we keep the magnetoelectric power method, or design around its patents with coils, sound or light?
3. Do we build the separate hardware safety cut-off our patent notes point to?
4. Who would make our chip, and our sealed case?
5. Is a 20-minute placement a firm design goal, and who would check it?
6. Which university hospitals would we approach first?
7. How do we stay clearly apart from Motif Neurotech, which is already testing a similar implant?
