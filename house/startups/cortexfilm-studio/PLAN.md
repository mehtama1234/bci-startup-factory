# CortexFilm Studio: end-to-end plan

CortexFilm Studio is a made-up working name for one of our 15 ideas. It is a plan, not a company or a product.
Nobody has tested it in people. It is not allowed for sale by the US regulator (FDA) or any other regulator.

Evidence labels: **Public record** means public sources. **Our calculation** means our own calculation, never
measured in a person. Nothing has been modelled in a computer yet. **Teaching picture** means example figures for planning, not sales or measurements. Facts come only from `docs/atlas_data/*.json`,
`docs/memos/cortexfilm-studio.html` and `docs/decks/cortexfilm-studio.html`. Where the data is silent, we write "not known yet".

**The page and its identity.** The page's headline is one short spoken line: a planned film thin enough to follow the brain's folds. "Thinner than a hair" sits in the lede below it. The landing page (`docs/startups/cortexfilm-studio.html`) follows the brief in
`IDENTITY.md`: mark, voice (steady, exact, spoken), and this order: what it is; today's grids are thick and stiff;
a film thin enough to follow the folds (FIG. 1, a teaching picture); one operation; a practice film check; the evidence;
the path to approval; five risks; every word on screen; nine choices (the open questions in section 10); eighteen months.
The practice film check uses only section 4.1's film check and its stand-in 75 percent minimum. It draws the 24 contacts as solid (touching) and hatched (not touching) dots, like FIG. 3. Below the minimum, "Film ready" is visibly greyed out, a flag beside it reads "Greyed out: too few contacts touch", and pressing it only explains why. The dot key reads "Hatched: not touching (no signal, never zero)". It saves nothing.
Example prices on the page are marked "example price, not live".

## 1. What it is, in one line

A planned film, with a target thickness thinner than a hair, would rest on the brain surface during surgery. It would help the team map speech and movement areas.

## 2. Who it is for, and the problem

- **Patients:** people having surgery for epilepsy or a brain tumour. Later, perhaps people who cannot speak.
- **Clinicians:** brain surgeons, and the specialist who reads brain signals during the operation.
- **Buyers:** specialist epilepsy surgery centres and brain-tumour centres. Companies that run brain monitoring during
  surgery, and university speech-surgery teams, are other routes in. *Teaching picture.*

**The problem.** Standard electrode grids (sheets of metal contacts) are thick and stiff. In our view, not checked, they press on the brain surface
and do not follow its folds. So they may miss the fine borders of speech and movement areas a surgeon needs to see.

## 3. The product

- **Device:** a sterile, single-use film of polyimide (a tough, bendable plastic) with a grid of contact points.
  - Target film thickness: 12 microns, a micron being a thousandth of a millimetre. A target we set; not yet modelled in a computer or made. *Our calculation.*
  - Gap between contact points: 0.4 mm. Our aim: close contacts to record finer detail. Whether that helps find speech and movement areas is not known yet. *Our calculation.*
- **Cable:** a flat cable from the film's edge to a cart beside the operating table.
- **Software:** mapping software on a workstation (a computer on the cart) that aims to draw a live map of activity under the film. Whether recording alone, without small currents, can show speech and movement areas is not known yet.
- **How it is used:** the surgeon lays the film on the open brain, the team maps, and the film is lifted off before
  closing. It is meant to stay in the body only during the operation.
- Whether the film can also send small currents to test brain areas: not known yet.

## 4. Product UX

These are design plans, our design proposal only. No screen has been built or tried by a surgical team.
The mapping software runs on the cart. Five people meet the product: the signal specialist, the surgeon,
the scrub nurse, the patient and the hospital buyer. Only the specialist touches the screen during surgery.

Plain words used below: the **theatre** is the operating room. **Hatched** means filled with thin stripes.
The **signal specialist** is the person who reads brain signals during the operation. A **510(k) review** is the
US regulator's (FDA's) check that a device matches one already allowed for sale.

One rule shapes every screen: **the cart never blocks surgery.** If anything fails, the team goes back to the
hospital's usual mapping method, and the screen says so in plain words.

**Screens for the planned prototype.** We assume the theatre's own wall screen shows the wall view, fed from the cart.
The cart's screen stays with the specialist. This settles open question 8 for the planned prototype only; it stays open for the product.

