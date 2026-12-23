# BioMerge Lab — end-to-end plan

BioMerge Lab is one of 15 studio ideas by NeuroForge OS, the small team behind the Sense.Silicon site. The name is a working name we made up. It is a plan on paper and in
computer models. It has not been tested in people. No regulator has allowed it for sale. It has no revenue, no
customers, no sales and no signed partners. Every figure below carries one evidence label:

- **Public record** — from a public source.
- **Our calculation** — our own engineering model or planning file. Not checked by anyone outside us, and never
  measured in a person.
- **Teaching picture** — an example figure for teaching, not real money.

## 1. One line

A living patch of engineered cells, laid on the brain surface, meant to grow a gentle link to brain tissue. A small
reader on the scalp would read its signal by sound.

There is no trial to join and no way to get this patch. The first thing we would build is lab record software.
We plan to have the three record books working 3 to 6 months after we start: gene sequence safety, protein stability
and the clean-room record. No start date is set. Nothing can be bought or trialled yet.
No price has been set.

## 2. Who it is for, and the problem

The problem (Not sourced: this is a claim from our own idea file, quoted in `docs/atlas_data/startups.json`. That file
cites no public source for it, and it is not a calculation): stiff metal electrodes placed inside the brain trigger scar tissue. Scar builds within months. The
recorded brain signal gets weaker as it builds. That can mean repeat surgery to replace a device.

Who it is for, as named in our data (planned users named in our own data, not customers):

- **Patients.** People who would need a long-lasting brain link, where a repeat operation is a real cost to them. Which
  illness comes first is not known yet.
- **Clinicians.** Neurosurgeons and regenerative medicine centres. Regenerative medicine means growing or replacing
  living tissue.
- **Buyers.** Our data names regenerative medicine centres and drug company research partners as the target buyers.
  Hospitals are not the first buyer, because hospital billing is years away.
- **Who uses version one.** Lab scientists and quality reviewers in those centres use the record software. Surgeons
  and theatre teams come much later, with the patch.

Gap: we have no interviews with patients, surgeons or buyers on file. That is not known yet.

## 3. The product

Three parts. All are designs, not built hardware.

1. **The living patch.** Engineered cells or engineered proteins on a soft carrier, placed on the brain surface rather
   than pushed into tissue (surface only is our current choice, still open; see open question 8). The hope is that softness means less scar than a stiff needle. That has not been shown.
2. **The sound reader.** A small reader that sits on the scalp and sends sound through the skull to read the patch.
   Our data names gas-vesicle proteins, which are tiny gas pockets inside cells that show up in sound pictures, and
   acoustic coupling models. Acoustic coupling means how well sound crosses from the reader into the head.
   Whether these cells could report brain activity is unknown. We hold no paper showing they do in a living brain.
3. **The software.** Three record books, which our data calls the core of the idea: a check that no engineered gene
   sequence is a safety hazard, a check that the proteins stay stable, and clean-room sterilisation records. All three
   would go into one filing folder we design for a regulator to audit. No inspector has read it yet.

**How it is used (planned).** A surgeon places the patch in an open-skull operation (our own reading of the design: the patch sits under the skull).
A trained technician holds the sound reader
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
- **Sign for a step.** These need a badge scan plus a four-digit PIN. They are "Sign the run off", "Clear, with a reason" and
  "Hold, with a reason". So do "Close the batch, with a reason", "Release" and "Save the record". The PIN keypad has large keys
  for gloved hands. The record stores who signed and when.
- **Wrong or forgotten PIN.** A wrong PIN shows: "PIN not accepted. Nothing has been signed. Try again." After three
  wrong PINs in a row, that badge cannot sign. The screen says: "PIN locked. Ask your lab lead to reset it. Nothing has
  been signed." A forgotten PIN takes the same route. The lab lead resets it with their own badge and PIN. The person
  then sets a new PIN at their next sign-in. A lab lead cannot reset their own PIN; a second lab lead or our setup staff
  does it.
- **Who the lab lead is.** The lab lead is the person who runs the lab, such as the head of the laboratory. The lab
  lead is a role of its own. One person may hold both the lab lead and the reviewer roles.
- **Roles.** The lab lead gives each badge a role at first use: scientist, reviewer, theatre nurse, technician or
  sponsor. A scientist's badge never shows the reviewer screens. Anyone with both roles still cannot release a batch
  they worked on.
- **Signed out.** After ten minutes with no use, the tablet signs out. Work in progress is saved as a draft, never
  signed.

### Laboratory scientist (the first real user, years before any patient)

