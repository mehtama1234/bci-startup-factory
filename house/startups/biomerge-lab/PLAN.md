# BioMerge Lab — end-to-end plan

BioMerge Lab is one of our 15 studio ideas. The name is a working name we made up. It is a plan on paper and in
computer models. It has not been tested in people. No regulator has allowed it for sale. It has no revenue, no
customers, no sales and no signed partners. Every figure below carries one evidence label:

- **Public record** — from a public source.
- **Our calculation** — our own engineering model, never measured in a person.
- **Teaching picture** — an example figure for teaching, not real money.

## 1. One line

A living patch of engineered cells, laid on the brain surface, meant to grow a gentle link to brain tissue. A small
reader on the scalp would read its signal by sound.

## 2. Who it is for, and the problem

The problem (Our calculation: it comes from our own idea file, quoted in `docs/atlas_data/startups.json`; that file is
our own model and cites no public source for it): stiff metal electrodes placed inside the brain trigger scar tissue. Scar builds within months. The
recorded brain signal gets weaker as it builds. That can mean repeat surgery to replace a device.

Who it is for, as named in our data (Teaching picture, because these are planned buyers, not customers):

- **Patients.** People who would need a long-lasting brain link, where a repeat operation is a real cost to them. Which
  illness comes first is not known yet.
- **Clinicians.** Neurosurgeons and regenerative medicine centres. Regenerative medicine means growing or replacing
  living tissue.
- **Buyers.** Our data names regenerative medicine centres and drug company research partners as the target buyers.
  Hospitals are not the first buyer, because hospital billing is years away.

Gap: we have no interviews with patients, surgeons or buyers on file. That is not known yet.

## 3. The product

Three parts. All are designs, not built hardware.

1. **The living patch.** Engineered cells or engineered proteins on a soft carrier, placed on the brain surface rather
   than pushed into tissue. The hope is that softness means less scar than a stiff needle. That has not been shown.
2. **The sound reader.** A small reader that sits on the scalp and sends sound through the skull to read the patch.
   Our data names gas-vesicle proteins, which are tiny gas pockets inside cells that show up in sound pictures, and
   acoustic coupling models. Acoustic coupling means how well sound crosses from the reader into the head.
3. **The software.** Three record books, which our data calls the core of the idea: a check that no engineered gene
   sequence is a safety hazard, a check that the proteins stay stable, and clean-room sterilisation records. All three
   go into one filing folder a regulator can audit.

**How it is used (planned).** A surgeon places the patch in an operation. The patient wears or holds the sound reader
over the site for a reading session. The software records every batch, every check and every session. Nothing here has
been tried in a person.

## 4. Product UX

This is our design proposal. No screen is built, and no one has tried these steps. One decision per screen. Each
screen has one main button. Where a second button exists, the tables name it. Words in quotation marks are the exact
words we plan to put on screen. This section is the single source for those words; the page copies them exactly.

**Who touches the product, in order.** The first version is used only in the laboratory. The theatre and patient steps
are planned for much later, and no person receives a patch in the first version.

| Order | Person | What they hand on | To whom |
|---|---|---|---|
| 1 | Laboratory scientist | A batch record with every check done, asking for release | Quality reviewer |
| 2 | Quality reviewer (a second person) | A release card for one batch, or a hold with the reason | Theatre team, or back to the scientist |
| 3 | Theatre team (surgeon and circulating nurse) | A placement record and a scalp map showing where the reader goes | Reading technician |
| 4 | Reading technician | A session summary in plain words, and the next date | Patient or carer |
| 5 | Centre lead or research sponsor | One filing folder per batch | Inspector or regulator |

The circulating nurse is the theatre nurse who is not scrubbed in, so they can touch screens. In the first version,
steps 3 and 4 happen only in animal studies, with a research surgeon and a laboratory technician.

### Signing in, signing and roles (all staff)

