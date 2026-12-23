# VagusPulse Bio: the end-to-end plan

This is our own untested idea. VagusPulse Bio is a working name we made up. It has not been tested in people.
No regulator has allowed it for sale. There are no customers, sales, partners or measured results.
There is nothing to buy, trial or order yet. The first planned step, in months 0 to 3, is bench work (lab tests with no people or animals), interviews and a patent search.

Every figure carries one evidence label:

- **Public record**: from a public source.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number for planning, not a sale or a result.

Sources used: the `vaguspulse-bio` entry in `docs/atlas_data/startups.json`, the other `docs/atlas_data/*.json` files
that mention it, `docs/memos/vaguspulse-bio.html` and `docs/decks/vaguspulse-bio.html`. Nothing else.

## 1. What it is, in one line

A planned neck implant that would pulse the vagus nerve, aiming to calm inflammation. It would set each dose from the
nerve's own reply, with a separate heart-rate check that would stop the pulses.

## 2. Who it is for, and the problem

- **Patients:** adults with rheumatoid arthritis first (the immune system attacks the joints). Crohn's disease (it
  attacks the gut) may come later; it is out of the first version.
- **Clinicians:** joint doctors (rheumatologists), gut doctors, and the neck or nerve surgeons who would place the
  implant.
- **Buyers:** specialist arthritis centres first, then health plans, and employers who pay their staff's health
  costs directly. Gut-disease (Crohn's) centres come in only if that illness is added later.
- **What already exists:** SetPoint Medical's implant for rheumatoid arthritis is already approved in the US (see
  section 6). Nobody has shown that our idea would do better than it.

**The problem.** Many patients take biologic drugs, made from living cells. Our notes give an example cost of over
$60,000 a year per patient (Teaching picture). These drugs weaken the immune system. For many patients they stop
working over time.

**Why it is hard.** The vagus nerve also controls the voice box and slows the heart. Too strong a pulse can cause a hoarse
voice or a dangerously slow heart. The dose must stay inside a narrow window.

## 3. The product

- **Nerve cuff.** A soft sleeve around the vagus nerve in the neck. It would send each pulse and record the nerve's reply.
- **Reply-guided dosing.** The nerve's combined electrical reply to a pulse is called an ECAP (evoked compound action
  potential). The implant would adjust each dose so the reply stays inside the window the doctor set.
- **Small implant.** A sealed metal case under the skin. It would make and time the pulses. Where it would sit is
  not decided yet.
- **Heart-rate watchdog.** A separate check, apart from the dosing software, that would stop all pulses if the heart slows
  below a safe line.
- **Clinician tablet.** It would set the dose window and show each patient's history.
- **Patient app and tracking service.** It would give a short daily symptom check and a dose record for the clinic.
- **Power.** Battery or outside charging: not known yet.

How it is used: a surgeon places the cuff and implant in a short operation in the neck, not on the skull. A doctor
sets the dose window at a clinic visit. The implant then gives doses on its own, and the patient answers a daily check.

## 4. Product UX

This whole section is our design proposal. No screen has been built or tested with patients, doctors or buyers.

Three rules shape every screen:

- **One action per screen.** Each step asks the person to do one thing.
- **Safety never waits for the phone.** The heart-rate watchdog runs inside the implant. A lost phone or a dead app cannot turn it off.
- **A gap is shown as a gap.** A missing reading or answer is never filled with a zero or a guess.

**Words the patient screens explain the first time they appear**

- **Dose window:** "The range of pulse strengths your doctor chose for you. The implant stays inside it."
- **Safe heart rate:** "The lowest heart rate at which pulses may run. Below it, the implant stops pulsing."
- **Watchdog:** "A separate check inside the implant. It watches your heart rate and stops the pulses on its own."
- **Pair:** "Link your phone to your own implant, so the app can read it."

### 4.1 Who uses it, and where the work passes between people

