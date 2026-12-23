# SpikeLink OS: end-to-end plan

SpikeLink OS is a working name. OS means operating system: the software that runs the device. This is our untested idea.
It is not a company with products. It has not been tested in people. It is not allowed for sale by the US regulator (FDA).

Every figure carries one evidence label:

- **Public record**: from a public source, such as a public list of tests in people or a published study.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: example numbers for planning, not real sales or prices.

Sources used: the `spikelink-os` entry in `docs/atlas_data/startups.json`, other `docs/atlas_data/*.json` files that
mention it, `docs/memos/spikelink-os.html` and `docs/decks/spikelink-os.html`. Anything else is marked "not known yet".

## 1. What it is, in one line

A brain implant plan: hair-thin wires in brain tissue, and software that turns brain signals into typing.
Planned safety checks, still untested, would stop the device for some faults, such as the implant running too warm (planned, not built).

## 2. Who it is for, and the problem

**Patients.** People with severe paralysis, or with ALS (a disease that slowly stops nerves from moving muscles). Many
lose the ability to type or speak.

**Clinicians.** Brain surgeons and the research teams who set up and tune brain implants at teaching hospitals.

**Buyers.** Teaching hospitals with brain surgery units, and groups that pay for tests in people (test sponsors).

**The problem.** Many existing brain implants lose signal quality over time. Some rely on a connector that sticks out
through the skull. Setting up a test in people and preparing papers for the US regulator (FDA) takes years.
The signal loss and the years are our summary. We have not checked a source for either yet.

**Why it is hard.** Three design rules pull against each other:

- the implant's outer surface may warm at most 2.0 °C above body temperature, a limit in the safety standard ISO 14708-1 for active implants (**Public record**, source not checked here);
- the electric charge sent into tissue must stay inside known safety limits;
- the software must read over 1,000 channels (separate wire contacts) with under 15 thousandths of a second of delay.

The channel count and delay are goals from our engineering model (**Our calculation**).

## 3. The product

**Device (planned, not built).**

- An array of hair-thin wires placed in the outer layer of the brain.
- A sealed housing that holds the chips, with many wires passing through its sealed wall.
- How the signal leaves the head: not known yet. No choice has been made between a wireless link and a cable.
- Power source and battery: not known yet.

**Software (planned, not built).**

- A decoder: software that turns brain signals into commands, such as moving a cursor or picking a letter.
- The decoder adapts as signals slowly change from day to day (drift). Changes stay inside limits set in advance.
- Eight automatic safety checks (**Our calculation**) that would stop the device, for example when the implant warms too much.
- Our own list of 14 documents (**Our calculation**), laid out the way submissions to the US regulator (FDA) are, for before a test in people.

**How it is used.** A surgeon places the wires and housing in one operation. After healing, a research team tunes the
decoder with the patient. The patient then uses a screen to type or move a cursor by trying to move.

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff. Every screen, word and timing
below is planned, and every timing is "not known yet" unless stated.

**Three design rules for every screen.**

- One main action per screen. Everything else is one step away.
- The patient's backup way to communicate is never more than one action away. It does not use the implant.
- A state is never shown by colour alone. Each state also has a word and a shape.

**What the backup board is.** A separate eye-gaze board: a small screen beside the main screen, with its own camera that
follows the eyes. It does not use the implant, so it works when the implant, decoder or main screen fails. It is always on.
It offers a few fixed choices: "yes", "no", "Start", "Rest", "Slower", "Resume", "Skip", "Undo", "Done", "stop" and "help".
It also offers "I want to stop taking part". "Slower" sits next to "Rest" on the board.
"The backup board is ready" below means the main screen points to it; nothing has to open.

**Gap: if the backup board fails.** What to do if its camera loses the eyes, its power fails, or the patient is too
tired for eye-gaze is not designed yet.

### 4.1 Patient and carer

The patient has severe paralysis or ALS. They may be tired, and may only be able to move their eyes. The carer is a family
member or nurse who sits nearby.

**First use (with the research team in the room).**

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Set up the backup first | Before anything else, the team sets up the backup board and checks the patient can use it. | Practise "yes", "no", "stop" and "help" on the backup board. |
| 2. Learn and decide | A plain booklet and short video: what surgery means, the risks, and that this is a test, not a treatment. Read aloud on request. It also says the patient can leave at any time. | Ask a question, or say yes. The patient says yes on the backup board; the carer signs as witness only if the law needs a signature. |
| 3. First practice session | After healing, a dot moves slowly on screen. The patient tries to follow it by imagining moving a hand. | Try to follow the dot. |
| 4. First word | A board with only five large targets: "yes", "no", "stop", "help" and "more". Picking "more" shows the next set of choices. | Pick one target. |

