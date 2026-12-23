# NeuroASIC Forge: end-to-end plan

NeuroASIC Forge is a working name for one of our own ideas. It is a plan, not a company with products. Nothing here has
been made, sold or tested in people. Every figure carries one evidence label:

- **Public record**: from a public source, such as a published paper or a public list of tests in people.
- **Our calculation**: our own engineering model, run on a computer, never measured in a person.
- **Teaching picture**: example money or time figures for planning, not real sales or contracts.

Sources used: the `neuroasic-forge` entries in `docs/atlas_data/*.json`, the memo `docs/memos/neuroasic-forge.html` and the
deck `docs/decks/neuroasic-forge.html`. Anything not in those sources is marked **not known yet**. The product design and
screens in parts 3 and 4 are our proposal; they describe what we would build, not something that exists.

## 1. What it is, in one line

A ready-made, pre-checked chip design that listens to faint brain signals, which brain-implant makers could license
instead of designing their own.

## 2. Who it is for, and the problem

**Who buys it.** Small companies that build brain implants or deep brain stimulators (devices that send small electric
pulses into the brain). The data names "brain-device and nerve-stimulation hardware start-ups" as the target buyer.

**Who uses it day to day.**

- The buyer's chip and circuit engineers, who fit our chip into their implant.
- The buyer's quality lead (short for quality and regulatory lead), who must show safety evidence to the US regulator
  (FDA). We use "quality lead" on every screen and button.
- Chip factories and chip-packaging firms, who make and seal the chips.

**Who never sees it, but depends on it.** Patients and the doctors who implant and program the finished device. They see
only the customer's device. Hospitals and patients do not buy our chip; it is a part inside another company's implant.
If you have an implant, this plan is not about your device. Ask your clinic about it. The chip sets how much heat the implant makes, and heat is a hard limit inside the head.

**The problem.**

- A brain signal is measured in millionths of a volt. A stimulation pulse next to it is measured in thousandths of a volt or more.
- The chip must pick up the faint signal beside that pulse, on a tiny power budget, without warming the brain.
- Our planning notes estimate each implant team spends about two years and $5M to $10M or more on such a chip
  (**Teaching picture**). The same notes say such chips often run too hot or drain small implant batteries.
  These are our notes, not a survey of real teams.
- A custom chip run at a chip factory takes about 24 weeks per round (**Teaching picture**).

## 3. The product

**The chip design (the core).** A licensed chip design with four chip blocks (B to E in the page drawing, FIG. 1):

1. **Amplifier rows**: many identical circuits that make faint brain signals bigger. Our model sizes it for
   1,024 channels on the brain's surface, meaning 1,024 separate recording points, and 256 channels for deep
   implants (**Our calculation**).
2. **Digitizer**: turns each signal into numbers.
3. **Decoder** (not in the first version): would find patterns on the chip itself, so less data has to leave the head.
4. **Heat and leak watcher**: checks warming and stray electric current.

**The safety checks that would come with it.** Each design would ship with our heat and electric-leakage checks. The
heat limit is from ISO 14708-1 clause 17.1, a safety standard for active implants. It says the implant's outer surface
must stay within 2 °C of body temperature (**Public record**). Our heat model is set to a target of under 2.0 °C
surface warming (**Our calculation**). This is the most warming the design would allow, not how much it would warm. No chip exists
yet, so none has been measured against it. The model uses the Pennes bioheat equation, a standard formula for how
living tissue carries heat.

In short: we would check on a computer, and later on the bench, one thing. An implant using the chip must keep its
outer surface within 2.0 °C of body temperature.
None of this has been tested on a real chip.

**What a customer would get (our proposal):**

- the chip design files, or finished, screened chips;
- an evaluation board: a small test board with the chip, plugged into a laptop by cable;
- bench software for the laptop, to see each channel and run tests;
- a "fit check" web tool to estimate heat before any purchase;
- an evidence pack: test reports a customer can put in their own file for the US regulator (FDA).

**How it would be used.** An engineer would check fit online and test the evaluation board on the bench. Then the
engineer would design the chip into the implant and order screened chips for the customer's own tests.

**How it would make money (Teaching picture).** About $250,000 per customer program, for engineering work and the
licence. Then $45 to $120 per packaged medical-grade chip.

