# VenoLink Stent-16: end-to-end plan

This is our untested idea. VenoLink Stent-16 is a working name we made up; the 16 is a placeholder. It has not been tested in people. It is not
allowed for sale by the US regulator (FDA). We plan brain-device companies and raise money for our ideas, so we are not
a neutral judge.

Evidence labels (from `house/bci-labels.txt`), one per figure:

- **Public record**: from a public source, such as a published study or a public test registry.
- **Our calculation**: our own engineering model, never measured in a person or an animal.
- **Teaching picture**: example numbers for planning, not real sales or contracts.

Sources used: the `venolink-stent` entry in `docs/atlas_data/startups.json`, the other `docs/atlas_data/*.json` files
that mention it, `docs/memos/venolink-stent.html` and `docs/decks/venolink-stent.html`. Nothing else.

## 1. What it is

A brain implant that a doctor places through a neck vein into a large vein on top of the brain, with no skull opening planned for the stent. A separate small operation for the electronics may be needed; not decided.

## 2. Who it is for, and the problem

- **Patients.** People with severe paralysis, for example from ALS (a disease that slowly stops nerves from moving
  muscles). Many can no longer use a keyboard or phone.
- **Clinicians.** Interventional neuroradiologists: doctors who treat brain blood vessels from the inside. They use
  catheters (thin flexible tubes) and live X-ray video.
- **Buyers.** Hospitals with a stroke catheter lab. This is a room where doctors guide catheters through blood vessels
  using live X-ray. Sales would go through these labs, through makers' sellers of stents and catheters, and through ALS
  clinics.

**The problem.** Most brain implants that could help need an opening in the skull. That can bring infection risk and
time to recover. Our understanding, not yet checked: few brain surgeons place these implants, which may limit access.

**Why it is hard.** A device in a vein must not cause blood clots. It must not block too much of the vein. It must read
clear signals through the vein wall.

**Why it might matter.** We mean stroke catheter labs: hospitals whose doctors remove brain clots by catheter. Our
understanding, not yet checked against a count: these are far fewer than heart catheter labs. We have not yet found a reliable US count, and how many more doctors could place
the device is not known.

## 3. The product

Planned, not built.

| Part | What it does | Status |
|---|---|---|
| Target vein | The superior sagittal sinus: a large vein running front to back along the top of the brain, above the movement area. | Chosen in our model |
| Stent-electrode | A stent (a small mesh tube that rests against a vessel wall) with metal contacts that pick up brain signals. | Number of contacts not known yet. The 16 in the working name is a placeholder; our notes do not confirm it. |
| Delivery kit | A catheter that carries the folded stent up from the jugular vein in the neck. | Planned |
| Electronics and power | A sealed titanium and ceramic case keeps body fluid away from the chips (memo picture). | Where it sits and how it is powered: not known yet |
| Home decoder | Software on a home computer that turns brain signals into clicks and simple commands. | Planned |
| Safety checks | Planned: automatic checks for clot risk and for how much of the vein the stent fills. Whether clot risk can be estimated this way is not known. | In our computer model only |

**How it is used.**

1. A doctor places the stent in a catheter lab, guided by live X-ray. No skull opening is planned for the stent.
2. In our assumed plan, the patient takes two blood-thinning medicines for a set period.
3. After healing, a care team tunes the decoder with the patient.
4. The patient then controls a home computer by trying to move.

**Design limits in our model.** Not measured:

- The stent may fill 25% or less of the vein's open space. This target is **Our calculation**.
- The model uses 180 days of two blood-thinning medicines taken together. The 180 days is an assumption, not a
  calculation: an assumed treatment plan, not yet matched to a published one.
- The model also covers the stent's outward push on the vein wall, and X-ray dose during placement. Their limits are
  not stated in our sources: not known yet.

## 4. Product UX

Our design proposal. It has not been tried with anyone. Every screen below is a planned mock-up, not built software.

**Who uses it.** Five kinds of people touch the product: patient, carer, catheter lab doctor, care team, and hospital staff. Each has different hands, eyes and energy.

**Carer's phone.** It gets the dose reminder (step 3) and the call alert (step 11). Whether that is a small carer app, or text messages and calls, is not decided yet. Either way it is one more surface for the prototype.

