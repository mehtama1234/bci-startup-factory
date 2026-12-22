# NeuroShield RNS: end-to-end plan

NeuroShield RNS is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the US regulator's public list of approvals or the public US list
  of tests in people.
- **Our calculation**: our own engineering model, never measured in a person or built as hardware.
- **Teaching picture**: an example number for planning, not a sale, a price list or a measured result.

Facts come only from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/neuroshield-rns.html`)
and its slide show (`docs/decks/neuroshield-rns.html`). Anything else is marked "not known yet".

## 1. What it is, in one line

A small implant set into the skull that listens to the brain and sends a short, gentle pulse only when a seizure starts.

The method is called responsive neurostimulation (RNS). "Responsive" means it acts only when it detects a seizure,
not on a fixed timer. "Closed loop" means the same device listens and responds.

## 2. Who it is for, and the problem

**Patients.** Adults with epilepsy whose seizures start in one part of the brain (focal epilepsy) and keep coming
despite drugs.

**Clinicians.** Epilepsy doctors (epileptologists) and brain surgeons who place, set and review brain implants.

**Buyers.** Level 4 epilepsy centres in the US. These are the most specialised epilepsy centres, as graded by the
National Association of Epilepsy Centers.

**The problem.** Many people with epilepsy keep having unpredictable seizures even with drugs. Our notes put this at
roughly one in three. The public source behind that figure is not linked in our data yet, so we treat it as not known
yet. Seizures bring a risk of injury, and a risk of sudden unexplained death in epilepsy.

**Why it is hard.** Three demands pull against each other:

- The implant must catch a seizure within a tenth of a second (100 milliseconds).
- False alarms waste pulses, which would drain a battery meant to last 10 years.
- It must not heat up inside a 3 tesla magnetic resonance imaging (MRI) scanner. A 3 tesla scanner is a strong kind
  common in hospitals. Metal parts and leads can heat in it.

## 3. The product

### Device

- **Implant in the skull.** A sealed metal case set into the bone. It holds the battery, the seizure detector and the
  pulse maker.
- **Two kinds of lead.** A thin strip that lies on the brain surface, and a deeper lead that reaches below it.
- **Graphene contacts.** Graphene is a sheet of carbon one atom thick. Ours is nanoporous: full of tiny pores. Our
  notes say this is meant to keep the leads safe in a 3 tesla scanner.
- **Pulse balance record.** A continuous log showing that each pulse puts in and takes back the same electric charge.
  Balanced pulses protect brain tissue.
- **Separate safety cut-off.** Our patent notes point to an independently powered hardware cut-off as open ground. We
  plan one, so a software fault cannot keep pulsing.

### Software

- **Clinician review software.** An online service where doctors review logged detections, mark them as real or false,
  and change settings inside fixed safety limits.
- **Patient seizure diary.** A simple screen or booklet for logging seizures and warning feelings.
- **Not known yet:** how data leaves the implant (for example a wand held over the head, or a wireless link).

### How it is used

1. A specialist epilepsy team decides the patient is suitable.
2. A brain surgeon places the leads and sets the implant into the skull.
3. The epilepsy doctor turns on detection, then reviews logged events over the following weeks.
4. The doctor adjusts settings at each review. The patient keeps a diary.
5. Before any scan, the doctor switches the implant to scan mode.

## 4. Product UX

These screens and steps are our design plan. None has been built or tested with users.

### Patient and family

| Step | What it shows | The one action |
|---|---|---|
| Decision guide | The surgery, its risks, and that the device is untested | List questions for the doctor |
| After surgery | Wound care steps and who to call | Confirm you have read them |
| Scanner card | A wallet card with the conditions for a safe scan | Show it to scanner staff |
| Seizure diary | Recent days and notes | Log a seizure, or a warning feeling |
| Device status | Battery life left in years and months; next review date | Book a review |

A family member or carer can log a seizure for the patient. The diary works with one hand.

### Epilepsy doctor

| Screen | What it shows | The one action |
|---|---|---|
| Patient list | Each patient, with anything needing review at the top | Open a patient |
| Event review | Each logged detection with its brain recording | Mark it as a seizure or a false alarm |
| Settings | Detection and pulse settings inside fixed safety limits | Send new settings |
| Pulse balance record | Every pulse check, passed or failed, in words | Export it for the patient record |
| Before a scan | The scan conditions | Switch the implant to scan mode |

### Brain surgeon in theatre

| Screen | What it shows | The one action |
|---|---|---|
| Lead check | Each contact as reading well, weak or not reading, in words | Confirm the leads |
| Implant check | That the implant hears signals and its pulse check passed | Approve closing the wound |

### Scanner staff

| Screen | What it shows | The one action |
|---|---|---|
| Scan mode check | Whether scan mode is on, and the scanner limits | Confirm before the scan starts |

### Hospital buyer

| Screen | What it shows | The one action |
|---|---|---|
| Evidence summary | What is known and not known yet | Decide whether to take part in a test |
| Link to patient records | Not known yet | (none until designed) |

### Failure states: what the user sees

| What goes wrong | What the screen says or does |
|---|---|
| Detector unsure | No pulse is sent. The event is logged as "unsure" for the doctor to review. |
| Weak contact | "Contact 3 on the strip is not reading well. Pulses through it are paused." |
| Pulse check failed | "Pulses stopped: a charge balance check failed." The hardware cut-off holds pulses off. |
| Scan mode off | "Do not scan yet. Ask the epilepsy team to switch on scan mode." |
| Setting out of range | "This setting is outside the safety limit." The software refuses to send it. |
| No recent data | The diary shows the date of the last data, never a blank or a zero. |
| Battery near its end | Not known yet: how much warning the patient gets. |

### Accessibility

- States use words and shapes, never colour alone.
- Every screen works with a screen reader and a keyboard.
- Patient guides use plain words and large type, in more than one language.
- The diary can be used one-handed, and by a carer.

## 5. First version scope

**In:**

- One skull implant with one surface strip and one deeper lead, for adults.
- Seizure detection with a short responsive pulse.
- The pulse balance record, fixed safety limits and the hardware cut-off.
- Scan mode for a 3 tesla scanner.
- Clinician review software and a patient seizure diary.

**Out:**

- Children and teenagers.
- Seizures that start across the whole brain at once (generalised epilepsy).
- Predicting seizures before they start. Our notes mention it as a future gain; it is not in the first version.
- Settings changed by the patient at home.
- A recharging battery.

## 6. Path to approval, in plain words

A permanent brain implant is in the highest-risk group of devices, called Class III. It needs full approval from the
US regulator (FDA). The route has five steps:

1. **Bench and animal safety tests.** Heat, electrical safety, sealing and how long the parts last.
2. **Permission to test in people.** The US regulator (FDA) must agree before any test in people. This permission is
   called an investigational device exemption (IDE), under US rule 21 CFR 812.
3. **Early small test.** Usually 5 to 15 patients, mainly to check safety.
4. **Large test at several hospitals.** It must show real benefit for patients.
5. **Full approval.** Called premarket approval (PMA) by the US regulator (FDA).

**A real example of this route.** The NeuroPace RNS System was approved by the US regulator (FDA) in 2013, as approval
P100026. (Public record)

**Typical time and cost of this route.** About 6.5 years and about $65 million of evidence. These are historical
middle values for planning; real programmes vary widely. (Teaching picture)

### Evidence it would need

- Scanner heating tests to the ASTM F2182 method, a standard way to measure heating near implants.
- Seizure detection checked on real recorded brain signals, with its false alarm rate.
- Proof that the graphene contacts and sealed case last for years in the body.
- Battery life tests, sped up in the lab.
- Electrical and implant safety standards, such as ISO 14708-3 for implanted nerve stimulators.
- Software and cyber security records, and a quality system for making medical devices.
- Results from the early and the large test in people.

**Getting paid.** Medicare already pays hospitals for this kind of skull implant surgery, under payment group MS-DRG
023. (Public record) Our implant would still need its own approval before any payment. Our data names the main barrier: paying for a large test against NeuroPace's more than 10 years
of data after approval.

## 7. Known and not known yet

### Known

| What | Figure | Label |
|---|---|---|
| Time to spot a seizure | 62 milliseconds or less, on a computer model only | Our calculation |
| Scanner heating | Under 0.5 degrees Celsius in a 3 tesla scanner, in our model only | Our calculation |
| Battery life | 10 years, in our model; no battery has been built | Our calculation |
| NeuroPace RNS System | Approved by the US regulator (FDA) for adults with focal epilepsy drugs do not control (P100026) | Public record |
| NeuroPace's later study | Study NCT02403843 followed 324 patients after approval | Public record |
| NeuroPace's reported result | Half of patients had seizures cut by 82% or more after 3 years or more | Public record |
| Inbrain Neuroelectronics | Uses graphene. Holds a US regulator (FDA) Breakthrough Device designation for Parkinson's disease, which speeds review; it is not an approval | Public record |
| Hospital payment group | MS-DRG 023 already covers this kind of skull implant surgery | Public record |
| Example system price | $42,000 | Teaching picture |
| Example review software price | $1,200 a year per clinician | Teaching picture |
| Example money to first sale | About $58 million | Teaching picture |
| Example time to first sale | About 64 months | Teaching picture |

### Not known yet

- Whether the detector works as well on real brain signals as in our model, and its false alarm rate.
- Whether nanoporous graphene contacts last 10 years in the body.
- Whether scanner heating stays under the line in real bodies and real leads.
- How data leaves the implant.
- Cost to make one implant.
- Whether patents block us. Our patent notes call responsive seizure stimulation a crowded area.
- Which hospitals would run the tests in people.
- The public source for "one in three patients keep having seizures".

## 8. Top risks, and a cheap first test for each

| Risk | Cheapest first test |
|---|---|
| Too many false alarms | Run the detector on public recorded seizure data and count false alarms per day. |
| Leads may heat in scanners | Heat test a dummy implant in a gel model of the body, to the ASTM F2182 method. |
| Graphene contacts may wear out | Age contacts in warm salt water and pulse them millions of times. |
| Battery may not last 10 years | Feed the power model with the false alarm counts from the first test. |
| Doctors may not switch | Ten interviews with epilepsy doctors who already use the NeuroPace system. |
| Patents may block us | A professional search on detection, sealing and chip designs before building. |
| Parts take too long to get | Ask two suppliers of sealed wire openings (feedthroughs) for lead times. Our notes say about 26 weeks (Teaching picture). |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Detector tested on public recordings; ten doctor interviews; patent search. |
| 3 to 6 | First graphene contact samples; ageing tests begin in warm salt water. |
| 6 to 9 | Dummy implant heat tested in a gel body model; first screens tested on paper. |
| 9 to 12 | An early meeting with the US regulator (FDA); quality system started. |
| 12 to 18 | Bench prototype of implant and leads; a plan for animal safety tests. |

## 10. Open questions for the owner

1. What public source backs "one in three patients keep having seizures despite drugs"? Until it is linked, the page
   does not show the figure.
2. How should data leave the implant: a wand held over the head, or a wireless link? This shapes the patient screens.
3. Is seizure prediction meant for a later version, or should the first version include it?
4. Should we share the sealed case and its wire openings with our other implant ideas, as our supply notes suggest?
5. Which hospital would we approach first for the early test in people? Our notes name UC San Francisco only as a
   possible fit.
6. How do we compete with more than 10 years of NeuroPace data? Is scanner safety enough of a reason to switch?