### 4.1 Signal specialist (runs the cart during surgery)

The signal specialist owns the cart.

**First use (once, before any patient).**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Practice mode | A recorded example case, with "PRACTICE. NOT A PATIENT." across the top | Run the whole case once |
| 2. Sign-off | A short list of what was practised | Press "Practice done", saved with the specialist's name and the date |

A case cannot start without this sign-off. A specialist without it who opens Start case sees:
"Practice not signed off for [name]. Run practice mode first." Only practice mode is offered.
The same rule covers "Hand over". If the incoming person has not signed off, the screen says:
"Practice not signed off for [name]. They cannot take over. The case stays with [current specialist]." "I have taken over" is greyed out.

**Each case (the daily use).**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Start case | Case name, and a box to scan the film pack, or to type its batch number by hand | Scan the pack's barcode |
| 2. Pack check | Batch number and use-by date, in large text | Accept the pack |
| 3. Cart check | Cable, power and recording, each marked "ready" or "not ready" | Run the check |
| 4. Film check | Each contact point as touching (solid) or not touching (hatched), with a count | Press "Film ready" |
| 5. Photo | The camera view of the film on the brain | Take the photo, so the map lines up with the brain |
| 6. Live map | Activity under each contact, drawn on the photo, and a "Film moved" button | Mark an area and name it from a short list |
| 7. Map check | Each mark in a list, for reading aloud to the surgeon | Press "Surgeon agreed", saved with the time |
| 8. Film out | A box: "Film lifted and counted out by the scrub nurse", and a button: "Film not whole" | Tick it with the nurse, or press "Film not whole" |
| 9. Report | Marks, photo, time log; marked "draft" until signed | The specialist signs; then the surgeon signs |

**Step 1, when the pack will not scan.** The screen says: "Pack not read. Type the batch number from the label."
A typed number goes through the same checks as a scanned one. If the pack is the wrong product, the screen says:
"This is not a film pack for this system. Do not use it." The case cannot start with that pack.

**Step 3, when an item is not ready.** The screen says, for example: "Cart not ready: power. Fix it, then run the check again."
Two buttons show: "Run the check again" and "Stop and map the usual way". "Next" stays greyed out until all three items are ready.
The film case is blocked, but surgery is never held up.

**Step 4, when too few contacts touch.** "Film ready" is greyed out and does nothing when pressed. The screen shows the
"too few contacts" message from 4.7, with two buttons: "Re-lay the film" and "Stop and map the usual way". The minimum
number of contacts is open question 7. Until it is answered, the planned prototype would use a stand-in minimum of 75 percent
of contacts touching. The screen shows "Stand-in minimum: 75%, not a clinical value". This is our proposal, not decided.

**Step 6, naming and changing a mark.**

- **Name:** every mark gets one area name from a fixed list: "Speech", "Movement" or "Feeling".
- **Keep clear flag:** the specialist can add one flag, "Keep clear", when the surgeon must avoid the area. It shows after the name, as in "Speech: keep clear".
  An optional typed note of up to 40 letters can be added, such as "naming pictures". No other names are allowed, so the wall view stays short.
- **Edit:** select a mark, press "Edit", and change its name, note or outline. The mark gets a new time.
- **Clear:** select a mark and press "Clear". The screen asks "Clear Mark A? Yes / No". A cleared mark leaves the map
  but stays in the time log, struck through.
- **Undo:** "Undo" reverses the last add, edit or clear. It works by keyboard too.
- Any change after the surgeon agreed sets the list back to "Not agreed yet".

**Step 7, when the surgeon asks for a change.** The specialist goes back to step 6 and makes the change. Then the
specialist reads the whole list aloud again, not only the changed mark. "Surgeon agreed" is pressed only after the full read-back.

**Stop and map the usual way (on every screen).** A button, "Stop and map the usual way", sits in the same corner of
every case screen. After one confirm, the screen says: "Case stopped. Map the usual way. Your marks so far are saved as a draft."
The map is hidden so nobody reads it by mistake. The report records "Stopped at 10:51. Mapped the usual way.", with a
reason picked from a short list. The film-out tick and both signatures are still needed. The draft list of reasons, not tested with users:
"Cart not ready", "Too few contacts touch", "Signal not clear", "Film moved", "Surgeon's choice" and "Other", with a short typed note.

