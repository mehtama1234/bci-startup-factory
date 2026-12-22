# RapidEEG ICU: end-to-end plan

RapidEEG ICU is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the public US list of tests in people.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number for planning, not a sale, a price list or a measured result.

Facts come only from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/rapideeg-icu.html`) and
its slide show (`docs/decks/rapideeg-icu.html`). Anything else is marked "not known yet".

## 1. What it is, in one line

A single-use dry headband that a bedside nurse fits in minutes. A remote brain doctor then checks a patient in a coma
for silent seizures.

The method is electroencephalography (EEG): reading the brain's electrical activity, its brainwaves, from the scalp.
"Dry" means the sensors need no sticky gel.

## 2. Who it is for, and the problem

**Patients.** Adults in a coma in an intensive care unit (ICU, the hospital ward for the most ill patients) or in the
emergency room. They cannot show or say that something is wrong.

**Clinicians.** Bedside nurses, who would fit the band. Brain doctors (neurologists), who read the result, often from
far away through a tele-neurology group. Tele-neurology means brain doctors who review patients over a secure link.

**Buyers.** Emergency departments, community hospitals and intensive care units. Hospital value analysis committees
(the groups that decide what a hospital buys) and group purchasing organisations (shared buying groups for hospitals)
make the decision.

**The problem.** Many patients in a coma have non-convulsive seizures: seizures with no shaking, so nobody at the
bedside can see them. Only a brainwave test can find them. Most community hospitals have no brainwave technician on
duty around the clock.

**Why it is hard.** Intensive care rooms are electrically noisy, and patients move. Our goal is for the band to go on in
about five minutes, with no gel mess, while keeping false seizure alarms low.

## 3. The product

**Device.**

- A single-use dry headband with built-in sensors. A new band is used for each patient. The number of sensors is not
  known yet.
- A bedside hub that records the brainwaves, checks each sensor's contact and shows a trace.

**Software.**

- A sensor contact check that names any sensor not touching the skin well.
- A fixed-rule seizure check ("deterministic seizure triage" in our notes). It flags stretches that may be seizures.
  The same input always gives the same answer; it does not learn or change after sale.
- Remote review: the trace goes to a brain doctor, who makes the call. The hub never decides treatment.

**How it is used.** A nurse fits the band at the bedside. The hub checks contact and starts recording. Flagged
stretches go to a remote brain doctor, who confirms or rejects them and sends a signed note back. The band is thrown
away afterwards.

## 4. Product UX: screens and steps for each user

These screens are our design plan. None has been built or tested with users. Each screen has one main action.

### Bedside nurse

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Start | The patient's name and record number | Confirm the patient |
| 2. Fit the band | A head drawing showing where the band sits | Press "Band is on" |
| 3. Contact check | Each sensor as good, weak or no contact, in words | Adjust the sensor named |
| 4. Recording | Time recorded and review status | Mark an event, such as "patient turned" |
| 5. Possible seizure | The flag, and that the doctor has been asked | Call the doctor if the patient changes |
| 6. End | A summary for the patient record | Save, then remove and throw away the band |

### Remote brain doctor

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Review list | Every waiting recording, flagged ones first | Open a recording |
| 2. Trace view | The brainwave trace, flagged stretches and signal quality | Move to a flagged stretch |
| 3. Decision | The flag and the nurse's event marks | Confirm or reject, and write a note |
| 4. Report | The note, ready for the bedside team | Sign and send |

### Patient and family

| Step | What it shows | The one action |
|---|---|---|
| 1. Leaflet | A one-page plain guide: the band only listens; it sends nothing into the head | Ask the nurse questions |
| 2. Bedside card | What the band is and what each sound means | None needed |

The patient is in a coma and cannot take part. The leaflet must say the band is one tool, not a promise of a better
outcome.

### Hospital buyer and technical staff

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Evidence summary | What is known and not known yet | Decide whether to run a pilot |
| 2. Daily self-test | Whether the hub passed its checks | Confirm, or log a fault |
| 3. Link to patient records | Not known yet | Not known yet |

### When something goes wrong

| Failure | What the user sees |
|---|---|
| Weak contact | "Sensor 3 is not touching the skin. Move hair aside and press gently." The trace shows a gap. |
| Too much noise | A hatched gap with "No check: signal not clear". Never a calm, empty trace. |
| Link to the doctor lost | "Remote review paused. Recording continues. Call the doctor on duty." |
| Used band | "This band has been used. Fit a new band." |
| Power loss | Not known yet. |

No flag ever says "no seizure". The screen says "no flag so far, doctor review still needed".

### Accessibility

- Alerts use words, a sound and a shape, never colour alone.
- Type is large enough to read from the foot of the bed.
- Buttons are big enough for gloved hands.
- Leaflets in plain language; other languages are not known yet.

## 5. First version scope

**In.**

- One bedside hub and one single-use dry band, for adults.
- Sensor contact check and a brainwave trace on the hub.
- A fixed-rule flag for possible seizures.
- Sending the trace to a remote brain doctor, and a signed report back.

**Out.**

- Children and newborns.
- Any automatic treatment decision. A doctor always decides.
- Use at home or in an ambulance.
- Brain-state trends beyond seizures, such as confusion in intensive care.
- Self-learning software that changes after sale.

## 6. Path to approval, in plain words

We aim at the US regulator (FDA) as a moderate-risk device, called Class II. The planned route is a 510(k). It means
showing the US regulator (FDA) that the device is as safe and works as well as one already allowed for sale.

Our notes name Ceribell's quick bedside brainwave systems as the nearest match. Ceribell, a real company, has several
510(k) clearances from the US regulator (FDA) for these systems (**Public record**). Our data file lists three of
its 510(k) numbers: K241589, K251936 and K261101 (**Public record**). The file says they were checked against the FDA
database. The web link it gives points to a different company's record, so we have not rechecked them ourselves.

Whether the US regulator (FDA) accepts the match is not known yet. An early meeting (a "pre-submission") would ask.

**Evidence it would need.**

- Electrical safety beside other intensive care equipment.
- Skin safety for a band that touches the head.
- Bench tests of signal quality against a standard gel sensor.
- Seizure flag tests on recorded brainwaves already read by experts.
- Usability tests with nurses in a mock ward, timing each fitting.
- Software and cyber security records, and a quality system for making medical devices.
- Whether a test in people is needed for the 510(k) is not known yet.

**Being paid.** Our notes plan to use a hospital billing code that already exists. CPT 95700 is a US billing code
(CPT means Current Procedural Terminology) for setting up continuous brainwave monitoring (**Public record**). Whether
insurers would pay it for this band is not known yet. Medicare, the US public health insurer for older people, also has
an extra new-technology hospital payment. Ceribell's delirium monitor (delirium is sudden confusion) won up to
$2,171 per case from 1 October 2026 (**Public record**). That payment is granted to one product at a time; whether
this idea could get it is not known yet. Our data names the main barrier: hospital buying committees accepting a
per-patient band price.

## 7. Known vs not known yet

**Known.**

| Item | Value | Label |
|---|---|---|
| Fitting time in a computer model of a nurse | 4.2 minutes; no nurse has tried it | Our calculation |
| Detection target for long silent seizures (non-convulsive status epilepticus) | 94 in 100; a goal, not a result | Our calculation |
| False alarm limit | No more than 0.25 per hour (one every four hours); a goal, not a result | Our calculation |
| Ceribell, a real company | Quick bedside brainwave systems allowed for sale by the US regulator (FDA) | Public record |
| Ceribell's study NCT03534258 (DECIDE) | Marked completed on the public US list of tests in people; not ours | Public record |
| Example hub price | $12,000 | Teaching picture |
| Example band price | $145 per patient | Teaching picture |
| Example cost of a helicopter transfer the band might avoid | $25,000 or more | Teaching picture |
| Example money needed to first sale | About $8 million | Teaching picture |
| Example months to first sale | 14 | Teaching picture |
| Example lead time to make hospital single-use sensors | 10 weeks | Teaching picture |

**Not known yet.**

- Whether dry sensors give a clean enough signal in a real, noisy ward.
- Real detection and false alarm rates, in recordings or in people.
- How many sensors the band needs.
- Cost to make the band and the hub.
- Test sites. The slide show lists one possible academic test centre; whether anyone there has been contacted is not
  known yet.
- Whether sensor or electrode patents block the design.
- Whether the US regulator (FDA) accepts the nearest match.
- How the hub links to hospital patient records, and what it does on power loss.

## 8. Top risks and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| Dry sensors may be too noisy | Record side by side with gel sensors on volunteers' scalps in a noisy room. No patients. |
| The flag may miss seizures | Run it on public brainwave recordings already read by experts. |
| Too many false alarms | Replay long recordings and count false flags per hour. |
| Nurses may find it slow to fit | Timed fitting trials on mannequins with intensive care nurses. |
| The nearest match may be refused | Ask early, in a pre-submission meeting with the US regulator (FDA). |
| Hospitals may not pay per band | Ten interviews with hospital buying committees before setting a price. |
| A strong rival is already on sale | Ask ten brain doctors what would make them switch, before building. |
| Crowded electrode patents | A patent search on dry electrodes before the first lab band. |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Ten buyer interviews, ten doctor interviews and a patent search. |
| 3 to 6 | First lab band and hub; side-by-side noise tests with gel sensors. |
| 6 to 9 | Seizure flag run on expert-read recordings; mannequin fitting trials; paper screens. |
| 9 to 12 | An early meeting with the US regulator (FDA); quality system started. |
| 12 to 18 | Design frozen for safety tests; a plan for any test in people that is needed. |

## 10. Open questions for the owner

1. How many sensors should the first band have, and where on the head?
2. Should the first version sell with our own remote doctor service, or plug into existing tele-neurology groups?
3. Is a rival to an approved, selling product the right first target, or should we pick a gap it does not cover?
4. Which public, expert-read brainwave recordings may we use to test the flag, and on what terms?
5. Our data file says the 510(k) numbers were checked, but its link points elsewhere. Who rechecks them on the public US
   database?
6. Do we want to pursue the extra Medicare new-technology payment, given it needs its own decision?
7. Which possible test centre, if any, should we approach first?
