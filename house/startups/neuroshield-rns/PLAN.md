# NeuroShield RNS: end-to-end plan

NeuroShield RNS is a made-up working name for one of our untested ideas. It is a plan, not a company or a product for
sale. It has not been tested in people. No regulator has allowed it for sale.

Every figure below carries one evidence label:

- **Public record**: from a public source, such as the US regulator's public list of approvals or the public US list
  of tests in people.
- **Our calculation**: our own engineering model, never measured in a person or built as hardware.
- **Teaching picture**: an example number for planning, not a sale, a price list or a measured result.

Facts come from our data files (`docs/atlas_data/*.json`), the idea's memo (`docs/memos/neuroshield-rns.html`)
and its slide show (`docs/decks/neuroshield-rns.html`). Two published sources are also named where they are used: the
2017 guideline from the American Academy of Neurology on sudden death in epilepsy, and a 2020 review by Razavi and
others in the journal Epilepsia. Anything else is marked "not known yet".

## 1. What it is, in one line

A small implant set into the skull that listens to the brain and sends a short, gentle pulse only when a seizure starts.

The method is called responsive neurostimulation (RNS). "Responsive" means it acts only when it detects a seizure,
not on a fixed timer. "Closed loop" means the same device listens and responds.

**Planned difference from NeuroPace.** NeuroPace's approved implant already works this way. Ours aims to stay safe in a
strong 3 tesla MRI (magnetic resonance imaging) scanner. This is untested, and NeuroPace's own scanner rules are not
checked here.

## 2. Who it is for, and the problem

**Patients.** Adults with epilepsy whose seizures start in one part of the brain (focal epilepsy) and keep coming
despite drugs.

**Clinicians.** Epilepsy doctors (epileptologists) and brain surgeons who place, set and review brain implants.

**Buyers.** Level 4 epilepsy centres in the US. These are the most specialised epilepsy centres, as graded by the
National Association of Epilepsy Centers.

**The problem.** Many people with epilepsy keep having unpredictable seizures even with drugs. Our notes put this at
roughly one in three. The public source behind that figure is not linked in our data yet, so we treat it as not known
yet. Seizures that keep coming bring a risk of injury, and a rare risk of sudden unexpected death in epilepsy. Source: the 2017
guideline on this from the American Academy of Neurology. (Public record)

**Why it is hard.** Three demands pull against each other:

- The implant must catch a seizure within a tenth of a second (100 milliseconds). This is our own design target,
  from our slide show. No doctor or regulator has set it.
- False alarms waste pulses, which would drain a battery meant to last 10 years.
- It must not heat up inside a 3 tesla magnetic resonance imaging (MRI) scanner. A 3 tesla scanner is a strong kind
  common in hospitals. Metal parts and leads can heat in it.

## 3. The product

### Device

- **Implant in the skull.** A sealed metal case set into the bone. It holds the battery, the seizure detector and the
  pulse maker.
- **Two kinds of lead.** A thin strip that lies on the brain surface, and a deeper lead that reaches below it.
- **Graphene contacts.** Graphene is a sheet of carbon one atom thick. Ours would be nanoporous: full of tiny pores. Our
  notes say this is meant to keep the leads safe in a 3 tesla scanner.
- **Pulse balance record.** A continuous log showing that each pulse is charge-balanced: it puts in and takes back the
  same electric charge. Balanced pulses are a design meant to protect brain tissue.
- **Separate safety cut-off.** Our patent notes point to an independently powered hardware cut-off as open ground. We
  plan one, so a software fault cannot keep pulsing.

### Software

- **Clinician review software.** An online service where doctors review logged detections, mark them as real or false,
  and change settings inside fixed safety limits.
- **Patient seizure diary.** A simple phone screen or paper booklet. Patients or carers log seizures and warning
  feelings.
- **Not known yet:** how data leaves the implant (for example a wand held over the head, or a wireless link).

### How it is used

1. A specialist epilepsy team decides the patient is suitable.
2. A brain surgeon places the leads and sets the implant into the skull.
3. The epilepsy doctor turns on detection, then reviews logged events over the following weeks.
4. The doctor adjusts settings at each review. The patient keeps a diary.
5. Before any scan, the doctor switches the implant to scan mode.