**Daily use.**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Daily start | One large status: "Ready", or "Needs a short practice first". How long the practice takes: not known yet. | Start. Start is picked on the backup board or by the carer, since the decoder is not yet tuned that day. |
| 2. Short practice (if needed) | The moving dot again, with a count of how many rounds are left. | Follow the dot, or pick "Skip" on the backup board. |
| 3. Typing board | Letters, plus three suggested next words. A large "Undo" target sits in the top-left corner. While a word is being typed, it removes the last letter; after that, the last word (our proposal, not decided). "stop" sits in the bottom-left corner and "help" in the bottom-right; both are also on the backup board. A spoken voice can read the text out. | Pick a letter or word, or "Undo". |
| 4. Rest | A large "Rest" target is always in the same corner, top right, opposite "Undo". It pauses the decoder without switching anything off. To stop a misread picking it, the patient holds the pick for 2 seconds (timing not known yet). | Pick "Rest". To come back, look at "Resume" on the backup board for 2 seconds (timing not known yet). |
| 5. Done for the day | What was typed is saved. "Who can see your words: not decided yet. Until then, ask your team before typing anything private." The team needs signal data, and words can be worked out from it. | Pick "Done" on the screen or the backup board. The carer switches off. |

**Leaving the study.** "I want to stop taking part" is always on the backup board. Picking it asks once more, then tells
the carer. No reason is needed. Gap: how the research team is told is not designed yet. What happens to the implant if the patient leaves, or the study ends,
is not known yet. The options would be to leave it in place, switched off, or remove it in a second operation. The
patient would choose with the team, and the booklet in step 2 would say this.

**When something goes wrong (the exact words on screen).**

| What happened | The words on screen | The safe fallback |
|---|---|---|
| A safety check stops the device | "Paused for safety. You did nothing wrong. A sound is playing to call your carer. Use the backup board. The device stays off until your team checks it in person." | The backup board is ready beside the screen. Only the team can restart the device, in person. |
| The signal is weak | "Signal is weak today. Try a short practice, or use the backup board." | Both choices are on screen as two large targets. |
| The screen loses its link | "The screen lost touch with your implant. Your words are saved." | Use the backup board. Typing resumes where it stopped. |
| The screen misreads often: more than N "Undo" picks in 1 minute (N not known yet) | "The screen is misreading you. Pick Rest, then a short practice." | One "Undo" target removes the last letter, or the last word once a word is finished. "Undo" and "Rest" are also on the backup board, since the decoder is what is failing. |
| The patient picks "stop" | "Stopped. The screen is paused. A sound is playing to call your carer." | The decoder pauses at once, the same as Rest; no team is needed. A sound plays at the carer's side. To come back, look at "Resume" on the backup board. |
| The patient picks "help" | "A sound is playing to call your carer. The screen still works." | Nothing pauses. A sound plays at the carer's side, even if the carer view is closed. |
| No one answers within N minutes (N not known yet) | "Your carer has not answered yet. The sound is getting louder." | Gap: how a second person or the research team is reached is not designed, so the screen does not promise it. |
| The carer answers | "Your carer has seen this." | The carer taps "I'm here" on the carer view. |

**Alert route: not known yet.** How an alert reaches the carer's phone or the research team, at night or outside the
hospital, has not been designed. Until it is, the screens only promise that the sound plays at the carer's side.

**Accessibility for these users.**

- Works with no hands. Targets are large, with high contrast and a fixed layout that never moves.
- Text can be read aloud. Text size can be raised by the carer.
- A carer view mirrors the screen on a second device. Its screens and actions:
  - Alert: shows what happened, in the same words as the patient screen. Action: tap "I'm here".
  - I'm here: tells the patient "Your carer has seen this" and stops the alert sound.
  - Slow mode: gives more time per choice. Action: switch it on or off.
  - Night mode: the dim, warm screen. Action: switch it on or off, or set the hour it starts.
  - Switch off: ends the day after the patient picks "Done". Action: switch off.
- A "slow mode" gives more time per choice for tired days. The carer sets it, or the patient picks "Slower" on the backup board, next to "Rest".
- Low light at night: a dim, warm screen setting, so the patient can rest. The carer sets it, or it starts at a set hour.
- At night, if the device pauses for safety and the carer has not tapped "I'm here": the screen brightens to show the pause words in large
  text. The alert at the carer's side gets louder until someone answers. The backup board stays on.