| Person | What limits them | What they need most |
|---|---|---|
| Patient | Little or no hand movement. Often tired. Speech may be weak or gone. | A sure way to say yes, no and "call someone". |
| Carer | Usually family, at home, often worried and short of sleep. | Plain words, one thing to do, and a number to call. |
| Catheter lab doctor | Sterile gloves on, eyes on the live X-ray, a dim room. | Two numbers they can read from across the room. |
| Care team | A clinic nurse or engineer who tunes the decoder. Sees many patients. | Who needs a call today, and why. |
| Hospital and test sponsor | Staff who run the test and report to the US regulator (FDA). | Gaps shown as gaps, ready to export. |

### 4.1 Patient and carer

Steps are numbered 1 to 12 here, and the web page uses the same numbers: first use is 1 to 7, daily use is 8 to 12.

**First use, from deciding to the first tuning**

| Step | When | What the screen shows | The one action |
|---|---|---|---|
| 1. Learn and decide | Before placement, in the clinic | A plain booklet and short video: the procedure, blood thinners, bleeding and clot risks, and that this is a test. Once opened, the stent may not be removable. This is not known yet. It can be read aloud. | Ask a question, or agree |
| 2. Ways to agree | Before placement, in the clinic | Sign with a witness; or agree by eye gaze, switch or spoken yes, with a witness; or a legal representative signs. | Agree in one of these ways |
| 3. Medicine reminder | Placement day, set up on the carer's phone before leaving the lab ward | Today's two blood-thinner doses and days left in the planned course. Three buttons: Taken, Missed, and "Stopped: care team told me to, because of bleeding". The last one is only for when the care team has said to stop. After Missed, the screen reads: "Do not take an extra dose. Call the care team before giving it." A Call care team button dials the right number for the hour. The app never suggests a double dose. | Mark each dose |
| 4. Warning cards | Going home, on screen and printed | Two cards side by side: the clot and stroke card, and the bleeding card (wording under "When something goes wrong"). | Carer confirms they have both |
| 5. First tuning | Week N after placement, in the clinic (N not set yet) | One large target lights up. The patient tries to move one chosen body part to select it. Short rounds with rests. | Select the target |
| 6. Home setup card | End of first tuning, on screen and printed | What "Ready" means. The patient's start move. Where the backup board and printed letter board are. Who answers, by hour (step 7). | Carer confirms they have it |
| 7. Who answers, by hour | On the home setup card | Example wording: "Day: clinic 9 to 5. Night and weekends: on-call number on this card." Hours are an example; each clinic sets its own. | Carer confirms they have it |

**Daily use, at home**

| Step | What the screen shows | The one action |
|---|---|---|
| 8. Daily start | One large word: "Ready" or "Needs a short tune-up". The app decides from yesterday's missed clicks. The rule (how many misses) is not set yet. | Do the start move: the one fixed move chosen at first tuning. Success: the app sees it 3 times in a row within 30 seconds (numbers not set yet). If it fails, the short tune-up opens. The carer can also press Start. |
| 9. Short tune-up | Five targets, one at a time. A bar shows how many are left. | Select each target. If targets are still missed after the tune-up, the screen reads "Clicks are not ready today. Use the backup board." The backup board opens and the care team's list flags the patient. The miss limit is not set yet. |
| 10. Click board | Big tiles: Yes, No, Call carer, Type, Messages, Web. Yes and No are always first. A Pause tile sits in the same corner on every screen (corner not set yet). A Stop calling tile is shown only while a call is running. | Pick a tile |
| 11. Call carer | Five screens, one line each. Ring: the carer's phone shows "[Name] needs you now"; the room speaker chimes. Calling: "Calling [carer's name]..." No answer: "No answer yet. Calling again." Second contact, after N minutes (N not set yet): "[Carer's name] did not answer. Calling [second contact's name] now." Stop calling: its own tile, "Stop calling? Yes / No". If no one answers at all: "No one has answered yet. We will keep trying. To call emergency services, use the backup board." | Wait. Pressing Call carer again never cancels. To cancel, pick the separate Stop calling tile, then answer "Stop calling? Yes / No" by switch, eye gaze or the carer, never the implant. No is the default. |
| 12. Pause and resume | A Pause tile in the same corner on every screen. Pause stops all implant clicks at once. The screen reads "Paused. To resume, hold your switch, look at Resume, or ask your carer." | Pause: pick the tile. Resume: hold the single switch for 2 seconds, look at Resume on the backup board, or the carer presses Resume. The implant cannot resume, so a stray signal cannot restart clicks. While paused, Call carer and Emergency stay on the backup board. |

