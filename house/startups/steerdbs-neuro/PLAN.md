# SteerDBS Neuro: end-to-end plan

SteerDBS Neuro is a working name. DBS means deep brain stimulation: small electrical pulses sent through a thin wire
placed deep in the brain. This is our untested idea. It is not a company with products. It has not been tested in
people. It is not allowed for sale by the US regulator (FDA), and nothing has been filed with any regulator.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or a public register of tests in people.
- **Our calculation**: our own engineering model or rough score, never measured in a person.
- **Teaching picture**: example numbers for planning, not real prices, sales or plans anyone has agreed to.

Sources used: the `steerdbs-neuro` entry in `docs/atlas_data/startups.json`, and other `docs/atlas_data/*.json` files
that mention it. These are the capital, knowledge graph, literature, regulatory and strategy matrix files. We also used
`docs/memos/steerdbs-neuro.html` and `docs/decks/steerdbs-neuro.html`. Anything else is marked "not known yet". Product screens and first version scope
are our design proposal, not facts from the data.

## 1. What it is, in one line

A planned deep brain stimulation lead with split contacts and a chest unit to power it, plus clinic software and a
hardware cut-off. The software would lean pulses toward the target and block any setting that crosses a safety line
in front of the nerve pathway. Whether that lowers side effects is not tested.
Steering itself is not new. Medtronic, Boston Scientific and Abbott already sell steerable leads, our notes say
(records not checked here).
None of it is built. Whether we build our own lead and chest unit, or start with software for leads already sold, is
still undecided (section 10, question 2).

## 2. Who it is for, and the problem

**Patients.** People with Parkinson's disease or tremor (shaking a person cannot stop) who already qualify for deep
brain stimulation.

**Clinicians.** Movement disorder neurologists and their nurses, who tune the pulse settings. Functional neurosurgeons,
who place the lead.

**Buyers.** Movement disorder clinics, Parkinson's centres and the hospitals around them. Hospitals buy through
purchasing groups that serve many hospitals at once.

**The problem.** A standard lead sends pulses out in every direction. Some reach nearby nerve pathways by mistake.
Patients can then get slurred speech or muscle pulling. Staff tune the settings by hand to avoid this. Our notes say a
tuning visit can take about 3 hours. No public source yet, and other notes say "cutting visits in half" (see open
question 4). So the page says only: we do not have a reliable figure for how long tuning takes today. Our 15 minute
visit is a goal, not measured.

**Why it is hard.** With eight contacts there are many possible settings. Choosing well needs careful maths about which
tissue each setting reaches. A mistake can switch on the motor pathway next to the target. Our notes name it the
internal capsule: a bundle of nerve fibres that carries movement and speech signals.

## 3. The product

**Device (planned, not built).**

- A lead with 8 contacts (**Our calculation**: the design in our computer model). Some contacts are split into
  segments that face different ways. The exact layout is not known yet.
- Separate current control for each contact. Our notes call this multiple independent current control: the current on
  each contact is set on its own, so the pulses can lean one way.
- A chest unit that makes the pulses and holds the battery. Its size, battery type and battery life are not known yet.
- A hardware cut-off: a planned circuit that stops the pulses even if the software fails. Our patent notes cover
  self-adjusting stimulation. They name only two 2026 filings by number (from Motif Neurotech and Amber Therapeutics).
  Both stop at software adjustment and do not claim such a cut-off. This is from our notes, not checked by a patent
  lawyer. We looked at only two filings, so other patents may already claim a separate cut-off.
- What we think is new: the software safety line that blocks settings, plus this separate cut-off. We have not checked
  whether makers' current programming software already blocks such settings.

**Software (planned, not built).**

- A tissue model: software that estimates which tissue each setting reaches.
- Suggested settings, each shown with how much reaches the target and how much reaches the pathway.
- A safety line drawn around the nerve pathway. Settings that cross it cannot be sent to the chest unit.
- First model result (**Our calculation**, a rough computer estimate only, never measured): of the tissue the model
  says the pulses reach, 82% or more lies inside the target. 4.5% or less lies on the internal capsule. It rests on
  a lead designed only on paper, not checked against any measurement.