### 4.2 Clinician (surgeon and research team)

The surgeon uses the screens in the operating room. The research team uses them in tuning sessions and a weekly review.

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Plan the operation | The patient's scans and where the wires would go. | Confirm the plan. |
| 2. Check during surgery | A grid of all wire contacts, each marked "clear", "weak" or "not checked", with a shape for each. | Accept the placement. The circulating nurse (the non-scrubbed nurse) presses Accept on the surgeon's spoken OK. |
| 3. First tuning | How well the decoder followed the patient this session, as a simple line over time. | Save these settings. |
| 4. Weekly review | How much the signals drifted (changed slowly) this week, and a log of every safety check that fired. | Approve or refuse a decoder update. |
| 5. Safety report | Which check fired, when, and the reading at that moment. | Restart the device with a second person confirming, or keep it off and file a report. |

**What the screen says (the exact words).**

- A safety check fires: "Stopped by check 3 of 8: implant surface 1.8 °C above body heat. This check stops at 1.8 °C, before the 2.0 °C
  limit. Device is off." The numbers are an example. The real stop point is not known yet.
- A contact fails: it is drawn hatched with "not reading", never as zero.
- The link is lost: "Link to the implant lost at 14:02. Decoder paused. Last good reading saved." The time is an example.
- A decoder update would cross a limit set in advance: "Update refused: it would change more than the agreed limit." The
  old settings stay in use.
- A decoder update is approved: "Update approved. New settings start at the next session. The old settings are kept and
  can be put back."

**Accessibility.** Works with a keyboard alone; in surgery the circulating nurse (the nurse who is not scrubbed in) uses it, not the scrubbed surgeon. Readable on
a cart screen across an operating room. Status never relies on colour alone. Night shift staff may be tired, so every
action that restarts the device asks for a second person to confirm.

### 4.3 The handover: research team to patient and carer

This is the moment most likely to go wrong, so it gets its own screen.

1. **Handover checklist.** The research team sees five items: settings saved, backup board tested, carer trained on "Rest"
   and "stop", alert sound tested, contact number shown. Action: tick each item.
2. **Carer card.** The carer gets a one-page printed card. It shows the screen messages above and who to call.
3. **First day alone.** The patient's daily start screen shows "Your team checked this today" with the date. Action: Start.
4. **Handback.** If a safety check fires, the device stays off. Only the research team can restart it, in person, from their
   screen, with a second person confirming.
5. **Night nurse.** A night nurse is ward staff, not research team, and may not restart the device. After a night-time
   safety stop they check the patient, keep the backup board in use and leave the device off. Then they call the
   research team on the number on the carer card. Whether this number is answered at night, and who to call if not:
   not known yet.

### 4.4 Hospital and test sponsor (buyer)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Set up accounts | The hospital's study lead creates an account for each staff member. Each person signs in with their own name. | Add a staff member. |
| 2. Readiness check | The 14-document folder, each marked "done", "in progress" or "not started". | Assign an owner to a missing document. |
| 3. Set up the site | Staff training, kit ordering, and the hospital review board's decision. | Book training. |
| 4. Running the test | Number of people taking part, harm reports, and device logs. | Export a report for the US regulator (FDA). |

**When something goes wrong.**

- A missing or out-of-date document is drawn hatched with the words "not done", never hidden.
- A harm report opens a fixed checklist with a deadline: "Harm report: 4 of 7 steps done. Due in 3 days." The numbers are
  an example.
- An export fails: "Report not exported: 2 documents are not done. Nothing was sent." The number is an example.

### 4.5 Left out of the first version, on purpose

| Left out | Why |
|---|---|
| Use at home without a research team | Too risky before we know how the safety checks behave in people. |
| Patient changing decoder settings | Changes must stay inside limits a clinician approves. |
| Speech made from brain signals | Typing is simpler to check and to explain. Speech may come later. |
| A phone app for the patient | One screen is easier to test and keep safe. |
| Remote restart by the team | A person must be in the room after a safety stop. |
| Remote monitoring from outside the hospital | The alert route is not designed yet. |
| Charts for patients | Patients see one status word. Detail lives on the clinician screens. |

### 4.6 UX assumptions not tested yet, and the cheapest test for each

