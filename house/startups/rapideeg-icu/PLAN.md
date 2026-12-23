# RapidEEG ICU: end-to-end plan

RapidEEG ICU is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the public US list of tests in people.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number or goal for planning, not a sale, a price list or a measured result.

A few items come only from our data file and we have not rechecked them. Those are marked "reported in our data
file, not yet rechecked" instead of a label.

Facts come only from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/rapideeg-icu.html`) and
its slide show (`docs/decks/rapideeg-icu.html`). Anything else is marked "not known yet".

## 1. What it is, in one line

A single-use dry headband that a bedside nurse could fit in minutes (our goal). A remote brain doctor would then check
a patient in a coma for silent seizures.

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

**The problem.** Non-convulsive seizures are seizures with no shaking, so nobody at the bedside can see them. Only a
brainwave test can find them. We believe they are common in coma. We also believe few community hospitals have a
brainwave technician on duty around the clock. Neither belief is sourced yet.

**How it would differ from the rival on sale.** Not decided yet. A rival bedside system, Ceribell's, is reported to be
on sale (section 7). We would start from a dry band one nurse fits, and a doctor's signed answer for one stretch only.
We have not compared these with Ceribell's system.

**Why it is hard.** Intensive care rooms are electrically noisy, and patients move. Our goal is for the band to go on in
about five minutes, with no gel mess, while keeping false seizure alarms low.

## 3. The product

**Device.**

- A single-use dry headband with built-in sensors. A new band is used for each patient. The number of sensors is not
  known yet.
- A bedside hub that records the brainwaves, checks each sensor's contact and shows a trace (the brainwave line on
  the screen).

**Software.**

- A sensor contact check that names any sensor not touching the skin well.
- A fixed-rule seizure check ("deterministic seizure triage" in our notes). It flags stretches that may be seizures.
  The same input always gives the same answer; it does not learn or change after sale.
- Remote review: the trace goes to a brain doctor, who makes the call. The hub never decides treatment.

**How it is used.** A nurse fits the band at the bedside. The hub checks contact and starts recording. Flagged
stretches go to a remote brain doctor, who confirms or rejects them and sends a signed note back. The band is thrown
away afterwards.

## 4. Product UX: screens and steps for each user

Everything in this section is our design proposal. No screen has been built. None has been tried by a nurse, a doctor
or a family. Section 4.11 lists the guesses we still need to test.

Five rules run through every screen:

- One main action per screen, on one large button.
- No typing at the bedside. The nurse scans or picks from a short list.
- Every alert uses words, a sound and a shape, never colour alone.
- The hub never says "no seizure" on its own. Only a doctor's signed answer can, and only for one stretch. Before that, it says "No flag so far. Doctor review still needed."
- The hub never gives treatment advice. A doctor decides.

### 4.1 Who uses it, and where

| Person | Where and when | What makes it hard |
|---|---|---|
| Bedside nurse | Intensive care or emergency room, often at night | Gloves on, several patients, alarms all around, tired |
| Remote brain doctor | At home or in another hospital, often at night | Many hospitals at once, small screen, woken from sleep |
| Patient | In a coma in the bed | Cannot see, speak, move or agree to anything |
| Family | At the bedside | Worried, new to brainwave tests, may read little English |
| Hospital buyer and technical staff | Office and equipment room | Need facts they can check, and a hub that fits their network |

### 4.2 Bedside nurse: first use

1. **Practice mode.** The hub has a practice mode for a foam head. Every practice screen carries the words "PRACTICE:
   not a patient". Nothing is sent to a doctor.
2. **Three picture steps.** Training is the same three picture steps the nurse will see on real shifts. There is no
   separate manual to learn first.
3. **Sign-off.** A trainer ticks the nurse off after one practice fitting. The planned length of training is not known
   yet.

### 4.3 Bedside nurse: each check

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Start | Self-test result and a large "New check" button | Tap "New check" |
| 2. Patient | Name, record number and age, read from the wristband. Also an "Unknown patient" button (see 4.8). | Scan the wristband, then tap "Yes, this patient" |
| 3. Reason | A short list: "Not waking", "Odd eye or face movements", "After a seizure", "Other" | Pick one reason. It can be changed later from step 7. |
| 4. Band | Band size and "New band" once the pouch code is read | Scan the band pouch |
| 5. Fit | A head drawing in three numbered picture steps | Tap "Band is on" |
| 6. Contact check | Each sensor by place, in words: "Left forehead: good" | Press on the sensor the screen names |
| 7. Recording | Time recorded, "Sent to brain doctor on duty: waiting" and "No flag so far. Doctor review still needed." | Tap "Mark event" and pick from a list. Tap "Change" on a mark or the reason to fix it. |
| 8. Possible seizure | "Possible seizure at 02:14. Doctor asked at 02:14. This is not a diagnosis." | Tap "Seen". Call your unit's doctor or emergency team if breathing, colour or movement changes, and follow the hospital's own seizure plan. |
| 9. Doctor's answer | The doctor's signed note, in full, with time and name | Tap "Read", then follow the hospital's own plan |
| 10. End | A summary for the patient record | Tap "Stop and save". The hub asks "Stop recording for this patient?" with "Yes, stop" and "Keep recording". Then remove and throw away the band. |

**Step 6, how it ends.** Our proposal is to warn, not block (open question 10). We think a short delay to a brainwave check
costs more than one weak sensor.

- All sensors good: the screen says "All sensors good. Recording started." The hub moves to step 7 by itself.
- A sensor still weak after 2 tries: the screen says "Left forehead still weak." It offers two buttons.
- "Start anyway" records, and shows that sensor's missing stretch as striped, so the doctor knows it is missing. The
  doctor sees "1 sensor weak" on the trace.
- "Fit a new band" goes back to step 4.
- Fewer than half the sensors good: "Start anyway" is not offered. The screen says "Too few sensors touching. Fit a
  new band."

**From step 2 on, always on screen.** A strip at the top reads "Brain doctor on duty: [number]". It shows on every screen from step
2 to step 10. The nurse never has to hunt for the number.

**Two doctors, two names.** The brain doctor on duty reads the trace from afar. Your unit's own doctor is the ward
doctor at the bedside. Every screen names which one it means.

**Step 8, if nobody taps "Seen".** The possible-seizure screen stays on top of every other screen. Its tone repeats
every 30 seconds. After 3 minutes the tone gets louder. Recording carries on throughout. These times are our proposal.

**Step 8, if the link is down.** The doctor has not been asked, so the screen does not say so. It reads: "Possible
seizure at 02:14. Brain doctor not reached: link down. Call the brain doctor on duty: [number]. This is not a diagnosis." Once the
link returns, the hub sends the flag and the screen changes to "Doctor asked at [time]".

**Step 8, a mistaken "Seen".** "Seen" only stops the tone. The flag stays on screen and on the handover
card, and the doctor is still asked. A mistaken tap cancels nothing.

**Step 8, what the nurse does while waiting.** The screen also says: "While you wait: stay with the patient and follow
the hospital's own seizure plan."

**Step 9, what the nurse sees for each of the doctor's 3 choices.**

| Doctor's choice | Words on the hub | Next action for the nurse |
|---|---|---|
| Seizure seen | "Doctor saw a seizure at 02:14. Follow the hospital's own plan. Recording continues." | The seizure tone plays. Tap "Read" and act on the plan. |
| No seizure in this stretch | "Doctor saw no seizure from 02:05 to 02:20. Only for this stretch. Monitoring continues." | Tap "Read". Keep watching the patient. |
| Cannot tell: signal poor | "Doctor could not tell: signal poor. Check the band fit. Recording continues." | Tap "Read", then press on each sensor the screen names |

**Pause: band off for a scan, a transfer or a wash.** From step 7 the nurse can tap "Pause". They pick a reason:
"Scan or transfer", "Washing", "Skin care", "Other".

- The screen says "Paused at 03:05. Not recording. Doctor told."
- After 30 minutes paused, the hub gives the reminder tone: "Still paused: 30 minutes. Not recording."
- To restart, the nurse taps "Band back on" and scans the wristband again. Then the hub asks "Same band" or "New band".
- "Same band" goes to step 6, the contact check. "New band" goes to step 4, the band scan.
- The trace shows the pause as a striped stretch with its reason, so the doctor knows it is missing. It never shows
  a calm flat line.

**Turning the patient** needs no pause. The nurse marks it with "Mark event".

The event list in step 7 is short: "Patient turned", "Suction", "Drug given", "Family touching head", "Other". These
marks help the doctor tell movement from a seizure.

Our goal is about five minutes to fit the band. Our computer model gives 4.2 minutes; no nurse has tried it (Our
calculation).

### 4.4 Remote brain doctor

First use: the doctor signs in with the hospital's own account. A short tour runs on a sample recording marked "SAMPLE:
not a patient".

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Alert | On phone or laptop: "New flag. Bed 4, [hospital]. Waiting 2 minutes." | Open it |
| 2. Review list | Every waiting recording, flagged first, with waiting time | Open the top recording |
| 3. Trace view | The trace opens at the flag. Nurse marks and signal quality sit on the same timeline. | Step through flags with the arrow keys |
| 4. Decision | Three choices: "Seizure seen", "No seizure in this stretch", "Cannot tell: signal poor" | Pick one and add a short note |
| 5. Send | The note as the nurse will see it | Tap "Sign and send" |
| 6. Delivery | "Delivered to Bed 4 at 02:31", or "Not delivered yet. Phone the unit: [number]." | Phone the unit only if not delivered |

"Cannot tell" is a real choice on purpose. A forced yes or no on a poor trace would be unsafe.

**If no doctor opens the alert.** The waiting time on the alert keeps counting up. At a wait set by each hospital (our proposal; open question 9), two
things happen at once:

- The alert goes to a backup doctor named at setup: "Not opened by the brain doctor on duty. Bed 4 waiting 10 minutes."
- The hub tells the nurse: "No brain doctor answer yet. Call the brain doctor on duty: [number]."

The nurse's phone call is the last safety net. The hub never waits in silence.

### 4.5 Handovers between people

| Handover | What passes across | How the person confirms |
|---|---|---|
| Nurse to doctor | Patient age, reason for the check, event marks, sensor quality, pauses | Sent with the recording; the nurse does nothing extra |
| Doctor to nurse | The signed note, in full | The answer tone, or the seizure tone for "Seizure seen", plays until a nurse taps "Read" (see 4.9) |
| Nurse to next nurse, at shift change | A one-screen card: time on, flags, doctor answers, weak sensors, pauses, last skin check | The new nurse scans their badge and taps "I am taking over" |
| Nurse to family | A one-page leaflet and a bedside card | The nurse hands them over and answers questions |
| Hub to technical staff | Daily self-test result and any logged fault | Staff tap "Checked" or "Fault logged" |

**If no new nurse taps "I am taking over".** The hub keeps the last nurse's name on screen and keeps recording.
Fifteen minutes after the shift change time, the card shows "No nurse has taken over Bed 4." The reminder tone plays
every 2 minutes until a badge is scanned. Shift times come from the hospital at setup.

### 4.6 Patient and family

1. **Leaflet.** One plain page: "This band reads brainwaves. It sends nothing into the head." It also says the band is
   one tool, not a promise of a better outcome.
2. **Bedside card.** Printed on the hub's side: what the band is, and what each sound means. "Three rising notes: the hub
   has flagged a possible seizure, or the doctor has seen one. The nurse and doctor are checking. Two low notes:
   the nurse needs to check the band or the hub. One soft note: the doctor has replied." The card ends: "Ask the nurse for an
   interpreter." It shows the same line as a picture of a speech bubble.
3. **Ask a person.** The one action for a family member is to ask the nurse. There is no family screen.

The patient is in a coma and does nothing. Each hospital's own rules decide who can agree to the test for the patient.

**Skin check under the band.** The hub shows: "Skin check due: lift the band edge and look. Tap 'Skin OK' or 'Skin
red'." There is no sound; the message waits on screen.

- "Skin OK" logs the time on the handover card.
- "Skin red" shows: "Skin red logged. Follow the hospital's skin care plan. Tell your unit's own doctor." This means the ward doctor, not the brain doctor.
- How often the check comes up is not known yet. Skin tests will set it.

### 4.7 Hospital buyer and technical staff

| Step | What it shows | The one action |
|---|---|---|
| 1. Evidence sheet | What is known and not known yet, with an evidence label on every figure | Decide whether to run a pilot |
| 2. Setup | Network test, the on-call and backup doctors' numbers, the wait before escalation (our proposal; open question 9), shift times | Tap "Run setup test" |
| 3. Daily self-test | "Passed" or "Failed", with the date | Tap "Checked", or log a fault |
| 4. Monthly summary | Checks run, bands used, flags and link drops (planned; no figures exist) | Export it |
| 5. Link to patient records | Not known yet | Not known yet |

### 4.8 When something goes wrong

Each message below is our proposed wording, shown on the hub exactly as written. Each has a safe fallback.

| Problem | Exact words on screen | Safe fallback |
|---|---|---|
| No wristband, or it will not scan | "Wristband not read. Pick 'Unknown patient' and give the check code (for example 'Unknown patient K7') to the doctor by phone." | The hub gives a check code, such as "Unknown patient K7". The doctor joins it to the record later. |
| Band pouch will not scan | "Band code not read. Scan again, or open a new band pouch." | The hub will not record on a band it cannot check |
| Weak contact | "Left forehead sensor is not touching the skin. Move hair aside and press gently." | Other sensors keep recording; the missing stretch shows as striped |
| Still weak after 2 tries | "Left forehead still weak. Start anyway, or fit a new band." | "Start anyway" records, the missing stretch shows as striped and the doctor is told |
| Too much noise | "No check: signal not clear. Recording continues." | A striped stretch the doctor knows is missing, never a calm flat line |
| Link to doctor lost | "Remote review paused. Recording continues on this hub. Call the brain doctor on duty: [number]." | The hub stores the recording and sends it when the link returns |
| No doctor answer | "No brain doctor answer yet. Call the brain doctor on duty: [number]." | Shown after a wait set by each hospital (our proposal; open question 9); a backup doctor is alerted too |
| Used or old band | "This band has been used or is out of date. Fit a new band." | The hub will not record on it |
| Wrong patient | "Wristband does not match this check. Scan again or start a new check." | Shown when the wristband scanned after a pause is not this check's patient. Nothing is sent until the match is fixed. |
| Battery low | "Battery low. Plug in the hub." | What happens on full power loss is not known yet |
| Hub fault | "Hub failed its self-test. Do not use. Call technical staff: [number]." | At the start, the "New check" button is greyed out and labelled "Not available". If the hub fails during recording, the screen, the recording and the doctor alert are not known yet. |

### 4.9 Accessibility for the real users

- **Tired nurses at night.** A dim night screen that brightens only for an alert. Large type, readable from the foot of
  the bed. One action per screen, so nothing must be remembered.
- **Gloved hands.** Large buttons that work with gloves. Scanning replaces typing.
- **Alarm fatigue.** The hub has only the three sounds listed below. Each must differ from other intensive care
  monitors.
- **Colour blindness.** Words and shapes carry every state; colour only repeats them.
- **Doctors.** Keyboard-only review, zoom, and a high-contrast trace for a dark room.
- **Families.** A plain leaflet and a large-print copy. The bedside card says "Ask the nurse for an interpreter".
  Which other languages come first is not known yet.
- **Patient.** No hands, no voice, no sight. The design asks nothing of the patient.

**The hub's only sounds.** This is the one list. The tone shapes are our proposal and untested.

| Sound | When it plays | How it repeats | How it stops |
|---|---|---|---|
| Seizure tone: three rising notes | Possible seizure (step 8), and the doctor's answer "Seizure seen" (step 9) | Every 30 seconds, louder after 3 minutes | A nurse taps "Seen", or "Read" for the answer |
| Check tone: two low notes | Lost signal, lost link, no doctor answer, battery low, still paused, no nurse taken over | Every 2 minutes | A nurse taps the message. This quiets it for 5 minutes only. If the cause is still there, the tone and message come back every 5 minutes until it is fixed. |
| Answer tone: one soft note | The doctor's answer "No seizure in this stretch" or "Cannot tell: signal poor" (step 9) | Every minute | A nurse taps "Read" |

The skin check and the end of a check make no sound.

### 4.10 Left out of the first version, and why

| Left out | Why |
|---|---|
| A family app or family screen | A worried family needs a person, not a screen |
| Any "all clear" message | The hub cannot rule out a seizure |
| Treatment advice on screen | A doctor always decides |
| Free-text typing at the bedside | Slow and error-prone with gloves; pick lists instead |
| Direct link into patient records | Every hospital differs; a printable summary comes first |
| Settings to turn alarms off | A silenced alarm could hide a real flag |
| Children and newborns | Different head sizes and different seizure patterns |
| Many languages | English first, with an interpreter through the nurse; the next languages are not known yet |

### 4.11 Untested UX guesses, and the cheapest test for each

| Guess | Cheapest test |
|---|---|
| Nurses can fit the band from three picture steps | Paper steps and a foam head; 5 intensive care nurses, timed, talking aloud |
| The night screen is readable from the foot of the bed | A printed screen at 2 metres in a dim room; 5 nurses |
| The problem messages tell nurses what to do next | 11 message cards; ask 5 nurses "What would you do now?" |
| "This is not a diagnosis" neither scares nor falsely calms | Card test with 5 nurses and 5 lay volunteers |
| Warn, not block, is right for a weak sensor | Show the "Start anyway" card to 5 brain doctors and 5 nurses; ask if they would accept the gap |
| The unknown-patient flow works with no typing | Card test with 5 emergency room nurses: "What would you do now?" |
| Nurses read "No seizure in this stretch" as limited, not as all clear | Card test with 5 nurses: "What would you do now?" Count anyone who would stop watching |
| Doctors accept a "Cannot tell" choice | A clickable mock-up on public recordings; 5 brain doctors, 30 minutes each |
| The event list covers what nurses really do | Ask 5 nurses to list events from their last night shift |
| The three tones stand out from other monitors, and from each other | Play recorded ward sounds with the three test tones to 5 nurses |
| The shift handover card is enough | Role-play a handover with a paper card; 3 pairs of nurses |
| Families find the interpreter line and the leaflet clear | Leaflet and bedside card test with 5 lay volunteers, explained back in their own words |
| Buyers understand the evidence sheet | 5 buyers read it, then explain it back in their own words |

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

Our notes name Ceribell's quick bedside brainwave systems as the nearest match. Our data file says Ceribell, a real company, has
several 510(k) clearances from the US regulator (FDA) for these systems. It lists three 510(k) numbers: K241589,
K251936 and K261101 (reported in our data file, not yet rechecked). The file says they were checked against the FDA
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
(CPT means Current Procedural Terminology) for setting up continuous brainwave monitoring (reported in our data file, not yet rechecked). Whether
insurers would pay it for this band is not known yet. Medicare, the US public health insurer for older people, also has
an extra new-technology hospital payment. Ceribell's delirium monitor (delirium is sudden confusion) won up to
$2,171 per case from 1 October 2026 (reported in our data file, not yet rechecked). Whether
this idea could get it is not known yet. Our data names the main barrier: hospital buying committees accepting a
per-patient band price.

## 7. Known vs not known yet

**Figures we have, with their labels.** None of these is a measured result.

| Item | Value | Label |
|---|---|---|
| Fitting time in a computer model of a nurse | 4.2 minutes; no nurse has tried it | Our calculation |
| Detection target for long silent seizures (non-convulsive status epilepticus) | 94 in 100; a goal, not a result | Teaching picture |
| False alarm limit | No more than 0.25 per hour (one every four hours); a goal, not a result | Teaching picture |
| Ceribell's study NCT03534258 (DECIDE) | Marked completed on the public US list of tests in people; not ours | Public record |
| Example hub price | $12,000 (example price, not live) | Teaching picture |
| Example band price | $145 per patient (example price, not live) | Teaching picture |
| Example cost of a helicopter transfer the band might avoid | $25,000 or more; not sourced or measured | Teaching picture |
| Example money needed to first sale | About $8 million | Teaching picture |
| Example lead time to make hospital single-use sensors | 10 weeks | Teaching picture |

**Reported in our data file, not yet rechecked.** Ceribell, a real company, has quick bedside brainwave systems
allowed for sale by the US regulator (FDA). We have not checked the FDA database ourselves.

**Not known yet.**

- How long it would take to reach a first sale. Our 18-month plan ends before any FDA filing.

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
| A strong rival is reported to be on sale (not yet rechecked) | Ask ten brain doctors what would make them switch, before building. |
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
3. Is a rival to a product reported as approved and selling (not yet rechecked) the right first target, or should we pick a gap it does not cover?
4. Which public, expert-read brainwave recordings may we use to test the flag, and on what terms?
5. Our data file says the 510(k) numbers were checked, but its link points elsewhere. Who rechecks them on the public US
   database?
6. Do we want to pursue the extra Medicare new-technology payment, given it needs its own decision?
7. Which possible test centre, if any, should we approach first?
8. Should the doctor's review screen live inside existing tele-neurology software, or be our own screen?
9. Who sets the wait before "No doctor answer yet" appears and a backup doctor is alerted: us, or each hospital?
10. Should a weak sensor block the start of recording, or only warn? Our proposal in 4.3 is to warn. Brain doctors
    should confirm it.

## Page identity (kept in step with docs/startups/rapideeg-icu.html)

The page's mark, voice and order of sections are set in `house/startups/rapideeg-icu/IDENTITY.md`. Voice: calm,
literal, brief. The mark is a flagged stretch: a brainwave line with a burst, a small flag and a bracket. FIG. 1 is the
bed drawing: the nurse fits the band, the hub asks, the remote doctor answers. FIG. 2 is "Follow one flag through one
night": the reader picks a time in a made-up half hour, and at 02:20 the doctor's answer. The page then shows what the
hub would say, using only the screen words in section 4. The doctor's answer chips read "Seizure seen", "No seizure in
this stretch" and "Cannot tell". At 02:14 the flag reaches the doctor. At 02:16 the link breaks: the hub shows "Remote
review paused", the doctor already has the 02:14 flag, and the recording since 02:16 is sent once the link returns. It
is a teaching picture, not data from any patient.