| From | To | What would be handed over | How the screen would show it |
|---|---|---|---|
| Surgeon | Joint doctor | A placed cuff that gave a clear nerve reply, and a watchdog that would have passed its test in theatre | A signed operation summary would appear in the doctor's clinic list |
| Joint doctor | Patient | A chosen dose window, switched on | The tracking service would tell the app over the internet, before pairing. The app would move from "Waiting for your clinic" to "Pair the app", then to "Your implant is on" |
| Patient | Joint doctor | Daily symptom answers | Answers and gaps would appear on the patient's history |
| Implant | Clinic on duty | A watchdog stop, as soon as the phone relays it | An urgent phone call to the clinic (see 4.5, "Urgent: watchdog stop") |
| Implant | Joint doctor | Every paused dose | The patient would move up the clinic list |
| Studio | Buyer | What is known and not known yet | An evidence summary, with every figure labelled |

**Carers.** A carer, such as a partner, can sit with the patient and use the patient's own phone. A separate carer login is left out of the first version (see 4.9).
If the patient faints or cannot use the phone, the carer does not need to unlock it.
The carer shows the emergency card on the lock screen and calls 911 (999 in the UK). The exact card words are in 4.2.

### 4.2 Patient: first use

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Is this for me? | Who it may suit, and that it is not proven. The risks of the operation: infection, bleeding, a neck scar, harm to nearby nerves. Known side effects of nerve pulses: a hoarse voice, a cough, a slow heart | Book a clinic talk |
| 2. Before the operation | What happens on the day, what to bring, who to phone with questions | Confirm the date |
| 3. Waiting for your clinic | "Your implant is placed. It stays off until your doctor sets it up." | Nothing to do; the screen says so |
| 4. Pair the app | "Pair means link your phone to your own implant. Hold the phone flat over your implant, where your clinic showed you." Then the implant's name: "VP-XXXX. This matches the name on your clinic letter and emergency card." Shown only after the tracking service tells the app, over the internet, that the clinic has switched the implant on | Press "This is my implant". If the name does not match the clinic letter, "This is not my implant" leads to: "Ask your clinic for help." |
| 5. Your implant is on | What a normal day looks like, the three daily questions, and what "dose window", "safe heart rate" and "watchdog" mean, in the exact words of the list above | Press "Show me today" |
| 6. Emergency card | The exact card words (below), on screen and on a wallet card | Save the card to the phone's lock screen |

**Emergency card words:** "I have a vagus nerve implant in my neck. Implant VP-XXXX. Call [clinic number]. Ask my clinic before any MRI scan. If I have fainted, call 911 (999 in the UK)."

Step 4: how close the phone must be is not known yet. Our design guess is a few centimetres, so the screen shows the gesture as a picture.
If pairing fails after switch-on, the screen says: "Your implant is on and is designed to work without the phone. Try again, or call your clinic."
Step 6 is for ambulance and hospital staff. How staff would switch the implant off in an emergency is not known yet.
What MRI scanners and airport scanners would do to the implant is not known yet (see 4.10).

### 4.3 Patient: each day

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Today | Normal day: "Today's doses ran" with a tick. After one paused hour: "One dose paused. The implant will try again in one hour." with a half circle (our proposal, not decided). After a whole day of paused doses: "Today's doses did not run" with an empty circle. After a stop: the "After a stop" screen, with a warning triangle | Press "Answer today's questions" |
| 2. Three questions | Joint pain, stiffness, tiredness, each 0 to 10 with large buttons. 0 is best and 10 is worst: "0 No pain" to "10 Worst pain you can imagine"; "0 No stiffness" to "10 Cannot move"; "0 Not tired" to "10 Too tired to do anything". A spoken answer is read back: "You said 7. Is that right?" with "Yes" and "No" buttons. No: the screen shows the 0 to 10 buttons again for that question | Send the answers |
| 3. Done | "Thank you. Your clinic will see this." | Close the app |
| Today, after a stop | "Your doses are stopped until your doctor checks. Call your clinic now on [number]. At night and at weekends this number goes to the on-call doctor. If you feel faint, call 911 (999 in the UK)." Only once the tracking service confirms it got the stop does the clinic line change to "Your clinic has been told. Your clinic will phone you. If no one has phoned within 30 minutes, call your clinic on [number]." The 30 minutes is our proposal, not decided. The clinic's number is shown in large type | Press "Call my clinic" |
| When needed: side effect | Common side effects, such as a hoarse voice or a cough, and the clinic's number. "At night and at weekends this number goes to the on-call doctor. If you feel faint, call 911 (999 in the UK)." | Press "Call my clinic" |
| When needed: I want it off or out | "Call your clinic. Your doctor can switch the implant off at a clinic visit. Taking it out needs another neck operation. Your doctor will talk it through with you." | Press "Call my clinic" |