| Assumption | Cheapest test |
|---|---|
| Patients understand "Paused for safety" and do not feel they failed | Show the paper screens to 5 people living with ALS, with their carers. Ask what they think happened. |
| Five targets are enough for a first word | Paper prototype with an eye-gaze board and 5 volunteers, timed. |
| Carers notice the alert sound | Test the sound in a busy room with 5 carers. |
| The handover checklist catches what matters | Walk 3 research nurses through it on paper. Ask what is missing. |
| The contact grid is readable in surgery | Show a printed grid to 5 surgeons at arm's length for 5 seconds. |
| Sponsors want the readiness check | Short calls with 5 test sponsors, using a clickable mock-up. |
| The daily start is clear when picked on the backup board | Paper screens and a paper eye-gaze board with 5 volunteers. Time how long Start takes. |
| Rest, Resume and Undo work, and Rest is not picked by mistake | Rest and Undo on a paper eye-gaze board with 5 volunteers. Count wrong Rest picks. |
| "stop" and "help" are told apart | Ask 5 people living with ALS and their carers what each word would do. |
| Slow mode gives enough time on tired days | Paper board with 5 volunteers at two speeds. Ask which feels easier. |
| The night screen lets the patient rest but shows a pause clearly | Show the dim screen and the pause screen to 5 carers in a dark room. |
| Night ward nurses can follow the steps after a safety stop | Walk 3 night ward nurses through the steps on paper. |
| Patients can say yes, or leave the study, on the backup board | Walk 5 people living with ALS through the consent and leaving steps on paper. |

## 5. First version scope

**In:**

- the wire array and sealed housing as bench prototypes;
- the decoder for cursor control and typing only;
- the eight safety checks, tested on a bench;
- the clinician tuning and review screens;
- the 14-document folder for a first request to test in people.

**Out (for later):**

- speech synthesis (a spoken voice made from brain signals);
- sending signals back into the brain, such as a sense of touch;
- home use without a research team present;
- control of robot arms or wheelchairs;
- any sales.

## 6. Path to approval, in plain words

Our own records (the atlas data) put this idea in Class III: the US regulator's (FDA) highest-risk group, for permanent brain implants.

1. **Bench tests.** Heat, electric charge, sealing and software safety, all tested outside the body.
2. **Animal tests.** Tests that tissue tolerates the materials, and 90-day and 180-day studies in large animals.
   These must follow the FDA lab rule for animal safety studies: Good Laboratory Practice, US rule 21 CFR 58
   (**Public record**). Only a few labs can run them (our summary; source not checked here).
3. **Permission to test in people.** An IDE (investigational device exemption: permission to test an unapproved device in
   people) from the US regulator (FDA).
