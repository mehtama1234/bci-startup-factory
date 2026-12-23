# SonoFocus OS: end-to-end plan

This is our own untested idea, not a company and not a product. "SonoFocus OS" is a working name we made up.
OS means operating system, the software that runs the device. Nothing here has been tested in people.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a public list of tests in people or a regulator's database.
- **Our calculation**: our own engineering model or score, never measured in a person.
- **Teaching picture**: example numbers or drawings for planning, not real prices, sales or results.

Facts come only from `docs/atlas_data/*.json`, `docs/memos/sonofocus-os.html` and `docs/decks/sonofocus-os.html`.
Where those files say nothing, this plan says "not known yet".

The idea page (`docs/startups/sonofocus-os.html`) follows this plan. Its mark, voice, section order, drawing and
try-it console are set out in `IDENTITY.md` beside this file.
On the page, the "Who presses what" section shows the stop rule in full. Three folds follow: the exact words when
something goes wrong, every screen person by person, and what is not tested yet.
Where the page first names Exablate, it says: Exablate destroys a small spot of tissue; ours would not, and whether gentle sound helps is unknown.

## 1. What it is, in one line

A headset that aims focused ultrasound through the skull to one spot deep in the brain, with no surgery, run from a clinic console.

Ultrasound is sound too high to hear. Focused means the sound meets at one small spot.

## 2. Who it is for, and the problem

**Patients.** Adults with long-lasting pain, essential tremor or depression that drugs have not helped.
Essential tremor is a shaking of the hands. Many such people also refuse open brain surgery.
Our notes say "millions" are in this group. The exact number is not known yet.

**Clinicians.** Psychiatrists and pain doctors who already run outpatient procedures, where the patient goes home the same day.

**Buyers.** Pain clinics and depression clinics. Many already offer TMS (transcranial magnetic stimulation: magnetic
pulses through the scalp, used for depression). Hospital outpatient mental-health groups are a third route.

**The problem.** Sound can reach deep brain areas from outside the head. But skull bone bends and scatters sound
differently in every person. Too little sound misses the spot. Too much can heat the tissue.

## 3. The product

| Part | What it does |
|---|---|
| Clinic console | A computer on a cart. It would plan each session and stop the sound before set limits. |
| Sound emitter in a headset | Would send the sound through scalp and skull toward the chosen spot. |
| Gel pad, used once | Would carry the sound from the emitter into the scalp. A new pad each session. |
| Planning software | Is planned to work out how one person's skull bends the sound, then correct the aim for that skull. |
| Two hard limits | One on sound pressure strong enough to form tiny bubbles (the "mechanical index"). One on tissue warming (the "thermal index"). |

**How it is used.** About 20 minutes per session in an outpatient clinic (Teaching picture: a design goal, never measured).
No large magnet scanner is needed in the room. Our notes compare this with a magnet scanner suite costing about
$3 million (Teaching picture: a rough planning figure).

The exact limit values are not known yet. How the skull is mapped (an existing head scan, or another way) is not known yet.

## 4. Product UX

This whole section is our design proposal. No screen has been built or tried with real users.
Each screen has one main action. Four people touch the product: the patient, the nurse or technician,
the clinician and the clinic manager who buys it. All numbers in this section (such as 80% or 1 second) are design proposals, not measured.

**Where the patient's screen is.** The patient may be lying still and cannot see the console.
So the patient has their own screen: a tablet on a stand arm, at eye level beside the chair, facing the patient.
A small speaker on the same arm speaks the status aloud. The headset sits on top of the head and leaves the ears open.
Whether the spoken words can be heard with the headset on is not known yet (see 4.9).

**The stop button, in one rule.** "Hold the button gently the whole time. If you let go, the sound pauses. To stop, squeeze hard for 1 second." A short or light squeeze, as from a tremor, does nothing.
If the patient lets go of the button or drops it, the sound pauses at once. The safe fallback is no sound.

**The foot pedal, same rule.** "Keep the pedal down to run. Lift your foot to pause. To stop, press it hard for 1 second." The screens show the same words as for the button, with "foot pedal" in the nurse's line.

**Sign-in and roles.** Each staff member signs in to the console with their own badge tap and a 4-digit PIN.
The manager sets each person's role: nurse, clinician or manager. A nurse cannot approve a plan; only a clinician can.
A person whose training is not passed, or has run out, cannot press Start or Approve. They see: "Your training is not complete. Ask your manager."