The three questions should take under one minute. That time is our target, not a measured result.
The on-call number is planned; each clinic would have to agree it before any test. Whether the cuff can always be taken out safely is not known yet.

### 4.4 Surgeon who places the implant

The surgeon is scrubbed and cannot touch a tablet. A theatre nurse holds it and presses for them. The screen is read from across the room.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Test pulse | One large word: "Clear reply" or "No clear reply", with the reply trace below | Accept the cuff, or move it and test again |
| 2. Watchdog test | That a pretend slow-heart signal stopped the pulses, with the time it took | Confirm the test passed |
| 3. Close | A summary for the patient record: cuff position, test results, implant serial number | Sign and hand over to the clinic |

### 4.5 Joint doctor

**First visit after the operation**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Strength test | Nerve replies at rising pulse strengths, run one at a time while the patient is in the room | Mark the first strength that causes a hoarse voice or cough |
| 2. Set the window | The suggested dose window, kept below the voice limit from step 1. The heart limit is a fixed line: pulses stop below 45 beats a minute (a line in our notes; its basis is not recorded) | Choose the window |
| 3. Switch on | A plain summary of the window, read back in words | Press "Switch on" |

**Urgent: watchdog stop**

| Step | What happens | The one action |
|---|---|---|
| 1. Alert | When the patient's phone relays a stop, the tracking service phones the clinic. In clinic hours it rings the clinic nurse on duty. At nights and weekends it rings the on-call joint doctor | Answer the call |
| 2. Patient page | The stop time, the heart rate before it, and whether the patient answered today's questions | Press "Call the patient" |

Our target is a call to the clinic within 15 minutes of the phone relaying the stop. This is a target, not a measured result.
If nobody answers, the call moves to the next person on the clinic's list. Each clinic would set that list before any test.
What to do if the patient does not answer is not decided yet. Each clinic would set it before any test.

**Each week**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Clinic list | Every patient. Stopped doses first, then paused doses, then missed answers, then the rest | Open the top patient |
| 2. Patient history | Doses, nerve replies, watchdog stops and symptom answers over weeks, with gaps hatched | Keep the window, or change it |
| 3. Visit note | A short summary for the patient record | Save the note |

Only a doctor can change the window. The screen will not accept a window above the voice limit found in step 1.
Only a doctor can switch pulses back on after a watchdog stop, and only after the patient has been checked.

### 4.6 Hospital buyer or health plan

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Evidence summary | What is known and not known yet, each figure with its evidence label | Decide whether to talk further |
| 2. Cost comparison | Not built. How we would compare implant costs with drug costs is not known yet | None yet |

### 4.7 When something goes wrong

| What happened | Exact words on screen | Safe fallback |
|---|---|---|
| Heart slowed, phone near and online | The app shows the one "After a stop" screen (see 4.3). Until the tracking service confirms it got the stop, it says "Call your clinic now on [number]." After that it says "Your clinic has been told." | Pulses stay off until a doctor checks. The patient cannot switch them back on. |
| Heart slowed, phone near the implant but offline | "Dose stopped: your heart slowed too much. Your phone cannot reach your clinic. Call your clinic now on [number]. At night and at weekends this number goes to the on-call doctor. If you feel faint, call 911 (999 in the UK)." | Pulses stay off until a doctor checks. The phone sends the stop to the clinic as soon as it is online. |
| Heart slowed while the phone was away | "Dose stopped while your phone was not near. Call your clinic now on [number]. At night and at weekends this number goes to the on-call doctor. If you feel faint, call 911 (999 in the UK)." This changes to "Your clinic has been told" only once the tracking service confirms it got the stop | The implant stops pulses on its own and stores the stop. The phone relays it on the next link. |
| No clear nerve reply | "Dose paused: the implant could not read the nerve's reply. It will try again in one hour." | No dose is given on a guess. The history shows a hatched gap, never a zero. |
| Paused all day | "Today's doses did not run. Please call your clinic on [number] today." This changes to "Your clinic has been told. You do not need to do anything." only once the tracking service confirms it. | The patient moves up the clinic list. |
| App cannot reach the implant | "No link to your implant. Your implant is designed to keep working without the phone. Hold the phone over your implant and try again. If this keeps failing, call your clinic on [number]." | The implant is designed to keep the doctor's window and the watchdog. The phone cannot check this while there is no link. |
| Pairing fails after switch-on | "Your implant is on and is designed to work without the phone. Try again, or call your clinic." | The implant keeps the doctor's window. The watchdog still works. |
| Wrong implant nearby | "This is not your implant. Ask your clinic for help." | The app will not pair. Nothing on the implant changes. |
| Answers could not be sent | "Your answers are saved on this phone and will send when you are online. You do not need to answer again." | Answers are designed to stay on the phone until sent, and are not shown as a gap. |
| Symptom check missed | "No answers today. You can answer tomorrow." | The clinic sees a gap, not a guessed score. |
| Clinic has not heard from the implant | "Last heard from: 3 days ago" on the doctor's list | Shown as unknown, never as fine. |
| Doctor picks too strong a window | "This is above the voice limit you found. Choose a lower strength." | The window is not saved. |
| Low power | Not known yet; it depends on the power choice | Not known yet |