## 4. Product UX

All screens and steps here are our design proposal. None has been built, and none has been tested with patients,
carers or clinicians. Exact screen words are planned wording. Clinicians must check them before any test in people.

Phone numbers in square brackets, such as [team number], are filled in by the clinic at first set-up. We never
invent a number.

### Design rules for every screen

- **One action per screen.** Each screen has one main button. Everything else is secondary.
- **Words first.** Every state is written in words, with a shape. Colour is never the only signal.
- **No flashing.** Nothing on any screen flashes or blinks. Some people have seizures set off by flashing light.
- **Always show when the implant last sent an update.** A blank or a zero could be read as "no seizures". So we never
  show one.
- **The implant decides pulses, not the app.** No patient screen can start, stop or change a pulse.
- **The app does not call for help, and says so.** Home, "Saved" and the "Your first week" sheet all carry one line.
  It reads: "This app does not call for help. If a seizure lasts more than 5 minutes, or another seizure starts before the person has recovered, call 911." (Wording for a clinician to check.)

### The people, and how they hand over

| Who | When they use it | Hands over to |
|---|---|---|
| Brain surgeon and theatre nurse | During the operation | Epilepsy doctor, through a theatre record |
| Epilepsy doctor or epilepsy nurse | First set-up, turning pulses on, then reviews every few weeks | Patient and carer, through a printed sheet |
| Patient and carer | Every day at home | Epilepsy team, through the diary and the implant's updates |
| Scanner staff, often at night | Before any MRI scan | Epilepsy team on call, who switch scan mode on and off |
| Hospital buyer or test sponsor | Before agreeing to take part in a test | Epilepsy centre team |

### Patient and carer: first use (in clinic, about two weeks after surgery)

An epilepsy nurse sits with the patient and carer. The patient never sets up alone.

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Welcome | "Your implant is listening. You do not need to do anything for it to work." | Next |
| 2. Listen-only weeks | "For the first weeks it only listens. It does not pulse yet. Your doctor will turn pulses on at a review." | Next |
| 3. Add a carer | "A carer can log seizures for you. They can also see your past logs and your next review date. They cannot change any setting." The carer uses the app on their own phone, linked to the patient. Not known yet: how the two phones are linked. One idea is a one-time code the nurse shows in clinic. | Add a carer, or skip |
| 4. Practise a log | A pretend seizure, logged with the nurse watching | Log a practice seizure |
| 5. Scanner card | The wallet card, with the words below | Put the card in your wallet |
| 6. Teach back | The nurse asks the patient to explain the card in their own words | Nurse ticks "explained back" |

**Removing a carer later.** Settings, then People, then the carer's name. The screen says: "Remove Sam? Sam will no
longer be able to log seizures or see your logs." The one action: Remove.

**The "Your first week" sheet.** The patient leaves with one printed page. It says who to call and when, gives
[team number] and [on-call number], and ends with: "This app does not call for help. If a seizure lasts more than 5
minutes, or another seizure starts before the person has recovered, call 911." (Wording for a clinician to check.)

**The scanner wallet card, word for word (planned wording).**

- Front: "BRAIN IMPLANT. Do not scan until scan mode is confirmed. Call the epilepsy team on call: [on-call number],
  24 hours. No answer in 15 minutes? Do not scan. Call the hospital switchboard and ask for neurology on call."
- Back: "I have an implant in my skull for epilepsy. It may send short pulses to stop a seizure. Only the epilepsy team
  can switch scan mode on and off. Scan done? Ask the epilepsy team to switch scan mode off. Name: [name]. Epilepsy
  centre: [centre]. If I cannot speak, ask my carer, or check my medical ID. Carer: [name and phone]."
- Not known yet: what to do if the scan is urgent and cannot wait. The treating doctor decides. Wording for a
  clinician to check. The card must not read as "never scan", even in an emergency.