**Handover between people**

- **Doctor to care team.** After placement, the care team gets a placement summary: stent size, vein fill, and each contact's first reading. They book the first tuning from it.
- **Care team to patient and carer.** First tuning ends with the home setup card. Planned: the care team watches the carer find the backup board once before they leave.
- **Carer and patient.** The carer view mirrors the patient's screen. The carer can start, pause, resume and switch to the backup board. The carer cannot send messages as the patient. This keeps the patient's voice their own.

**When something goes wrong.** Exact words on screen, then the safe fallback.

Draft wording. No doctor or nurse has reviewed it yet.

| What happens | Words on screen | Safe fallback |
|---|---|---|
| Signal lost | First: "Signal paused. You did nothing wrong. Telling your carer now." Once the alert is delivered: "Your carer has been told." If the alert fails: "We could not reach your carer. Use the backup board to call." | The backup board lives on its own tablet by the bed, always on. When the signal drops, the tablet chimes and shows its call tiles. The same board also opens on the home screen at once. It needs no implant: an eye-gaze camera (it follows where the eyes look) or a single switch. It has two call tiles. Call carer phones the carer, then the second contact. Emergency phones the local emergency number after a "Call emergency services? Yes / No" check. The patient answers by eye gaze or the switch. No is the default, so a stray look does not call. What the call says is our proposal, not decided: a recorded message gives the patient's name and home address. It says "This person cannot speak. Please send help." It repeats until the call ends. The carer and second contact get an alert at the same moment. The backup board stays open until clicks are back. When the signal returns: "Signal back. Do your start move to use clicks again." The carer can also press Resume. |
| Clicks look wrong | "Clicks seem off. Tune up now, or use the backup board?" | Implant clicks are ignored on this screen. The choice is made with the switch, eye gaze or the carer. Nothing is sent until one is picked. |
| Repeated misses | "Slowing down to help. You did nothing wrong." | Click speed slows. The words stay for a few seconds so the patient knows it is not broken. |
| Dose not marked | "Today's dose is not marked. Do not take an extra dose. If you are sure it was missed, call the care team before giving it. Day: clinic 9 to 5. Night: on-call number on your card." | A Call care team button that dials the right number for the hour. The app never suggests a double dose. |
| Warning signs of a clot or stroke | Carer card: "Sudden new weakness, sudden bad headache, or sudden trouble seeing? Carer: call emergency services now." Patient card: "Press Call carer now. If no one answers, use Emergency on the backup board." | The app does not diagnose. It shows the cards every day and on request. |
| Warning signs of bleeding | "Nosebleed that will not stop, black stools, or blood in urine? Call your care team now. Do not stop your medicine on your own. If bleeding is heavy, or you cannot reach the care team, call emergency services." | Shown next to the clot card. Marking "Stopped: care team told me to, because of bleeding" puts the patient at the top of the care team's list. |
| Home computer off or broken | Nothing on screen. | The backup board still works on its own tablet by the bed, not the home computer. A printed letter board hangs by the bed. The home setup card names both and the care team's number. |

**Accessibility**

- **No hands.** Every action works by trying to move, by a single switch, or by the carer.
- **Low vision.** Large tiles, high contrast, and every word can be read aloud.
- **Tiredness.** Short sessions. Click speed slows after repeated misses, and the screen says so in plain words.
- **Pause is always one step away.** Resume needs the switch, eye gaze or the carer, never the implant.
- **Lost speech.** Yes and No come first on every board.
- **Worried, tired carers.** The same words on screen and on paper. One action per screen. Who answers at night is on the card.

### 4.2 Catheter lab doctor

**First use.** The doctor practises the whole procedure on a bench model vein with the screen running, before any patient.

