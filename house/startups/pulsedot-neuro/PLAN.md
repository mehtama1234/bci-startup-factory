# PulseDot Neuro: end-to-end plan

This is our untested idea. PulseDot Neuro is a made-up working name.
It is close to Motif Neurotech's implant, "DOT" in our notes, so it will change. Nothing has been built or tested in people.
We plan brain-device companies and raise money for our ideas, so we are not a neutral judge of this one.
This is not available to anyone. If you are struggling now, talk to your own doctor or call your local crisis line.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or the public list of tests in people.
- **Our calculation**: our own design targets, scores and money estimates, from computer models, our spreadsheet model or our own analysis. None has been checked on a real device.
- **Teaching picture**: example figures for planning, such as example prices we made up for planning and wait times. They are not quotes, real prices or sales.
  On the public page this label marks drawings only. Example prices there carry their own words, "example price, not live".

The public page (`docs/startups/pulsedot-neuro.html`) follows the identity brief in `IDENTITY.md`: the "dot under the bone"
mark, a gentle, plain and careful voice, and the section order set there. Its "Move the cap" screen is a teaching
picture built only from the draft screen words in section 4. Example prices on the page say "example price, not live".

Sources used: our data files in `docs/atlas_data/`, plus the idea's notes and slide show (`docs/memos/pulsedot-neuro.html`,
`docs/decks/pulsedot-neuro.html`). Anything they do not say is marked "not known yet".

## 1. What it is, in one line

A planned brain implant, which we aim to make pea-sized, powered through the skull by a wearable cap, with no neck wires or chest battery.

## 2. Who it is for, and the problem

**The problem.** Today's brain stimulators run wires under the skin of the neck to a battery in the chest. Those wires
can break or get infected (Fenoy and Simpson, Journal of Neurosurgery, 2014; Public record). Non-rechargeable batteries need surgery to replace every few years;
rechargeable ones last longer but must be charged often. This is general background; source not checked here.

**Patients.** Our notes name people with severe depression that other treatments have not helped as the first group.
Source: our idea file (visions/pulsedot-neuro.json) says "treatment-resistant depression". The exact patient group, and how they
are chosen, is not known yet.

**Clinicians.**

- Functional neurosurgeons: surgeons who place devices that change how brain circuits work. They place the node.
- Psychiatrists who treat severe depression with devices. They refer patients and set the therapy.

**Buyers.** University neurosurgery centres, outpatient surgery centres (clinics where patients go home the same day),
and networks of psychiatrists who use device treatments.

**Why a buyer would care.** Our plan aims for a 20-minute placement, which would save operating-room time. This has never been measured.
Today's deep brain stimulator surgery can take several hours (general background; source not checked here).

**For a buyer, in one minute (the page opening).** The buyers we have in mind are those above (none asked yet). Example price: $28,000 per implant and
$3,500 per cap (example price, not live). Earliest US approval: our notes guess after 2031. That is a guess, not a forecast.
There would also be no chest-battery wires to fracture. These are claims from our plan.

## 3. The product

**Device.**

- **The node.** A sealed implant we aim to make pea-sized. It would sit just under the skull bone, above the dura, the brain's tough outer cover. It would send
  small electrical pulses to a chosen area on the brain's surface. It would have no battery and no wires into the brain.
- **The wearable cap.** It would send power to the node through the skull, using a magnetic field. The node would turn that field
  into electricity with a magnetoelectric layer (a material that makes a voltage when a magnetic field squeezes it).
  The cap would have built-in limits on how much heat the head absorbs (planned, not built).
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

This is our design proposal. No screen has been built or tried with real users. Every step below is planned.

**Who uses what.**

- **Patient**: the wearable cap, plus a small home tablet we lend. Many patients would have a carer helping.
- **Carer**: a family member or friend the patient names. In the first prototype they get a text message with a link to a short web page.
  That page shows only what the patient allows. It is not an app, and it is not designed yet; a gap.
- **Psychiatrist and clinic nurse**: the clinic software, on a desktop in the clinic.
- **Neurosurgeon and theatre nurse**: a surgery checklist screen, plus a test unit that talks to the node during surgery.
- **Buyer**: a cost and care-plan summary. It is a document and a short screen, not an app.
- **Test monitor**: a records screen, used only while the device is in a test in people.

