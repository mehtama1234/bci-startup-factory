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
- The buyer's quality and regulatory lead, who must show safety evidence to the US regulator (FDA).
- Chip factories and chip-packaging firms, who make and seal the chips.

**Who never sees it, but depends on it.** Patients and the doctors who implant and program the finished device. They see
only the customer's device. The chip sets how much heat the implant makes, and heat is a hard limit inside the head.

**The problem.**

- A brain signal is measured in millionths of a volt. A stimulation pulse next to it is measured in thousandths of a volt.
- The chip must pick up the faint signal beside that pulse, on a tiny power budget, without warming the brain.
- Our planning notes estimate each implant team spends $5M to $10M or more, and about two years, on such a chip
  (**Teaching picture**). The same notes say such chips often run too hot or drain small implant batteries.
  These are our notes, not a survey of real teams.
- A custom chip run at a chip factory takes about 24 weeks per round (**Teaching picture**).

## 3. The product

**The chip design (the core).** A licensed chip design with four parts:

1. **Amplifier rows**: many identical circuits that make faint brain signals bigger. Our model sizes it for
   1,024 channels, meaning 1,024 separate recording points (**Our calculation**).
2. **Digitizer**: turns each signal into numbers.
3. **Decoder**: finds patterns on the chip itself, so less data has to leave the head.
4. **Heat and leak watcher**: checks warming and stray electric current.

**The safety checks that would come with it.** Each design would ship with our heat and electric-leakage checks. They
would follow ISO 14708-3, an international safety standard for active implants. Our heat model is set to keep brain
tissue warming under 2.0 °C (**Our calculation**). No chip has been measured against it. It uses the Pennes bioheat equation, a standard formula for how living
tissue carries heat.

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

Rules for every screen:

- One main action per screen, as one primary button.
- States are shown in words and patterns, never colour alone. Missing data is hatched and says "not known yet".
- Works with a keyboard alone and with a screen reader. Text is at least 14 pixels. Plain words, with each
  technical term explained beside it.

### 4a. Customer chip engineer

| Step | Screen | What it shows | The one action | When something goes wrong |
|---|---|---|---|---|
| 1 | Fit check (web) | Inputs: channel count, power budget, where the implant sits. Output: our heat estimate against the 2.0 °C line, with its range. | "Ask for an evaluation kit" | If an input is outside our model's range, the result is hatched and says "outside what our model covers". |
| 2 | Agreement | A plain summary of the evaluation licence and confidentiality terms. | "Sign and request the kit" | If signing fails, the form keeps entries and names the missing field. |
| 3 | Bench setup (laptop app) | Step-by-step pictures: plug in the board, the cable, the test signal. A live check of each connection. | "Start the bench test" | If the board is not found, the screen says which cable to check, with a picture. |
| 4 | Channel view | A grid of all channels, each with its noise level in words and numbers. | "Run the noise test" | A dead channel is hatched and says "no signal on channel N" with likely causes. |
| 5 | Pulse test | How fast the amplifier recovers after a stimulation pulse. | "Run the pulse test" | If recovery is too slow, it says so in words, with the measured time. |
| 6 | Heat and leak report | Bench results next to our model, each with its label. | "Export the report" | Tests not run are listed as hatched rows, never as zero. |
| 7 | Design kit | Files to place the chip in the customer's own design, with version notes. | "Download the kit" | If a file is out of date, the screen says which version to use. |
| 8 | Chip orders | Each batch: made, screened, packed, shipped. | "Accept this batch" | A failed screen shows which chips failed and why, in words. |

### 4b. Customer quality and regulatory lead

| Step | Screen | What it shows | The one action | When something goes wrong |
|---|---|---|---|---|
| 1 | Evidence list | Every safety test the customer's file needs for our chip, with its status in words. | "Open the next missing item" | Missing tests are hatched rows saying "not run yet". |
| 2 | Test record | One test: method, result, who ran it, date, evidence label. | "Add to my file" | If a record changed since it was added, a notice says what changed. |
| 3 | Regulator access | How to let the US regulator (FDA) read our confidential test file, called a master file. | "Request a letter of access" | If our file is not yet ready, it says so plainly, with what is left. |
| 4 | Change notices | Any change to the chip design or factory, and what it affects. | "Confirm I have read this" | Unread notices stay at the top until confirmed. |

### 4c. Chip factory and packaging firm

| Step | Screen | What it shows | The one action | When something goes wrong |
|---|---|---|---|---|
| 1 | Batch sheet | The order, the screening steps and the sealing steps. | "Start this batch" | A missing step blocks the next one and names it. |
| 2 | Screening results | Which chips passed the known-good-chip screen (each chip tested before sealing). | "Send results" | A failed upload keeps results on the device and retries. |

### 4d. Patient and doctor (indirect)

They use the customer's device and software, not ours. **Not known yet:** whether our chip would send a self-check status
the customer's software could show to a doctor. If it did, it should be plain words, such as "chip warm: recording paused".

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

- The chip is a part, not a medical device on its own. Patients never buy it.
- The US regulator (FDA) reviews the customer's finished implant, not our chip alone.
- The data lists the nearest route as a 510(k) path, which is a review against a device already allowed for sale. Many
  brain implants instead need the full approval route for high-risk implants. **Not known yet:** which route each
  customer takes.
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

- A 2019 paper reports a paralysed patient moving an exoskeleton for over two years (**Public record**, The Lancet
  Neurology). The patient had two 64-channel wireless implants resting on the brain's outer covering. It was an
  early study, not an approved product. We read it as a sign of need for low-power chips; that reading is ours.
- A 2018 paper shows a compact pattern finder for brain signals with only a few thousand settings (**Public record**,
  Journal of Neural Engineering).
- Nearest real chip company: MintNeuro, a UK firm spun out of Imperial College London in 2022. It designs chips that
  record from and stimulate nerves (**Public record**). We have no link with MintNeuro. Neuralink and Paradromics are being tested in people and are
  not allowed for sale by the US regulator (FDA) (**Public record**).
- Our heat model target: under 2.0 °C of warming (**Our calculation**).
- Our own patent scan scores room to design around at 72 out of 100 (**Our calculation**). Its highest crowding
  score, across the two patent areas scanned, is 68 out of 100 (**Our calculation**). These are our scores, not a
  lawyer's opinion.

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

| When | Plan |
|---|---|
| Months 0 to 3 | Interview implant teams. Check our heat and noise model against published chips. Choose the first chip's scope. |
| Months 3 to 6 | Finish the first design. Build the fit check tool. Book a shared test chip run. |
| Months 6 to 12 | Chips back from the factory, about 24 weeks after booking (**Teaching picture**). Bench tests on the evaluation board. |
| Months 12 to 18 | First evidence pack. Offer evaluation kits to interested teams. The data's example puts first income near month 12 (**Teaching picture**); this depends on a signed customer, which we do not have. |

Example budget to first income: about $6.0M (**Teaching picture**).

## 10. Open questions for the owner

1. The data gives two problem costs: "$10M+" in one file and "$5M+" in another. Which should we use?
2. The deck's outlook mentions hospital sales and billing codes. That does not fit a chip sold to device makers. Should
   the deck be corrected?
3. Is the 510(k) route in the data meant for our chip, or for a typical customer device?
4. Do we sell design files, finished chips, or both, in the first version?
5. Should the first chip include the on-chip decoder, or leave it for a second chip?
6. Who would own the chip design rights if a customer pays for engineering work?
7. The data names large device makers as possible future buyers of this idea. Do we want to show that on public pages?