### Patient and carer: daily use

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Home | "Your implant last sent an update to your doctor today at 07:10. This is normal." The next review date. The "does not call for help" line. One large "Log a seizure" button. A small "Past logs" link below it. | Log a seizure |
| 2. When | "Now", "Earlier today" or "Another day". "Earlier today" opens a time picker. "Another day" opens a date and time picker, for a seizure overnight or before. A "Back" button leaves without saving anything. | Pick one, or go back |
| 3. What kind | Four pictures with words: "A warning feeling", "Seizure: stayed aware", "Seizure: not aware", "Not sure". Tapping one saves the log. A "Back" button returns to "When". | Pick one (this saves it), or go back |
| 4. Saved | "Saved. Your doctor will see this at your next review. No one is watching this live. This app does not call for help." A small link below: "Picked the wrong one? Change this log." | Done |
| 5. Sending | Placeholder for the first prototype: sending is automatic, and the patient does nothing. Home shows only the "last sent an update" line. | (none) |

"Stayed aware" and "not aware" rule each other out. We avoid "awake" and "awareness", which sound alike. A log takes
three taps. The same steps exist in a paper booklet for people without a phone.

**Home after pulses are on.** "Pulses have been on since 3 March. Your implant now listens and pulses." This line stays
on Home, above the "last sent an update" line.

### Patient and carer: finding and changing a past log

Both the patient and any added carer can do this. A carer can change only logs, never a setting.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Find past logs | On Home, the small "Past logs" link. Or, straight after saving, "Picked the wrong one? Change this log." | Open past logs |
| 2. Past logs | Each log, newest first, as a time and a kind in words: "Today 14:32. Seizure: not aware." Logs from the last 24 hours show "Change". | Open a log |
| 3. Change this log | "Change this log? You can change the time or the kind until 14:32 tomorrow. Your doctor will see both the first entry and the change." The time uses the same pickers as "When". The kind uses the same four pictures as "What kind". A "Back" button leaves without saving. Below it, a "Remove this log" link. It asks: "Remove this log? Your doctor will see it was removed." Buttons: "Remove" and "Keep this log". | Save the change, or press "Remove" |
| 4. Changed | "Changed. Your doctor will see this at your next review." | Done |

After 24 hours, a log shows: "This log can no longer be changed. Tell your doctor at your next review." The same
steps undo a mis-tap on "What kind". "Remove this log" undoes a log made by mistake, such as "Seizure now" pressed
by accident.

### Carer: "Seizure now", during a seizure

The carer uses the app on their own phone, linked to the patient. The lock screen widget is on the carer's phone.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Find the button | A large "Seizure now" button on the lock screen widget. If the phone does not allow that, it is the top button on Home. | Press "Seizure now" |
| 2. Time stamped | "Time stamped: 14:32. Add details later. If a seizure lasts more than 5 minutes, or another seizure starts before the person has recovered, call 911." Below it, a small link: "Pressed by mistake? Remove this log." It opens the "Remove this log?" question from "Change this log". | (none; the screen can be left) |
| 3. Reminder, 1 hour later | "You logged a seizure at 14:32. Add what kind when you are ready." | Add details |
| 4. What kind | The daily use "What kind" screen, with the time already filled in | Pick one (this saves it) |

If the details are never added, the log stays as "Seizure at 14:32, kind not added". The doctor still sees it. One
more reminder comes the next morning, then no more.

### Epilepsy doctor or nurse: first set-up

| Step | What the screen shows | The one action |
|---|---|---|
| 1. New patient | The theatre record from the surgeon: leads placed, contact readings | Accept the record |
| 2. Detection on | Listen-only mode: detection on, pulses off | Turn on detection |
| 3. Print sheet | "Your first week" sheet for the patient, in their language, with the clinic numbers filled in | Print |

### Epilepsy doctor and patient: turning pulses on (the handover)

This is the biggest moment for the patient. It happens at a review, a few weeks after set-up, with the patient there.