**How it would reach buyers (Teaching picture).** Direct sales to funded implant teams; through chip factories and
chip-packaging firms; and through medical-device start-up programmes.

**Shared chip across our ideas (Teaching picture).** Our planning notes say one shared chip could serve seven of our
implant ideas. That would save six separate chip designs. No one has checked this yet.

## 4. Product UX (our proposal)

No screen in this section exists. It is our design proposal for what we would build. Nothing here has been tried with
real users yet; part 4k lists what we would test first and how.

### 4a. Who uses what

| Person | Where they meet the product | How often |
|---|---|---|
| Buyer: the implant firm's founder or head of engineering | A shared fit check result and a one-page summary | Once or twice, when choosing a chip |
| Customer chip engineer | Fit check (web), bench app (laptop), design kit, chip orders | Daily for weeks of bench work, then at each chip order |
| Customer quality lead (quality and regulatory lead) | Evidence list and change notices (web) | Weekly while building their file for the US regulator (FDA) |
| Chip factory and packaging firm | Batch sheet and screening upload (web, often a shared tablet) | At each batch |
| Our own operations staff | Turn a chip request into a factory batch sheet | At each order |
| Patient and doctor | Never our screens; only the customer's device | Not applicable |

### 4b. Rules for every screen

- One main action per screen, shown as one primary button. Everything else is a plain link.
- States are shown in words and patterns, never colour alone. Missing data is hatched and says "not known yet".
- Every number carries its label: Our calculation, a bench result, or Teaching picture. A model figure never looks
  like a measured one.
- A test that was not run shows as "not run yet", never as zero or a blank.
- Units show both ways: the symbol for experts, then plain words, such as "4.1 ms (thousandths of a second)". An
  engineer can turn the plain words off in settings.
- Works with a keyboard alone and with a screen reader. Text is at least 14 pixels. Each technical term is explained
  beside it in plain words.
- Text contrast meets WCAG AA, the common web access standard: at least 4.5 to 1 for normal text and 3 to 1 for large
  text, icons and patterns. This holds in the dark theme too.

### 4c. The buyer: deciding whether to try it

0. **Fit check, open to anyone (web, no account).** Usually an engineer at the implant firm fills it in first (inputs in
   4d step 1). Action: "Share this result". This makes a read-only link that works for 30 days.
1. **Fit check result, opened from the shared link.** Shows our heat estimate for their implant as a range (4d step 1).
   It is set against the 2.0 °C surface warming target and marked Our calculation. Action: "Ask for an evaluation kit".
2. **One-page summary.** Shows what the kit holds, the example price (Teaching picture) and what is not known yet.
   Action: "Send to my engineer".
3. **Agreement.** A plain summary of the evaluation licence and confidentiality terms, with the full text one link away.
   Action: "Sign and request the kit". This needs a second press on "Confirm and sign" before anything is sent.

Why the fit check is open (our proposal for open question 9): the buyer's first step depends on a link someone can make
without an account. The result states our model's limits in plain words, so sign-up would hide nothing.

### 4d. The customer chip engineer

**First use (about one day, planned).**

1. **Fit check (web).** The fit check from step 0 is carried into the new account. Three inputs:
   - Channel count: a whole number from 16 to 1,024 (our model is sized for up to 1,024).
   - Power budget for the chip: a number in mW (milliwatts, thousandths of a watt), from 5 to 50 mW. This range is
     planned and not checked yet.
   - Where the implant sits: a picker, not free text. Choices: "On the brain's surface", "Deep inside the brain", "Under
     the scalp, outside the skull".
   Output: our heat estimate as a range of surface warming, such as "about 0.8 to 1.4 °C, Our calculation" (example
   numbers). The whole range is always shown, never cut off at 2.0 °C. If the range is wholly under 2.0 °C, it says
   "Under our 2.0 °C target". If part of the range is above 2.0 °C, that part is hatched. The screen then says "Part
   of this range is above our 2.0 °C target. Try fewer channels or a lower power budget". If the whole range is above,
   it says "Above our 2.0 °C target". Action: "Save this fit check".
2. **Unbox and connect (laptop app).** Numbered pictures: board, cable, test signal. Each connection gets a live tick
   and the word "connected". Action: "Start the bench test".