**Signing.** The specialist signs first, then the surgeon. The surgeon signs after surgery, out of the sterile gown.
The report leaves "draft" only when both have signed and "Film out" is ticked.

### 4.2 Surgeon (reads the map, does not touch the cart)

The surgeon's hands stay sterile, so the surgeon never touches the screen. Everything works by speaking to the specialist.

| Step | What it shows | The one action |
|---|---|---|
| 1. Before the first case | A short guide to laying and lifting the film | Confirm training is done |
| 2. Wall view in theatre | A large map on the theatre's wall screen; each mark named in words, such as "Speech: keep clear" | Ask the specialist to add, change or clear a mark |
| 3. Map check before cutting | The list of marks, read aloud by the specialist | Say "agree" or ask for a change |
| 4. After surgery | The draft report, already signed by the specialist | Sign the report second |

### 4.3 Scrub nurse (handles the sterile film)

The scrub nurse is the nurse who keeps the sterile kit and counts every item in and out.

| Step | What it shows | The one action |
|---|---|---|
| 1. Pack label | Large words: "Single use. Sterile. Use by [date]." | Open the pack and hand the film to the surgeon |
| 2. Count card in the pack | "Film in" and "Film out" boxes, like the swab count | Tick "Film out" when the film is lifted, and tell the specialist |
| 3. Film not whole | The card says: "Piece missing? Do not tick. Tell the surgeon. Search as for a swab." | Tell the surgeon and the specialist; tick only when every piece is found |

### 4.4 Patient and family (never see a screen)

| Step | What it shows | The one action |
|---|---|---|
| 1. Consent talk | A plain leaflet, key lines below | Agree or decline |
| 2. If they decline | The leaflet says the team will map the usual way instead; surgery still goes ahead | None needed |
| 3. If awake during surgery | Nothing on a screen. The surgeon and the anaesthetist (the doctor who keeps you comfortable) explain beforehand | Do the tasks the team asks, as planned |
| 4. After surgery | A one-page summary of the map, in plain words, shared by the surgeon | Ask questions |

**The leaflet's key lines (our draft, not tested with patients).**

- "This film has not been tested in people. You can say no, and your operation still goes ahead." (These lines come first.)
- "During your operation, the team may lay a thin plastic film on the surface of your brain."
- "It is meant to record the brain's own signals, to help the team find the areas for speech and movement. Whether it does this well is not known yet."
- "The team plans to take it all out before your operation ends. The scrub nurse checks it comes out whole, as with a swab. If any piece is missing, the team searches for it before closing, as they would for a swab, and your surgeon will tell you."
- "What can go wrong for you: not known yet."
- "If this film is used before it is allowed for sale, it will be part of a research study. You will be asked separately if you want to take part."
- "The usual risks of your brain operation still apply. Your surgeon will explain them."
- "Ask your surgeon any question before you decide."
- "A photo of your brain's surface, taken during the operation, is kept in your medical record."
- "If the film stops working, the team maps the usual way and your operation goes on."
- "You can say no. If you do, the team maps the usual way and your operation goes ahead."

**If you are awake during surgery.** Some speech mapping is done with the patient awake and asked to speak.
Whether this film would be used with awake patients is not known yet. That choice belongs to your surgical team, not to the film.
If you will be awake, your surgeon and anaesthetist tell you beforehand. They say what you will be asked, for example to name pictures.

**After surgery.** Speaking or reading may be hard for a while. So the summary also goes to your family or carer, if you agree.
It comes in large print and as a read-aloud recording. You can ask the clinic for it again at any time.

### 4.5 Hospital buyer

These are planned screens, our design proposal, not built.

| Step | What it shows | The one action |
|---|---|---|
| 1. Product sheet | Example price, not live (*Teaching picture*), what the cart needs, and the regulator's status: "Not allowed for sale. A 510(k) review is planned." | Ask for a demo set for mock operations, never for patients |
| 2. Planned order screen | Films the hospital would hold, with use-by dates; films within 30 days of their date are flagged in words | Reorder films |

### 4.6 Handovers between people