| Step | Who | What the screen shows | The one action |
|---|---|---|---|
| 1. Ready check | Doctor | Weeks of listen-only events, marked, with the false alarm count in numbers and words | Next |
| 2. Turn on pulses | Doctor | Starting pulse settings, inside fixed safety limits | Turn on pulses |
| 3. Waiting | Doctor | "Waiting for the implant to confirm pulses are on." Pulses stay off until it does. | (none; screen updates itself) |
| 4. What changed today | Doctor, then patient | The sheet's first line: "Today we turned pulses on. Your implant will now send a short pulse when it spots a seizure starting." | Print or send to the patient |
| 5. Home | Patient | "Pulses have been on since 3 March. Your implant now listens and pulses." | (none) |

### Epilepsy doctor or nurse: each review

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Patient list | Each patient, sorted by reason, in words. Safety first: "Pulse check failed on 2 March. Pulses paused. Call the patient." Then missing updates: "No data for 9 days. Check the link with the patient." Then events to review. | Open a patient |
| 2. Event review | Each logged detection with its brain recording, beside any diary entry at the same time | Mark it: seizure, false alarm or unsure |
| 3. Summary | Counts of detections, pulses and false alarms since the last review, in numbers and words | Next |
| 4. Settings | Current and new settings side by side, inside fixed safety limits | Send new settings |
| 5. Waiting | "Waiting for the implant to confirm the new settings." Old settings stay until it does | (none; screen updates itself) |
| 6. What changed | A plain sheet for the patient: "What changed today" | Print or send to the patient |

Event review works fully by keyboard, so a tired doctor can mark many events quickly.

The idea page lets a reader try a draft of this screen: one made-up listen-only week of five events, each marked
seizure, false alarm or unsure, with the count and the ready check words updating as they go. If a mark clashes
with the diary (Event 2 or Event 5 marked false alarm), or any event is left unsure, the screen says "Not ready yet"
and that the doctor would look at those events again, beside the diary, before the ready check. Otherwise it shows the
ready check words. The week, times and diary entries are made up (Teaching picture). It cannot turn pulses on. The look
and voice are set in `IDENTITY.md`.

### Brain surgeon and theatre nurse: in the operation

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Lead check | Each contact as "reading well", "weak" or "not reading", in large words readable from 2 metres | A nurse outside the sterile area presses "Confirm the leads" at the console. Our untested plan. |
| 2. Implant check | That the implant hears signals and its pulse check passed | Approve closing the wound |
| 3. Theatre record | A summary sent to the epilepsy doctor | Send the record |

### Scanner staff: before a scan, often at night

| Step | Who | What they see | The one action |
|---|---|---|---|
| 1. Wallet card | Scanner staff | The card front: "BRAIN IMPLANT. Do not scan until scan mode is confirmed." The on-call number. | Call the epilepsy team |
| 2. Scan mode check | On-call epilepsy doctor or nurse | Their own on-call tool: "Scan mode is on." The scanner limits, in words. Scanner staff hear this by phone. How scan mode is switched, from afar or in person, depends on open question 2, how data leaves the implant. Not known yet. | The on-call doctor or nurse presses "Confirm before the scan starts" |
| 3. After the scan | Scanner staff | The card back: "Scan done? Ask the epilepsy team to switch scan mode off." | Call the epilepsy team |

Scanner staff need no login and no app. The card must make sense in 10 seconds.

### Hospital buyer or test sponsor

| Step | What the page shows | The one action |
|---|---|---|
| 1. Evidence summary | What is known and not known yet, each with its evidence label | Open the test site pack |
| 2. Test site pack | What a test site would need: staff time, training, scanner rules | Ask to talk to the team |
| 3. Link to patient records | Not known yet | (none until designed) |

### When something goes wrong: the exact words, and the safe fallback