3. **First noise test.** A grid of all channels, each with its noise level in µV (millionths of a volt) and in words.
   Which µV levels match which words is not known yet; we would set the bands from the first measured chips.
   Action: "Run the noise test".

**Daily use (weeks of bench work).**

4. **Today's bench.** The last session's results, what changed, and the next test not yet run. Tests reopened by a
   change notice sit at the top with the words "Reopened by change notice 7". Action: "Continue where I stopped".
5. **Pulse test.** How fast the amplifier recovers after a stimulation pulse, in ms (thousandths of a second).
   Action: "Run the pulse test".
6. **Heat and leak report.** Bench results next to our model, each with its label. Action: "Export the report".
7. **Design kit.** Files to place the chip in their own design, with version notes. Action: "Download the kit".
8. **Chip orders.** Each batch: requested, made, screened, packed, shipped. Action: "Accept this batch". This needs a
   second press on "Confirm: accept batch 12" (example number). For 10 minutes after, a banner reads "Batch 12
   accepted" with an "Undo" button. After that, the reject link below still works. A plain link
   below reads "Reject this batch: tell us why". It opens a short form: a reason picker (wrong count, damaged
   packaging, failed our own test, other) and a note box. If no reason is chosen: "Please choose a reason before
   sending." New chips are asked for with the link "Request more chips".

### 4e. The customer quality lead

1. **Evidence list.** Every safety test their file needs for our chip, each with its status in words. Action: "Open the
   next missing item".
2. **Test record.** One test: method, result, who ran it, date, evidence label. Action: "Add to my file".
   "My file" is a list inside our tool of the records this quality lead has chosen. It can be exported as one PDF.
3. **Regulator access.** How to let the US regulator (FDA) read our confidential test file, called a master file.
   Action: "Request a letter of access".
4. **Change notices.** Any change to the chip design or factory, and what it affects. Action: "Confirm I have read
   this".

### 4f. The chip factory and packaging firm

**Getting started.** We create the factory's account when we sign the factory contract. The factory lead adds each
operator by name. On the shared tablet, an operator taps their name and enters a 4-digit code.

1. **New batches.** Batch sheets our operations staff made from customer requests, newest first. Action: "Open this
   batch".
2. **Batch sheet.** The order, the test steps and the sealing steps, in order. The operator scans the batch label to
   start. Action: "Start this batch".
3. **Test each chip before sealing.** One chip at a time, with pass or fail in words. If a chip fails, the screen says:
   "Chip 37 did not pass. Do not seal it. Put it in the tray marked FAILED, then scan the next chip." Action: "Send
   results". This needs a second tap on "Confirm: send results for batch 12" (example number).
4. **Returned batches.** A batch the customer rejected shows "Returned by customer" and their reason. Action: "Open
   return details".

### How work passes between people

- **Anyone to buyer.** "Share this result" on the open fit check sends a read-only link by email or chat.
- **Buyer to engineer.** The signed agreement creates the engineer's account. The engineer gets an email naming the
  buyer who invited them. The link works for 7 days.
- **Engineer to quality lead.** "Export the report" also offers the link "Send to my quality lead". The report arrives
  in their evidence list as a new row, with who ran it and when.
- **Quality lead to engineer.** A change notice that affects bench results reopens those tests on the engineer's
  "Today's bench" screen.
- **Engineer to factory.** "Request more chips" goes to our operations staff. They turn it into a batch sheet, which
  appears in the factory's "New batches" list and in an email to the factory lead.
- **Factory to engineer.** Sent results move the batch to "screened" on the engineer's "Chip orders" screen.
- **Engineer back to factory.** "Reject this batch" moves the batch to the factory's "Returned batches" list, with the
  reason. Our operations staff are told too.

### 4g. Patient and doctor (indirect)

They use the customer's device and software, not ours. **Not known yet:** whether our chip would send a self-check
status the customer's software could show. If it did, we would suggest plain words, such as "Chip warm: recording
paused", with a next step the customer's clinical team chooses, such as "Call your clinic if this shows again today".
These words are untested with patients. Testing them, and choosing the screen, would be the customer's job.

### 4h. When something goes wrong: exact words on screen