| From | To | What passes, and how |
|---|---|---|
| Buyer | Specialist | A set-up cart, and practice mode with a recorded case |
| Scrub nurse | Surgeon | The sterile film, from a pack checked for its use-by date |
| Specialist | Surgeon | Each mark read aloud: "Mark A, speech, keep clear. Agree?" The surgeon answers out loud |
| Specialist | Relief specialist, in a long case | The specialist presses "Hand over". The incoming person sees one screen: each mark, whether it is agreed and when, the time of the last photo, the contact count and any open alarm. They press "I have taken over", saved with their name and the time |
| Scrub nurse | Specialist | "Film out", ticked on the count card and on the screen |
| Specialist | Next team | The signed report in the patient record, with the photo and marks |
| Surgeon | Patient, family or carer | A one-page plain summary, in a talk after surgery, also in large print and read aloud |

### 4.7 When something goes wrong: the exact words on screen

| What happens | The words on screen | The safe fallback |
|---|---|---|
| One contact loses touch | That point turns hatched: "No signal here." It never shows as zero activity. | Map with the rest, or press the film down gently |
| Too few contacts touch | "Too few contacts are touching. This map is not reliable. Re-lay the film or map the usual way." | Re-lay, or the usual mapping method. The minimum number is not known yet (open question 7) |
| The film moved after the photo | "The film may have moved. The map may not line up with the brain. Take a new photo." | Re-lay flow below. Shown when the specialist presses "Film moved". Whether the software can spot movement itself is not known yet |
| The cable comes loose | "Cable not connected. The map is paused. Last good map from 10:42." The old map is greyed and hatched. | Reconnect; the map restarts on its own |
| Too much electrical noise | "Too much electrical noise. Check nearby equipment, then try again." | Pause the map; switch off or move other devices |
| The software restarts | "The program restarted. Marks saved up to 10:42. Surgeon agreement is cleared. Check the list and read it aloud again before any cut." | Each mark is saved the moment it is added, changed or cleared. The photo is kept. Lost: any change not yet finished when it stopped. Agreement always resets, so the specialist checks the list, then reads it aloud again. Our proposal, not decided |
| The pack is past its use-by date | "This film is past its use-by date. Do not use it. Open a new pack." | A new pack; the case cannot start with the old one |
| Film not counted out | "Film not counted out. Check with the scrub nurse before you sign." | The report stays a draft until the box is ticked |
| Film not whole | "Film not whole. Do not close. Tell the surgeon and the scrub nurse." | The report stays a draft until the nurse confirms every piece is found. The surgeon leads the search; the scrub nurse checks the pieces |
| The cart is not ready | "Cart not ready: power. Fix it, then run the check again." The item that failed is named. | Run the check again, or stop and map the usual way; surgery is not held up |
| The pack will not scan | "Pack not read. Type the batch number from the label." | Type the batch number by hand |
| The pack is the wrong product | "This is not a film pack for this system. Do not use it." | A correct pack; the case cannot start with this one |
| The team stops using the film | "Case stopped. Map the usual way. Your marks so far are saved as a draft." | The hospital's usual mapping method |

Times and counts above are examples. Every message names what happened, what still works, and one next step.

**Re-lay flow.** A misaligned map is the most dangerous silent failure, so it has its own path.

1. The specialist presses "Re-lay the film" or "Film moved". The live map pauses.
2. Old marks turn grey and hatched, labelled "Before re-lay, 10:42". They never move onto a new photo by themselves.
3. The team re-lays the film if needed. The specialist repeats step 4 (film check) and step 5 (new photo).
4. The specialist marks again on the new map. Old marks stay in the report, struck through.
5. The list is read aloud again and "Surgeon agreed" is pressed again before any cut.

### 4.8 Accessibility for the real users

- **Surgeon, sterile and up to three metres away:** never needs touch; very large text on the wall view; marks in words.
- **Specialist, in long cases in a dim theatre:** a dark view; large buttons that work with gloves; every action works by keyboard.
- **No time-outs that clear work.** A tired specialist late in a long case cannot lose marks by waiting.
- **Colour-blind and low vision:** maps use patterns and words, never colour alone. Text can be made larger.
- **Sound:** one distinct tone per alarm type, always with words on screen. Sound is never the only signal.
  The alarm types with a tone: cable loose, too few contacts, film may have moved, too much noise, program restarted,
  film not counted out, film not whole. One lost contact and an out-of-date pack have no tone, to avoid alarm fatigue (staff tuning out constant alarms).