**How a stop reaches the patient.** When the phone is near, the app would send a push notification with an alarm sound. Our aim is for it to sound even when the phone is silenced. Phone makers limit this, so whether it is possible is not known yet.
When the phone is away, the patient would see the message when the phone next links to the implant. The same alarm would then sound.
Whether the implant itself could buzz to warn the patient is not known yet.

The phone wording for "If you feel faint" needs review by clinicians before any test.

### 4.8 Accessibility for the real users

- **Painful, stiff hands (rheumatoid arthritis).** Large buttons, one tap per answer, no swiping, pinching or typing.
- **Voice is optional.** Answers can be spoken and are read back to confirm. A tap always works too, because a hoarse voice is a known side effect.
- **Tiredness.** Three questions, under a minute as a target, and missing a day is fine.
- **Low vision and older users.** Text can be enlarged. Every screen works with a screen reader.
- **Colour.** Alerts use words and a shape, never colour alone.
- **Carers and emergencies.** The emergency card shows on the lock screen, so nobody needs to unlock the phone.
- **Scrubbed surgeon.** One large word on the theatre screen, read from across the room. A nurse presses for them.
- **Busy clinic.** The clinic list puts the patients who need a look first, so a doctor can stop reading early.
- **Plain words.** The patient guide says plainly that the implant is not proven. Other languages are not planned yet.

### 4.9 Left out of the first version, and why

- **Patient dose controls.** Only a doctor changes the window. A wrong dose can slow the heart.
- **Nerve reply charts for patients.** Raw traces would worry more than help. Patients see "ran", "paused" or "stopped".
- **Messages to the clinic in the app.** Nobody watches them at night. The app shows "Call my clinic" and the number instead.
- **A separate carer login.** It raises consent and privacy questions. A carer uses the patient's phone with them, or the lock-screen card.
- **Smartwatch app.** One device is enough to test first.
- **Crohn's disease screens.** Crohn's is out of the first version (see section 5).
- **Buyer cost calculator.** Its method is not chosen.

### 4.10 Untested UX guesses, and the cheapest test for each

| Our guess | Cheapest test |
|---|---|
| People with stiff hands can pair the app and answer three questions in under a minute | Paper prototype, timed, with 5 people who have rheumatoid arthritis |
| Patients can tell "paused" from "stopped" without alarm | Read-aloud test of the failure screens with 5 patients |
| Patients understand "dose window", "safe heart rate", "watchdog" and "pair" from the plain explanations | Ask 5 patients to explain each word back after reading the screen |
| Three questions are enough for a doctor to judge progress | Show 5 joint doctors made-up histories and ask what is missing |
| Doctors can set a window from the strength test screen | Paper prototype with made-up replies, 5 joint doctors |
| A theatre team can read "Clear reply" from across the room | A mock screen in a training theatre with 3 surgical teams |
| Voice answers work for quiet or hoarse voices | Try the phone's built-in voice input with 5 people speaking quietly |
| The clinic list order fits a real clinic week | Sit in on one arthritis clinic session and map what they check first |
| A clinic can answer an urgent stop call within 15 minutes, day and night | Walk through the call chain on paper with 2 arthritis clinics |
| A 45 beats a minute line does not cause false stops during sleep or in fit patients | Replay public overnight heart-rate recordings through the watchdog logic and count the stops |
| Paramedics find the emergency card on a locked phone | Ask 5 paramedics to find it on a locked phone, timed |
| The card tells staff enough before an MRI scan | Show the card to 3 MRI safety staff and ask what they would do next |
| MRI scanners leave the implant and patient safe | Not known yet; ask an MRI safety expert to review the design before any bench test |
| Airport scanners leave the implant working | Not known yet; pass a bench unit through a walk-through metal detector and check its settings after |
| Buyers want an evidence summary before any cost figure | Show a paper summary in the 10 buyer interviews already planned |