**The home device: a lent tablet first.** For the paper and clickable prototypes we design for one tablet we lend.
It needs no setup by the patient, and works for people without a smartphone. It comes paired with the cap,
with large text, a speaker and a stand. A phone app may come later. Buttons on the cap alone are left out (see below).

**Rules every screen follows.**

- One main action per screen, on one large button.
- Plain words. A status is always written in words, never shown by colour alone.
- Nothing on the home screens can change the therapy. Only the psychiatrist can, in the clinic.
- If the cap, the tablet or the link fails, therapy is designed to stop safely. The node has no battery, so it is designed to go quiet
  when power stops. Neither is tested.
- A failure screen says what happened, what the person should do, and who to call.
- The patient is told openly what the clinic will see. Nothing is reported in secret.

### Patient: first use (at the clinic, with a nurse)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Welcome | the patient's first name, the clinic's name and phone number, and "Your nurse will help you set this up" | press "Start" |
| 2. Put on the cap | a picture of the cap on a head, front and side, with a mark where the node sits. A "Show me again" button plays a short video | press "It is on" |
| 3. Find the implant | the screen searches for the node, then says "Found your implant" in words and by voice | press "Next" |
| 3a. Implant not found at the clinic | "We cannot find your implant yet. Your nurse will move the cap and try again." | main button for the nurse: "Try again". After three tries: "Call the surgery team"; first use waits for them. Not designed further yet |
| 4. Try a short session | a 1-minute practice run, with a large "Stop" button and an "I feel unwell" button that always work | press "Stop" or let it finish |
| 5. Add a carer (optional) | "Would you like someone to see your sessions?" | add a name and phone number, or press "Not now". The entry screen is not designed yet; a gap |
| 6. Who sees what | "Your clinic sees when you do a session, if it ends early, and your mood answers. Your carer sees only what you allow. You can change this at any time." This promise needs the settings screen, still a gap (see "Settings: who sees what" below) | press "I understand" |
| 7. Your plan | the session times the psychiatrist set, in words, such as "Once a day, in the morning" | press "Got it" |

The patient leaves with a printed one-page guide. It has the cap pictures, the clinic number, and the plain answers below.

**Plain answers, in the printed guide and behind a "Questions" button on the tablet (draft):**

- "What does a session feel like?" Not known yet. We will write this after tests in people. Draft: "Tell your clinic about anything you feel."
- "Can I move during a session?" "Sit or lie still and rest. If the cap moves, the session pauses until you put it back."
- "Can I sleep or shower in the cap?" "No. Take the cap off to sleep or shower." This is our first-version choice, not a tested rule.
- "What if I stop using it?" "Your implant goes quiet when the cap is off. Please talk to your clinic before you stop, so they can plan your care."

### Patient: daily use (at home)

The planned session length and how often are not known yet. The screens work for any schedule. Words in square brackets are not decided yet.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Reminder | "Time for your session." A sound and an alert on the tablet, at a time the patient chose | press "Open"; smaller buttons "Later" and "Skip today" |
| 1a. Reminder put off or ignored (draft) | "Later" reminds once more in [1 hour]. If ignored or skipped, no more alerts that day and no blame message | none; the clinic sees no session that day |
| 2. Ready check | "Cap found. Ready to start." Also shows cap battery, in words such as "enough for today" | press "Start session" |
| 3. During the session | time left in large numbers, and "Working" in words. The screen can be left alone | none; "Stop" and "I feel unwell" are always there |
| 4. Done | "Session done. Thank you." Days in a row are not shown, to avoid guilt on missed days | press "Close" |
| 5. Weekly check-in | up to five mood questions chosen by the psychiatrist, one per screen | send answers, or "Skip this week" |

**Screens promised but not designed yet (gaps).**

- **Settings: who sees what.** Step 6 of first use and the carer section promise the patient can change what the carer sees,
  or remove a carer, at any time. That needs a settings screen on the tablet. Not designed yet.
- **Carer entry.** Step 5 asks for the carer's name and phone number, because the invite goes by text message.
  The screen that takes them is not designed yet.
