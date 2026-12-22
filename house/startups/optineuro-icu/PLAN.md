# OptiNeuro ICU: end-to-end plan

OptiNeuro ICU is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the public US list of tests in people.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number for planning, not a sale, a price list or a measured result.

Facts come only from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/optineuro-icu.html`) and
its slide show (`docs/decks/optineuro-icu.html`). Anything else is marked "not known yet".

## 1. What it is, in one line

A soft cap that shines timed pulses of weak light through the head. The aim is to let an intensive care team watch
brain blood oxygen at the bedside, without surgery.

The method is time-domain functional near-infrared spectroscopy (TD-fNIRS). In plain words: it times each pulse of
near-infrared light, the kind just past red that the eye cannot see. Light that comes back late has travelled deeper,
so it carries news from the brain rather than the scalp.

## 2. Who it is for, and the problem

**Patients.** Adults in intensive care after a stroke or a brain injury. Many cannot speak or move, so they cannot say
when something is wrong.

**Clinicians.** Nurses and doctors in a neuro intensive care unit (a hospital ward for the most ill brain patients).

**Buyers.** Neuro intensive care directors and hospital value analysis committees. A value analysis committee is the
hospital group that decides which products the hospital buys.

**The problem.** These patients can suffer silent drops in brain blood flow. Our data says today's options need a hole
drilled in the skull for a probe, or a trip to a scanner. Moving an unstable patient to a scanner carries its own risk.
Brain oxygen monitors that use light already exist, and our notes name them as the nearest kind of device (section 6).
Whether this cap would do better than them is not known yet.

**Why it is hard.** Near-infrared light scatters heavily in hair and bone. To separate brain blood flow from scalp blood
flow, the system must time light in picoseconds. A picosecond is a millionth of a millionth of a second.

## 3. The product

**Device.**

- A single-use soft cap with light sources and light detectors. A new cap is used for each intensive care stay.
- A bedside monitor that sends the light pulses, times them and shows the results.
- Built-in heart-beat checks: a good contact shows the pulse of the heart in the light signal.
- Laser safety interlocks: automatic shut-offs that stop the light if the cap lifts or a limit is reached. The limits
  come from a US laser safety standard for eyes and skin (ANSI Z136.1).

**Software.**

- A signal quality check that hides any reading it cannot trust, rather than showing a wrong number.
- A brain oxygen trend for each side of the head, over hours.
- An alert when the trend drops.
- An automatic report for the hospital that estimates cost savings. The method behind this report is not known yet.

**How it is used.** A nurse places the cap at the bedside. The monitor checks contact and light safety. The care team
then watches the trend during the stay. The cap is thrown away when the stay ends.

## 4. Product UX: screens and steps for each user

Accessibility rules for every screen:

- Alerts use words, a sound and a shape; never colour alone.
- Large type that can be read from the foot of the bed.
- Touch targets big enough for gloved hands.
- Every screen works with the monitor's buttons as well as by touch.
- A missing reading shows as a hatched gap with the words "No reading", never as zero.

### 4.1 Bedside nurse

| Step | Screen | What it shows | The one action |
| --- | --- | --- | --- |
| 1 | Start | The patient's name from the hospital record, and the cap size to use | Confirm the patient |
| 2 | Place the cap | A drawing of the head with where each sensor sits | Press "Cap is on" |
| 3 | Contact check | Each sensor as a tile: good, weak or no contact, in words | Adjust the sensor named on screen |
| 4 | Light safety check | Whether the light is safe to start, and why if not | Start the light |
| 5 | Watching | The trend for each side, and the time of the last good reading | Mark an event, such as "patient turned" |
| 6 | End of stay | A summary to save to the patient record | Save, then remove and throw away the cap |

What the nurse sees when something goes wrong:

- **Weak contact:** "Sensor 3 is not touching the skin. Move hair aside and press gently." The trend shows a gap.
- **Cap lifted:** "Light paused: the cap lifted from the skin." The light stays off until contact returns.
- **Reading not trusted:** the trend greys out with the words "No reading: signal not clear".
- **Cap past its use:** "This cap has been used. Fit a new cap."
- **Power loss:** what happens is not known yet.

### 4.2 Neuro intensive care doctor

| Step | Screen | What it shows | The one action |
| --- | --- | --- | --- |
| 1 | Ward view | Every monitored bed, with any active alert at the top | Open a bed |
| 2 | Patient trend | Hours of brain oxygen on each side, with nurse event marks | Choose a time window |
| 3 | Alert detail | When the drop began, how large it is, and whether the signal was trusted | Acknowledge, and note the action taken |
| 4 | Handover | A short summary for the next shift | Sign the handover |

What the doctor sees when something goes wrong: gaps in the trend stay visible, with the reason written beside them. The
system never fills a gap with a guess.

### 4.3 Patient and family

Most patients will be too ill to take part in choices. Families meet the device first.

| Step | What they get | The one action |
| --- | --- | --- |
| 1 | A one-page leaflet in plain words: what the cap does, that it uses light, not surgery | Ask the nurse questions |
| 2 | A bedside card that says what the cap is and what any sound means | None needed |

The leaflet must say the cap is one tool among many, not a promise of a better outcome.

### 4.4 Hospital buyer (value analysis committee)

| Step | What they see | The one action |
| --- | --- | --- |
| 1 | A plain summary of the evidence, including what is not known yet | Decide whether to run a pilot |
| 2 | A cost report from the system, with its method and its limits | Review it against their own data |

### 4.5 Hospital technical staff

| Step | What they do | The one action |
| --- | --- | --- |
| 1 | Connect the monitor to the hospital network and patient records | Approve the connection |
| 2 | Run the daily self-test | Confirm it passed, or log a fault |

How the monitor links to patient records is not known yet.

## 5. First version scope

**In:**

- One bedside monitor and one single-use cap for adults.
- Brain oxygen trend for each side of the head.
- Contact check, heart-beat check and laser safety shut-offs.
- Alerts when the trend drops, and a handover summary.

**Out (for later, or never):**

- Children and newborns.
- Any automatic treatment decision. The system only shows information to clinicians.
- Use at home or in an ambulance.
- Mixing in brainwave readings (EEG, electroencephalography: electrical activity read from the scalp).
- The automatic cost-savings report, until its method has been checked.

## 6. Path to approval, in plain words

Our data aims at the US regulator (FDA) as a moderate-risk device, called Class II. Two routes are possible:

- **510(k):** show the US regulator (FDA) that the device is as safe and works as well as one already allowed for sale.
  Our notes point to brain oxygen monitors that use light as the nearest kind of device. No single device has been
  chosen.
- **De Novo:** a route for a new kind of moderate-risk device with no close match already on sale.

Which route fits is not known yet. A pre-submission meeting with the US regulator (FDA) would answer it.

Evidence it would need:

- Light safety for eyes and skin, against the laser standard.
- Electrical safety and safe use alongside other intensive care equipment.
- Bench tests on head-like models that show it can tell brain light from scalp light.
- Tests in people that compare its readings with an accepted reference method.
- Usability tests with real nurses in a mock intensive care room.
- Software and cyber security records.
- A quality system for making medical devices (ISO 13485, the international standard for it).

Hospitals also need proof that it shortens intensive care stays, which needs larger tests in people. Our data names
this as the main barrier to getting paid.

## 7. Known vs not known yet

**Known (from our files):**

- The idea exists only as computer models of how light travels through the head, timed in picoseconds. **Our
  calculation.**
- Laser safety limits from the US laser standard are built into the model. **Our calculation.**
- A real company, Kernel, sells timed-light headsets for research, not for diagnosis. **Public record.**
- A real company, Ceribell, makes a quick intensive care brainwave (EEG) system. It is allowed for sale by the US
  regulator (FDA) through several 510(k) clearances. **Public record.**
- Ceribell's multi-centre intensive care study, NCT03534258 on the public US list of tests in people, is marked
  completed. It tests a brainwave device, not a light cap, and is not our study. **Public record.**
- Our data links three research items, one paper and two conference sessions, and all are lab work only. **Public
  record.**
- One 2019 lab paper on imaging deep inside the body with sound could one day compete. **Public record.**

**Not known yet:**

- Whether the cap reads the brain well enough through adult hair and skull in real patients.
- How early it could spot a drop, if at all. The claim of "hours earlier" in our notes is a hope, not a result.
- Whether it shortens intensive care stays or saves money.
- Which approval route fits.
- Unit cost to make the cap and monitor.
- How it links to hospital patient records.
- Test sites. No hospital has agreed to anything.
- Whether patents block it. Our patent check covered chips and wireless power, not light timing.

**Example numbers (Teaching picture only):**

- Bedside monitor: $35,000 each. **Teaching picture.**
- Single-use cap: $220 per intensive care stay. **Teaching picture.**
- Possible hospital saving: $6,000 to $12,000 per monitored patient. **Teaching picture.**
- Money to first sale: about $14 million. **Teaching picture.**
- Time to first sale: about 22 months. **Teaching picture.**
- Single-use cap supply time: about 10 weeks. **Teaching picture.**

**A real figure that is not ours:**

- Ceribell's extra Medicare payment for new technology is up to $2,171 per case, from 1 October 2026. **Public
  record.** We have not applied for this payment. Whether OptiNeuro ICU could ever qualify is not known yet.

## 8. Top risks, and a cheap first test for each

| Risk | Cheap first test |
| --- | --- |
| Light cannot reach the brain well through adult hair and thick skull | Bench test on layered head-like models with hair samples, before any person |
| Scalp blood flow fools the reading | Bench test that changes only the "scalp" layer and checks the brain reading stays still |
| Laser light harms eyes or skin | Measure light output against the standard on the bench; test the shut-offs a thousand times |
| Nurses find the cap slow or hard to fit | Timed fitting trials on mannequins with intensive care nurses |
| Alerts add to alarm fatigue (staff tune out too many alarms) | Replay recorded trends to clinicians and count false alerts |
| Hospitals will not pay for a single-use cap inside fixed payments per diagnosis | Ten interviews with value analysis committees before building the cost report |
| The approval route is unclear | One pre-submission meeting with the US regulator (FDA) |
| Patents block the light timing method | A paid patent search on light timing methods |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
| --- | --- |
| 0 to 3 | Bench model of head layers; ten buyer interviews; patent search on light timing |
| 3 to 6 | First lab prototype of cap and timing unit; light safety measured on the bench |
| 6 to 9 | Mannequin fitting trials with nurses; first screen designs tested on paper and screen |
| 9 to 12 | Pre-submission meeting with the US regulator (FDA); quality system started |
| 12 to 18 | Design frozen for safety testing; a plan for a first small test in people, with ethics review |

## 10. Open questions for the owner

1. Should the first version include brainwave (EEG) readings, or stay light-only?
2. Is the first buyer the stroke centre or the trauma centre?
3. How much of the cost-savings report should exist before outcome data exists?
4. What reference method should the first test in people compare against?
5. Build the timing electronics ourselves, or buy them in?
6. Is a test site already in mind? Our notes list one target hospital, with no contact recorded.