### 4.11 The dosing example on the startup page

The startup page (`docs/startups/vaguspulse-bio.html`) has a small teaching example: the reader picks what happens after
one pulse, and sees what the implant would do next. It uses only the screen wording above. Teaching picture; made up,
not from any patient. The dosing rule in it is our proposal, not decided.

| After one pulse | What the implant does next | Patient's Today screen | Clinic list |
| --- | --- | --- | --- |
| Clear reply | Next dose stays at this strength, inside the window | "Today's doses ran", with a tick | Dose and reply added to the history |
| Faint reply | Next dose one step stronger, never above the window the doctor set below the voice limit | "Today's doses ran", with a tick | History shows doses rising; doctor keeps or changes the window at the next visit |
| No clear reply | "Dose paused ... It will try again in one hour." No dose on a guess | "One dose paused ..." with a half circle (our proposal) | Paused all day: patient moves up the list |
| Heart slows below 45 beats a minute | Heart check stops every pulse until a doctor checks | "After a stop" screen, warning triangle | Urgent call; stopped doses first |

The page's identity brief is `house/startups/vaguspulse-bio/IDENTITY.md`.

## 5. First version scope

**In**

- One nerve cuff and one small implant, for adults with rheumatoid arthritis.
- Doses set by the nerve's reply, inside a window the doctor chooses.
- The heart-rate watchdog.
- Clinician tablet, a simple patient app, the daily symptom check.

**Out**

- Crohn's disease, until the arthritis version has been tested.
- Children.
- Automatic changes to the dose window; only a doctor changes it.
- Wireless implants placed through a blood vessel. Two linked lab studies in animals, not checked here, point this way, but it is out of scope.
- The cost comparison for buyers, until its method is checked.

## 6. Path to approval, in plain words

A lasting implant on a nerve would very likely be treated as a highest-risk (Class III) device by the US regulator (FDA), as SetPoint's was.

1. **Permission to test.** The US regulator (FDA) must allow tests in people first. This is called an IDE
   (investigational device exemption).
2. **Full approval.** After the tests, the US regulator (FDA) decides on full approval, called PMA (premarket approval).

The nearest example: SetPoint Medical, a real company, has a neck implant for rheumatoid arthritis. It was approved by
the US regulator (FDA) on 30 July 2025, approval number P240039 (Public record). Its test in people, NCT04539964,
enrolled 243 adults; 242 were split at random between the implant and a sham (Public record). Its posted results show it
met its main goal, a measure of joint improvement (Public record). It is not ours. We checked both against the FDA's
approval records and ClinicalTrials.gov on 22 December 2026.

**Evidence it would need**

- Bench tests of the cuff, the pulses and the watchdog shut-off.
- Proof that the sealed case keeps body fluid out for years.
- Tests that the materials are safe inside the body.
- Animal tests of nerve safety and the heart-rate stop.
- Software and cyber security records, and a quality system for making medical devices.
- A small first test in people, then a large test against a sham. A sham means some people get the implant switched
  off, and nobody knows who. Our notes say this large test (200 or more patients) is the main barrier (Teaching
  picture).

**Payment.** A payment code exists for placing a vagus nerve stimulator: CPT 64568 (Public record; source not checked here). CPT is the US list of
billing codes for medical procedures. Whether insurers would pay for this implant under it is not known yet.

## 7. Known vs not known yet

**Known: public record and example numbers**