**First use.** Our setup staff create the lab with the lab lead present. They scan the lab lead's badge and give it the
lab lead role. That is the only badge we set up. The lab lead then gives every other badge its role, including the
reviewers'. A reviewer picks the hazard list version and sets the stability limits. The scientist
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
| 1 | Waiting for review | Batches asking for release, oldest first. Held sequences and close requests also land here, marked "Held sequence" or "Close requested". Each opens straight to screen 2 | "Open" on a batch |
| 2 | Gaps and flags first | Only what is missing, flagged or out of range, before anything that passed | "Clear, with a reason" on each item (badge and PIN; the reason is typed and stored) ("Hold, with a reason"). On a close request the main button is "Close the batch, with a reason" (badge and PIN) |
| 3 | Release decision | One line: "Release batch BM-0412?" with the name of who asked | "Release" (badge and PIN) ("Hold, with a reason") |

"Hold, with a reason" is the same button on both screens. It always needs a typed reason, a badge scan and a PIN.

**Handover.** A released batch gets a release card with a scannable code. That card travels with the batch. A held
batch goes back to the scientist with the reason in words.

### Theatre team (much later; first in animal studies)

The surgeon is sterile and does not touch the screen. The circulating nurse drives it. Capital letters are at least
2 centimetres tall, so a person can read them from two metres. Our working choice is a screen of about 60 centimetres
across, on a wheeled cart at the foot of the table. The nurse drives it by scan and touch. The nurse paper test below
checks this choice.

| # | Step | What it shows | Main button |
|---|---|---|---|
| 1 | Scan the batch | "Cleared for use" or "Stop. Do not open", in one line | Scan the release card. On "Cleared for use", the screen moves to step 2 by itself |
| 2 | Placement guide | Where the patch goes, and the matching reader spot on a scalp map | "Mark the spot" |
| 3 | Placement record | Patch code, site, time, who placed it | "Save the record" (badge and PIN) |
| 4 | Handover sheet | The scalp map and patch code, ready to print or send | "Send to the reading team" |

**Reviewer on duty.** The lab keeps a reviewer rota with a name and phone number for every hour of a planned
operation. A placement cannot be booked for a time with no reviewer on the rota.

### Reading technician and patient or carer (much later)

A plan for many years from now. No clinic, reading or patch exists today, and there is no one to call about this patch.

Reading sessions are planned in a clinic, run by a trained technician. The patient does not need to use their hands or
their voice.