| Where | What the screen says | Safe fallback |
|---|---|---|
| Fit check | "Channel count must be a whole number from 16 to 1,024. You entered 2,048." | The entry stays, named and focused. No estimate is shown. |
| Fit check | "Power budget must be a number from 5 to 50 mW (milliwatts). You entered 80." (example number) | The entry stays, named and focused. No estimate is shown. The 5 to 50 mW range is planned and not checked yet. |
| Fit check | "Part of this range is above our 2.0 °C target. Try fewer channels or a lower power budget." | The whole range stays visible and hatched above 2.0 °C. It is never cut off or rounded down. |
| Fit check | "Outside what our model covers. We cannot estimate heat for these inputs." Shown for two mixes (our proposal, not checked): "Deep inside the brain" with more than 256 channels or more than 20 mW; "Under the scalp, outside the skull" with more than 30 mW. | The result is hatched, not shown as a number. A link offers "Ask for a check". It sends the inputs to us inside the tool, with no email or phone. The screen then says "Sent for a check. The reply will show on this saved fit check." We have no engineers yet, so reply time is not known yet. |
| Shared fit check link | "This shared fit check link has expired. Ask the person who shared it for a new link." | Links work for 30 days. No old result is shown. A button offers "Run my own fit check". |
| Agreement | "Not sent. Please fill in: company address." | All entries are kept. The missing field is named and focused. |
| Invitation, buyer's view | "Invitation sent to the engineer on 3 March. Not opened yet." (example date) | A link offers "Resend the invitation". |
| Invitation, engineer's view | "This invitation link has expired. We have told the person who invited you." | A button offers "Send me a new link". |
| Bench setup | "Board not found. Check the cable at the back of the board (picture 2)." | The app stays on setup. No test starts. |
| Any test | "Board disconnected during the noise test. Results up to channel 512 are saved. Reconnect to continue." (example channel) | The test pauses. On reconnect, a button offers "Continue from channel 513". The app keeps the laptop awake during a test. |
| Channel view | "No signal on channel 214. Likely causes: loose wire or a damaged channel." | The channel is hatched and left out of averages, never counted as zero. |
| Heat watcher, during any test | "Chip warming above the bench limit. Test stopped. Let the chip cool before you re-run." The bench limit is not known yet; it would be set once a real chip is measured. | The test stops by itself (our proposal for open question 8). Results so far are saved and marked "stopped early". A live chip reading shows it cooling. A button "Re-run this test" unlocks once the chip is back within 0.5 °C of its reading before the test (our proposal, not checked). |
| Heat watcher, no reading during a test | "No chip temperature reading. Test stopped. Check the board connection." | The test stops by itself. Results so far are saved and marked "stopped early". "Re-run this test" stays locked until a reading returns (our proposal, not checked). |
| Pulse test | "Recovery took 4.1 ms (thousandths of a second). Our model expected under 2 ms." (example numbers) | The result is kept and flagged in words, not hidden. |
| Report export | "Report not sent. We could not reach your quality lead. The report is saved here." | A link offers "Download the report" so it can be sent another way. |
| Design kit | "This file is version 1.2. Version 1.3 replaces it. Download 1.3." | The old file stays available, clearly marked "replaced". |
| Chip orders, change notice | "Change notice 7 affects batch 12, which is already ordered. Choose: keep the batch as ordered, or move it to the new design." | The batch is on hold until the engineer chooses. Nothing ships in the meantime. |
| Evidence list | "Not run yet." | A hatched row. Never a tick, never zero. |
| Test record | "This record changed on 3 March. See what changed." (example date) | The old version stays readable beside the new one. |
| Regulator access | "Our master file is not ready yet. Still to add: long-life tests." | No letter is offered until the file is ready. |
| Factory, chip test | "Chip 37 did not pass. Do not seal it. Put it in the tray marked FAILED, then scan the next chip." | The failed chip is logged and cannot be added to the sealed count. |
| Factory, sign-in | "That code does not match. Try again, or ask your factory lead to reset it." | After 5 wrong tries, that name locks for 5 minutes. Other operators can still sign in. |
| Factory, sign-in | "Forgot your code? We have told your factory lead. They can set a new one from their own login." (shown after tapping "I forgot my code") | The operator waits for the lead. No shared or default code is ever offered. |
| Factory, batch label | "Label not read. Hold it flat and still, about a hand's width from the camera." | After 3 tries, a link offers "Type the batch number instead". The number is checked against the batch list before the batch opens. |
| Factory, wrong batch | "Chip 41 belongs to batch 9, not batch 12. Put it back in its own tray." (example numbers) | The chip is not added and no test starts. The next scan carries on as normal. |
| Factory, upload | "Not sent yet. Results are saved on this tablet and will retry." | Results stay on the device until the upload works. |