- **Sign in.** Staff scan their own staff badge on the shared bench tablet. A badge scan works through gloves.
- **Sign for a step.** "Sign the run off", "Release" and "Save the record" each need a badge scan plus a four-digit
  PIN. The PIN keypad has large keys for gloved hands. The record stores who signed and when.
- **Roles.** The lab lead gives each badge a role at first use: scientist, reviewer, theatre nurse, technician or
  sponsor. A scientist's badge never shows the reviewer screens. Anyone with both roles still cannot release a batch
  they worked on.
- **Signed out.** After ten minutes with no use, the tablet signs out. Work in progress is saved as a draft, never
  signed.

### Laboratory scientist (the first real user, years before any patient)

**First use.** A reviewer creates the lab, picks the hazard list version and sets the stability limits. The scientist
signs in with a badge, sees an empty "Today" list, and imports a first batch from a spreadsheet. A one-screen tour
names the seven screens below. Nothing else is taught.

**Daily use.** The scientist opens "Today". It lists only batches with a step due, oldest first. Each line says what is
due in words, for example "Stability reading due".

| # | Screen | What it shows | Main button (second button) |
|---|---|---|---|
| 1 | Today | Batches with a step due, and any held batch at the top | "Open" on a batch |
| 2 | Batch intake | The cell or protein batch, its source, its date, scanned from its label | "Start the batch record" ("Type the code" if the scan fails) |
| 3 | Sequence safety check | Each engineered gene sequence, and the hazard list version it is checked against | "Send for checking" |
| 4 | Check result | "Passed", "Held for review" or "Check did not run", each with the reason | One button, set by the result: "Passed" shows "Accept"; "Held for review" shows only "Send to a reviewer"; "Check did not run" shows only "Try again" |
| 5 | Protein stability | The readings over time as a chart, with the same numbers written in a table | "Record today's reading" |
| 6 | Clean-room record | Sterilisation run, operator role, equipment, outcome | "Sign the run off" (badge and PIN) |
| 7 | Ask for release | Every check for this batch, with gaps drawn as gaps | "Send to a reviewer" |

A scientist can never accept a held result. Only a reviewer can clear it.