| What goes wrong | Who sees it | What the screen says | Safe fallback |
|---|---|---|---|
| Detector unsure | Doctor | "Unsure: review this event." | No pulse is sent. The event waits for review. |
| Weak contact | Doctor | "Contact 3 on the strip is not reading well. Pulses through it are paused." | Other contacts keep working. |
| Pulse check failed | Patient, and doctor | Patient: "Your implant has paused pulses as a safety step. It is still listening. Keep taking your seizure medicines as usual. Call your epilepsy team: [team number]. Out of hours: [on-call number], any time." | The planned hardware cut-off (not built) holds pulses off until a doctor checks. |
| Scan mode off | Scanner staff | "Do not scan yet. Ask the epilepsy team to switch on scan mode." | No scan until it is confirmed. Switching from afar or in person depends on open question 2. |
| On-call team does not answer | Scanner staff, at night | Card: "No answer in 15 minutes? Do not scan. Call the hospital switchboard and ask for neurology on call." | The scan waits. Neurology on call is the second route. If switching needs someone in person, the wait may be longer (open question 2). Not known yet: an urgent scan that cannot wait. The treating doctor decides. |
| Setting out of range | Doctor | "This setting is outside the safety limit. It was not sent." | Old settings stay on the implant. |
| Settings not confirmed | Doctor | "The implant has not confirmed the new settings. The old settings are still on." | Old settings stay. Try again at the next link (depends on open question 2, how data leaves the implant). |
| No recent news | Patient | "Your implant last sent an update to your doctor 3 days ago. What to do: keep your phone charged and near you tonight. If this still shows tomorrow, call your epilepsy team: [team number]." The phone line is a placeholder. It depends on open question 2, how data leaves the implant. | Never a blank or a zero. The doctor's list shows "No data for 3 days". |
| Diary cannot connect | Patient | "Saved on this phone. It will send when you are back online." | Logs are kept on the phone. |
| Wrong time or kind logged | Patient or carer | "You can change this log for 24 hours." Found through "Past logs" on Home (see "finding and changing a past log"). | The first entry is kept in the record. |
| Battery near its end | Patient, and doctor | Placeholder rule: "Your implant battery has about 3 months left. Your team will plan a new one with you." Told in person at a review first. | The patient hears it at least 3 months ahead, in words, at a review. This is an untested guess. |

### Accessibility for the real users

- **After a seizure, people are often confused and tired.** The diary has one large button, no time limit and no
  typing.
- **Carers act fast and with one hand.** "Seizure now" works with one thumb, without unlocking the phone. Whether
  phones allow this is not known yet.
- **Some seizures are set off by flashing light.** No screen flashes, blinks or uses fast animation.
- **Low vision and screen readers.** Large type, high contrast, and every screen works with a screen reader and a
  keyboard.
- **Reading and language.** Plain words, pictures with words, and more than one language. A paper booklet for people
  without a phone.
- **Tired staff at night.** The scanner card is short, readable in 10 seconds, and needs no login.
- **Theatre.** Lead check words are large enough to read from 2 metres, by someone wearing gloves who cannot touch
  the screen. A nurse outside the sterile area presses "Confirm the leads" at the console.

### Left out of the first version, on purpose

- **Alerts to carers when the implant detects a seizure.** False alarms would cause worry and lost trust. We first need
  the real false alarm rate.
- **Calling for help.** The app and implant do not call anyone. A wrong or missed call would be worse than none. The
  screens say so plainly.
- **Settings changed by the patient.** Only the epilepsy team changes settings, inside fixed limits.
- **Seizure warnings before they start.** Prediction is not in the first version.
- **Smartwatch link.** It adds a second device to test and support. Not needed to prove the implant.
- **Link to hospital patient records.** Not designed yet. Reports are printed or exported instead.
- **Children's screens.** The first version is for adults only.

### UX guesses we have not tested, and the cheapest test for each

| Our guess | Cheapest test |
|---|---|
| A carer can log a seizure in three taps, under stress | Paper prototype with 5 carers, timed, with a pretend seizure |
| Patients understand "listening" versus "pulsing" | Printed screens, think-aloud with 5 adults with epilepsy, recruited through a clinic |
| "Stayed aware" and "not aware" are never mixed up | In the same think-aloud, read each choice aloud and ask which fits a described seizure |
| Patients and carers know what to do after "Pulse check failed" or "No recent news" | Show each screen to 5 patients and 5 carers. Ask: "What would you do now, and how worried are you?" |
| A carer finishes a "Seizure now" log after the reminder | Paper prototype: the carer stamps a time, then gets the reminder card an hour later |
| Three months' battery warning, told at a review, feels safe | Ask in the 5 patient sessions, with carers |
| Night scanner staff act correctly on the card | Show the card to 5 MRI radiographers for 10 seconds, then ask what they would do |
| Doctors find event review faster than what they use now | Clickable mock-up with public brain recordings, 5 epilepsy doctors |
| Patients prefer an app to a paper booklet | Ask only in the 5 patient sessions, with carers. Doctors cannot answer for patients. |
| Lead check words are readable in theatre | Print the screen at size, and read it from 2 metres with 3 theatre staff |
| The "What changed today" sheet is understood, including the pulses-on day | 5 patients read it, then explain it back in their own words |