### 4i. Accessibility for the real users

- **Engineers at the bench, often with gloves on.** Every bench button is at least 44 by 44 pixels. Single-key
  shortcuts on the normal keyboard, such as N for the noise test, work with gloves. The space bar presses the main
  button only for safe, repeatable steps, such as starting a test or "Continue where I stopped". "Accept this batch",
  "Send results", "Send to my quality lead" and "Sign and request the kit" are kept off the space bar. Each needs a
  second press on a confirm button. An accepted batch can be undone for 10 minutes (4d step 8). A plain USB foot
  pedal set to act as the space bar would also work; it is not required.
- **Screen reader users.** Results can be read aloud, one channel or one test at a time.
- **Colour-blind engineers.** Red-green colour blindness is common in men. Channel states use words and patterns,
  never red against green.
- **Long, late bench sessions.** A dark theme for dim labs: dark brown background, cream text, same contrast rules as
  4b. The app always shows what test is running and how long is left, so a tired person does not guess.
- **Factory staff on shared tablets, often on shifts.** Touch targets at least 56 by 56 pixels, with 8 pixels between
  them. Confirm buttons appear in a different place from the button that opened them, so a slip cannot press both. No typing for the common path; the batch label is scanned. Short, plain words, one step per screen.
- **Quality leads reading dense records.** One test per screen, plain headings, and a printable view of every record.

### 4j. Left out of the first version, and why

- **Phone app.** Bench work happens at a laptop next to the board. A phone adds work with no clear user.
- **Live sharing of raw brain-signal data.** The files are large and fall under privacy rules. Exported reports are
  enough for a first version.
- **Automatic upload to the regulator.** The regulator reads our master file through a letter of access, not through
  our software.
- **Any screen for patients or doctors.** They never touch our product. The customer owns those screens.
- **On-chip decoder and its settings screen.** The decoder is not in the first version of the chip, so it needs no
  screen yet (our proposal for open question 5).
- **Other languages.** English only at first; the first buyers we plan to approach work in English. Factory and
  packaging staff may not; see 4k.

### 4k. Untested UX assumptions, and the cheapest test for each

| Assumption (not tested) | Cheapest test |
|---|---|
| A founder would ask for a kit and sign after one page and a fit check link. | Send a paper one-pager and a mock fit check link to 5 implant founders; ask what else they would need before signing. |
| Engineers will trust a heat estimate that shows a range, not one number. | Show a paper fit check result to 5 implant engineers; ask what they would do next. |
| The fit check needs only three inputs, in the ranges above. | Ask 5 engineers to fill it in from their last project; note what they reach for that is missing. |
| Bench setup takes under one hour with pictures alone. | Give 3 engineers a mock board and printed setup steps; time them without help. |
| Engineers will notice tests reopened by a change notice on "Today's bench". | Show 5 engineers a clickable mock-up with one reopened test; see if they find it within a minute. |
| Quality leads want one evidence list per chip, not per test type. | Card-sort test with 3 quality leads using paper cards of 20 tests. |
| "Send to my quality lead" matches how teams really hand over reports. | Ask 5 teams how their last bench report reached their quality lead. |
| Factory staff prefer scanning to typing batch numbers. | Watch 2 factory staff log a batch on paper, then on a clickable mock-up. |
| Factory tablet screens in plain English are clear to operators who may not speak English as a first language. | Show the 4f screens to 2 factory operators; ask each to say every step back in their own words. |
| Our error words are clear without help. | Read the error table to 5 engineers; ask each to say what they would do. |
| The suggested patient status words, such as "Chip warm: recording paused", are clear and calm. | Read the suggested status words to 5 implant patients or carers; ask what each would do next. |

## 5. First version scope

**In:**