### 4.1 The patient

The patient is lying or sitting still, wearing a headset. They may be in pain, shaking or low in mood.
So the patient has almost no screen work. The clinic staff do the console; the patient holds a stop button.

**First visit (once)**

| Step | What the patient sees | The one action |
|---|---|---|
| 1. Leaflet from the clinic | What happens in a session, the risks, and that the device is unproven. An easy-read version with pictures too | Book a check-up |
| 2. Check-up and head map | Why the clinic needs the shape of the skull | Agree to the map, or say no |
| 3. Consent | A short easy-read summary first, then the full form. "This is a test of a device that is not proven." "You can say no now or at any visit. Your usual care will not change." | Sign, or decline with no pressure |
| 4. Teach-back | The nurse asks the patient to say in their own words what will happen and how to stop. Done for everyone, and slowly for people low in mood | Explain it back; the nurse goes over anything missed |
| 5. Practice with the stop button | A nurse shows the button on a silent test run. "Squeeze hard for 1 second to stop." | Squeeze hard for 1 second to stop the test run once |

People with tremor need not write a signature. They can say yes aloud with a witness who signs, or use a large stylus.

**Each session (the regular use)**

| Step | What the patient sees | The one action |
|---|---|---|
| 0. Waiting | If their plan is not yet approved, the tablet shows and says: "Your doctor is checking your plan. This may take a few minutes." | Wait; ask the nurse anything |
| 1. Check-in | Their name and today's session number on the patient tablet | Confirm name and date of birth aloud |
| 2. Fitting | The nurse fits the pad and headset. The tablet shows "The nurse is adjusting the pad", then a large tick | Say "comfortable" or "not comfortable". If not, the tablet says: "That's fine. The nurse will adjust it, or you can stop for today." The nurse refits, or the visit ends with no session |
| 3. Test the stop button | "Squeeze hard for 1 second to test." | Squeeze hard for 1 second; the screen shows "Stop button works". With a foot pedal: "Press the pedal hard for 1 second to test", then "Foot pedal works". No sound is on yet, so the test is not a patient stop |
| 4. Session | Minutes left in very large numbers, and "Hold the button gently the whole time. If you let go, the sound pauses. To stop, squeeze hard for 1 second." | Hold the button gently; squeeze hard for 1 second to stop. With the pedal: keep it down, lift to pause, press hard for 1 second to stop |
| 5. Afterwards | Three short questions: pain or mood today, any side effects, anything else. Big answer buttons. The nurse can read them aloud and tap the answers instead | Send the answers |
| 6. Safety check | Only if the mood answer is very low, or a side effect is reported: "Thank you. A nurse will talk with you before you leave." | Wait for the nurse |
| 7. Going home | A printed card: side effects to watch for, and "If you feel unwell after today, call this number." The clinic's own number is printed, with who answers it and when (for example, "clinic nurses, 8am to 6pm on weekdays"). Also: "If the clinic is closed, or you feel you might harm yourself, call your local emergency number now." | Take the card home |

In step 6 the clinician is alerted at once. The record cannot be signed until a nurse or clinician has written down how they responded.

### 4.2 The nurse or technician