**How it is used.** A surgeon places the lead and the chest unit in an operation, as in today's deep brain stimulation.
A neurologist or nurse then tunes the settings on a clinic tablet. The aim is a 15 minute tuning visit instead of about
3 hours. 15 minutes is our goal (**Teaching picture**, never measured). The 3 hour figure is from our notes, with no
public source yet (see open question 4). The patient lives with it day to day and uses a small remote and a home hub (see 4.1).

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff. Every screen has one main
action. Every wording in quotes is a draft for testing, not final text. Text in square brackets, such as
[clinic number], is filled in by each clinic.

**One name on every screen.** The area to avoid is always called the "nerve pathway". In section 2 it is the internal
capsule, but screens never use that word.

**Three design rules.**

- The patient can never raise the pulse strength alone. The remote only switches between settings the clinic saved.
- No setting that crosses the safety line can reach the chest unit. The send button stays off, and the screen says why.
- Each handover between people shows the same lead picture.

### 4.1 Who hands over to whom

| From | To | What passes | What the receiver checks |
|---|---|---|---|
| Surgeon | Tuning team | Final lead position and which way the segments face. | The lead picture matches the after-surgery scan. |
| Tuning team | Patient and carer | A main setting, a backup setting, a printed one-page card and a wallet card. | Both settings show on the remote before they leave. |
| Patient and carer | Tuning team | Weekly answers, plus any "Paused for safety" or "Backup" events stored on the remote, sent by the home hub. | Flags for worse speech, falls, low mood, a pause or a late check-in. |
| Clinic | Hospital buyer | Visit counts and visit lengths, with no patient names. | The monthly report adds up. |

**How a pause reaches the clinic.** There are no live alerts in the first version (see 4.8). A pause reaches the team in
two ways. First, the patient's screen tells them to call the clinic. Second, the remote stores the event. The remote
sits in the home hub each night, and the hub copies the event. The hub sends it with the next weekly check-in. It then
sits at the top of the follow-up screen (4.4).

**The home hub.** The remote's link to the chest unit is short range, so the remote cannot reach the clinic itself. A
small bedside hub does that job.

- It has a large touch screen with big buttons. It also charges the remote overnight.
- When the remote sits in it, the hub copies any stored "Paused for safety" or "Backup" events.
- Before "Send", the check-in review screen checks the remote is in the hub. If not, it shows "Put the remote in the
  hub before sending." This way a stored pause cannot miss the clinic while the check-in itself arrives on time.
- Below that message sits a second button: "No remote? Send answers now." Tapping it sends the answers without the
  remote's events. The hub then says: "Sent. Your remote's events are not included. Call your clinic about your remote:
  [clinic number]." The clinic sees "Sent without remote" on the check-in (our proposal, not decided).
- If the remote has not been in the hub for 3 days, the hub tells the clinic. The patient then appears on the late
  check-in list. (The 3 day limit is our design proposal, not tested.)
- It sends check-in answers and events to the clinic over the mobile phone network. It needs no home internet, no
  phone and no app.
- If the hub breaks, the patient brings the remote to the next visit. The clinic tablet reads the stored events from
  it there.

**If a check-in is late or never arrives.** Nobody watches answers live, but the study nurse checks a list of late
check-ins each working day. When a check-in is two days late, the patient's follow-up screen shows "Check-in late: call
today" at the top. It also shows the date of the last check-in received. The nurse then calls the patient or carer.
This stops a stored "Paused for safety" event from silently never arriving.

### 4.2 Patient and carer

**First use (before and around surgery).**

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Leaflet from the clinic | The surgery, the risks, and that this is a test of an unproven device. An easy-read version with pictures. | Book a talk with the team. |
| 2. Consent talk | That the device is unproven, what is recorded, and how to leave the test at any time. | Sign or decline. |
| 3. Surgery day | Not a screen. The surgeon places the lead and the chest unit. | None; the team leads. |
| 4. First tuning visit | The nurse tries settings while the patient walks, talks and holds out their hands. | Say how speech and movement feel. |
| 5. Going home | The remote shows "Main setting" and "Backup setting". The carer is shown all three buttons. | Press each button once, with the nurse watching. |
| 6. Wallet card | "I have a brain stimulator. Call this number: [clinic number]. Out of hours: [on-call number]." | Put it in a wallet or bag. |