| What | Figure | Label |
|---|---|---|
| SetPoint Medical's implant | Approved by the US regulator (FDA), 30 July 2025, P240039 (checked 22 December 2026) | Public record |
| SetPoint Medical's test in people | NCT04539964: 243 adults enrolled, 242 split at random against a sham; met its main goal (checked 22 December 2026) | Public record |
| Linked public sources | Three are linked to this idea; none tests this device. Two are lab work in animals; one is a medical society's website (see list below); source not checked here | Public record, not checked here |
| Example prices | Implant $32,000, plus $300 a month for dosing and tracking | Teaching picture |
| Example money to first sale | About $55 million over about 60 months | Teaching picture |
| Example part waits | Sealed case connectors about 26 weeks; custom chips about 24 weeks | Teaching picture |
| Example operation | About 45 minutes, without an overnight stay | Teaching picture |
| Payment code for the operation | CPT 64568 exists for placing a vagus nerve stimulator; its use here is untested (source not checked here) | Public record |

**The three linked public sources**

Source not checked here: we have not opened these three links ourselves.

1. A wireless nerve implant tested in pigs (lab work in animals): https://doi.org/10.1038/s41551-022-00873-7
2. Vagus nerve pulses from inside a neck vein (lab work in animals): https://doi.org/10.1088/1741-2552/acdb9b
3. The website of the North American Neuromodulation Society (NANS), a medical society: https://www.nans.org. Our notes
   list its yearly meeting as a place where nerve-reply dosing is discussed. It shows no result for this device.

**Our early numbers, not checked**

Two are lines in our notes; one comes from our computer model. Their basis is not recorded yet (open questions 1 and 2).

| What | Figure | Label |
|---|---|---|
| Heart-rate watchdog line | Pulses stop below 45 beats a minute. This is a line in our notes, not a calculation; who chose it and why is not recorded | None: a note, not a calculation |
| Wrong-fibre check | At most 6.5% stray activity in thin C-fibres (which can cause side effects); it is a line in our notes, not a calculation; what the 6.5% counts is not recorded | None: a note, not a calculation |
| Blood flow under the cuff | A model of blood flow in the nerve gave a ratio of 1.29; what it compares is not recorded | Our calculation |

**Not known yet**

- Whether reply-guided dosing calms inflammation in any person.
- Whether the nerve's reply stays clear for years as scar tissue grows round the cuff.
- Power source: battery or outside charging.
- Cost to make the implant.
- Test sites. Our notes list two US academic centres as possible sites; none has been approached.
- Whether patents block the cuff, the reply sensing or the shut-off.
- How a buyer cost comparison would be worked out.

## 8. Top risks and a cheap first test for each

| Risk | Cheapest first test |
|---|---|
| The nerve's reply is too faint to read inside the body | Record replies on a bench nerve model with body-like noise, before any animal |
| The watchdog reacts too slowly | Play recorded slow-heart signals into a bench unit and time each stop |
| Pulses reach the voice nerve fibres | Check the computer model against published nerve maps |
| It adds little over SetPoint Medical's approved implant | Ten interviews with joint doctors on what reply-guided dosing would change |
| Buyers will not pay up front | Ten interviews with health plans and employers before building a cost model |
| Patents block the design | A patent search on cuffs, reply sensing and heart shut-offs |
| Sealed case parts arrive late | Ask two suppliers for lead times early (example: about 26 weeks, Teaching picture) |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Bench nerve model; doctor and buyer interviews; patent search |
| 3 to 6 | First lab cuff and pulse unit; watchdog timed on the bench |
| 6 to 9 | Choose the power source; first screens tested on paper with doctors and patients (see 4.10) |
| 9 to 12 | An early meeting with the US regulator (FDA); quality system started |
| 12 to 18 | First animal safety tests planned; sealed case samples ordered early |

## 10. Open questions for the owner

1. What does the 1.29 blood-flow ratio compare, and what line counts as safe?
2. Who chose the 45 beats a minute watchdog line and the 6.5% wrong-fibre limit, and on what basis?
3. Battery or outside charging for the first version?
4. Rheumatoid arthritis first, or Crohn's disease first?
5. What would reply-guided dosing do better than SetPoint Medical's approved implant, in a way a doctor would notice?
6. Should the first version share a sealed case and chip with our other implant ideas, as our supply notes suggest?
7. Which test sites should we approach, and when?

Closed: SetPoint Medical's approval (P240039) and study NCT04539964 were checked against the FDA's approval records and
ClinicalTrials.gov on 22 December 2026. The study record shows 243 enrolled and 242 split at random, so we now say both.