- **After "Ask for a nurse visit".** Draft words: "We have asked your clinic for a nurse visit. They will call you by [next working day]."
  One action: "Close". The clinic's patient list shows "Nurse visit asked: cap not found". Not designed further yet; a gap.
- **Questions.** The plain answers above, one per screen, behind a "Questions" button. Not designed yet.

### Patient: when something goes wrong (draft words on screen)

These are the draft words. They must be checked with psychiatrists and patients before use.
Words inside square brackets are placeholders or medical wording that psychiatrists must approve.

| What happened | What the screen says | Safe fallback |
|---|---|---|
| Cap cannot reach the node | "The cap cannot find your implant. Move the cap as the picture shows, then press Try again." | after three tries, one screen: "Skip today's session. Your clinic will see this by [next working day]. [Missing one day is OK.] Call them if you are worried." Main button: "Skip today". Second button: "Ask for a nurse visit". Words in square brackets need psychiatrists' approval |
| Cap comes off or slips during a session | "The cap has moved. Your session has paused. Put it back as the picture shows." | if it is not back in [2] minutes, the session ends and counts as stopped early |
| Heat limit reached | "Your session paused to keep your head cool. This is a normal safety pause. Keep the cap on and rest. It will start again by itself in a few minutes." That the pause is normal and safe is a design aim, not tested. | if the cap comes off during the pause: "If you take the cap off, put it back within [2] minutes or the session ends early." Back on within [2] minutes, the session goes on; if not, it ends as stopped early. If it pauses three times: the session ends and the clinic is told. Screen: "Your session ended early to keep your head cool. You did nothing wrong. Your clinic will see this." One action: "Close" |
| Cap battery low, before a session | "The cap needs charging. Put it on the charger. You can start your session after that." | the session cannot start; nothing else changes |
| Cap battery low, during a session | "The cap battery is low. Your session will stop in [2] minutes. Charge the cap, then finish later today." | the session stops gently and counts as stopped early, not missed |
| Cap lost or broken | "Your cap is not working. Call your clinic on [clinic number] for a new one. Your implant simply stays quiet without the cap." The quiet implant is a design aim, not tested | no sessions until a new cap arrives; the clinic sees the gap |
| Tablet lost, broken or flat | no screen can show. The printed guide says: "If your tablet is lost, broken or will not charge, call your clinic on [clinic number]." | no sessions until the clinic lends a new tablet; the clinic sees the gap. Not designed further yet |
| Tablet lost its link to the clinic | "Your session works without internet. Your results will be sent later." | sessions still run; results wait on the tablet |
| Patient presses Stop | "Session stopped. That is fine. Your clinic will see it ended early. You can start again later today." | the clinic sees it was stopped early |
| Patient presses "I feel unwell" | "Your session has stopped. If you feel very unwell, call [emergency number]. Otherwise, call your clinic on [clinic number]." | the session stops at once; two large call buttons; the clinic is told |
| Mood answers suggest a crisis | "You said things are very hard right now. Please call [clinic number] now. If your clinic is closed, call [crisis line], open day and night. In an emergency, call [emergency number]." | three large call buttons. In working hours the clinic is told at once |
| Crisis answer, out of clinic hours | "Your clinic is closed now. Call [crisis line], open day and night, or [emergency number]. Your clinic will see your answer when it opens." | the alert goes to the clinic's list for the next working day; who else gets it at night is not known yet (question 9) |

**The crisis rule.** Which answer, to which question, counts as a crisis is set by the psychiatrist. The rule is not known yet.
The crisis wording is a draft, and must be checked with psychiatrists and patient groups before use.

### Carer

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Invite | a text message: "[Name] has invited you to a care page." It does not name the treatment. It holds a link | open the link, then accept or decline |
| 2. Daily view | on a short web page from that link: "Session done today" or "No session yet today", in words. The page is not designed yet; a gap | none; read only |
| 3. Help mode | not decided: see question 10. If allowed, the same steps as the patient, when the patient asks for help | if allowed, press "Start session" with the patient |

A carer cannot change settings or read mood answers unless the patient agrees. The patient can remove a carer at any time.