**When consent is hard.** Parkinson's can slow thinking and speech. The patient may bring a carer to the consent talk.
Where the law allows, a legal proxy can sign. A legal proxy is a person allowed by law to decide for the patient. The
easy-read version is offered to everyone. After signing, the patient calls the study nurse with questions. That number is
on the first page of the consent form and on the wallet card.

**Daily use (at home).**

| Step | What the remote or hub shows | The one action |
|---|---|---|
| 1. Morning check | "Working. Main setting. Chest unit battery: about 12 days. Remote charged." Large words, no numbers to work out. If the remote missed its night in the hub: "Remote low. Put it in the hub today." The remote still works until it is flat. | None, unless something looks wrong. |
| 2. Side effect, such as slurred speech | A big "Backup" button. | Press "Backup". The remote says "Backup setting on. Tell your clinic at the next check-in." |
| 3. Back to normal | "Backup setting on." | Press "Main" to go back. The remote says "Main setting on." |
| 4. Backup is worse too | Either setting. | Press "Status". The remote says "[Main or Backup] setting on. Chest unit battery: about 12 days. Still not right? Call your clinic: [clinic number]. Out of hours: [on-call number]." It names whichever setting is on. |
| 5. Weekly check-in, on the home hub | Five short questions about tremor, speech, walking, falls and mood, one per screen. Each answer is one large button: "Yes", "No", or "1" to "5". Every number button shows its anchor words: "1 = very bad", "5 = very good" (our proposal, not decided). Every question has a "Back" button. A review screen comes last: "Check your answers. Tap one to change it." | Tap "Send" on the review screen. A carer can tap for the patient. On success the hub says "Sent. Thank you." |
| 6. Before a scan, airport or hospital stay | The wallet card: "I have a brain stimulator. Call this number: [clinic number]. Out of hours: [on-call number]." | Show the card. |

The battery figure above is made up for this example (**Teaching picture**). Battery type and life are not known yet.

The printed card also gives the clinic number and "Out of hours: [on-call number]."

**When to call now, not at the check-in.** The printed card and the wallet card both carry this rule. "If speech
trouble or weakness came on suddenly, or one side of the face droops, call emergency services now. This may not be the
stimulator." A sudden change can be a stroke, which needs care within hours.

**A low mood answer.** Deep brain stimulation can affect mood. A mood answer of 1 or 2 on the 5 point scale is low, where 1 means very bad and 5 means very good. The
next screen then says this. "If you feel unsafe or think about harming yourself, call [crisis line] now. Your clinic will see this
answer at your next visit. Your next visit may be weeks away. If you feel low, call [crisis line] or your clinic: [clinic number]." The patient or carer taps the large "OK" button on the hub to go on. Nobody watches answers live, so the screen says
that too.

### 4.3 Surgeon

| Screen | What it shows | The one action |
|---|---|---|
| 1. Plan | The scan with the target area and the nerve pathway marked. | Set the lead's path. |
| 2. In the operating room | Which way the split segments face after placement, as an arrow on the lead picture. | Confirm the direction. |
| 3. Handover | The final lead position, with the after-surgery scan side by side. | Send it to the tuning team. |

In the operating room the surgeon's hands are sterile. A team member presses the buttons. Text is readable from 2 metres.

### 4.4 Neurologist or nurse who tunes it

**First tuning visit.**

| Screen | What it shows | The one action |
|---|---|---|
| 1. Patient map | The lead, the target area and the safety line around the nerve pathway. | Open a tuning session. |
| 2. Suggested settings | Three settings, each with how much reaches the target and how much reaches the nerve pathway. | Pick one to try. |
| 3. Try it | The setting in use and a timer. A large "Stop - go back to last safe setting" button sits on the right. | Record tremor and speech as better, same or worse. |
| 4. Save | The chosen main setting and a backup setting. | Send both to the chest unit, after one confirm. |
| 5. Visit record | What was tried and how long the visit took. | Sign it. |