**Handover.** The scientist cannot release their own batch. Asking for release sends the batch to a second person. If
the reviewer holds it, the batch comes back to the top of "Today" with the reason (see "What the person sees when
something goes wrong").

### Quality reviewer (the second signer)

**How a reviewer learns a batch is waiting.** The shared tablet's home screen shows a count, for example "3 batches
waiting for review". Reviewers also get one email a day, at 8 in the morning, listing what waits. There are no text
messages.

| # | Screen | What it shows | Main button (second button) |
|---|---|---|---|
| 1 | Waiting for review | Batches asking for release, oldest first | "Open" on a batch |
| 2 | Gaps and flags first | Only what is missing, flagged or out of range, before anything that passed | "Clear" on each item ("Hold the batch") |
| 3 | Release decision | One line: "Release batch BM-0412?" with the name of who asked | "Release" (badge and PIN) ("Hold, with a reason") |

**Handover.** A released batch gets a release card with a scannable code. That card travels with the batch. A held
batch goes back to the scientist with the reason in words.

### Theatre team (much later; first in animal studies)

The surgeon is sterile and does not touch the screen. The circulating nurse drives it. Capital letters are at least
2 centimetres tall, so a person can read them from two metres. Our working choice is a screen of about 60 centimetres
across, on a wheeled cart at the foot of the table. The nurse drives it by scan and touch. The nurse paper test below
checks this choice.

| # | Step | What it shows | Main button |
|---|---|---|---|
| 1 | Scan the batch | "Cleared for use" or "Stop. Do not open", in one line | Scan the release card |
| 2 | Placement guide | Where the patch goes, and the matching reader spot on a scalp map | "Mark the spot" |
| 3 | Placement record | Patch code, site, time, who placed it | "Save the record" (badge and PIN) |
| 4 | Handover sheet | The scalp map and patch code, ready to print or send | "Send to the reading team" |

**Reviewer on duty.** The lab keeps a reviewer rota with a name and phone number for every hour of a planned
operation. A placement cannot be booked for a time with no reviewer on the rota.

### Reading technician and patient or carer (much later)

Reading sessions are planned in a clinic, run by a trained technician. The patient does not need to use their hands or
their voice.

| # | Step | Who acts | What it shows | Main button |
|---|---|---|---|---|
| 1 | Plain explainer, before consent | Patient or carer | What the patch is, what is unknown, what could go wrong. In print, on screen, read aloud, with captions | "Ask a question" |
| 2 | Check-in | Technician | The patient's name, patch code and scalp map, after a wristband scan | Scan the wristband |
| 3 | Place the reader | Technician | A guide that says "closer" or "found" as the reader moves | "Start the reading" |
| 4 | Reading | Technician, with the patient able to stop it | "Reading", with time left, or "No reading". A patient line: "Say stop, or close your eyes for three seconds, and we stop." | "Stop" |
| 5 | Session done | Patient or carer | "Reading saved. Your next visit is 14 May." No brain signal is shown | "Finish" |

**The explainer's first words.** "This patch is an experiment. We do not know yet if it is safe or if it works."

**Questions.** "Ask a question" records the question in the patient's words. The study doctor answers in writing
within two working days. The answer comes on paper, large type, with an audio copy, and by email if the patient wants.
It can go to the carer. The technician reads it aloud at the next visit.

**How a patient stops a reading.** The patient can say "stop", close their eyes for three seconds, or have their carer
say stop. The technician watches the patient, not the screen, and presses "Stop" at once. The explainer says this in
the same words.

**Handover.** The patient or carer gets a printed summary in large type, with an audio version. A copy on their phone
is optional. The patient can name a carer to receive it. The technician's notes go to the care team, not to the patient
screen. The printed summary ends with these words:

"Call the clinic any time, day or night, if you have any of these. A fever, a bad headache, fluid from the wound, a
fit or new weakness. The number is at the top of this sheet. In an emergency, call [emergency number]."

### Centre lead or research sponsor (the planned buyer)

| # | Screen | What it shows | Main button |
|---|---|---|---|
| 1 | Example folder | One worked folder, marked Teaching picture, with its gaps shown | "Open" on a section |
| 2 | Site record | Batches held, batches released, checks outstanding | "Open" on a batch |
| 3 | Audit export | One folder per batch, as a plain document and a spreadsheet that open without our software | "Export" |

### What the person sees when something goes wrong

Every failure stops forward movement. Nothing is ever shown as passed, zero or normal when we do not know.

| | What went wrong | Exact words on screen | Safe fallback |
|---|---|---|---|
| A | A check did not run | "Check did not run. The hazard list could not be reached. Nothing has been passed." | Batch stays on hold. Button: "Try again" |
| B | A sequence is flagged | "Held for review. Sequence 3 matches an entry on the hazard list." | A second person must clear it. The hold shows wherever the batch appears |
| C | The hazard list is out of date | "Checks paused. The hazard list is older than your lab's limit." | No new checks run until a reviewer updates the list |
| D | Stability out of range | "Held. Protein stability fell below your limit on 12 March." | Record a repeat reading, or close the batch |
| E | Clean-room record missing | "Cannot release. There is no clean-room record for this batch." | Release button stays off. The folder shows the hole |
| F | Wrong batch scanned in theatre | "Stop. Do not open. This batch is not cleared for use. Call the reviewer on duty: [name], [phone number]." | Placement record is locked. The screen shows the name and number from the rota. If no reviewer answers, the batch is not used. The team waits or uses another cleared batch. There is no override |
| G | The reader cannot find the patch | "No reading. Move the reader along the marked spot." After three tries: "Stop. Tell the care team." | No signal is drawn. The session is saved as "No reading", never guessed. The patient sees the words in row L |
| H | The software is offline | "Saved on this device only. It will send when the connection is back." | The batch cannot be released until the record has sent |
| I | The batch label will not scan | "Label not read. Scan again, or type the batch code." | Typing is allowed. The code is typed twice and must match. The record marks it "Typed, not scanned" |
| J | Spreadsheet import has errors, at first use | "3 rows could not be imported. Nothing from those rows was saved." | Good rows are imported. Each bad row is listed with its reason in words. Fix and import only those rows |
| K | Sign-in fails, or the tablet times out | "Badge not recognised. Scan again, or ask your lab lead to add you." After ten minutes with no use: "Signed out. Your work is saved as a draft." | Nothing is signed without a badge and PIN. Drafts wait on "Today" |
| L | A reading fails or is stopped (patient screen) | "We could not get a reading today. This does not mean anything is wrong. Your next visit is 14 May." | Shown on "Session done" instead of "Reading saved". The technician explains it in person |
| M | A reviewer holds a batch | On the scientist's "Today", at the top: "Held by the reviewer: clean-room run 2 is not signed. Fix this, then send it back." | After the fix, the main button is "Send back to the reviewer" |
| N | The release card is lost or will not scan in theatre | "Card not read. Type the batch code from the label." If the code cannot be confirmed: "Stop. Do not open. We cannot confirm this batch." | A typed code gets the same cleared check. With no confirmation, the batch is not opened. The reviewer can print a new card |
| O | Wrong person at reading check-in | "Not a match. This wristband is not for patch BM-0412. Do not start." | The reading stays locked. The technician checks name and date of birth with the care team |
| P | The patient asks to stop mid-reading | Patient screen: "We have stopped. Thank you. Stopping is always fine." | The session is saved as "Stopped at the patient's request". Nothing is guessed from the part read |
| Q | The audit export fails | "Export did not finish. Nothing was saved. Try again." | No half-made folder is kept. The folder can still be read on screen |

The dates, names, numbers and batch code above are made-up examples (Teaching picture).

### Accessibility for the real users

- **Scientists in clean-room gloves.** Large targets, at least 44 pixels across. Routine steps work by scanning labels
  and badges, not typing. A shared bench tablet, not a personal phone. The PIN keypad has large keys.
- **The theatre team.** The surgeon never touches the screen. One line per step. Capital letters at least
  2 centimetres tall, readable from two metres by a nurse under bright lights.
- **Patients who may have weak hands, low vision or tire quickly.** No step needs the patient's hands or voice. A
  patient can stop a reading by closing their eyes for three seconds. The explainer comes in print, large type and
  audio. No step has a time limit.
- **Patients with hearing loss.** The audio explainer has captions and a written transcript.
- **Language.** An easy-read, plain-language version, and translated versions in the languages the clinic chooses.
- **A patient who cannot consent for themselves.** A carer or legal representative decides, under local rules and the
  ethics committee's approval. The patient is still told in plain words. If the patient shows distress, or says or
  signals stop, the session stops.
- **A patient who cannot speak.** Identity is checked by wristband scan, then name and date of birth with the carer.
- **Everyone.** Every state is in words, never colour alone. Rust marks one thing only, never a result. Works by
  keyboard alone and with a screen reader, which reads a screen aloud. Every chart has its numbers written out. Text
  scales to twice its size without loss. Sentences of 25 words or fewer.

### Left out of the first version, on purpose

- **Any patient or theatre screen in real use.** The first version has no use in a person. Those screens stay paper
  prototypes.
- **Reading sessions at home.** Placing the reader needs training, and its safety is not known yet.
- **Showing the brain signal to patients.** We do not know what the signal means yet. A raw line could give false hope
  or worry.
- **Automatic release.** A person signs every release. Software should not pass a living product on its own.
- **Links to hospital record systems.** Hospitals are not the first buyer, and each link is slow to build.
- **Text message alerts.** A count on the tablet's home screen and one email a day instead. Fewer alerts are less
  likely to be ignored.

### Untested UX assumptions, and the cheapest test for each

| Assumption (not known yet) | Cheapest test |
|---|---|
| Scientists will record every step here, not in a paper notebook | Shadow three labs for a day each. Then try the seven screens on paper with five scientists |
| A second signer does not slow labs too much | Time a mock release on paper, with two people, in three labs |
| "Held for review" and "Check did not run" are not confused | Show each screen for five seconds to eight scientists and ask what it means |
| Gloved hands can work the bench tablet and PIN keypad | Wear clean-room gloves on a printed tablet mock-up, with five scientists |
| A circulating nurse can drive the theatre steps without delay, on a cart screen | A walk-through with three theatre nurses and a mock tray |
| The "Gaps and flags first" screen helps reviewers find problems faster | A paper test with three reviewers, timed against a full list |
| The "closer" and "found" guide helps place the reader | A clickable mock-up with three technicians and a dummy head |
| Patients understand what is unknown | Read the explainer aloud to five people from a patient group. Ask each to explain it back |
| Patients read "Session done" and the failed-reading words without alarm | Show both to five patients. Ask each to explain them back |
| Buyers value the filing folder | Show the example folder to ten research groups and write down what they say |
| An inspector can read the export without our software | Ask two quality consultants to audit one example folder |

### Open UX questions

1. Who is the quality reviewer in a small lab with one scientist? Can a sponsor sign remotely?
2. Should the patient see anything beyond "Reading saved" and the next date? Our view is no, until the signal is
   understood.
3. Is a cart screen right for theatre, or a wall screen? Our working choice is a cart; the nurse walk-through decides.

## 5. First version scope

**In.** The three record books as working software: sequence safety checks, protein stability checks, clean-room
records, and one auditable filing folder. Bench and laboratory work on the patch. Computer models of the sound
reading. A sound reader test rig.

**Out.** Any use in a person. Any claim of a medical benefit. Hospital billing. A built, sterile, regulator-grade
manufacturing line. Any named illness as the first target.

Why (Teaching picture): our data says early income, before any patient use, could come from selling the checking and
screening work. No buyer has agreed to this.

## 6. Path to approval, in plain words

This idea sits in the hardest lane, because it is both a living thing and a device.

- **The lane** (Our calculation: our own planning file, quoted in `docs/atlas_data/regulatory_reimbursement.json`): a
  combination product. The US regulator (FDA) would review it twice: once as a device, once as a living or biological product.
  Two sets of rules, one product.
- **Precedent** (Our calculation, same planning file): our file notes that no living brain device has yet been approved
  by the US regulator (FDA) on this lane. The earliest step is an early feedback meeting with the regulator, before any application.
- **Typical length and cost on this lane** (Our calculation, from the same file, which marks these as planning
  figures): about 8.5 years to clearance and about 95 million US dollars of evidence cost. These are the lane's
  planning numbers, not a promise about this idea.

**Evidence it needs, in order.** Bench data on the patch. Proof the engineered cells or proteins stay what they are
meant to be. Sterile manufacturing that can be repeated. Animal safety work to the recognised biological safety
standard, including 90-day and 180-day looks at the tissue. Then an application to test in people. Then tests in
people. Then, much later, an approval application.

## 7. Known versus not known yet

**On file** (from our own data files; each item carries its own label):

- The problem it targets (Our calculation): scar round stiff electrodes weakens the signal.
- The lane (Our calculation): a combination product, reviewed twice, with no approved living brain device precedent.
- Patent picture (Our calculation): the electrode and bio-material area scores 86 out of 100 for crowding. The sound
  area scores 74 out of 100 for open room. Both are our scores on our own 0-to-100 scales, not legal advice.
- The sound area is not empty (Our calculation): our patent file lists gas-vesicle reporter genes in a crowded zone.
  Those are the proteins this idea relies on. Thin sheets laid on the brain surface are also in a crowded zone.
- Design-around note on file (Our calculation): avoid hooked mechanical needles that push a thread into tissue. Favour
  surface placement without cutting the brain's covering.
- Supply chain (Teaching picture, planning estimates, not vendor quotes): the animal safety laboratory slot is the
  slowest step at about 22 weeks. Sound transducer arrays take about 16 weeks. A transducer is the part that turns
  electricity into sound.
- Science on file (Public record): two supporting sources, one lab paper and one conference track, neither
  clinic-ready. Three papers threaten the idea, because they show faster or competing routes. One is a 2025 paper in a
  major medical journal on a retinal implant restoring reading vision.
- Nearest real companies named in our data (Public record): Cortical Labs and Science Corp. Their status is only what our data says.
  Cortical Labs ships living-neuron computers for research, which our data says are not human medical implants.
  Science Corp has European authorisation for a retinal implant and runs biohybrid research. Our data says its US
  approval is still pending. Neither is an approval for anything described on this page.

**Not known yet:**

- Which illness or patient group comes first.
- Whether a living patch actually scars less than a soft synthetic thread in the same animal.
- Whether sound can read the patch through a human skull at a useful quality.
- How long the cells or proteins keep working once placed.
- How the two regulator reviews would be sequenced in practice.
- Whether any buyer would pay for the checking work alone.
- What the patch and reader would cost to make.

Money figures in our data are **Teaching picture** examples. They are about 95 million US dollars from start to first
income, and about 160 million US dollars of peak yearly income within five years. They also include 75 thousand US
dollars per patch and delivery kit. They are not sales, orders, or quotes from anyone.

## 8. Top risks, and the cheap test for each

| Risk | Cheap first test |
|---|---|
| The living patch scars as much as a stiff wire | A side-by-side animal study: patch, soft thread, stiff wire, same animal. The tissue is read by someone who does not know which sample is which |
| Sound cannot read the patch through a human skull | A bench test through real or printed human skull bone, before any animal work |
| The two-review lane makes this too slow to fund | Pay for one early feedback meeting with the regulator and write down what they ask for |
| The cells or proteins drift over time | A long shelf and bench test of stability, months before any animal work |
| A faster, synthetic route wins | Read the three threatening papers on file against our own targets, in writing, and set a bar we must beat |
| Nobody pays for the checking work | Show the filing folder to ten research groups and ask what they would pay, with the answers written down |
| The patent-crowded electrode area blocks us | Ask a patent lawyer whether surface placement and our sound proteins would break anyone's patents |

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Pick one illness and one patient group as the first target, in writing. Write the reading quality
  the sound link must reach. Book the animal safety laboratory slot, because it runs about 22 weeks.
- **Months 3 to 6.** The three record books as working software, with the filing folder exporting. Skull-bone bench
  test of the sound reading. The patent lawyer's check.
- **Months 6 to 10.** Patch batches made to a repeatable recipe. Stability test running. Early feedback meeting with
  the US regulator (FDA) requested.
- **Months 10 to 15.** Side-by-side animal study, with tissue read blind to which sample is which. First full filing folder for one batch.
- **Months 15 to 18.** Write up what the animal study showed, including anything that failed. Decide whether to go on,
  change the idea, or stop. Nothing here puts a device in a person.

## 10. Open questions for the owner

1. Which illness and patient group is the first target? Nothing can be sized until this is chosen.
2. Is selling the checking and screening software a business of its own, or only a way to fund the implant?
3. Do we have the money for an 8.5-year lane, or should this idea be re-scoped to the software alone?
4. What reading quality, in plain numbers, would make the sound link worth building? We have no bar on file.
5. Would a soft synthetic thread get most of the benefit? It might need one regulator review instead of two. We have
   not checked this.
6. Who signs off on the sequence safety hazard list, and against which public list?
7. Can we share an animal safety laboratory slot with our other ideas, as our supply chain file suggests? That is a
   planning idea; no laboratory has agreed to it.
8. Should the patch go on the brain surface only, or is inside tissue still on the table?