### Psychiatrist (and clinic nurse)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Patient fit | history, past treatments, and the checklist for taking part, ticked in words | mark "Suitable" or "Not suitable", then refer |
| 2. Before surgery | the referral note and the surgeon's planned date | send to the surgeon |
| 3. First settings visit | only settings inside the safety limits are offered; each change needs a reason typed in | save the starting settings |
| 4. Patient list | one row per patient, sorted with "needs attention" first, each reason in words | open a patient |
| 5. Progress | sessions done, sessions stopped early, cap wear time and mood answers over time | change settings or book a visit |

**Psychiatrist failure screens.**

- Setting out of range: "This setting is above the safety limit of [limit]. Choose a lower one." The save button stays off.
- No sessions for 3 days: the patient moves up the list with "No sessions for 3 days". The nurse is prompted to phone.
- Crisis answer: "[Name] gave a crisis answer on [date]. Please contact them today." It cannot be dismissed until someone records a call.
  No one is named to act on this at night yet; this is a gap (question 9).
  The rule that raises it is set by the psychiatrist; the rule is not known yet.

### Neurosurgeon (and theatre nurse)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Planning | the brain scan with the target area and the planned node spot | approve the plan |
| 2. Surgery-day check | node batch number, expiry date and seal test record, side by side with the plan | confirm it matches |
| 3. Check before closing | a live test that the test unit can power the node and hear it answer | mark "Placement done" |
| 4. Handover note | node position, test result and any notes, sent to the psychiatrist | send the note |

**Surgeon failure screens.**

- Record mismatch: "Batch number does not match the plan. Do not open this node. Use a different node or stop." The next step stays locked.
- Node does not answer: "The node is not answering. Check the test unit is over the node, then try again." After three tries it says "Consider removing and replacing the node."

### Handovers between people

1. **Psychiatrist to surgeon.** The referral note goes to the surgeon's planning screen. The surgeon sees why the patient was chosen.
2. **Surgeon to psychiatrist.** The handover note arrives on the psychiatrist's patient list as "New: placement done".
3. **Surgeon to patient.** Before the patient goes home, the theatre nurse gives a card: "Your first cap fitting is on [date] at [clinic]."
   The same date shows on the clinic's patient list.
4. **Clinic to patient.** At the first fitting a nurse sits with the patient through steps 1 to 7. The patient leaves with the printed guide.
5. **Patient back to clinic, for re-fitting.** If the patient forgets how to place the cap, they press "Show me again" for the video,
   or use the guide's pictures. If the cap is still not found after three tries, the same screen as in the failure table shows.
   Its main button is "Skip today"; its second button is "Ask for a nurse visit".
   That second button leads to a draft confirmation screen, listed in the gaps above. It is not designed yet.
6. **Patient to carer.** The patient chooses what the carer sees. The default is "session done or not" only.
7. **Patient to clinic, every day.** Session results go to the clinic. The patient is never asked to report numbers by hand.

### Buyer (hospital or clinic)

| Step | What it shows | The one action |
|---|---|---|
| 1. Cost summary | example prices and operating-room time, each marked as an example | ask for a talk |
| 2. Care plan | how the yearly care plan would work, and who supports the cap | ask questions |

All prices on these screens are Teaching picture figures. There are no real quotes yet.

### Test monitor (only during a test in people)

| Step | What it shows | The one action |
|---|---|---|
| 1. Records | every visit, side effect and signed change, in date order | sign and lock a record |

Failure: "Signature did not save. The record is still open. Nothing is lost. Please sign again."

### Accessibility for the real users

- **Low energy and low mood.** Few steps, one button per screen, no streaks or scores, and no blame when a session is missed.
- **Slow or unclear thinking.** Short sentences, one idea per screen, and the same layout every day.
- **Low vision and older users.** Large text by default, high contrast, and every status spoken aloud on request.
- **Shaky hands.** Large buttons with space between them. The cap fits by feel, with a raised mark at the front.
- **Hearing loss.** Every sound alert also shows on screen and can vibrate.
- **Screen readers.** All screens label every button and status in words.
- **Tired clinic staff.** The patient list puts problems first, in words. No alarm sounds for things that can wait.
- **Language.** Plain English first. Other languages are planned but not chosen.
- **Privacy on a shared phone.** Text messages never name the treatment.

### Deliberately left out of the first version