**Screen 3, the timer and the stop button.** The timer shows how long the setting has run. Some side effects, such as
muscle pulling, can take minutes to show. The timer stops staff from judging too soon. The clinic sets the shortest time
to wait. If the patient has a side effect, one press on "Stop" brings back the last safe setting at once. The screen then
says "Back on last safe setting. Mark this setting as a side effect?"

**Screen 4, the confirm.** The confirm says: "Send Main and Backup to [patient initials]'s chest unit?" The buttons are
"Send" and "Not yet". On success it says: "Sent. Main and Backup are on the chest unit. Check both on the remote." If the
send does not finish, see 4.6.

**Page demo: lean the pulses.** The startup page (`docs/startups/steerdbs-neuro.html`, FIG. 2) has a small working
demo of the tuning screen. The clinician picks which way the pulses lean (toward the target; up, toward the pathway; down, toward the pathway; or all
ways). Up and down lean left, toward the safety line. A line under the heading says: "Try Up at High to see a refusal." and a strength (low, medium or high). A drawn circle shows the reach. If it crosses the safety line, it turns
hatched, the words "Cannot be sent" appear inside the drawing beside the safety line, and the screen shows the exact
words from 4.6: "This setting reaches the nerve pathway. It cannot be sent. Pick another setting." The last safe
setting keeps running. Toward the target, the words match the drawing: at medium, part of the reach sits in the target
area; at high, the reach covers most of the target area and spreads past it. Shapes are made up, not our tissue model (**Teaching picture**).

**Follow-up visit.** The patient map opens on the last saved setting. A list shows the weekly answers since the last
visit. Anything flagged is at the top: any "Paused for safety" event first, then low mood, falls and worse speech. The
one action is "Start from last setting".

### 4.5 Hospital that buys it, and the sponsor of the test in people

| Step | What it shows | The one action |
|---|---|---|
| 1. What you need | Staff, training, and the treatment insurers already pay for. | Press "Book a call" to talk to our team. |
| 2. Training | A checklist for surgeons, neurologists and nurses. | Finish the training check. |
| 3. Clinic view | Tuning visits each month and how long they took. No patient names. | Download the report. |
| 4. Safety log (sponsor only) | Every pause, blocked setting, failed send and contact fault, with dates. | Export it for the safety review. |

### 4.6 When something goes wrong (exact words and the safe fallback)

| What happened | Who sees it | Words on screen | Safe fallback |
|---|---|---|---|
| A setting crosses the safety line. | Tuning team | "This setting reaches the nerve pathway. It cannot be sent. Pick another setting." | Send button stays off. The last safe setting keeps running. |
| A contact stops working. | Tuning team | "Contact 5 is not working. Settings that use it are off." | The chest unit skips that contact. Suggestions are worked out again without it. |
| A send does not finish. | Tuning team | "Not sent. The chest unit still has the old settings. Hold the tablet near the chest and try again." | The chest unit only switches once a whole setting has arrived. The old settings keep running. |
| Software fault in the chest unit. | Patient and carer | "Paused for safety. Call your clinic: [clinic number]. Out of hours: [on-call number]. Your shaking or stiffness may come back. Do not drive." | The planned hardware cut-off would stop the pulses, so no wrong setting runs. It is not built or tested yet. Symptoms may return. The event goes to the clinic (4.1). |
| Battery low. Depends on battery choice. | Patient and carer | If rechargeable: "Battery low: about 3 days left. Charge tonight." If not: "Battery low: about 3 days left. Call your clinic to plan a new battery." | Pulses keep running until the cut-off level. |
| Remote loses its link. | Patient and carer | "Not connected. Your setting has not changed. Hold the remote close to your chest and try again. Still not connected? Call your clinic: [clinic number]. Out of hours: [on-call number]." | The chest unit keeps the last saved setting. "Backup" cannot be switched until the link is back. If pressed, the remote says "Not connected. Backup is not on yet. Hold the remote close to your chest and press again." |
| Remote lost, broken or flat away from the hub. | Patient and carer | On the printed card: "Lost or broken remote? Your setting keeps running. You cannot switch to Backup without the remote. Call your clinic: [clinic number]. Out of hours: [on-call number]." | The chest unit keeps the last saved setting. The weekly check-in can still go: the hub offers "No remote? Send answers now" (4.1). The clinic sends a spare remote (our proposal, not decided). |
| The weekly check-in does not send. | Patient and carer | On the hub: "Not sent yet. Your answers are saved. The hub will try again every hour. If this stays, call your clinic: [clinic number]." | Answers and stored events stay on the hub until sent. The clinic's late check-in list catches it after two days. |
| A check-in is late or never arrives. | Study nurse | On the follow-up screen: "Check-in late: call today. Last check-in: [date]." | The nurse calls the patient or carer. At the next visit the tablet reads stored events straight from the remote. |
| Scan cannot be read. | Surgeon or tuning team | "This scan is missing the target area. Please load a new scan." | No settings are suggested. Manual tuning stays possible. |
| Tablet not working at a visit. | Tuning team | Not a screen. | A printed sheet of the saved settings, and the maker's support number. |