- **Scrub nurse:** the pack label uses large words, not symbols alone.
- **Patient and family:** plain leaflet, a large-print version, a read-aloud version, and an interpreter where needed. Other languages are planned.
- **Patient after surgery:** the summary also goes to family or a carer, with a read-aloud version, and can be asked for again.

### 4.9 Deliberately left out of the first version, and why

| Left out | Why |
|---|---|
| Voice control for the surgeon | Theatres are noisy and a misheard command could add a wrong mark. We expect spoken read-back with the specialist to be safer; not tested. |
| Software that names areas by itself | That would be a claim we cannot back. Only people add marks. |
| Free-text mark names | A short fixed list keeps the wall view readable. A typed note is allowed beside the name. |
| A touch screen or tablet for the surgeon | It would break the sterile field. |
| Viewing the map from another room or from home | It adds security and privacy work before we know the basics work. |
| A patient app | The patient never uses the product. A paper summary is enough. |
| Controls for sending small currents | Whether the film can do this is not known yet. |
| Joining the map to brain scans or surgical navigation systems | Useful later, but each link is a large build and test job. |

### 4.10 UX guesses we have not tested, and the cheapest test for each

| Untested guess | Cheapest test |
|---|---|
| Specialists can check the film quickly with the solid and hatched dots | A clickable mock-up with recorded example data, tried by 5 specialists |
| Specialists read hatched "No signal here" as missing, not as zero | Show 5 specialists still screens and ask what each dot means |
| The error messages in 4.7 lead to the right next step | Show the 13 messages on cards to 5 specialists; ask what they would do next |
| Specialists notice when the film has moved | Shift a printed photo under a paper map; see if 5 specialists press "Film moved" |
| The three mark names (plus the Keep clear flag) are enough | Ask 5 specialists to name the areas in 3 recorded example cases using only the list |
| The buttons work with gloved hands | 5 specialists in surgical gloves tap through a tablet mock-up; count missed taps |
| Every action works by keyboard alone | Run the whole practice case with no mouse or touch; note any step that gets stuck |
| The surgeon can read the wall view from the table | Print it full size; 5 surgeons read it from three metres in a mock theatre |
| Spoken read-back fits the theatre routine | Role play during a mock operation with 2 surgical teams |
| A mid-case handover screen is enough | Role play a relief specialist taking over a mock case, with 5 specialists |
| The film-out tick fits into the nurse's normal count | Talk through a mock pack and count card with 5 scrub nurses |
| Patients understand the leaflet | Teach-back with 5 people about to have epilepsy or tumour surgery, or their families: they explain it in their own words |
| Buyers want our order screen and not their hospital's stock system | Interviews with 5 hospital buyers |

## 5. First version scope

**In:** the single-use film for mapping during surgery; the mapping software; the cart.

**Out:** a long-term implant (for example to help people speak); turning brain signals into words; wireless links; home use.

## 6. Path to approval, in plain words

1. **Surgery-only film: a 510(k) review.** The US regulator (FDA) checks that a device matches one already allowed for
   sale. The data lists this step as Class II, the middle-risk group. This is our plan, not a result.