- the amplifier rows, digitizer and heat watcher as one chip design;
- our computer model of heat and noise;
- a one-time test chip run at a chip factory;
- an evaluation board and bench software;
- the fit check web tool;
- a first evidence pack with bench tests.

**Out (for later):**

- the on-chip decoder in finished form;
- wireless power and data;
- the implant case, sealing and electrodes (the customer's job);
- any test in animals or people;
- a full confidential file for the US regulator (FDA).

## 6. Path to approval, in plain words

- In our reading, the chip would count as a part, not a medical device on its own. Patients never buy it. Not
  checked with the FDA or a lawyer.
- The US regulator (FDA) reviews the customer's finished implant, not our chip alone.
- Our data names the 510(k) route (review against a device already on sale). We have not checked whether that fits.
  Many brain implants need PMA (premarket approval), the full route for high-risk implants. **Not known yet:** which
  route each customer takes.
- We would keep a confidential file of our test results, called a master file. A customer's application could point to
  it, so the regulator reads it without the customer seeing our design secrets.

**Evidence it needs:**

- bench tests: noise, pulse recovery, power use, electric leakage;
- heat tests on a model of tissue, checked against our heat model;
- tests for long life inside a sealed case;
- factory screening records and change control (written rules for changing the design);
- the customer's own animal and human tests, which we would support but not run.

None of this evidence exists yet.

## 7. Known vs not known yet

**Known:**

- A 2019 paper by Benabid and others reports a paralysed patient moving an exoskeleton over about two years
  (**Public record**, The Lancet Neurology, doi:10.1016/S1474-4422(19)30321-7). The patient had two 64-channel
  wireless implants resting on the brain's tough outer covering, not inside the brain. It was an
  early study, not an approved product. We read it as a sign of need for low-power chips; that reading is ours.
- Nearest real chip company: MintNeuro, a UK firm spun out of Imperial College London in 2022. It designs chips that
  record from and stimulate nerves (**Public record**). We have no link with MintNeuro. Neuralink and Paradromics are being tested in people and are
  not allowed for sale by the US regulator (FDA) (**Public record**).
- ISO 14708-1 clause 17.1 limits warming at an active implant's outer surface to 2 °C (**Public record**).
- Our choice to design to that limit, with a heat model target of under 2.0 °C (**Our calculation**). This is the
  most warming the design would allow, not a measured result.
- Our own patent scan scores room to design around at 72 out of 100 (**Our calculation**). Its highest crowding
  score, across the two patent areas scanned, is 68 out of 100 (**Our calculation**). These are our scores, not a
  lawyer's opinion. On the page this reads "our own reading, not checked by a lawyer", and the side panel defines
  **Our calculation** as our own computer model or scoring, never measured in a person and never checked by a lawyer.

**Not known yet:**

- whether a real chip meets our model's noise, power and heat numbers;
- the chip's size, exact power use and cost to make;
- whether any implant team would license it;
- which regulator route each customer would take;
- whether the shared chip could fit the different needs of our seven implant ideas;
- the team, and who would own the chip design rights.

## 8. Top risks, and how we would test each cheaply first

| Risk | Cheapest first test |
|---|---|
| The chip runs hotter or noisier than our model says. | Compare our model with published chip results first; then a small shared test chip run. |
| Implant teams prefer to design their own chip to keep control. | Interview ten implant teams about their last chip project before writing more designs. |
| Long design-in time: income waits until customers' devices reach late tests in people. | Ask interviewed teams when they freeze their chip choice; plan cash around the slowest answer. |
| Patent conflict with existing chip designs. | A paid search by a patent lawyer on the amplifier and digitizer designs we pick. |
| Factory delay: about 24 weeks per chip run (**Teaching picture**). | Book a shared test run early; design the first chip to need only one run. |
| One shared chip cannot fit seven different implants. | List each idea's channel count, power and size needs on one page before design starts. |

## 9. Milestones, 0 to 18 months (plans, not promises)

None started yet. Example first income: a $250,000 program fee (example price, not live) in months 12 to 18 (**Teaching picture**), only if a customer signs.

| When | Plan |
|---|---|
| Months 0 to 3 | Interview implant teams. Check our heat and noise model against published chips. Choose the first chip's scope. |
| Months 3 to 6 | Finish the first design. Build the fit check tool. Book a shared test chip run. |
| Months 6 to 12 | Chips back from the factory, about 24 weeks after booking (**Teaching picture**). Bench tests on the evaluation board. |
| Months 12 to 18 | First evidence pack. Offer evaluation kits to interested teams. First income in this window would be a $250,000 program fee (example price, not live; **Teaching picture**). This depends on a signed customer, which we do not have. |

Example budget to first income: about $6.0M (**Teaching picture**).

## 10. Open questions for the owner

1. The data gives two problem costs: "$10M+" in one file and "$5M+" in another. Which should we use?
2. The deck's outlook mentions hospital sales and billing codes. That does not fit a chip sold to device makers. Should
   the deck be corrected? Until it is, the page does not link to the deck.
3. Is the 510(k) route in the data meant for our chip, or for a typical customer device?
4. Do we sell design files, finished chips, or both, in the first version?
5. Should the first chip include the on-chip decoder, or leave it for a second chip? Our proposal: leave it out of the first version (4j).
6. Who would own the chip design rights if a customer pays for engineering work?
7. The data names large device makers as possible future buyers of this idea. Do we want to show that on public pages?
8. Should the bench app stop a test by itself when the chip warms past the bench limit, or only warn the engineer? Our proposal: stop by itself (4h).
9. Should the fit check be open to anyone, or only after a short sign-up, given it shows our model's limits? Our proposal: open, no sign-up (4c).

## 11. How the public page tells this plan

The page `docs/startups/neuroasic-forge.html` follows the identity brief in `IDENTITY.md` (mark, voice, story). Its
sections, in order:

1. What it is: the hard listening chip, designed once, for small implant makers to license. It ends with one plain
   next step: interviews with implant teams in months 0 to 3; no evaluation kit exists yet (test kits planned for
   months 12 to 18). It also says what a firm would license: the chip design, a test board and screened chips
   (example price, not live: about $250,000 per program, then $45 to $120 per chip).
2. The problem: one hard listening chip, built again by many teams (part 2). It opens with the line "Most small
   implant teams, in our reading, build this chip themselves." A note says the reading is from our planning notes,
   not a survey, and that firms such as MintNeuro already design such chips. Then a set-off quote marked as our
   example, not a real quote.
3. One chip, many implants: the parts we would design once (part 3, with the signature drawing and three counts).
   The warming count reads "The design limit: the implant's surface may warm by no more than 2.0 °C. Set by an
   implant safety standard. Not measured; no chip exists." It carries Public record, because the limit is from
   ISO 14708-1 clause 17.1. The third count is the power budget, "5 to 50 mW", the range the fit map takes
   (planned, not checked; Our calculation). The 24-week factory round stays in the plan only (section 9).
4. Fit map: a working preview of the fit check in 4d step 1. It shows only the "Outside what our model covers" rule
   from 4h (deep: above 256 channels or 20 mW; under the scalp: above 30 mW; our proposal, not checked). It shows no
   heat number, because no chip exists and nothing has been measured. Only the picked square carries a word ("in" or
   "out" in the disc); hatching marks the squares outside, and an ink line is drawn on the map at the edge of the
   model for the chosen site (for Deep: after 256 channels and after 20 mW).
5. From a web check to screened chips on the bench (how it would be used, with the example price, not live). Step 1
   says the free web tool would give our model's heat estimate as a range, and that the model is not yet checked
   against a real chip.
6. What the engineer, buyer, quality lead and factory would see (part 4). Two folds only: the engineer's first day,
   then one fold of four more screens numbered 4 to 7: the pulse test, a hot test that stops itself, "Accept this
   batch", and "Chip 37 did not pass. Do not seal it." The other screens, hand-offs, error words and access needs
   stay in this plan (4c to 4h). The "not tested yet" screen questions moved to part 7 on the page, and the screens
   left out of the first version moved to the first chip run.
7. Studies and firms on public record, and our own gaps (part 7).
8. Four decisions about the chip we have not made (part 10).
9. The first chip run: what goes in, what waits (part 5).
10. How a chip part reaches the US regulator (FDA) (part 6).
11. Five ways the chip business could fail (part 8).
12. Eighteen months from paper to first bench reports (part 9).

The signature drawing now shows one chip beside two dashed outlines of different implants other firms might build.
Neither implant exists, and neither is a part we make.