The fault and battery figures are **Teaching picture** examples. How the planned cut-off behaves in real use is not
known yet. If the battery is rechargeable, charging needs its own steps: what the patient holds where, and what the
remote shows while charging. Those wait until the battery is chosen.

### 4.7 Accessibility for the real users

- **The remote's three buttons.** "Main" switches to the main setting. "Backup" switches to the backup setting.
  "Status" shows and reads out one message, naming whichever setting is on: "[Main or Backup] setting on. Chest unit battery: about 12 days. Still not right? Call your clinic: [clinic number]. Out of hours: [on-call number]."
- **People with Parkinson's or tremor.** Hands shake or move slowly. The three buttons are large and physical, with gaps
  between them. A press must be held for one second, so a tremor does not press by mistake.
- **Sizes not set yet.** Button size, spacing and screen sizes for the remote and the hub are not set yet. The foam
  remote and cardboard hub tests (4.9) set them.
- **What happens during the hold.** A ring of marks fills around the button over the second. The remote gives one short
  buzz at the start. At the end it clicks, buzzes twice and says the setting name aloud. If the button is let go too
  early, the screen says "Hold a little longer" and nothing changes.
- **Freezing and weak hands.** A carer can press any button for the patient. The clinic can set a longer or shorter hold
  at the fitting visit.
- **Soft voice and slow speech.** Nothing needs speaking aloud or typing. Check-in answers are large taps on the hub,
  by the patient or a carer.
- **Older or low vision.** Large print, strong contrast, and status in words and shapes, never colour alone. Every
  change of setting also has a sound, a buzz and spoken words, so no reading is needed.
- **Memory and tiredness.** One question per screen. No time limits on patient screens.
- **Carers.** A carer can answer the check-in and is shown the remote on going-home day.
- **Clinic staff late in a long day.** The safety line is always on screen. The tablet asks for one confirm before
  sending, never more. The confirm names the patient's initials.
- **Screen readers.** All clinic screens carry text labels for screen reader software.
- **Language.** Patient words in plain language, offered in more than one language, plus an easy-read consent leaflet.

### 4.8 Left out of the first version, and why

- **Home tuning over the internet.** A wrong remote change could reach the patient with no clinician in the room.
- **Patient control of pulse strength.** It could push a setting toward side effects. The backup button is safer.
- **A phone app.** The remote with real buttons, and the large-button hub, are easier for shaking hands. An app adds
  data and security work.
- **Settings that change by themselves from brain signals.** This is closed-loop stimulation. It needs its own
  safety proof, so it waits.
- **Alerts sent straight to the clinic.** Clinics would need someone to watch them. Weekly check-ins come first. That is
  why the patient screens say to call, why stored pauses go with the next check-in, and why late check-ins are listed.

### 4.9 UX guesses not tested yet, and the cheapest test for each