| # | Step | Who acts | What it shows | Main button |
|---|---|---|---|---|
| 1 | Plain explainer, before consent | Patient or carer | What the patch is, what is unknown, what could go wrong. In print, on screen, read aloud, with captions | "Ask a question" ("I do not want to take part") |
| 2 | Consent | Patient or carer, with the study doctor | Who is signing: the patient, or a named carer or legal representative, and their link to the patient | "I agree to take part" (records the signer's name, role and date) ("I do not want to take part") |
| 3 | Check-in | Technician | The patient's name, patch code and scalp map, after a wristband scan | Scan the wristband |
| 4 | Place the reader | Technician | A guide that says "closer" or "found" as the reader moves | "Start the reading" |
| 5 | Reading | Technician, with the patient able to stop it | "Reading", with time left, or "No reading". A patient line: "Say stop, or close your eyes for three seconds, and we stop." | "Stop" |
| 6 | Session done | Patient or carer | "Reading saved. Your next visit is 14 May." No brain signal is shown | "Finish" |

**The explainer's first words.** "This patch is an experiment. We do not know yet if it is safe or if it works."

**Saying no.** Both the explainer and the consent screen have a button that says "I do not want to take part". If you
press it, the screen says: "Thank you for telling us. Saying no is always fine and does not change your care. You do
not need to give a reason." The record stores the choice, who made it and when.

**Questions.** "Ask a question" records the question in the patient's words. The study doctor answers in writing
within two working days. The answer comes on paper, large type, with an audio copy, and by email if the patient wants.
It can go to the carer. The technician reads it aloud at the next visit.

**How a patient stops a reading.** The patient can say "stop", close their eyes for three seconds, or have their carer
say stop. The technician watches the patient, not the screen, and presses "Stop" at once. A stop is never questioned
first. A tired patient may close their eyes without meaning stop. After any stop, the technician asks: "Do you want
to go on today?" The reading starts again only if the patient or carer says yes. The explainer says this in the same
words.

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

Every failure stops forward movement at the step it affects. Nothing is ever shown as passed, zero or normal when we do not know.

| | What went wrong | Exact words on screen | Safe fallback |
|---|---|---|---|
| A | A check did not run | "Check did not run. The hazard list could not be reached. Nothing has been passed." | Batch stays on hold. Button: "Try again" |
| B | A sequence is flagged | "Held for review. Sequence 3 matches an entry on the hazard list." | A second person must clear it, with a typed reason, badge and PIN. The hold shows wherever the batch appears |
| C | The hazard list is out of date | "Checks paused. The hazard list is older than your lab's limit." | No new checks run until a reviewer updates the list |
| D | Stability out of range | "Held. Protein stability fell below your limit on 12 March." | The scientist's button is "Record a repeat reading" (second button: "Ask a reviewer to close it"). Only a reviewer can close a batch, with "Close the batch, with a reason" (badge and PIN). A closed batch can never be released. It stays in the folder, marked "Closed, not released" |
| E | Clean-room record missing | "Cannot release. There is no clean-room record for this batch." | Release button stays off. The folder shows the hole |
| F | Wrong batch scanned in theatre | "Stop. Do not open. This batch is not cleared for use. Call the reviewer on duty: [name], [phone number]." | Placement record is locked. The screen shows the name and number from the rota. If no reviewer answers, the batch is not used. The team waits or uses another cleared batch. There is no override |
| G | The reader cannot find the patch | "No reading. Move the reader along the marked spot." After three tries: "Stop. Tell the care team." | No signal is drawn. The session is saved as "No reading", never guessed. The patient sees the words in row M |
| H | The software is offline | "Saved on this device only. It will send when the connection is back." In theatre: "Offline. We cannot confirm this batch. Do not open." | The batch cannot be released until the record has sent. In theatre, "Scan the batch" never shows "Cleared for use" offline. The team waits for the connection |
| I | The batch label will not scan | "Label not read. Scan again, or type the batch code." | Typing is allowed. The code is typed twice and must match. The record marks it "Typed, not scanned" |
| J | Spreadsheet import has errors, at first use | "3 rows could not be imported. Nothing from those rows was saved." | Good rows are imported. Each bad row is listed with its reason in words. Fix and import only those rows |
| K | Sign-in fails, or the tablet times out | "Badge not recognised. Scan again, or ask your lab lead to add you." After ten minutes with no use: "Signed out. Your work is saved as a draft." | Nothing is signed without a badge and PIN. Drafts wait on "Today" |
| L | A wrong or forgotten PIN | "PIN not accepted. Nothing has been signed. Try again." After three wrong PINs in a row: "PIN locked. Ask your lab lead to reset it. Nothing has been signed." | The badge cannot sign until the lab lead resets the PIN with their own badge and PIN. The person sets a new PIN at next sign-in. Work waits as a draft |
| M | A reading fails or is stopped (patient screen) | "We could not get a reading today. A missed reading can happen. On its own it does not mean you are unwell. The technician will explain what happens next." | Shown on "Session done" instead of "Reading saved". The technician explains it in person and gives the next visit date |
| N | A reviewer holds a batch | On the scientist's "Today", at the top: "Held by the reviewer: clean-room run 2 is not signed. Fix this, then send it back." | After the fix, the main button is "Send back to the reviewer" |
| O | The release card is lost or will not scan in theatre | "Card not read. Type the batch code from the label." If the code cannot be confirmed: "Stop. Do not open. We cannot confirm this batch." | A typed code gets the same cleared check. With no confirmation, the batch is not opened. The reviewer can print a new card |
| P | Wrong person at reading check-in | "Not a match. This wristband is not for patch BM-0412. Do not start." | The reading stays locked. The technician checks name and date of birth with the care team |
| Q | The patient asks to stop mid-reading | Patient screen: "We have stopped. Thank you. Stopping is always fine." | The session is saved as "Stopped at the patient's request". Nothing is guessed from the part read |
| R | The audit export fails | "Export did not finish. Nothing was saved. Try again." | No half-made folder is kept. The folder can still be read on screen |

The dates, names, numbers and batch code above are made-up examples (Teaching picture).

### The release gate on the page (a demonstration, not built software)

The page has one working demonstration of the core job: the release gate. A reader sets four checks on made-up batch
BM-0412 (gene sequence safety check, protein stability, clean-room record, who releases it). The gate lists what
blocks release, gaps before flags. The page's no-script default lists the missing clean-room record first, then the
low stability flag, matching what the script shows. It runs in the browser only and saves nothing. Label: Teaching picture.

On the page it is set out as a batch record sheet: a ruled header (batch record BM-0412, living patch, asked by a lab
scientist, made-up example), then one ruled row per check, check name left and choice right.

It reuses the exact words above where they exist. These words are new, for the demonstration only:

| State | Words on the page |
|---|---|
| One or more items open | "Held in the lab: 2 open items" (the count changes) |
| No stability reading | "No stability reading yet. A gap is never shown as passed." |
| Same person releases | "Cannot release. No one releases a batch they worked on." |
| All four clear | "All four checks are in. A reviewer may now press Release, with badge and PIN." Then: "A person signs every release. Software never passes a living product alone." |
| Release button | Shown disabled, "Release is off while items are open", while anything is open. With all four clear it becomes "Release batch BM-0412" |
| Made-up badge and PIN step | "Badge and PIN, made up. On the real tablet you would scan your badge, then type a four-digit PIN. Here one press stands in for both." Buttons: "Scan badge and sign", "Not now" |
| After signing | Stamp "Released". "Released: batch BM-0412, signed by a second person." Then: "Made-up badge and PIN. Nothing was signed or saved." Changing any check starts again |

The page's look and voice (mark, voice words, section order) are set in `IDENTITY.md` beside this file.

### Accessibility for the real users

- **Scientists in clean-room gloves.** Large targets, at least 44 pixels across. PIN keys at least 64 pixels across. Routine steps work by scanning labels
  and badges, not typing. A shared bench tablet, not a personal phone. The PIN keypad has large keys, as above.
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
| Closing the eyes for three seconds is rarely done by accident, by a tired patient | Watch ten mock sessions of full length with volunteers. Count eye closings of three seconds not meant as stop |
| Buyers value the filing folder | Show the example folder to ten research groups and write down what they say |
| An inspector can read the export without our software | Ask two quality consultants to audit one example folder |

### Open UX questions

1. Who is the quality reviewer in a small lab with one scientist? Can a sponsor sign remotely?
2. Should the patient see anything beyond "Reading saved" and the next date? Our view is no, until the signal is
   understood.
3. Is a cart screen right for theatre, or a wall screen? Our working choice is a cart; the nurse walk-through decides.

## 5. First version scope

**In.** The three record books as working software: gene sequence safety checks, protein stability checks, clean-room
records. Their records would go into one filing folder we design for an inspector to check (untested). Bench and laboratory work on the patch. Computer models of the sound
reading. A sound reader test rig.

**Out.** Any use in a person. Any claim of a medical benefit. Hospital billing. A built, sterile, regulator-grade
manufacturing line. Any named illness as the first target.

Why (Our calculation, untested): our data says early income, before any patient use, could come from selling the checking and
screening work. No buyer has agreed to this.

## 6. Path to approval, in plain words

This idea sits in the hardest lane, because it is both a living thing and a device.

- **The lane** (Our calculation: our own planning file, quoted in `docs/atlas_data/regulatory_reimbursement.json`): a
  combination product. The US regulator, the FDA (Food and Drug Administration), would review it as both a device and
  a living or biological product. Such mixed products usually go in as one application, led by one part of the FDA.
  Two sets of rules, one application.
- **Precedent** (a claim in our planning file, source not checked here): our file notes that no living brain device has yet been approved
  by the US regulator (FDA) as a combined living product and device. The earliest step is an early feedback meeting with the regulator, before any application.
- **Typical length and cost on this lane** (Our calculation, from the same planning file): about 8.5 years to
  clearance and about 95 million US dollars of evidence cost. Source not checked here: the file calls these typical
  figures for this kind of product and names no outside source. They were not worked out for this idea. No regulator
  has told us this, and it is not a promise.

**Evidence it needs, in order.** Bench data on the patch. Proof the engineered cells or proteins stay what they are
meant to be. Sterile manufacturing that can be repeated. Animal safety work to the recognised biological safety
standard, including 90-day and 180-day looks at the tissue. Then an application to test in people. Then tests in
people. Then, much later, an approval application.

## 7. Known versus not known yet

**On file** (from our own data files; each item carries its own label):

- The problem it targets (Not sourced: a claim from our own idea file, as in section 2): scar round stiff electrodes
  weakens the signal.
- The lane (Our calculation): a combination product, reviewed as both device and living product in one application,
  with no approved living brain device precedent.
- Patent picture (Our calculation): the electrode and bio-material area scores 86 out of 100 for crowding (high means many patents already exist there). The sound
  area scores 74 out of 100 for open room (high means room is left to patent). Both are our scores on our own 0-to-100 scales, not legal advice.
  The 74 is for the focused ultrasound area as a whole. The next item is one crowded corner inside it, so both hold.
- The sound area is not empty (Our calculation): our patent file lists gas-vesicle reporter genes in a crowded zone.
  Those are the proteins this idea relies on. Thin sheets laid on the brain surface are also in a crowded zone.
- Design-around note on file (Our calculation): avoid hooked mechanical needles that push a thread into tissue. Favour
  surface placement without cutting the brain's covering.
- Supply chain (Our calculation, planning estimates, not vendor quotes): the animal safety laboratory slot is the
  slowest step at about 22 weeks. Sound transducer arrays take about 16 weeks. A transducer is the part that turns
  electricity into sound.
- Science on file (Public record): 1 related paper, not clinic-ready, which does not test this patch. It is Farhadi,
  Ho, Sawyer, Bourdeau and Shapiro, "Ultrasound imaging of gene expression in mammalian cells", Science, 2019 (doi
  10.1126/science.aax4804). Also on file, not counted as support: the curated brain-interface track of the Society for
  Neuroscience meeting, Neuroscience 2025, a list of early abstracts. Source:
  https://www.sfn.org/meetings/neuroscience-2025. Gap: we hold no abstract numbers from it, so it is unchecked.
- Threatening papers on file (Public record): 3, because they show faster or competing routes.
  - Carpentier, Canney, Vignot and others, "Clinical trial of blood-brain barrier disruption by pulsed ultrasound",
    Science Translational Medicine, 2016. Its doi is 10.1126/scitranslmed.aaf6086. A test in people with brain tumours.
  - Li, Jiang, Fu, Sun, Yan, Li and Liu, "Nanorobot-based Direct Implantation of Flexible Neural Electrode for BCI".
    IEEE Transactions on Biomedical Engineering, 2024. Its doi is 10.1109/TBME.2024.3406940. BCI means brain-computer
    interface. A robot method for inserting
    soft threads, on the bench and in rodents.
  - Holz, Palanker, Sahel and others, "Subretinal Photovoltaic Implant to Restore Vision in Geographic Atrophy Due to
    AMD". New England Journal of Medicine, 2025. Its doi is 10.1056/NEJMoa2501396. An eye implant study in people with
    macular disease. AMD means age-related macular degeneration.
- Nearest real companies named in our data (Public record): Cortical Labs and Science Corp. Their status is only what
  each company says on its own website, as our file checked it on 18 December 2026.
  Cortical Labs ships living-neuron computers for research, which our data says are not human medical implants.
  Source: corticallabs.com.
  Science Corp says it has European authorisation (a CE mark) for a retinal implant, and runs biohybrid research. Its
  US approval is still pending. Source: science.xyz. Gap: we hold no notified body or registry entry for the CE mark.
  Neither is an approval for anything described on this page.

**Not known yet:**

- Which illness or patient group comes first.
- Whether a living patch actually scars less than a soft synthetic thread in the same animal.
- Whether sound can read the patch through a human skull at a useful quality.
- How long the cells or proteins keep working once placed.
- How the device and living-product parts of the one application would be split in practice.
- Whether any buyer would pay for the checking work alone.
- What the patch and reader would cost to make.
- Whether the patch can be removed, and what leaving the study after placement would involve, is not known yet.
  The plain explainer will cover this before anyone consents.

Money figures in our data are **Teaching picture** examples: about 160 million US dollars of peak yearly income within
five years, and 75 thousand US dollars per patch and delivery kit. They are not sales, orders, or quotes from anyone.
Our money file also gives about 95 million US dollars before first income. That is the same typical lane figure as in
section 6, so it carries the same label there: Our calculation.

## 8. Top risks, and the cheap test for each

| Risk | Cheap first test |
|---|---|
| The living patch scars as much as a stiff wire | A side-by-side animal study: patch, soft thread, stiff wire, same animal. The tissue is read by someone who does not know which sample is which |
| Sound cannot read the patch through a human skull | A bench test through real or printed human skull bone, before any animal work |
| Rules for a living device may take too long to fund | Pay for one early feedback meeting with the regulator and write down what they ask for |
| The cells or proteins drift over time | A long shelf and bench test of stability, months before any animal work |
| A faster, synthetic route wins | Read the three threatening papers on file against our own targets, in writing, and set a bar we must beat |
| Nobody pays for the checking work | Show the filing folder to ten research groups and ask what they would pay, with the answers written down |
| The patent-crowded electrode area blocks us | Ask a patent lawyer whether surface placement and our sound proteins would break anyone's patents |

## 9. Milestones, 0 to 18 months (plans, not promises)

Months count from the day we start. No start date is set.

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
5. Would a soft synthetic thread get most of the benefit? It might face device rules only, without living-product
   rules. We have not checked this.
6. Who signs off on the sequence safety hazard list, and against which public list?
7. Can we share an animal safety laboratory slot with our other ideas, as our supply chain file suggests? That is a
   planning idea; no laboratory has agreed to it.
8. Should the patch go on the brain surface only, or is inside tissue still on the table?