- **Patients changing their own settings.** Too risky without clinic oversight. Only the psychiatrist can change therapy.
- **A phone app, and buttons on the cap alone.** One lent tablet is simpler to design, test and support first.
- **Charts of mood for patients.** A falling line could upset someone with depression. Patients see words, not graphs.
- **Streaks, badges and reminders that scold.** They can make people feel worse on bad days.
- **Brain recordings on any screen.** The node is planned to stimulate only. What it can sense is not known yet.
- **Video calls in the app.** Clinics already have their own systems.
- **A buyer dashboard.** Buyers need a short summary, not an app, at this stage.
- **Many languages.** We will choose after we know which hospitals take part.

### UX assumptions we have not tested, and the cheapest test for each

| Assumption (not tested) | Cheapest test |
|---|---|
| Patients can place the cap well enough at home | paper cap and a printed head picture; watch 5 people try, with no help |
| Patients accept wearing the cap daily (hair, comfort, being seen in it) | 5 people wear a dummy cap for 3 days and tell us how it went |
| Patients find a lent tablet easier than a phone app | a paper prototype of both, tried by 5 people |
| A patient with low energy will start a daily session | a 2-week reminder-only trial with 5 volunteers, using a dummy app |
| "No streaks" feels kinder, not less motivating | show both versions on paper to 5 people with lived experience of depression |
| The heat-pause message does not frighten people | show it on paper to 5 people and ask what they think is happening |
| The crisis wording is clear and not frightening | review by 3 psychiatrists and one patient group |
| The carer invite wording is private enough | show "[Name] has invited you to a care page." to 5 patients and ask if they would send it |
| Carers want only "session done or not" | interview 5 carers of people with depression |
| Psychiatrists will read a "needs attention" list daily | a paper patient list shown to 5 psychiatrists and 5 clinic nurses |
| Surgeons will use the batch check, not skip it | walk 3 theatre nurses through a paper checklist in a mock theatre |
| Three tries before skipping is right | ask 5 nurses and 5 patients what they would do at each try |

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
allowed for sale. Our notes say this; source not checked here. Powering an implant from outside, with no battery,
is not new: our notes say Motif's is battery-free too (not checked here). What would set PulseDot apart is open question 7.

## 7. Known vs not known yet

**Known:**

- At least one real, similar implant we know of is in an early test in people: Motif Neurotech's RESONATE study
  (ClinicalTrials.gov registry number NCT07594483, from our data files; source not checked here). Others may exist.
  Label: Public record, but this registry number is from our data files and not checked here.
- A 2019 published study (Benabid and others, The Lancet Neurology, doi 10.1016/S1474-4422(19)30321-7) reported that a wireless implant over the dura let one man with paralysis of all four limbs control
  a powered body frame (an exoskeleton). **Public record**
- A 2022 published study (Chen, Kan, Yu, Yang, Robinson and others, Nature Biomedical Engineering, doi 10.1038/s41551-022-00873-7)
  showed a tiny magnetoelectric implant stimulating nerves, at lab stage. **Public record**
- A 2014 published review (Fenoy and Simpson, Journal of Neurosurgery) reported that brain stimulator wires can break
  or get infected, needing more surgery. **Public record**

**Our design targets (lines we set, not results):**

- Power margin line: at least 1.25 times the power the node needs. **Our calculation**
- The US limit for phones: at most 1.6 watts absorbed per kilogram of tissue (US phone rule; source not checked here). No label: source not checked here.
- Head heat line: we chose that same 1.6 limit as our line. The choice is ours. **Our calculation**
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

**Money (example prices and our own estimates, not sales):**

- $28,000 for the implant, an example price we made up for planning, not a quote or real price. **Teaching picture**
- $3,500 for the wearable cap, an example price we made up for planning, not a quote or real price. **Teaching picture**
- Our spreadsheet model estimates $64 million and 70 months before the first sale. **Our calculation**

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
7. How do we stay clearly apart from Motif Neurotech, which is already testing a similar implant? Our name is close
   to its implant, "DOT", so the name will change.
8. We chose a lent tablet for the first prototypes. Should a phone app follow, and when?
9. Who gets a crisis alert out of clinic hours? The patient's screen text is drafted in section 4.
10. Should carers be able to start a session for a patient who cannot use the screen?