| Our guess | Cheapest test |
|---|---|
| Clinicians will trust three suggested settings with target and nerve pathway numbers. | Paper screens with 5 neurologists and 5 nurses, using made-up patients. |
| A one-second hold, with a buzz and a filling ring, stops presses caused by tremor. | Foam remote mock-ups with 5 people with Parkinson's, through a patient group. |
| Patients will press "Backup" for a side effect instead of waiting, and know when to call emergency services. | A short scenario talk with 5 patients and their carers. |
| The safety line message is clear without training. | Show the message to 5 nurses and ask them to say what it means. |
| Patients and carers can use the hub's touch screen, and understand "Not sent yet". | A cardboard hub mock-up with 5 patients and carers. |
| "Back" and the review screen let people with tremor fix a wrong tap before "Send". | On the cardboard hub mock-up, ask 5 patients with tremor to fix one wrong answer. |
| Five weekly questions are not too many. | A two-week paper diary with 5 patients already living with deep brain stimulation. |
| A sterile team member can confirm segment direction fast. | Walk through the operating-room screen with 2 surgical teams, on a printed mock-up. |
| The handover picture avoids re-reading the scan. | Time 3 nurses picking up a made-up patient from a printed handover. |
| Patients understand the failure words, such as "Paused for safety" and "Not connected". | Read each message aloud to 5 patients and carers. Ask what they would do next. |
| The low mood message is clear and not frightening. | Show it to 5 patients and carers, with a mental health nurse present. |
| The monthly report answers a clinic manager's questions. | Show a made-up report to 3 clinic managers and ask what is missing. |

## 5. First version scope

**In.**

- One lead with 8 contacts, one chest unit and the hardware cut-off.
- Clinic tablet software with suggested settings and the safety line.
- One illness and one target area. Whether Parkinson's or tremor comes first is not known yet.
- Visit records for the clinic and for the test in people.

**Out.**

- Settings that change by themselves from brain signals (closed-loop stimulation). Our knowledge graph links this idea
  to that approach, but it is left for later.
- Tuning from home over the internet.
- Uses for mental health conditions.
- Wireless designs with no chest battery.

## 6. Path to approval, in plain words

A brain implant falls in the highest risk group, called Class III by the US regulator (FDA). That means the full
approval route.

1. **Computer and bench tests.** Check the tissue model, electrical safety, the seal of the chest unit and the
   hardware cut-off.
2. **Permission to test in people.** The US regulator (FDA) calls this an investigational device exemption. It is
   needed before any test in people in the US.
3. **Full approval.** The US regulator (FDA) calls this premarket approval. It needs proof of safety and benefit from
   tests in people.

**Evidence it would need.**

- Proof the tissue model matches real measurements, first in tissue-like gel.
- Proof the software blocks settings over the safety line, and that the cut-off works on its own.
- Lab tests on long-term safety of the lead. Which tests are needed is not known yet.
- A test in people comparing side effects and tuning time with today's care.

**The bar set by others.** A 2020 study (INTREPID, in The Lancet Neurology) tested a lead with separate current on each
contact in Parkinson's. It was randomised and compared with a switched-off or dummy setting, so people did not know which they had
(**Public record**). The published summary reports 160 people in the early analysis. Working stimulation added
about 1.2 more good hours a day than the switched-off or dummy setting. The two groups gained 3.03 and 1.85 hours from
their own starting points. This compared the system switched on with switched off, not steered with unsteered pulses. It supports that such a system helped people compared with switched off. It says
nothing about steering or our safety line. Our notes name directional systems from Medtronic, Boston Scientific and Abbott as the nearest
earlier premarket approvals. This is from our notes, not Public record. We have left out product names until we check
each one's exact approval record ourselves.

**Who would pay.** Insurers already pay for deep brain stimulation surgery. Our notes say US Medicare pays for placing the lead
under surgery code 61867. We have not checked which hospital stay payment groups apply. Medicare calls these DRGs
(diagnosis related groups) and uses them to price a stay. Our notes say 025 to 027, but such stays are often listed
under 023 to 024 (source not checked here). That our device would be paid this way is our planning assumption (**Teaching picture**). No insurer has been asked. The
hardest step our notes name is entering hospital purchasing contracts held by the three large makers.

**Time and money (not plans anyone has agreed to).**

- About 58 months to first income (**Our calculation**, from our own cost guesses, not checked by anyone outside).
- About $48 million spent before first income (**Our calculation**, from our own cost guesses, not checked by anyone
  outside).