**Each procedure**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Plan the route | The patient's vein scans, the planned route, and the vein's width. | Confirm the stent size |
| 2. Safety pause | A short checklist: right patient, blood thinners started, kit batch number. | Confirm all items |
| 3. Position check | Two big numbers. Vein fill predicted for this spot, against the 25% line. X-ray time so far, shown with no line and labelled "limit not set". | Accept the position |
| 4. Accept opens the stent | The screen asks once more: "Open the stent here? This may not be undone." Whether an opened stent can be pulled back is not known yet. | Confirm, or go back |
| 5. Contact check | Measured vein fill after opening. Each contact marked clear, weak or not reading. | Save the first reading |
| 6. Handover | The placement summary, filled in from steps 1 to 5. | Send it to the care team |

**When something goes wrong**

| What happens | Words on screen | Safe fallback |
|---|---|---|
| Vein fill over the line | "Vein fill over the 25% line. Check before you accept." | Accept stays locked until the doctor types a reason. The doctor stays in charge. |
| Live check lost | "Live check lost. Use your standard X-ray view." | Our screen never blocks the lab's own X-ray tools. |
| A contact fails | "Contact 3: not reading." | Shown as a gap, never as a low number. |

**Accessibility.** A lab technician at the side desk drives the screen, so the doctor's gloved hands stay sterile. A state never relies on colour alone; each also has a word and a shape. Goals, not yet tested: numbers readable from across a dim room, and an alert sound unlike the lab's own alarms.

### 4.3 Care team

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Today's list | Patients sorted by need: doses stopped for bleeding first, then missed tune-ups, unmarked doses, overdue vein scans. | Open the top patient |
| 2. Tuning session | The patient's targets, hits and misses, and session length. | Save the decoder settings |
| 3. Follow-up review | Vein scan results, blood-thinner record, and how well the decoder followed the patient. | Sign off the visit |

- **When something goes wrong.** A missing scan shows "Scan not done", never zero. A patient with no data for two days shows "No data from home. Call to check." The two-day limit is not set yet.
- **Accessibility.** Works with a keyboard only. Clear at the end of a long clinic day: one list, sorted, with the reason in words.

### 4.4 Hospital and test sponsor

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Readiness check | Required documents and staff training, each marked done, in progress or not started. | Give a missing item an owner |
| 2. Book the lab | Catheter lab dates, kit ordering, and the hospital review board's decision. | Book a date |
| 3. Running the test | People taking part, harm reports, and vein follow-up results. | Export a draft report for the US regulator (FDA). Draft, not checked against FDA requirements. |

- **When something goes wrong.** An overdue follow-up is drawn hatched with the words "not done", never hidden. Missing data reads "no data yet", never zero.
- **Accessibility.** Every table prints, and works with a screen reader.

### 4.5 Left out of the first version, and why

| Left out | Why |
|---|---|
| Speech made from brain signals | None of the published vein-implant studies listed here reports speech. Clicks come first. |
| A phone app for the patient | One home computer means fewer things to break and support. |
| The carer sending messages as the patient | It would blur whose words are whose. |
| Automatic calls to emergency services | False alarms could do harm. The app is not built to diagnose. The patient or carer can still call by choice, using Emergency on the backup board. |
| Tuning at home without the care team | Safety and support come first in a test. |
| Billing and payment screens | Nothing is for sale. |

### 4.6 Untested UX guesses, and the cheapest test for each

| Our guess | Cheapest test |
|---|---|
| Patients reach the backup board fast when the signal drops. | Paper prototype with 5 people who use eye-gaze boards today, and their carers. |
| Pause and resume work without the implant. | Paper prototype with 5 switch users. Time to resume. |
| Carers read "Ready" and "Needs a short tune-up" correctly. | Show the words to 5 carers. Ask each to say back what to do. |
| The error words calm people rather than scare them. | Read the patient messages to 5 patients and carers. Note each reaction. |
| Patients and carers understand consent. | Teach-back with 5 patients and carers: each explains the risks in their own words. |
| Carers act on the clot and bleeding cards. | Show each card to 5 carers. Ask what they would do, and time the answer. |
| Carers accept that they cannot send messages as the patient. | Ask 5 carers, and note who objects and why. |
| Carers mark doses reliably for months. | A two-week paper dose chart with 5 carers of people with ALS. |
| Two big numbers help the doctor decide during placement. | A clickable mock-up with 5 catheter lab doctors during a bench model case. |
| The technician, not the doctor, should drive the screen. | Watch 2 stroke procedures, with permission, and map who touches what. |
| The care team's sorted list puts the right patient first. | Card sort with 3 clinic nurses on 10 made-up patients. |
| Sponsors want gaps drawn hatched, not hidden. | Show the report mock-up to 3 test coordinators. |