The nurse does the fitting and runs the session once the clinician has approved the plan.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Today's list | Booked patients, each with "Plan approved" or "Waiting for clinician" | Open the next patient |
| 2. Check identity | Name, date of birth and photo from the record | Confirm it is the right person |
| 3. Fit | A head outline split into zones; a zone is one marked area of the head. Each zone shows "Good" or "Refit" in words and a shape. Then "Ask the patient to squeeze hard for 1 second to test" | Press Start. It stays off until every zone says Good and the screen shows "Stop button works" (or "Foot pedal works") |
| 4. Live | Minutes left, pad contact, and warming as a bar against its limit | Press Stop if the patient asks, looks upset, moves their head, reports pain, dizziness or sickness, or the headset slips. A nurse stop gives Stopped, and only a clinician can allow a restart (see 4.6) |
| 5. End | "Session complete" and any pauses, with the reason | Send the record to the clinician |
| 6. Paused or stopped by itself (only after an automatic stop) | After warming or lost pad contact: "Paused: waiting for clinician to allow restart." After a system fault: "Stopped: system fault. Waiting for clinician to allow restart." The reason is shown too | Call clinician, then ask the patient first |
| 7. Paused by the patient (after the patient's stop or a let-go button) | Nurse: "Ask the patient first." Patient tablet: "The nurse will ask if you want to go on." | Once the patient says "yes, go on", press Restart. The patient tablet then says: "Sound is starting again." |

**The warming bar.** At 80% of the warming limit, the bar gets a thick outline and says: "Warming at 80% of the limit. Watch closely."
At 95% of the limit ("near its limit"), the sound would pause by itself. The exact limit is not known yet.

On the idea page, a small mock-up of this live screen lets a reader pick a warming level (40%, 80% or 95%) and a
patient action (hold, let go, squeeze, squeeze again). It shows the state, the exact words from 4.6 and who may restart.
At 95% the automatic stop wins: the sound has already paused by itself, so restart needs a clinician, whatever the patient does.
A second hard squeeze still ends the session.
It is our design proposal, not built.

### 4.3 The clinician

The clinician plans the dose once per patient, and checks after each session.

| Step | What the screen shows | The one action |
|---|---|---|
| 0. Load head map | The head map for this patient: "Received" or "Missing parts", with the part named | Open the map |
| 1. Plan | The skull model and the corrected aim at the one target spot set for this illness | Confirm the target spot |
| 2. Dose check | The planned sound beside both hard limits, as numbers and bars | Approve the plan |
| 3. Hand over | A one-line summary for the nurse: target, length, limits | Release the plan to the nurse |
| 4. Restart request (only after an automatic stop or a nurse stop) | The reason for the stop, and warming at the moment it stopped | Allow restart, or End session |
| 5. Review | The session log, pauses, the patient's three answers and any safety-check response | Sign the record |

The first version has one target spot for one illness (see section 5). So step 1 has no list to pick from; the clinician checks the spot.

### 4.4 The handover between people

| From → to | What is passed | How the screen makes it safe |
|---|---|---|
| Clinician → nurse | The approved plan | The nurse cannot start until the plan says "Approved by" with a name and time |
| Nurse → patient | Control to stop | Each session's step 3 tests the stop button; Start stays off until it works |
| Nurse → clinician | The session record | The record waits in the clinician's list until signed |
| Nurse → clinician | A restart after an automatic stop or a nurse stop | Only a clinician's "Allow restart" turns Start back on. Sound starts only after the patient says "yes, go on" |
| Clinic → patient at home | Who to call | The printed card: side effects, the clinic's number with who answers and when, and the local emergency number for nights and crises |
| Clinic → manager | Counts and stopped sessions | The month view shows the reason for every stop |

### 4.5 The clinic that buys it (practice manager)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. What you need | Room size, power, staff roles and training hours | Ask questions |
| 2. Set-up and training | A checklist per staff member, with who has passed. On first use: "No staff are trained yet. Add your first staff member." | Finish the training check |
| 3. Day view | Booked sessions and gel pads left in stock | Order more pads |
| 4. Month view | Sessions run, sessions stopped, and the reasons | Download the report |

**When stock or training runs out.**

- Pads low: "5 gel pads left. Order more today."
- No pads: Start stays off for everyone. "No gel pads left. Order pads before the next session."
- Training due: "Training for Sam Lee runs out in 14 days." (an example name)
- Training run out: "Sam Lee's training has run out. They cannot start sessions until they pass again."

### 4.6 When something goes wrong

The safe fallback is always the same: no sound. The device never "tries again" by itself.

| What goes wrong | What happens | Exact words on screen |
|---|---|---|
| Pad not touching well | Start stays off | Nurse: "The pad is not touching well in zone 3. Please refit it." (A zone is one marked area of the head outline.) Patient: "The nurse is adjusting the pad." |
| Warming near its limit (95%) | The sound would pause by itself | Patient: "Paused to keep you safe. A nurse is coming. The nurse will ask if you want to go on." Nurse: "Paused: warming near its limit (95%)." |
| Pad contact lost mid-session | The sound would pause by itself | Patient: "Paused. Please stay still. A nurse is coming. The nurse will ask if you want to go on." Nurse: "Pad contact lost. Refit before you restart." |
| Patient squeezes stop | The sound stops at once | Patient: "Stopped. You are in control. The nurse will ask if you want to go on or finish for today." Nurse: "Stopped by the patient." |
| Stop button test fails | Start stays off | Patient: "The nurse will check your button." Nurse: "Stop button not detected. Swap the button or use the foot pedal, then test again." |
| Patient says the fit is not comfortable | Start stays off | Patient: "That's fine. The nurse will adjust it, or you can stop for today." Nurse: "Patient not comfortable. Refit, or end the visit with no session." |
| Patient lets go of or drops the button | The sound pauses at once | Patient: "Paused. The nurse will give you the button back." Nurse: "Paused: stop button not held." |
| Patient lifts the foot pedal | The sound pauses at once | Patient: "Paused. Press the pedal down when the nurse says." Nurse: "Paused: foot pedal lifted." |
| Patient presses the foot pedal hard for 1 second | The sound stops at once | Patient: "Stopped. You are in control. The nurse will ask if you want to go on or finish for today." Nurse: "Stopped by the patient (foot pedal)." |
| Nurse presses Stop | The sound stops at once; the log keeps the nurse's name and reason | Patient: "Stopped. The nurse has stopped the sound to check on you." Nurse: "Stopped by the nurse. Choose a reason, then call the clinician." |
| Nurse restarts after a patient stop or a let-go | Sound resumes only after the patient says "yes, go on" | Patient, before: "The nurse will ask if you want to go on." Patient, on restart: "Sound is starting again." Nurse: "Ask the patient first." |
| Plan over a limit | Approve stays off | Clinician: "This plan is over the warming limit by 12%. Lower the dose." (12% is an example) |
| Head map cannot be read | No plan is made | Clinician: "The head map is missing the back of the skull. Please send a new map." |
| Console fault or power loss | The sound stops; the log is kept | Patient: "Stopped. No sound is being sent. A nurse is with you. The nurse will ask if you want to go on." Staff: "Stopped: system fault. No sound is being sent." |
| Wrong patient chosen | Start stays off | Nurse: "This plan belongs to another patient. Go back to Today's list and open the right patient." |
| Session ended early (clinician presses End session, or a second patient stop) | No more sound in this session; the log is kept | Patient: "Today's session has ended. You did nothing wrong. A nurse will talk with you." Nurse: "Session ended early. The reason is saved in the record." |
| Very low mood or a side effect reported | The record cannot be signed until a response is written | Patient: "Thank you. A nurse will talk with you before you leave." Clinician: "Patient answer needs a response." |

**Three states, the same words on every screen and in the log.**

- Paused: sound off after a let-go, a lifted pedal, warming or lost pad contact. It can restart, by the rules below.
- Stopped: sound off after a patient stop, a nurse stop or a system fault. It can restart, by the rules below.
- Session ended: no more sound in this session.
- "Automatic stop" names a cause, not a state: warming, pad contact or a system fault.

**Who can allow a restart.**

- After any automatic stop (warming, pad contact, system fault), sound restarts only if a clinician allows it and the patient says "yes, go on". The log keeps the reason.
- After the patient's own stop, or a let-go button, the nurse may restart once the patient says "yes, go on" aloud. No clinician is needed.
- After a nurse stop, only a clinician can allow a restart, and the patient must also say "yes, go on". A nurse stop means the nurse saw a reason for concern. Our proposal, not decided.
- Only a hard squeeze, or a hard pedal press, counts as a patient stop. Let-gos and drops only pause; they do not end the session.
- The stop button test in step 3 happens before any sound, so it never counts as a patient stop.
- A second patient stop in one session ends the session.

### 4.7 Accessibility for the real users

- **Patients who shake or are in pain.** The stop button is large and soft, held in the palm. "Hold the button gently the whole time. If you let go, the sound pauses. To stop, squeeze hard for 1 second." A foot pedal is an option.
  Holding the button for a whole session has not been tried with people who shake. A slip only pauses the sound; the nurse hands the button back. If slips keep happening, the nurse can offer the foot pedal.
- **Patients who cannot read the screen.** The session status is also spoken aloud from the patient tablet and shown in large numbers.
- **Patients with tremor at consent and questions.** Say yes aloud with a witness, or use a large stylus. Big answer buttons, or the nurse reads the questions aloud.
- **Patients low in mood or anxious.** Calm words, no countdown alarms, no flashing. Every question has a "skip" choice. Teach-back at consent: the patient repeats the plan in their own words.
- **Tired staff at the end of a long day.** One action per screen, big targets, words and shapes for status, never colour alone.
- **Staff with low vision.** Large text, strong contrast and screen reader labels on the console.
- **Patients who speak other languages.** Leaflet, consent, the home card and patient screens planned in more than one language.

### 4.8 Deliberately left out of the first version

| Left out | Why |
|---|---|
| A patient app at home | Every session happens in the clinic; a home app adds risk with no first-version benefit. The printed card gives a phone number instead |
| Patient control of dose or length | Only the clinician sets the dose; the patient can only stop |
| Auto-restart after a pause | A person must look before sound starts again |
| Several target spots in one session | One spot keeps the screens and the safety checks simple |
| Live brain readouts on screen | Not part of the first device, and they could confuse patients |
| Links to hospital record systems | Costly to build; a printed or exported record is enough at first |

### 4.9 Untested UX assumptions, and the cheapest test for each

| Assumption (not tested) | Cheapest test |
|---|---|
| Patients who shake can squeeze hard for 1 second when they mean to, and not by accident | Foam mock-ups tried by 5 people with tremor, with their consent |
| The fit screen's zones make sense to nurses | Paper prototype with 5 nurses: can they say which zone to refit? |
| A three-question form after each session is short enough | Ask 5 patients from a TMS clinic to try it on paper |
| Clinicians understand the dose bars beside the limits | Show 5 pain or depression doctors three designs; ask them to spot the unsafe plan |
| The patient words on pause feel calm, not scary | Read the messages to 5 people and ask how they feel |
| Managers want a monthly report, not a weekly one | Ask 3 clinic managers which they would open |
| Spoken status can be heard with the headset on | 5 people wear a mock headset in a quiet room while a speaker plays the words |
| The 80% warning helps nurses, and does not alarm them | Show the live screen on paper to 5 nurses and ask what they would do |

## 5. First version scope

**In**

- One headset, one console and the single-use gel pad.
- Skull correction for one person at a time, and the two hard limits.
- One target spot for one illness. Which illness comes first is not known yet.
- Session logs for the clinic and for the test in people.

**Out**

- Use at home.
- Several target spots in one session.
- Opening the barrier that keeps drugs out of the brain (another idea of ours covers that).
- Destroying tissue, as some large scanner-based systems do.

## 6. Path to approval, in plain words

The US regulator (FDA) has not approved or cleared this idea; nothing has been filed with any regulator.

1. **Bench tests.** Measure sound strength and warming in skull models. A skull model is a copy made of materials that act like bone.
2. **Permission to test in people.** If the US regulator (FDA) judges the study significant risk, it must first grant an investigational device exemption.
   Significant risk means a chance of serious harm. An investigational device exemption is FDA permission to test an unapproved device in people.
   If lower risk, a hospital ethics board can approve it. Which applies is not known yet.
3. **New device type request.** The US regulator (FDA) calls this De Novo. It is a route to sale for a new kind of low- or moderate-risk device with nothing like it already on sale.
   Our notes say the device could fall in the moderate (Class II) or high (Class III) risk group.
   If the FDA calls it high risk, the route is full premarket approval (PMA), which is longer and costlier. PMA means proving safety and benefit with large studies before any sale. Which route applies is not known yet.

**Evidence it would need**

- Bench data on sound strength, warming and electrical safety.
- Proof the software stops the sound at each limit.
- A small test in people focused on safety.
- A larger test against a sham, a fake session that looks real.

**Nearby real examples (Public record)**

- ONWARD Medical's ARC-EX got a De Novo decision from the US regulator (FDA) in 2024 (record DEN240014: https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/denovo.cfm?id=DEN240014).
  It stimulates the spinal cord through the skin, with no surgery. The decision followed a 65-patient test.
- Insightec's Exablate Neuro is allowed for sale by the US regulator (FDA) for essential tremor and some Parkinson's symptoms.
  The regulator approved it in 2016 for essential tremor, then for some Parkinson's symptoms.
  FDA record P150038: https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpma/pma.cfm?id=P150038.
  It works inside a large magnet scanner. It works by destroying a small spot of tissue, unlike the gentle sound in this plan. Our notes say its other uses are still being tested; source not checked here.

**Other real groups working on sound and the brain (Public record)**

- Nudge: a company. Its own site (https://nudge.com) describes early research studies in people. Not allowed for sale.
- Forest Neurotech, now named Arbor Neuroscience: a non-profit research group.
  Its own site (https://www.arborneuroscience.org), checked 18 December 2026, gives the new name.
  Our notes say it runs an early UK study through an opening in the skull; source not checked here. Not allowed for sale.

**Who would pay (Teaching picture)**

- In our example, patients would pay the clinic directly at first.
- Next, a temporary insurer code that tracks new procedures (a "Category III" code).
- The hardest step is a permanent code insurers pay for (a "Category I" code), for low-intensity ultrasound in depression and pain.
- Our notes also list an existing code for focused ultrasound surgery (61715). Whether it would apply is not known yet.

## 7. Known vs not known yet

| Known | Label |
|---|---|
| Two 2025 papers relate to the approach. Our notes describe both as lab-only, with no tests in people; we have not re-read the papers here. Estrada and others shaped sound across several brain spots (https://doi.org/10.1038/s41551-025-01449-x). Yuan and others mapped brain responses to sound in animals (https://doi.org/10.1109/TBME.2025.3612200) | Public record |
| A high bar for evidence: a 2020 sham-controlled trial of implanted stimulation in Parkinson's, the INTREPID study (https://doi.org/10.1016/S1474-4422(20)30108-3) | Public record |
| A test in people of low-intensity sound for opioid addiction is listed on ClinicalTrials.gov: NCT04197921 (status not checked) | Public record |
| An Alzheimer's test of focused ultrasound to open the brain's drug barrier is listed on ClinicalTrials.gov as completed: NCT03671889 | Public record |

| Not known yet |
|---|
| Whether it helps anyone: never tested in people |
| The exact sound pressure and warming limits |
| How the skull is mapped for each patient |
| The first illness and the first target spot |
| Whether any hospital would run a test in people: none has been asked |
| How many patients are in the target group |
| Which risk group the US regulator (FDA) would choose |
| Emitter lead time and supply risk. Our notes guess about 16 weeks; source not checked here |
| A source showing skull bone bends sound differently in each person. Our notes say published papers show it; source not checked here |
| Two surgeon meeting talks on the evidence needed, mentioned in our notes. We found no links, so they are not checked |
| How crowded the focused ultrasound patents are. Our notes give scores, but not what they measure, so we leave them out |

## 8. Top risks, and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| Sound misses the spot or overheats tissue | Skull models in a water tank, measured with a hydrophone (an underwater microphone that measures sound) |
| No clear benefit over a sham | Read past studies; design the sham with clinicians before building anything |
| Insurers will not pay | Ask clinic owners whether patients would pay directly |
| Few makers of the emitter parts | Get quotes from two makers |
| Other firms' patents, mainly Insightec's | A patent lawyer checks our design. Our notes say wearable, low-intensity emitters are on different ground |
| Doctors prefer implants they know | Interview pain and depression doctors |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Write the two limits. Build the skull model in software. Talk to clinicians. |
| 3 to 6 | Build a bench emitter. Test it on skull models in water. |
| 6 to 9 | Build the screens. Try them with clinicians on a mock-up, with no patients. |
| 9 to 12 | Ask for an early meeting with the US regulator (FDA). |
| 12 to 18 | Pick the first illness. Prepare the request to test in people. |

**Example money (Teaching picture).** $85,000 per console plus $180 per session for the pad and software.
About $22 million spent before any income. About 34 months to first income. A peak yearly income of $64 million within five years.
There are no customers, sales or partners.

## 10. Open questions for the owner

1. Which illness comes first: long-lasting pain, essential tremor or depression?
2. How should the skull be mapped: an existing head scan, or a new method at the clinic?
3. Who sets the exact sound and warming limits, and from which published rules?
4. Should we aim for the lower-risk study route first, and is that realistic?
5. Can we share skull models and water-tank test gear with our other ultrasound idea?
6. Is direct patient payment a fair first step, given the illnesses involved?