- Example price, not live (**Teaching picture**): a $38,000 hardware kit plus $1,500 a year for the tuning software.
- Example income five years after launch: $95 million a year at its highest (**Teaching picture**).
- Clinical risk score: 74 out of 100 (our planning model's rough score, **Teaching picture**).

## 7. Known vs not known yet

**Known.**

- Our computer model's first result: of the tissue the model says the pulses reach, 82% or more is inside the target
  and 4.5% or less is on the internal capsule (**Our calculation**: a rough estimate on a lead designed only on paper,
  not checked against any measurement).
- A system with separate current per contact has been tested (on versus off) in a randomised, sham-controlled study
  in Parkinson's (2020, **Public record**).
- Deep brain stimulation reduces one measure of linked brain rhythms in Parkinson's (2015 study, **Public record**).
- Real companies nearby (**Public record**): NeuroPace's brain implant for epilepsy is allowed for sale by the US
  regulator (FDA). Inbrain Neuroelectronics has a Breakthrough Device designation from the US regulator (FDA) for
  Parkinson's; that means faster talks with the regulator, not approval.

**Our own estimates (not facts, never measured).**

- Patent crowding: the highest of our rough scores is 86 out of 100, for electrodes. The highest open room score is
  54 out of 100, for sealed packaging (**Our calculation**: our rough patent scores, not legal advice).
- Slowest part: sealed titanium or ceramic wire passes take about 26 weeks to get (**Teaching picture**: a planning
  estimate, not a quote). Their supply risk score is 92 out of 100.
- Implant chip runs at a chip maker take about 24 weeks (**Teaching picture**: a planning estimate, not a quote).
  Their supply risk score is 78 out of 100.

**Not known yet.**

- Whether steerable leads from three large makers are approved. Our notes say they exist. We have not checked their
  approval records ourselves.
- Whether it helps anyone. It has never been tested in people.
- Whether the tissue model matches real tissue.
- Real tuning time. 15 minutes is a goal.
- Contact layout, chest unit size, battery type and battery life.
- First illness and first target area.
- Which lab safety tests the US regulator (FDA) would ask for.
- Whether any hospital would run a test. Our notes list two academic centres we might approach; none has agreed.
- Real price, real costs and real demand.

## 8. Top risks and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| The tissue model is wrong in real tissue. | Measure a bench lead in tissue-like gel and compare with the model. |
| Clinicians do not trust suggested settings. | Five neurologists try the screens on a mock-up, with no patients. |
| Hospitals stay with the three large makers. | Interview ten clinic buyers about their purchasing contracts. |
| Crowded patents (highest score 86 out of 100, **Our calculation**). | A patent lawyer checks the design, starting with the hardware cut-off. |
| Slow, scarce sealed wire passes (about 26 weeks, **Teaching picture**). | Get quotes and lead times from two makers. |
| Newer methods compete: battery-free implants, or sound aimed into the brain from outside. | A twice-yearly check of new papers, which costs almost nothing. |
| The cost before income is large ($48 million, **Our calculation**). | Ask whether the software could first work with leads already on the market. |

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Write down the safety line rules. Talk to neurologists, nurses and surgeons. Order the patent check.
- **Months 3 to 6.** Build a bench lead. Compare the tissue model with gel measurements.
- **Months 6 to 9.** Build the tuning screens. Try them with clinicians on a mock-up, with no patients.
- **Months 9 to 12.** Build and test the hardware cut-off on the bench. Ask for an early meeting with the US regulator
  (FDA).
- **Months 12 to 18.** Pick the first illness and target. Plan the lab safety tests and the request to test in people.

## 10. Open questions for the owner

1. Parkinson's or tremor first? It decides the target area and the first test in people.
2. Build our own lead and chest unit, or start with software that works with leads already on the market?
3. Is the hardware cut-off worth its own patent filing before we talk to anyone outside?
4. Where does the "about 3 hours" tuning figure come from? We need a public source before we use it widely. Our
   other notes say "cutting visits in half", which does not match 3 hours to 15 minutes.
5. Should the first version include sensing brain signals, since our knowledge graph links this idea to closed-loop
   stimulation?
6. Which centres should we approach first, and who makes the first contact?
7. Our data links two trials to this idea as benchmarks: one in spinal cord injury and one in epilepsy. Neither tests
   deep brain stimulation. Should they be removed from the memo and slide show?
