# OptiNeuro ICU: end-to-end plan

OptiNeuro ICU is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the public US list of tests in people.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number or drawing for teaching, not a sale, a price list or a measured result.

Facts come only from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/optineuro-icu.html`) and
its slide show (`docs/decks/optineuro-icu.html`). Anything else is marked "not known yet".

## 1. What it is, in one line

A soft cap that shines timed pulses of weak light through the head. The aim is to let an intensive care team watch
brain blood oxygen at the bedside, without surgery.

The method is time-domain functional near-infrared spectroscopy (TD-fNIRS). In plain words: it times each pulse of
near-infrared light, the kind just past red that the eye cannot see. Light that comes back late is more likely to have travelled deeper.
So it is more likely to carry news from the brain than from the scalp.

## 2. Who it is for, and the problem

**Patients.** Adults in intensive care after a stroke or a brain injury. Many cannot speak or move, so they cannot say
when something is wrong.

**Clinicians.** Nurses and doctors in a neuro intensive care unit (a hospital ward for the most ill brain patients).

**Buyers.** Neuro intensive care directors and hospital value analysis committees. A value analysis committee is the
hospital group that decides which products the hospital buys.

**The problem.** Our notes say these patients can suffer silent drops in brain blood flow, and that such drops can add to
brain damage. We have not checked this yet.
Our data says some of today's options need a hole
drilled in the skull for a probe, or a trip to a scanner. Moving an unstable patient to a scanner carries its own risk.
We have not checked these points or asked nurses about them yet.
Our notes say brain oxygen monitors that use light already exist. They name this kind, cerebral oximetry ("measuring
brain oxygen"), as the nearest kind of device (section 6). Source not checked here.
No single device has been chosen or checked.
Whether this cap would do better than them is not known yet.

**Why it is hard.** Near-infrared light scatters heavily in hair and bone. To separate brain blood flow from scalp blood
flow, our approach is to time light in picoseconds. A picosecond is a millionth of a millionth of a second.

## 3. The product

**Device.**

- A single-use soft cap with light sources and light detectors. A new cap is used for each intensive care stay.
- A bedside monitor that sends the light pulses, times them and shows the results.
- Built-in heart-beat checks: a good contact is designed to show the pulse of the heart in the light signal.
- Laser safety interlocks: automatic shut-offs that stop the light if the cap lifts or a limit is reached. Our notes name
  a US laser safety standard for eyes and skin (ANSI Z136.1) for the limits. Which light safety standard the regulator
  would require is not known yet.

**Software.**

- A signal quality check that shows a striped gap with the words "No reading" in place of any reading it cannot trust.
- A brain oxygen trend for each side of the head, over hours.
- An alert when the trend drops.
- Later, not in the first version: an automatic report for the hospital that estimates cost savings. It stays out
  until its method has been checked (section 5).

**How it would be used.** A nurse would place the cap at the bedside. The monitor would check contact and light safety.
The care team would then watch the trend during the stay. The cap would be thrown away when the stay ends.

## 4. Product UX: screens and steps for each user

Everything in this section is our design proposal. No screen has been built. No nurse, doctor or family has tried it.
Numbers marked "placeholder" are stand-in numbers for the first paper prototype, until they are tested. The real values are not known yet.

### 4.0 Who uses it, and where

| Person | Where and when | What limits them |
| --- | --- | --- |
| Bedside nurse | At the bed, day and night, many tasks at once | Gloves on, little time, tired on night shifts, alarms everywhere |
| Neuro intensive care doctor | At the bed on rounds, or at the central desk | Many beds to check, short time per bed |
| Patient, sedated | In the bed, often unable to speak | Cannot press anything or say the cap hurts |
| Patient, awake or confused | In the bed, between sedation doses or as they recover | May not know where they are; may pull at the cap |
| Family | At the bedside, frightened | New words, stress, may not read English well |
| Hospital buyer | In an office, before and during a pilot | Needs proof, not promises |
| Hospital technical staff | In the hospital, at set-up and each day | Must fit the hospital network and safety rules |

Three rules hold for every screen:

1. **One main action per screen.** The main action is a single large button with a verb on it, such as "Start the
   light". Every screen with more than one button is listed here, and nowhere else adds one (our proposal, not decided):
   - **Contact check:** main "Check again". With exactly one weak sensor, a second button reads "Go on with sensor 3
     weak". With two or more weak sensors, only "Check again" shows.
   - **Place the cap, Contact check, Light safety check and End of stay:** a smaller second button, "Wrong patient? Stop
     the light and unlink this cap" (see 4.6).
   - **Watching:** main "Mark an event". Two smaller buttons, set apart: "Pause for scan or move" and "End of stay".
   - **Skin check:** a yes-or-no question, so two buttons spaced far apart: "Skin is fine" and "Skin problem: remove cap".
   - **Follow-up note:** a few short choices, such as "Told the doctor", or "Nothing to add".
   The doctor's Alert detail has one button, "Acknowledge"; it then opens a short note for the action taken.
2. **Check the patient, not the screen.** Every alert says to look at the patient first. The cap adds to usual checks;
   it never replaces them.
3. **Never show a guess.** A reading the system cannot trust shows as a striped gap with the words "No reading". It
   never shows as zero or as a smooth line.

**Words on nurse screens.** Nurse screens never use the word "trend". They say "brain oxygen over time". The key under
the line reads: "Striped gaps mean no reading we can trust."

**How the cap knows its patient.** At Step 1 the cap is linked to one patient. A "used" cap is one already linked to a
different patient, or one whose stay was ended with "Save, then remove and throw away the cap". The same patient can
wear the same cap again after a scan or a skin check. A cap linked to the wrong patient by mistake can be unlinked
(see 4.6, "Wrong patient confirmed").

**What the y-axis shows.** Not known yet. For the prototype, the line shows change from the patient's own starting
level, as a percentage. A drop is written as "Down 15% from the starting level, for 12 minutes". The starting level is
the first 30 minutes of good reading (placeholder). There is no absolute oxygen number on screen.

**While the starting level is being set.** The Watching screen shows the line in grey, with no percentages. A banner
reads "Setting the starting level: no alerts yet, 18 minutes left". The banner counts down from 30 minutes; this example
shows 18 left. No brain oxygen drop alert can fire in this time. Safety alerts
still work, such as "Light paused: the cap lifted from the skin." Usual bedside checks carry on. Gaps do not count
toward the 30 minutes, so the countdown waits during a gap.

**After a break.** After a pause, a skin-check removal or "Patient is back", the starting level stays the same. It does
not reset when the same cap is refitted, so a real drop during the break is not hidden. Drop alerts stay on. Whether
refitting the cap shifts the reading is not known yet. A bench test would refit one cap on a head-like model 20 times
and compare the readings (placeholder count). A new cap on the
same patient starts a new starting level, with the banner above.

### 4.1 Bedside nurse

**Before the first patient.** A practice mode runs on a mannequin head with the light off. The screen says "Practice
mode: no light, no patient record". A nurse can finish it in one sitting. How long that takes is not known yet.

**Screens in order.** Eight screens: Start, Place the cap, Contact check, Light safety check, Watching, Paused, Patient
is back, End of stay. During Watching, four more can appear: Shift check, Skin check, Bedside alert and Follow-up note.

**First use on a patient (target: a few minutes; the real time is not known yet).**

| Step | Screen | What it shows | The main action |
| --- | --- | --- | --- |
| 1 | Start | "Scan the patient's wristband." After the scan: the name and number from the hospital record, large, and the cap size | Press "This is the right patient" |
| 2 | Place the cap | A drawing of the head. Each sensor has a large printed number on the cap, and the drawing shows the same numbers | Press "Cap is on" |
| 3 | Contact check | Each sensor as a numbered tile: "Good", "Weak" or "No contact", in words | Adjust the sensor named on screen, then press "Check again" |
| 4 | Light safety check | "Light is safe to start", or the exact reason it cannot start, such as "Light cannot start: sensor 5 has no contact." | Press "Start the light" |
| 5 | Watching | Brain oxygen over time for each side, and the time of the last good reading | Mark an event, such as "patient turned" |

- **Step 1, wristband scan.** The monitor would have a wristband reader (planned). If the wristband does not match the
  record, the screen says "Wristband does not match this patient. Check the wristband, then scan again." Nothing starts.
  If there is no wristband or no link, the nurse types the patient number (see 4.6).
- **Wrong patient confirmed by mistake.** Steps 2 to 4 and the End of stay screen carry a second, smaller button:
  "Wrong patient? Stop the light and unlink this cap". What happens next is in the 4.6 table.
- **Step 3, the rule for "Weak".** Any "No contact" blocks Step 4. One weak sensor may go on: the button then reads
  "Go on with sensor 3 weak", and that sensor's part shows a striped gap. Two or more weak sensors: only "Check again".
- **Each sensor's number** is printed large on the cap itself, so at 3 a.m. a nurse can find sensor 3 without counting.

**Watching screen layout (our proposal, not decided; the page shows it as FIG. 3, a Teaching picture, draft, not built; FIG. 2 on the page is the "Step through one stay" interaction, a made-up stay drawn from the screens in this section).**

- A light bar along the top of the monitor flashes with any alert.
- While the starting level is set, a banner across the top reads "Setting the starting level: no alerts yet, 18 minutes
  left". Both lines are grey on a shaded band, with no percentages.
- The left side line sits on top and the right side line directly below, on the same scale.
- Any stretch the system cannot trust is a striped gap with the words "No reading". Never a zero.
- A one-line key sits under the lines: "Striped gaps mean no reading we can trust."
- Bottom left: the largest button, "Mark an event". Bottom right, set apart: "Pause for scan or move" and "End of stay".

**Each shift (daily use).**

| Step | Screen | What it shows | The main action |
| --- | --- | --- | --- |
| 1 | Shift check | Contact for each sensor, hours of good reading, and any gaps with their reasons | Tap your badge, then press "Checked" |
| 2 | Skin check reminder | "Lift the cap edge and check the skin, including the back of the head." Shown at a set interval | Press "Skin is fine", or "Skin problem: remove cap" (a stated exception) |
| 3 | Watching | As above | Mark events as they happen |

The skin check matters because a sedated patient cannot say the cap hurts. The back of the head is where the patient
lies on the cap, so it takes the most pressure. The right interval is not known yet. The hospital would set it, not the
nurse at the bed.

**After "Skin problem: remove cap".** The light stops at once, before the nurse lifts the cap. The gap is labelled
"Cap removed: skin problem". When the nurse decides the skin allows, the same cap goes back on through "Patient is back"
(below). The skin problem stays on the Shift check until a nurse presses "Checked".

**Bedside alert (nurse).**

| Step | Screen | What it shows | The main action |
| --- | --- | --- | --- |
| 1 | Alert | Full screen, full brightness: "Left side brain oxygen has dropped. Check the patient first, then the cap." Below it: "Down 15% from the starting level, for 12 minutes" (placeholder). The alert sound plays and the light bar flashes | Press "I have checked the patient" |
| 2 | Note | "What did you do?" with short choices, such as "Told the doctor" or "Cap adjusted" | Choose one, or press "Nothing to add" |

- **Silencing.** There is no separate silence button. Pressing "I have checked the patient" stops the sound.
- **If the drop is still there**, the alert sounds again after 15 minutes (placeholder; the unit would set this).
- **If no one presses it** within 5 minutes (placeholder; the unit sets this), the alert goes to the top of the doctor's
  Ward view. The bedside screen then says "No one answered this alert. Shown on the doctor's Ward view at 03:20." The
  sound keeps playing at the bed. This depends on the Ward view, which is itself an open question (section 10, question 9).
  Whether an unacknowledged alert passes to a doctor at all is also open (section 10, question 7).
  How the alert reaches a doctor away from the desk (pager, hospital alarm system) is not known yet.

**Handover between people.**

- **Nurse to nurse at shift change:** the Shift check screen is the handover. Each nurse taps their staff badge on the
  monitor's badge reader (planned). The screen shows both names and the time, and saves them as the handover record.
  If a hospital has no badges, each nurse types their staff number instead.
- **Nurse to doctor:** if an alert is not acknowledged at the bed, it appears at the top of the doctor's Ward view. Our proposal, not decided: it depends on open questions 7 and 9 in section 10.
- **Leaving for a scan or a move:** a "Pause for scan or move" button stops the light and keeps the readings so far.
  The first version asks staff to remove the cap before any scanner. Whether the cap is safe inside an MRI scanner is
  not known yet. The gap is labelled "Paused for scan or move".
- **Coming back:** the paused screen has one button, "Patient is back". It leads to the Contact check, then the Light
  safety check, on the same cap. The patient does not need a new cap.
- **End of stay:** a summary to save to the patient record. Action: "Save, then remove and throw away the cap". After
  this, the cap counts as used and will not start again.

### 4.2 Neuro intensive care doctor

| Step | Screen | What it shows | The main action |
| --- | --- | --- | --- |
| 1 | Ward view | Every monitored bed, with any active alert at the top | Open a bed |
| 2 | Patient trend | Hours of brain oxygen on each side, as change from the starting level in percent, with nurse event marks and gaps | Choose a time window |
| 3 | Alert detail | When the drop began, its size ("Down 15% from the starting level, for 12 minutes"), and whether the signal was trusted | Acknowledge, and note the action taken |
| 4 | Handover | A short summary for the next doctor: alerts, gaps and actions taken | Sign the handover |

**First use.** The doctor's first look is the Patient trend with a one-line key: "Each line is one side of the brain.
Striped gaps mean no reading we can trust." The key stays until the doctor closes it.

**Daily use.** On rounds the doctor opens each bed from the Ward view. Gaps in the trend stay visible, with the reason
written beside them, such as "Paused for scan or move". The system never fills a gap with a guess.

### 4.3 Patient and family

The patient never has to do anything. Most will be too ill to take part in choices. Families meet the device first.

| Step | What they get | The main action |
| --- | --- | --- |
| 1 | A one-page leaflet in plain words: what the cap does, and that it uses light, not surgery. The nurse gives it when the cap is first fitted | Ask the nurse questions |
| 2 | A bedside card: what the cap is, and its three sounds. A rising alert means a nurse must check the patient now. Two low notes mean the light has paused. One soft note means a skin check is due (see 4.6) | None needed |
| 3 | A line on the card: "If the cap looks loose or the skin looks red, tell the nurse" | Tell the nurse |
| 4 | A line on the card: "If an alert sounds and no nurse is in the room, press the call button. Do not touch the cap." | Press the call button |

**When the patient wakes, is confused or pulls at the cap.**

- The bedside card has a line for the nurse or family to read aloud: "This cap uses light to watch your brain. It should
  not hurt. Tell us if it does."
- If the cap lifts, the light stops by itself. The screen says "Light paused: the cap lifted from the skin."
- The light never restarts by itself. The two low notes repeat until it does (see 4.6).
- The nurse refits the same cap through "Patient is back". Whether an awake patient will keep the cap on is not known yet.

The leaflet must say the cap is one tool among many, not a promise of a better outcome. Families do not see the trend
screen explained to them as a score. A falling line could frighten them without the clinical picture behind it.

### 4.4 Hospital buyer (value analysis committee)

| Step | What they see | The main action |
| --- | --- | --- |
| 1 | A plain summary of the evidence, including what is not known yet | Decide whether to run a pilot |
| 2 | A pilot checklist: beds, nurses to train, and what will be counted | Agree the pilot plan |
| 3 | A monthly usage report: caps used, hours of trusted reading, gaps and their reasons | Review it with the unit |

The usage report counts use, not outcomes. The cost-savings report stays out until its method has been checked
(section 5).

### 4.5 Hospital technical staff

| Step | What they do | The main action |
| --- | --- | --- |
| 1 | Connect the monitor to the hospital network and patient records | Approve the connection |
| 2 | Run the daily self-test | Confirm it passed, or log a fault |
| 3 | Set the unit's rules: skin check interval, night mode hours, alert volume, and when alerts pass to a doctor | Save the unit settings |

How the monitor links to patient records is not known yet.

### 4.6 When something goes wrong: the words on screen, and the safe fallback

| Problem | Exact words on screen | Safe fallback |
| --- | --- | --- |
| Weak contact | "Sensor 3 is not touching the skin. Move hair aside and press gently." | That part shows a striped gap |
| Several weak sensors | "Sensors 2, 3 and 6 are weak. Check the cap fits, then press Check again." | Those parts show gaps; a side with no trusted sensor shows "No reading" |
| Light cannot start | "Light cannot start: sensor 5 has no contact." | Light stays off |
| Cap lifted | "Light paused: the cap lifted from the skin." | Light stays off. It never restarts by itself; only "Patient is back" starts it again |
| Cable unplugged from the cap | "Cable unplugged from the cap. Plug it back in, then press Check again." | Light off; gap labelled "Cable unplugged" |
| Reading not trusted | "No reading: signal not clear" | Striped gap; never a zero or a guess |
| Brain oxygen drop | "Left side brain oxygen has dropped. Check the patient first, then the cap." | Usual neuro checks; alert goes to the doctor if not acknowledged |
| Alert not acknowledged | "No one answered this alert. Shown on the doctor's Ward view at 03:20." | Sound keeps playing at the bed; alert tops the Ward view |
| Patient not found | "Patient not found. Type the patient number, or ask the ward clerk." | Nothing starts until the patient is confirmed |
| Typed number also not found | "Number not found. Check it against the wristband. If it is right, ask the ward clerk for a temporary patient number." | Nothing starts. The ward clerk gives the temporary number hospitals use for unregistered patients; the nurse types it |
| No record link at start | "Patient record link is down. Type the patient number from the wristband twice to confirm it." | Monitoring can start. Readings stay on this monitor and are matched to the record when the link returns |
| Wrong patient confirmed | After "Wrong patient? Stop the light and unlink this cap": "Cap unlinked. Readings so far were not saved to any record." | Light stops. Readings so far go to neither patient's record; they stay on the monitor for a safety review (how long is not known yet). If "Cap is on" was never pressed, the same cap can be linked to the right patient. Once a cap has been on a head, it cannot be relinked: "Throw this cap away and fit a new one." |
| Wristband does not match | "Wristband does not match this patient. Check the wristband, then scan again." | Nothing starts |
| Used cap | "This cap belongs to another patient or a finished stay. Fit a new cap." | Light will not start |
| Patient record link down | "Patient record link is down. Readings stay on this monitor for now." | Watching carries on; saving to the record waits |
| Self-test failed | "Self-test failed. Do not use this monitor. Call technical staff." | Monitor locks; use usual checks |
| Power loss | Our design proposal: "Power was lost from 03:12 to 03:40. No readings exist for that time." Action: press "Restart the light" | Light stays off until restarted. "Restart the light" leads to the Contact check, then the Light safety check, on the same cap. The starting level stays the same. Keeping readings taken before the power loss is a requirement for the hardware team. Whether it can be met is not known yet |

The drop wording is a draft. What counts as a drop, and how large, is not known yet.

How the alert reaches a doctor away from the desk (pager, hospital alarm system) is not known yet.

**Each sound, and what it means (draft).** These sounds would follow the medical alarm standard (IEC 60601-1-8, the
rules for alarm sounds on medical equipment). The bedside card lists the same three.

| Sound | When | Words on screen | Stops when |
| --- | --- | --- | --- |
| Alert: a three-note rising tone, repeating | Brain oxygen drop | "Left side brain oxygen has dropped..." | A nurse presses "I have checked the patient" |
| Light paused: two low notes | Cap lifted, cable unplugged, or Pause pressed | "Light paused: ..." | Plays once after Pause. Repeats every 5 minutes (placeholder) after a lifted cap or cable, until the light restarts |
| Skin check due: one soft note, every 5 minutes (placeholder) | The skin check interval has passed | "Lift the cap edge and check the skin..." | A nurse answers the Skin check |

**Alert volume.** The unit sets it at the monitor or the central desk, not the nurse at the bed. The speaker faces
away from the patient's head, not at their ear.

### 4.7 Accessibility for the real users

- **Gloved hands:** large buttons, spaced apart. Whether the monitor also needs physical buttons is in 4.9.
- **Tired staff at night:** night mode turns on by itself at hours the unit sets, such as 23:00 to 07:00. Any alert
  brings the screen back to full brightness. One main action per screen would keep choices few at 3 a.m.
- **Finding a sensor in the dark:** each sensor has a large printed number on the cap, matching the screen.
- **Reading from the foot of the bed:** large type for the line and the time of the last good reading.
- **Colour-blind staff and noisy rooms:** alerts would use words, a sound and a shape; never colour alone.
- **Staff who cannot hear the alert:** a light bar on the monitor would flash with the words.
- **Patients with no hands and no speech:** the patient never needs to act. The skin check stands in for "it hurts".
- **Awake or confused patients:** a short line read aloud from the card, and a light that stops by itself if the cap
  lifts.
- **Families:** the leaflet and card in short sentences, in the main languages of the hospital, with a drawing.

### 4.8 Left out of the first version, and why

- **A phone or tablet app for staff:** more devices to secure and more alerts to ignore. The bed and the central desk
  come first.
- **A family view of the trend:** a line without the clinical picture could mislead or frighten.
- **Alert limits that each nurse can change:** fewer settings means fewer setting mistakes. The unit sets them once.
- **A separate silence button:** acknowledging the patient check is the only way to stop the alert sound.
- **The cost-savings report:** its method is not known yet (section 5).
- **Treatment advice on screen:** the system only shows information. Clinicians decide what to do.

### 4.9 UX guesses we have not tested, and the cheapest test for each

| Untested guess | Cheapest test |
| --- | --- |
| Nurses can fit the cap quickly on real hair | Timed fitting of a mock cap on mannequin heads with wigs, 5 intensive care nurses, in months 0 to 3 |
| Staff read the striped gap as "no reading", not as zero | Paper prototype: show 3 printouts to 5 nurses and 5 doctors; ask what each means |
| One main action per screen is fast enough at night | Clickable prototype on a tablet, in a dimmed mock room, with 5 night-shift nurses |
| Alert words lead staff to check the patient first | Scenario cards with 5 nurses: "The screen says this. What do you do?" |
| The Shift check works as a nurse-to-nurse handover | Sit in on 3 real shift changes and compare with the paper Shift check |
| Gloved hands can hit every button | Gloved taps on the tablet prototype; count missed taps |
| The monitor needs physical buttons, such as "Next" and "Back" | Ask the same 5 nurses during the gloved-tap test which keys they reach for |
| Families understand the bedside card | Teach-back with 5 lay readers: they read it, then explain it in their own words |
| Doctors want a Ward view at the central desk | 5 short interviews with neuro intensive care doctors |
| Buyers want a usage report before outcome data | Add it to the ten buyer interviews already planned (section 8) |
| Change from the starting level, in percent, is the right y-axis | Show 3 versions of the line to 5 doctors; ask which one they would act on |
| The cap is comfortable at the back of the head for hours | Wear test: 5 volunteers lie on a pillow wearing a mock cap for 2 hours; check the skin |
| The alert is loud enough for staff but not harsh at the patient's ear | Play the draft sounds in a mock room; measure loudness at the pillow and at the door |
| Awake patients will keep the cap on | Ask 5 intensive care nurses how patients treat other head sensors today |

None of these tests needs the real cap or a patient. All can start in months 0 to 3, before the first lab prototype is finished.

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

We expect, but have not confirmed, that the US regulator (FDA) would treat it as a moderate-risk device, called Class
II. Two routes are possible:

- **510(k):** show the US regulator (FDA) that the device is as safe and works as well as one already allowed for sale.
  Our notes point to brain oxygen monitors that use light as the nearest kind of device. No single device has been
  chosen.
- **De Novo:** a route for a new kind of moderate-risk device with no close match already on sale.

Which route fits is not known yet. A pre-submission meeting with the US regulator (FDA) would answer it.

Evidence it would need:

- Light safety for eyes and skin, against whichever light safety standard the regulator requires. Which one is not
  known yet; our notes name a US laser standard (ANSI Z136.1).
- Electrical safety and safe use alongside other intensive care equipment.
- Bench tests on head-like models that show it can tell brain light from scalp light.
- Tests in people that compare its readings with an accepted reference method.
- Usability tests with real nurses in a mock intensive care room.
- Software and cyber security records.
- A quality system for making medical devices (ISO 13485, the international standard for it).

We expect hospitals to want proof that it shortens intensive care stays, which would need larger tests in people. No
hospital has been asked yet. Our data names this as the main barrier to getting paid.

## 7. Known vs not known yet

**Known (from our files):**

- The idea exists only as computer models of how light travels through the head, timed in picoseconds. **Our
  calculation.**
- The model uses limits from the laser safety standard named in our notes. **Our calculation.** Which standard the
  regulator would require is not known yet.
- A real company, Kernel, sells timed-light headsets for research, not for diagnosis. **Public record.**
- A real company, Ceribell, makes a quick intensive care brainwave (EEG) system. It is allowed for sale by the US
  regulator (FDA) through several 510(k) clearances: K241589, K251936 and K261101 in the FDA's public 510(k) database
  (https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K241589,
  https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K251936 and
  https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K261101).
  **Public record.**
- Ceribell's multi-centre intensive care study, NCT03534258 on the public US list of tests in people, is marked
  completed. It tests a brainwave device, not a light cap, and is not our study. **Public record.**
- Our data links three research items, one paper and two conference sessions, and all are lab work only. **Public
  record.** They are listed in our file docs/atlas_data/literature.json:
  - "EEG Conformer: Convolutional Transformer for EEG Decoding and Visualization", IEEE TNSRE, 2023
    (https://doi.org/10.1109/TNSRE.2022.3230250). A brainwave method, not a light cap.
  - Society for Neuroscience, Neuroscience 2025, neuroengineering track (https://www.sfn.org/meetings/neuroscience-2025).
  - Cognitive Neuroscience Society 2025 symposium on decoding thought states (https://www.cogneurosociety.org).
    Same light method, different use.
- One 2019 lab paper on imaging deep inside the body with sound could one day compete. **Public record.**
  It is "Ultrasound imaging of gene expression in mammalian cells", Science, 2019
  (https://doi.org/10.1126/science.aax4804), as listed in docs/atlas_data/literature.json.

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

- Bedside monitor: $35,000 each. Example price, not live. **Teaching picture.**
- Single-use cap: $220 per intensive care stay. Example price, not live. **Teaching picture.**
- Possible hospital saving: $6,000 to $12,000 per monitored patient. **Teaching picture.**
- Money to first sale: about $14 million. An example for teaching, not a budget or a forecast. **Teaching picture.**
- Time to first sale: about 22 months. **Teaching picture.**
- Single-use cap supply time: about 10 weeks. **Teaching picture.**

**A real figure that is not ours:**

- Ceribell's extra Medicare payment for new technology is up to $2,171 per case, from 1 October 2026. Source: the
  Medicare agency's (CMS, Centers for Medicare & Medicaid Services) public page on new technology add-on payments for
  hospital stays
  (https://www.cms.gov/medicare/payment/prospective-payment-systems/acute-inpatient-pps/new-medical-services-and-new-technologies),
  as listed in docs/atlas_data/regulatory_reimbursement.json. **Public record.** We have not applied for this payment. Whether OptiNeuro ICU could ever qualify is not known yet.

## 8. Top risks, and a cheap first test for each

| Risk | Cheap first test |
| --- | --- |
| Light cannot reach the brain well through adult hair and thick skull | Bench test on layered head-like models with hair samples, before any person |
| Scalp blood flow fools the reading | Bench test that changes only the "scalp" layer and checks the brain reading stays still |
| Laser light harms eyes or skin | Measure light output against the standard on the bench; test the shut-offs a thousand times |
| Nurses find the cap slow or hard to fit | In months 0 to 3: time 5 nurses fitting a mock cap on mannequins with wigs. Trials with the lab cap follow in months 6 to 9 |
| Alerts add to alarm fatigue (staff tune out too many alarms) | Replay recorded trends to clinicians and count false alerts |
| Hospitals will not pay for a single-use cap inside fixed payments per diagnosis | Ten interviews with value analysis committees before building the cost report |
| The approval route is unclear | One pre-submission meeting with the US regulator (FDA) |
| Patents block the light timing method | A paid patent search on light timing methods |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
| --- | --- |
| 0 to 3 | Bench model of head layers; ten buyer interviews; patent search on light timing; mock-cap fitting test with 5 nurses |
| 3 to 6 | First lab prototype of cap and timing unit; light safety measured on the bench |
| 6 to 9 | Fitting trials of the lab cap on mannequins with nurses; first screen designs tested on paper and screen |
| 9 to 12 | Pre-submission meeting with the US regulator (FDA); quality system started |
| 12 to 18 | Design frozen for safety testing; a plan for a first small test in people, with ethics review |

## 10. Open questions for the owner

1. Should the first version include brainwave (EEG) readings, or stay light-only?
2. Is the first buyer the stroke centre or the trauma centre?
3. How much of the cost-savings report should exist before outcome data exists?
4. What reference method should the first test in people compare against?
5. Build the timing electronics ourselves, or buy them in?
6. Is a test site already in mind? Our notes list one target hospital, with no contact recorded.
7. Should an unacknowledged alert pass to a doctor at all, and after how many minutes? Each unit, or one default?
8. How often should nurses lift the cap to check the skin, and who sets that interval?
9. Is the central-desk Ward view needed in the first version, or is the bedside screen enough?
10. Should families ever see the trend, for example with a nurse beside them?

## Page identity (kept in step with docs/startups/optineuro-icu.html)

The page's mark, voice and order of sections are set in `house/startups/optineuro-icu/IDENTITY.md`. Voice: steady,
exact, brief. FIG. 1 is the light-cap drawing (late light may be the brain's light). FIG. 2 is "Step through one stay": the
reader picks a time in a made-up six-hour stay, and the page shows what the Watching screen would say then. It uses only
the screen words in section 4. It is a teaching picture, not data from any patient.
The opening states where the idea stands, what a hospital would buy (one bedside monitor, plus a single-use cap for each
stay; nothing is for sale), how it differs from the light brain-oxygen monitors our notes say exist, called cerebral
oximeters (timing each pulse to tell brain from scalp; no single device named or checked; whether that works better is
not known yet), and the next step: a hospital interview, not a pilot, on what proof a buying committee would need.
FIG. 2 is drawn inside a screen frame: the banner strip on top, the light and alerts line, the two lines, and one large
main button at the bottom left, as in FIG. 3. The moments are 0:12, 1:30, 2:40, 3:40, 4:00 and 5:00. Each "No reading"
label sits inside the drawn past and shows only once the time line has passed the whole label.
The problem section's heading is hedged ("Our notes say brain oxygen can fall with no outward sign"), with a small
unnumbered teaching drawing of a still patient and a steady bedside pulse while brain oxygen drifts down inside. The
note that these are our words, not quotes, comes before the statements. On the page, the nurse's eight screens in
section 4.1 are drawn as a strip of thumbnails with the four Watching add-ons branching off, and the problems in
section 4.6 are shown as the screen's own banner strips.