4. **A small early test in a few people.** Mainly to check safety.
5. **A larger test at several hospitals.** To show real benefit to patients.
6. **Full approval.** A PMA (premarket approval: the US regulator's full review for highest-risk devices).

**A rough example of length and cost for this path:** about 6.5 years and about $65 million (**Teaching picture**, not from
a named data set; real programmes vary widely).

**Evidence it needs:** bench heat and charge data, animal safety data and a written software change plan.
It also needs a quality system, and safety and benefit data from tests in people. A software change plan (a PCCP: a plan agreed in advance for how
self-updating software may change) would be needed for the adapting decoder.

**Getting paid.** Existing payment routes include a Medicare payment group (a DRG, diagnosis-related group) for brain surgery with a major implant
(MS-DRG 023), and an extra new-technology payment.
The extra amount is set device by device; one recent device, Ceribell's delirium monitor, won up to $2,171 per case from October 2026 (**Public record**). It is not an implant; it only shows how the add-on works. Source: CMS FY 2027 IPPS final rule page, https://www.cms.gov/medicare/payment/prospective-payment-systems/acute-inpatient-pps/fy-2027-ipps-final-rule-home-page.
No lasting Medicare payment category for brain implants of this kind exists yet; that is the main payment hurdle (our summary; source not checked here).

## 7. Known vs not known yet

**Known (Public record, about others, not us):**

- Research teams have decoded speech from wires in brain tissue in tests in people. In one study of a man with ALS, the first
  30-minute session reached 99.6% accuracy on a 50-word set. Over about 8 months with a large vocabulary, word accuracy
  held near 97.5% (**Public record**; Card and others, NEJM 2024, https://doi.org/10.1056/NEJMoa2314132).
  That was speech, not typing, and it does not predict our results.
- Real companies are further ahead. Neuralink and Paradromics are in early tests in people under US regulator (FDA)
  permission; neither is allowed for sale (**Public record**).
- Blackrock Neurotech's NeuroPort array was cleared by the US regulator (FDA) through the 510(k) route, for recording
  under 30 days (**Public record**). Clearance means the FDA judged it similar to a device already on sale. Long-term
  implant use still runs under research permission (an IDE, investigational device exemption).

**Our model says (not checked) (Our calculation):** the design rules in section 2, eight safety checks, a 14-document folder.

**Not known yet:**

- whether our wires keep a clear signal for years;
- how the signal leaves the head, and how the device is powered;
- whether the safety checks work outside a computer model;
- the real cost to build one;
- whether insurers will pay;
- which hospital would run the first test;
- who is on the team.

## 8. Top risks, and a cheap first test for each

| Risk | Cheapest first test |
|---|---|
| Signal fades as scar tissue grows round the wires | Review published long-term recordings first; then a bench soak test of the wire coating. |
| The implant surface warms more than 2.0 °C above body temperature, the limit in ISO 14708-1 (**Public record**, source not checked here) | A bench model in warm salt gel with temperature probes. |
| The adapting decoder changes in an unsafe way | Replay recorded brain signals through it and check it never crosses its limits. Suitable public data: not known yet. |
| Sealed housing parts have few makers; our supply model guesses about 26 weeks to arrive, not a maker's quote (**Our calculation**) | Ask three makers for quotes and lead times now. |
| Crowded patents. Our rough patent screen of 13 patent families gave wire arrays a crowding score of 86 out of 100. The score is our rough measure of how many of those families cover the same area. (**Our calculation**) | A patent lawyer's review of the three most crowded areas. |
| No lasting payment for the device | Short talks with payment advisers to map it to existing payment groups. |
| Competitors are years ahead | Write down plainly what the safety checks and folder add that others lack; test it with five surgeons. |

**Money picture (Teaching picture, examples only):** $45,000 to $65,000 per implant kit, plus $600 a month for
decoder software updates and support (example price, not live). About $78 million and about 72 months before any first income.
That total is our example for the whole company, not only the studies. The $65 million and 6.5 years in section 6 are a
general example for the studies alone. Our 72 months is shorter than that, which may be hopeful. On the page, this money
paragraph sits in the six-gates section, just after the $65 million example.

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Confirm the first version scope. Build the bench heat model. Start the patent review. Get maker quotes.
- **Months 3 to 6.** Run the safety checks in software on recorded signals. Draft the 14-document folder.
- **Months 6 to 12.** Build bench prototypes of the wire array and housing. Run heat and charge tests. Ask the US regulator
  (FDA) for an early pre-submission meeting.
- **Months 12 to 18.** Choose how the signal leaves the head. Book animal safety studies, since slots take months.
  Our supply model guesses about 22 weeks; that is not a lab's quote (**Our calculation**).

## 10. Open questions for the owner

1. Should the first version be the whole implant, or the safety checks and folder offered to existing implant makers?
2. Wireless link or cable through the skin for the first version?
3. Cursor and typing first, or speech first?
4. Which teaching hospital do we approach first, and who makes that contact? What we want now is only a talk about hosting the first test in people. That test would come years later, after bench and animal tests.
5. How do we fund the roughly $78 million picture (**Teaching picture**): grants, investors, or both?
6. Should "OS" stay in the working name, since it needs explaining every time?
7. Who can see the patient's typed words? This gap must be closed before any test in people.

## 11. The public page (docs/startups/spikelink-os.html)

The page follows the identity brief in `IDENTITY.md`: voice steady, exact, frank, and a hand-drawn mark (brain spikes ending in a typing cursor).
Section order: what it is; what stands between a thought and a typed word; the signal drawing; a safety-stop rehearsal;
from operation to typing; what others have shown and what we have not; six ways it could fail; six gates to US sale;
a first build on the bench; every screen; six choices not made.
The reading-progress bar has 11 parts, one per section. The hero names the "8 safety checks and 14-document folder";
the page uses "14-document folder" everywhere for the same thing.

**Safety-stop rehearsal (Teaching picture, our design, not built).** The reader warms the implant surface in 0.1 °C steps.
Check 3 of 8 stops the device at 1.8 °C, before the 2.0 °C limit, using the words in section 4.2 and 4.1.
Once the device is off, warming stops at the stop point: the off device adds no more heat. Cooling does not restart it. Only the research team can restart it, in person, with a second person confirming; a night nurse may not.
Check 3 has not been tested on a bench, in an animal or in a person.
The patient screen is drawn as a small framed bedside screen: the mark, one large status word ("Ready" or "Paused"), then "Paused for safety. You did nothing wrong." as the main line.
The signal drawing's caption is conditional: in our design, every command would pass the safety checks, which would stop the device for some faults.
Above each fold in the second half, one line stays open: risk 6, step 2, the rule that a person must be in the room after a safety stop, and the first open choice.