2. **Nearest match:** Precision Neuroscience's Layer 7-T temporary film is allowed for sale by the US regulator (FDA),
   for use in the body for up to 30 days. Its file number is K242618, product code GYC (the regulator's device category) Source: the company's own news release, as listed in our data; not checked against the FDA's public 510(k) list. *Public record.*
3. **Evidence we expect the review to need:** bench tests for bending, current leaks and corrosion in warm salt water. Proof the
   materials do not harm tissue. Sterility, electrical safety, software checks, and usability tests with surgical teams.
   An early advice meeting with the US regulator (FDA) would come first.
   Whether the FDA will also ask for tests in people is not known yet.
4. **Later long-term implant:** it would need leave from the US regulator (FDA) to test in people (an IDE). Then
   comes the strictest route for high-risk devices (a PMA, Class III). The data names this move as the biggest money bottleneck.

When the film would first be used in a patient is not known yet. It cannot be used in patients until the FDA allows it for sale or approves a study.

## 7. Known vs not known yet

**Design target (planned, not made or measured)**

- Target film: 12 microns thick, contacts 0.4 mm apart. Targets from our own sums; not yet modelled in a computer, made or measured. *Our calculation.*

**Known**

- A similar temporary film is already allowed for sale by the US regulator (FDA): K242618, per the company's news release; not checked against FDA records. *Public record.*
- Published studies show surface electrodes (grids) can read speech signals. For example, a 2025 study in one trial volunteer streamed
  brain signals into a voice. It used a surface grid left in place long term, not a film like ours. *Public record.*
- Two payment codes, 95829 and 95961, pay for brain mapping during surgery. *Public record.* Who is paid, the hospital
  or the clinician, is not checked here.
  95829 covers recording from the brain surface. 95961 covers mapping with small currents, which this film may not do (open question 1).

**Not known yet**

- When the film would first be used in a patient.
- Whether insurers accept those codes for our film. Our plan to use them is an assumption, not checked with insurers.
- Whether our film survives handling in surgery (no film has been made).
- Signal quality in a real brain (no test in people).
- Whether surgeons find it faster or clearer (no surgical team has tried it).
- What a film costs to make (no factory quote).
- Whether the film can also send small currents to test brain areas.
- Whether recording alone, without small currents, can show speech and movement areas.
- Who would make the cart, or whether it would work with existing monitoring carts.

## 8. Top risks and the cheapest first test

| Risk | Cheapest first test |
|---|---|
| The film tears, leaks current or corrodes | Bend sample films many times and soak them in warm salt water on a bench |
| Few factories may make it (our view, not checked); example wait 18 weeks (*Teaching picture*, for the wait only) | Order small sample batches from two factories early |
| Surgical teams do not change habits | Interviews, then a mock operation with a model brain and the cart |
| Crowded patents on contacts and materials; rough crowding score 86 out of 100 from public patent filings, not checked by a patent lawyer (*Our calculation*) | A paid patent search before the design is fixed |
| Rivals set a high bar for speech: a 2024 study in one person reported 97.5% word accuracy with implants that go into brain tissue. Source: Card and colleagues, New England Journal of Medicine, DOI (lasting web address) 10.1056/NEJMoa2314132 (*Public record*) | Keep the first product on mapping in surgery; review the speech plan later |
| Mapping without surgery may improve: a 2025 study in animals mapped the brain with focused sound from outside. Source: Yuan and colleagues, IEEE Transactions on Biomedical Engineering (IEEE is an engineers' body), DOI (lasting web address) 10.1109/TBME.2025.3612200 (*Public record*) | Follow such studies each quarter |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Talk with surgical teams; write what the film and software must do; start a patent search |
| 3 to 6 | Get first sample films; run bending and salt-water soak tests |
| 6 to 9 | Build a first mapping software version; run mock operations with surgical teams |
| 9 to 12 | Start tissue-safety and sterility tests; ask the US regulator (FDA) for an early advice meeting |
| 12 to 18 | Fix the design; run the full set of bench tests; prepare the 510(k) file |

Money, all *Teaching picture*, not sales:

- $4,500 per film, and a $25,000 software licence per cart.
- $12.0 million needed before a first sale, and 18 months to a first sale in our model.
  This example leaves out the FDA review time after the file is sent, so a first sale would come later.
- $46 million yearly revenue example after five years.

## 10. Open questions for the owner

1. Should the film also send small currents for mapping, or only record?
2. Build our own cart, or work with existing monitoring carts and the companies that run them?
3. Which factory, and at what cost per film?
4. Does the 510(k) match to K242618 hold for our film's size, thickness and contact spacing?
5. When, if ever, do we start the long-term implant plan, and how is it paid for separately?
6. Which hospitals would host the first screen tests? A screen test means surgeons, signal specialists and scrub nurses try printed or mock screens in a mock theatre. No patients and no film are involved. None has been asked.
7. How many contacts must touch before the map counts as reliable? This sets the "too few contacts" message.
8. Does the cart's screen double as the wall view, or does the theatre's own wall screen show it? The planned prototype assumes the theatre's wall screen (see 4).
9. Should the report go into the hospital record system directly, or as a printed and scanned page at first?