## 5. First version scope

**In**

- Bench prototypes of the stent-electrode and delivery catheter, tested in model veins outside the body.
- Safety models: vein blockage, outward push on the vein wall, X-ray dose, and the blood-thinner period.
- The home decoder for clicks and simple commands only.
- The doctor, patient and hospital screens as clickable mock-ups, not built software.

**Out**

- Speech made from brain signals.
- Fine hand or finger control.
- A sense of touch sent back to the patient.
- Any sales.

## 6. Path to approval

We expect Class III: the highest-risk group of medical devices in the US. The FDA has not classified it. Nothing is filed.

1. **Bench tests.** Blockage, outward push on the vein wall, clot risk, sealing and software safety, all outside the body.
2. **Animal tests.** 90-day and 180-day studies in large animals, checking veins and tissue under a microscope. Our understanding
   is that few labs run these, so booking may take months. We have no firm wait time.
3. **Permission to test in people.** An IDE (investigational device exemption: permission to test an unapproved device
   in people) from the US regulator (FDA).
4. **A small early test in a few people.** Mainly to check safety, with vein scans at follow-up.
5. **A larger test at several hospitals.** To show real benefit to patients.
6. **Full approval.** A PMA (premarket approval: the US regulator's (FDA) full review for highest-risk devices).

**Evidence each step needs.** Bench data that the stent stays under the blockage line. Animal data that veins stay open
and tissue stays healthy. Early data in people on harm, open veins and daily use. Later data on real benefit.

**Payment.** Example only: an extra payment for new technology might pay a hospital about $2,000 per case. We have not
checked this figure against the real programme. Our understanding, not yet checked against payer records: no lasting payment category for vein-based brain implants exists yet. That would be the main payment hurdle.

**Example money.** About $62 million and 66 months before any income. **Teaching picture.**

**Example price.** $55,000 per stent and delivery kit, plus $500 a month for the home decoder. Example price, not live.
**Teaching picture.** On the page it sits in the same fold as the cost, time and payment examples.

## 7. Known vs not known yet

**Known**

- Synchron, a real company, is testing a vein-based brain implant in people with US regulator (FDA) permission. It is
  not allowed for sale. **Public record.**
- Synchron's US test (registry number NCT05035823) in 6 people reported no device-related harm causing death or lasting
  disability at one year. Source: Synchron's results talk at the Congress of
  Neurological Surgeons, September 2024, reported by the company and not yet in a journal. Report: University at
  Buffalo news, September 2024 (https://medicine.buffalo.edu/news_and_events/news/2024/09/levy-synchron-trial-results-20715.html).
  The trial record NCT05035823 lists this as the goal. **Public record, company-reported.**
- Veins stayed open; patients used home computers (4 people, 12 months). An earlier Australian test (NCT03834857) in
  4 people with ALS reported both: open veins on scans, and home computer use, as separate outcomes. Source: Mitchell and others, JAMA Neurology, 2023 (https://doi.org/10.1001/jamaneurol.2022.4847).
  **Public record.**
- A 2025 study recorded movement signals from inside this vein in two people with ALS. Source: Kacker and others,
  Journal of Neural Engineering, 2025 (https://doi.org/10.1088/1741-2552/adbd78). **Public record.**
- A published speech implant study, with sensors placed in the brain, reached over 60 words a minute. It had one
  person, in a lab. Source: Willett and others, Nature, 2023 (https://doi.org/10.1038/s41586-023-06377-x).
  None of the published vein-implant studies listed here reports speech. **Public record.**

**Not known yet**

- The number of contacts and the stent size.
- Where the electronics sit, and how they are powered.
- Whether our computer safety models hold up in lab tests or animal tests.
- The real cost to build, whether insurers pay, which hospital goes first, and who is on the team.

## 8. Top risks and cheap first tests

| Risk | Cheapest first test |
|---|---|
| Blood clots or a blocked vein | Flow model veins on a bench and measure how much the stent blocks. |
| Signals too weak for useful control | Review published recordings from inside this vein before building anything. |
| Other implants do more, such as fluent speech | Ask ten patients and carers whether reliable clicks are enough. |
| Crowded patents. The patent area for contacts and materials looks crowded; a lawyer has not reviewed it. | A patent lawyer reviews that area first. |
| Slow parts with few makers. Our understanding, not yet checked: few companies make thin, flexible contact sheets. Their wait times are not known. | Ask three makers for quotes now. |
| A competitor is years ahead | Write down what our safety checks add, and ask five catheter lab doctors if it matters. |

## 9. Milestones, 0 to 18 months

Plans, not promises.

| Months | Plan |
|---|---|
| 0 to 3 | Confirm the first version. Review published vein recordings. Start the patent review. Get quotes from makers. |
| 3 to 6 | Build a bench flow model of the vein. Run the blockage and clot-risk checks on it. |
| 6 to 12 | Build stent and catheter prototypes. Test placement in model veins. Ask the US regulator (FDA) for an early meeting. |
| 12 to 18 | Choose where the electronics sit. Book animal safety studies early, since we expect slots may take months. |

**What we are looking for.** A bench-test partner (a lab that tests prototypes in model veins outside the body), and a stroke catheter lab willing to advise us.

**What we would ask of each.** The bench lab would quote for, then run, blockage and clot-risk tests on our prototypes.
The catheter lab would let us watch two stroke procedures, with permission, and try our screen mock-up.

**Our next step.** In months 0 to 3, review published vein recordings and get quotes from makers. No contact address
is set up yet.

## 10. Open questions for the owner

1. Where should the electronics sit: in the chest, under the scalp, or powered from outside the body?
2. How many contacts? The 16 in the working name is a placeholder; our notes do not confirm it.
3. Do we build the whole implant, or offer the safety checks to makers already in this field?
4. Is clicking enough for a first version? Implants on or in the brain have decoded speech in published studies.
5. Which hospital catheter labs should we approach first? Our notes name candidates, but none has been contacted.

## 11. The web page, in step with this plan

The page `docs/startups/venolink-stent.html` follows the identity brief `house/startups/venolink-stent/IDENTITY.md`
(mark, voice, story). Its sections, in order:

1. A brain implant that would travel up a neck vein, so the skull stays closed. Under the headline: one compact
   status block (stage, tests, FDA, contact address, our stake), three short labelled lines (Who we want, What we would ask of you, Next step), then one call to action (the full notes, with the slide show beside it). The kicker says the 16 in the working name is a placeholder.
2. Clear thoughts, but no way to press the call button.
3. The route: up a neck vein, into a brain vein, out to a home computer (FIG. 1, Teaching picture).
4. The trade: no skull opening, but the vein must stay open (the 25% line, Our calculation; 180 days, an
   assumption, not a calculation).
5. Try the vein-fill check the doctor sees before the stent opens (FIG. 2, Teaching picture). The doctor picks a
   made-up predicted fill (14%, 25%, 31%) or "Check lost". The page shows the Position check words from section 4's
   catheter lab screens. A small clock is drawn above the gauge, and a two-cell readout under the drawing shows both big
   numbers: predicted vein fill, and X-ray time so far marked "limit not set". The 25% ring is the only dashed shape. Over the line, Accept stays locked until a reason is typed. No measured data.
6. Four public sources on the vein route (a trial record, one company talk and two journal papers), none about our design.
7. At home: clicks by trying to move, and a backup that never needs the implant. Open on the page: Call carer as a
   screen sequence, one line each (ring, calling, no answer, second contact, Stop calling). Every other screen sits
   in one fold, in order: first use (steps 1 to 7), daily use (8 to 12), problems, handover, care team, hospital, left out, untested guesses.
8. Three choices about the implant we have not made.
9. The first version stays on the bench.
10. Six steps to an FDA decision, none started. Its fold "Example price, cost, time and payment" holds the one
    example price (marked "Example price, not live") beside the cost, time and payment examples.
11. Side column: three labels, six ways the vein route could fail, eighteen months of plans.