## 5. First version scope

**In:**

- One skull implant with one surface strip and one deeper lead, for adults.
- Seizure detection with a short responsive pulse.
- The pulse balance record, fixed safety limits and the hardware cut-off (planned, not built).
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
| Time to spot a seizure | 62 thousandths of a second (62 ms) or less, on a computer model only. Not run on real brain recordings, so the false alarm rate at this speed is not known yet | Our calculation |
| Scanner heating | A rise of under half a degree Celsius near the leads, in a 3 tesla scanner, in our model only. Not run to the ASTM F2182 test method; the scan settings behind it are not stated | Our calculation |
| Battery life | 10 years, in our model; no battery has been built. It depends on a false alarm rate not known yet, since each false alarm uses power | Our calculation |
| NeuroPace RNS System | Approved by the US regulator (FDA) for adults with focal epilepsy drugs do not control (P100026) | Public record |
| NeuroPace's later study | Study NCT02403843 followed 324 patients after approval | Public record |
| NeuroPace's reported result, from a separate review | A review of 150 patients at 8 US epilepsy centres, published in 2020 (Razavi and others, in the journal Epilepsia). Among those followed 3 years or more, half had their seizures cut by 82% or more. This was a different, approved device, not ours. | Public record |
| Inbrain Neuroelectronics | Uses graphene. Holds a US regulator (FDA) Breakthrough Device designation for Parkinson's disease, which speeds review; it is not an approval | Public record |
| Hospital payment group | MS-DRG 023 already covers this kind of skull implant surgery | Public record |
| Example system price | $42,000 (example price, not live) | Teaching picture |
| Example review software price | $1,200 a year per clinician (example price, not live) | Teaching picture |
| Example money to first sale | About $58 million | Teaching picture |
| Example time to first sale | About 64 months | Teaching picture |

The 64 months and $58 million are below the typical 6.5 years (78 months) and $65 million in section 6. That is only
because our example plan guesses a faster route; we have not checked that guess. Nothing can be sold before full approval, so a slower route pushes the first sale
later.

### Not known yet

- Whether the detector works as well on real brain signals as in our model, and its false alarm rate.
- Whether nanoporous graphene contacts last 10 years in the body.
- Whether scanner heating stays under the line in real bodies and real leads.
- How data leaves the implant.
- What scanner staff do if a scan is urgent and cannot wait. The treating doctor decides. Wording for a clinician to check.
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
| 6 to 9 | Dummy implant heat tested in a gel body model; first screens tested on paper with carers, patients and scanner staff (section 4). |
| 9 to 12 | An early meeting with the US regulator (FDA); quality system started. |
| 12 to 18 | Bench prototype of implant and leads; a plan for animal safety tests. |

## 10. Open questions for the owner

1. What public source backs "one in three patients keep having seizures despite drugs"? Until it is linked, the page
   does not show the figure.
2. How should data leave the implant: a wand held over the head, or a wireless link? This shapes the patient screens.
3. Should seizure prediction be in the first version, or a later one? The answer shapes the
   battery and the screens.
4. Should we share the sealed case and its wire openings with our other implant ideas, as our supply notes suggest?
5. Which hospital would we approach first for the early test in people? Our notes name UC San Francisco only as a
   possible fit.
6. How do we compete with more than 10 years of NeuroPace data? Is scanner safety enough of a reason to switch?
   NeuroPace's current scanner rules: source not checked here.
7. How is a carer's phone linked to the patient? One idea is a one-time code the nurse shows in clinic. Not known yet.
