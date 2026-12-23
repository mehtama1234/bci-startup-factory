# IDE-Pilot QMS: end-to-end plan

This is our own untested idea. IDE-Pilot QMS is a working name we made up. It is a plan, not a product for sale.
No outside team has used it. Nothing here is a sales, approval or results claim.

Evidence labels used below (one per figure):

- **Public record**: from a public source, such as the public list of tests in people.
- **Our calculation**: our own design or engineering numbers, never measured with a real team.
- **Teaching picture**: a drawing, or example money and time numbers from our planning model, not real sales or measured results.

Words used in the name:

- **IDE** (investigational device exemption): the US regulator's (FDA) permission to test an unapproved device in people.
- **QMS** (quality management system): the rules and records a device maker keeps to show it builds devices safely.

Sources: our atlas entry for this idea, the linked atlas data files, our memo and our deck for it. For rule names and dates, we also use the public US rule texts. Nothing else.

## 1. One line

Software that ties each safety requirement of a brain device to its lab test and sign-off. It then seals them into one bundle of documents.

## 2. Who it is for, and the problem

**Who pays.** The head of quality and regulatory work at a young brain-device or medical-device company.

**Who uses it every day.**

- The quality and regulatory lead, who owns the records.
- Engineers, who add lab test results.
- Reviewers, who sign off each step.
- Outside regulatory advisers, who check the records before they go to the US regulator (FDA).

**Patients and clinicians.** They do not use it. Patients would gain only if device teams reach a safe test in people sooner. That gain is not known yet.

**Hospitals.** Not a user in the first version. Whether test-site staff ever need it is not known yet.

**The problem.** Before a first test in people, a device team must hand the US regulator (FDA) a large, linked paper trail. Our reading; source not checked here. Our notes say teams often build it in loose spreadsheets.

- Time teams may lose on this paperwork: 12 to 18 months. **Teaching picture** (from our planning notes, not measured).
- Adviser fees per team: about $500,000. **Teaching picture** (from our planning notes, not measured).
- Another note says the software would remove those 12 to 18 months of paperwork. **Teaching picture** (a claim in our notes, not measured).
- An earlier draft also gave "6 to 12 months". We could not find that figure in our sources, so we dropped it.

**Why it is hard.** Our reading: three sets of rules ask for links that show if anything was changed. Source not checked here.

The three sets of rules:

- US quality rules for device makers (21 CFR 820). Since 2 February 2026 this is the QMSR (Quality Management System Regulation). It builds in ISO 13485, the international quality standard. **Public record** (the FDA's final rule, US Federal Register, 2 February 2024).
- An international standard for how medical-device software is built (IEC 62304). Source not checked here.
- US rules for electronic records and signatures (21 CFR Part 11). Source not checked here.

Every requirement must point to a lab test and a named person's sign-off. A change anywhere must show up everywhere.

## 3. The product

**Device.** There is no device. This is software only. It never touches a patient.

**Software.** A workbench on a computer, with four parts:

1. A list of requirements: what the device must do and must never do.
2. Lab test results attached to each requirement. These are bench tests (checks on the device in a lab, not in people).
3. Sign-offs: a named person agrees that a test shows a requirement is met.
4. A sealed bundle: the documents packed into one file, a ZIP file (one compressed file holding many).

The seal is a digital fingerprint. If anyone edits a file after sealing, the fingerprint no longer matches (planned; the outside test of seals is not done).

- Documents in one bundle: 14, a placeholder. **Our calculation** (our design; the list is not known yet).
- Only an early bundle builder exists, in our own code. Only we have tried it, on test data. No outside team has used it. The product seal is planned, not built. The seal in the trace map on the page is a page sketch, not the product. There is nothing for anyone outside to inspect yet.
- Which 14 documents are in the bundle: not known yet. Our source data does not list them.

**Trace map.** A chart that links each requirement to its test and its sign-off. A missing link is a gap.

**How it is used.** A team sets up one device program. It adds requirements, attaches lab results and collects sign-offs. When the trace map shows no gaps, it builds and downloads the sealed bundle.

## 4. Product UX

This whole section is our design proposal. No screen has been built for outside users or tested with them.

**Words we use on screens**

- **Gap:** a requirement with no test or no sign-off yet.
- **Device program:** one device and all its records. We always say "device program", never "program" alone.
- **Fingerprint:** a code that shows whether the file changed after sealing.

**Rules for every screen**

- One main action per screen, shown as the largest button. The one exception is Review: "Sign" and "Send back" are two equal buttons on purpose, so neither is nudged.
- Status is always in words, never by colour alone. Each gap is a striped box marked "no test yet" or "no sign-off yet".
- Nothing in the record can be deleted. A change makes a new version, and the old one stays readable.
- Every screen shows who is signed in and which device program is open.
- Signing always needs a live connection. A signature is never saved to send later.
- Every editing screen shows "Last saved at [time]" under its title, so people can see what an outage would cost.

**How a person learns a task has arrived**

- An in-app count on "My tasks" or "Waiting for me", such as "2 new".
- A short email alert: "You have 2 new tasks in IDE-Pilot QMS." It holds no record content, only a sign-in link.
- Each person can turn the email alert off. The in-app count always stays.
- Records themselves never move by email. Whether this is enough is not tested (see the guesses below).

**The people, in the order they meet the product**

1. Quality and regulatory lead: sets up the device program, owns the records, builds the bundle.
2. Engineer: attaches lab test results.
3. Reviewer: signs, or sends work back.
4. Outside regulatory adviser: reads and comments, never edits.

Patients and clinicians never see this software. It holds no patient data in the first version.

### Quality and regulatory lead (main user and buyer)

**First use (our guess: one afternoon; not tested)**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Sign in | Company name, and a note that every change is kept with who and when (proposed; not yet checked against the US electronic records rules) | Sign in |
| 2. Start a device program | Device working name, where it sits in the body, the rules it must follow | Create device program |
| 3. Invite the team | Each person's name, email, role (engineer, reviewer or adviser) and what that role can do. The lead must also name a backup lead, who can unpause the lead's account. Invites cannot be sent without one | Send invites |
| 4. Add requirements | An empty list with one example row, or a spreadsheet to bring in | Add requirement |
| 5. First trace map | Each requirement as a striped box marked "no test yet" or "no sign-off yet"; a count such as "12 gaps" | Assign the first gap |
| 6. Assign | The gap in plain words, a list of engineers, a due date | Assign to [name] |

**Daily use**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Today | Gaps left, items waiting to be signed, items sent back, changes since yesterday, adviser notes | Open the oldest item |
| 2. Trace map | Lines from each requirement to its test and sign-off; gaps striped and named. A "Show as table" switch gives the same map as a table: requirement, test, sign-off, status | Open the first gap |
| 3. Changes | What changed and which sign-offs now need a fresh look | Ask for re-check (sends each item back to the reviewer who signed it) |

**Before sending to the US regulator (FDA)**

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Bundle check | The documents, each "ready" or "missing parts", with what is missing. We plan 14, but this is a placeholder: the list is not known yet. The prototype uses 4 stub documents. Requirements fill the requirements list. Attached tests fill the test reports. Signatures fill the sign-off record. Links between them fill the trace map | Build bundle |
| 2. Sealed bundle | File name, date, who built it, the fingerprint (a code that shows whether the file changed after sealing) | Download bundle |
| 3. Share with adviser | Who will see it, read only, and the date access ends | Send read-only link |
| 3a. End adviser access (any time, or if the link went to the wrong person) | Our proposal, not decided. On the team list, beside each adviser: "End access now". Then: "End access for [name] now? They will stop seeing this device program at once. Their notes stay in the history." After: "Access ended for [name] at [time]." | End access now |
| 4. Check a bundle (any time later) | A place to drop a downloaded bundle ZIP; then "Seal intact" or "Seal broken. [file] has changed since sealing. Build a new bundle before sending." | Check bundle |

**Empty and finished screens (exact words)**

| Screen | What the screen shows | The one action |
|---|---|---|
| Today, with nothing waiting | "Nothing waiting. No items to sign, nothing sent back, no changes since yesterday." | Open trace map |
| Trace map with no gaps left | "No gaps left. Every requirement has a test and a sign-off. You can build the bundle." | Build bundle |
| Sealed bundle (the finish line) | "Done. This bundle is sealed. Any change from now on starts a new version." | Download bundle |
| My tasks, empty | "No tasks right now. New tasks from [lead's name] will appear here." | None needed |
| Waiting for me, empty | "Nothing to sign right now. New items will appear here." | None needed |

### Anyone invited: first sign-in

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Open the invite | The email names the company, the device program, the role and who sent it | Accept invite |
| 2. Set a password | "This invite is for [name], [role]. Not you? Close this page." A password box, typed twice | Set password |
| 3. First screen | Engineers land on "My tasks", reviewers on "Waiting for me", advisers on the read-only device program | Open the first item |

If an invite went to the wrong address, the lead presses "Cancel invite" on the team list. The link then says "This invite was cancelled." No records are shown.

### Engineer

| Step | What the screen shows | The one action |
|---|---|---|
| 1. My tasks | Requirements waiting for a lab result, oldest first; items sent back on top, marked "Sent back" | Open task |
| 2. Attach a result | The requirement in plain words, the test plan, a place to drop the file. A returned item shows a banner: "Sent back by [name]: [reason]" | Attach result |
| 3. Add a short note | What was tested and on which unit, in a few lines. A "Reviewer" choice, pre-filled with the first name on the device program's reviewer list. The engineer can pick another reviewer, but never themselves | Send for sign-off |
| 4. Sent | "Sent to [name]" and when it was sent. Until the reviewer signs or sends it back, a "Take back before signing" button shows | Back to my tasks |
| 5. Take back (only if sent with the wrong file or the wrong reviewer) | "Take back this item from [name]? It has not been signed. You can fix it and send it again." | Take back |
| 6. Taken back | "Taken back from [name]. Fix the file or the reviewer, then send again." The item returns to the top of "My tasks". The take-back stays in history | Open task |

If the reviewer already has the item open, their screen shows: "[engineer's name] took this item back. Nothing was signed." The sign and send-back buttons are switched off. Their one action is "Back to Waiting for me". Once signed, the item cannot be taken back; the reviewer must withdraw the signature instead.

### Reviewer who signs

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Waiting for me | Items to sign, with what changed since the last version. A re-check item is marked "Changed since you signed" | Open item |
| 2. Review | Requirement, test result and engineer's note, side by side. A re-check item also shows the old sign-off | Sign, or send back with a reason (two equal buttons, on purpose) |
| 3a. Sign | Name, date and time. The meaning of the signature, a fixed choice: "Reviewed" or "Approved". One sentence: "Your company treats this electronic signature like a handwritten one. You are confirming this test shows the requirement is met." This wording is not yet checked against the US electronic records rules (21 CFR Part 11). Password asked again | Confirm signature |
| 4a. Signed | "Signed by [name] at [time] as [meaning]. This cannot be edited. If you signed by mistake, withdraw it." | Next item |
| 3b. Send back | The item, and a reason box that must be filled in | Send back to [engineer] |
| 4b. Sent back | "Returned to [name] with your reason." | Next item |

### Outside regulatory adviser

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Invite link | Which device program, read only, and when access ends | Open device program |
| 2. Read | Trace map and documents; nothing can be changed, and there are no edit buttons | Open a document |
| 3. Comment | A note box kept apart from the records | Leave a note |
| 4. Reply | The lead can reply under the note. The adviser sees "Read by [lead's name] on [date]" and any reply | Reply |
| 5. Access ended (if the lead ends it early, or the end date passes) | "Your access to this device program has ended. Ask [lead's name] if you still need it." No records are shown | None needed |

### Handovers between people

Each handover is a named task with a sender, a receiver and a date. The receiver learns of it from the in-app count and the short email alert above. The record itself never travels by email.

1. **Lead to engineer.** The lead assigns a gap on the "Assign" screen. The engineer sees it in "My tasks" with the requirement in plain words and the due date.
2. **Engineer to reviewer.** "Send for sign-off" puts the item in the chosen reviewer's "Waiting for me". The lead sets the order of the reviewer list at set-up. The engineer sees "Sent to [name]".
3. **Reviewer back to engineer.** "Send back" needs a reason. The item returns to the top of the engineer's list with a "Sent back by [name]: [reason]" banner.
4. **Lead to adviser.** A read-only link with an end date. The adviser's notes come back to the lead's "Today" screen. The lead can reply, and the adviser sees when a note was read.
5. **Lead to reviewer (re-check).** "Ask for re-check" sends the item back to the reviewer who signed it. It appears in "Waiting for me" marked "Changed since you signed", with the old sign-off shown next to it.

### When something goes wrong: the words on screen

| What happened | Exact words on screen | Safe fallback |
|---|---|---|
| A requirement changed after sign-off | "Needs re-check. This requirement changed after it was signed." | Old sign-off kept in history; bundle blocked until signed again |
| "Build bundle" pressed while gaps remain | "Not built. 3 documents are missing parts. See list." | Nothing is built; the list of missing parts opens |
| A downloaded bundle was changed (found on the "Check a bundle" screen) | "Seal broken. [file] has changed since sealing. Build a new bundle before sending." | The changed copy is not accepted; the sealed original stays in history and can be downloaded again |
| A lab result file cannot be read | "We could not open this file. Your earlier version is still saved." | Earlier version kept; asks for a new file |
| The spreadsheet import cannot match columns | "We could not match 2 columns: [names]. Choose what each one holds, or skip it." | Nothing is imported until the columns are matched; the spreadsheet is not changed |
| Two people edit the same requirement | "[name] saved a change to this requirement at [time]. Your text is kept below. Compare, then save." | Nothing is overwritten; both versions stay in history |
| Password check fails at signing | "Not signed. The password did not match. You have 2 tries left." | Nothing is signed; the review stays open. A "Forgot password" link opens in a new tab, so the review is not lost |
| Third failed password | "Not signed. Your account is paused after 3 tries. [lead's name] has been told." | Nothing is signed; [lead's name] can unpause the account. If the lead is paused, the backup lead unpauses them. If both are paused: "No one here can unpause this account. Contact your company's system administrator." |
| The sign-in session times out | Warning first: "You will be signed out in 2 minutes. Your work is saved." Button: "Stay signed in" | Saved work is kept; after signing in again, the same item reopens |
| The session ends during signing | "Not signed. You were signed out. Sign in again to finish." | Nothing is signed; you can try again after signing in |
| The connection drops while editing | "Not saved yet. Last saved at [time]. Keep this page open. We will try again." | Work stays on screen and saves when the link returns. If the page is closed anyway, changes since "Last saved at [time]" are lost |
| The connection drops while signing | "Not signed. No connection. Try again when online." | Nothing is signed; a signature is never saved to send later |
| An invite link has expired | "This link has ended. Ask [lead's name] for a new one." | No records shown; the lead sees the request |
| An invite went to the wrong address | "This invite was cancelled." (after the lead presses "Cancel invite") | No records shown; the lead sends a new invite to the right address |
| A read-only link went to the wrong adviser | The lead presses "End access now" (see "End adviser access"). The adviser then sees "Your access to this device program has ended. Ask [lead's name] if you still need it." | No records shown from then on; the end is kept in the history. Our proposal, not decided |
| The adviser tries to change a record | "You can read and comment only. To change a record, ask [lead's name]." | Nothing changes; the note box is offered instead |
| Someone tries to sign their own test | "You added this result, so someone else must sign it." | The item goes to the next reviewer on the device program's list |
| No other reviewer is left | "No other reviewer can sign this. Ask [lead's name] to add one." | The item waits, unsigned, on the lead's "Today" screen |
| The lead is the only reviewer | "No other reviewer can sign this. Invite a reviewer to finish." | The item waits, unsigned; the button opens the invite screen |
| Signed the wrong item or by mistake | Button: "Withdraw my signature". Then: "Withdraw your signature on [item]? Give a reason. This makes a new version. Your old signature stays in the history." A reason box must be filled in, and the password is asked again. After: "Signature withdrawn by [name] at [time]. Reason: [reason]." | The old signature is never deleted; it stays in history, marked "Withdrawn". The item returns to "Waiting for me" unsigned, and the bundle waits until it is signed again. |
| A signature is withdrawn after its bundle was sealed or downloaded | On "Today" and on "Bundle check": "Sealed bundle [file] from [date] no longer matches the current records. [name] withdrew a signature in it. Build a new version before sending." | The old bundle is marked "Out of date" in the history, never deleted. Checking a downloaded copy says the same words |

### Accessibility for the real users

The users are office and lab staff, often tired near a deadline, sometimes reading long lists late in the day.

- Every action works with a keyboard alone, with a visible focus ring.
- Every status uses words, so screen-reader and colour-blind users get the same meaning.
- Striped gap boxes also carry text, such as "no test yet" or "no sign-off yet". We will check that the stripes have enough contrast for low vision.
- The trace map lines have a table twin: requirement, test, sign-off, status. Screen-reader and keyboard users read the table.
- Text can grow to twice its size without content being cut off.
- Long lists can be filtered to "only gaps" or "only mine", so a tired user sees less.
- A warning comes 2 minutes before the session times out, and work is saved first.
- Signing never happens by accident: it needs a chosen meaning and your password again.
- Buttons use words, such as "Send back", never codes or icons alone.

### Left out of the first version, and why

- **Live links to lab instruments.** Each lab differs. Files are enough to test the main idea.
- **Electronic sending to the US regulator (FDA).** It adds risk before we know the bundle is right.
- **Phone app.** Signing and long reviews happen at a desk.
- **Many device programs for one company.** One device program keeps the first screens simple.
- **Automatic writing of documents.** Records must come from named people, not be made up by software.
- **Rules of other countries.** US rules first, to keep one checklist.

### UX guesses not tested yet, and the cheapest test

| Guess | Cheapest test |
|---|---|
| Quality leads can set up a first device program in one afternoon | Paper prototype with 5 quality leads; time each one |
| A striped gap box with a word is read faster than a coloured dot | Show 5 quality leads both versions of one trace map; ask them to find the gaps |
| Reviewers accept typing a password at every signature | Clickable mock-up with 5 reviewers; ask what would make them skip it |
| Advisers prefer read-only links to emailed files | Ask 5 advisers to review a made-up bundle both ways |
| Engineers will write a short note with each result | Watch 5 engineers attach a made-up result; count notes left empty |
| The error words above are clear | Read each message to 5 users; ask them what they would do next |
| A team's real requirement spreadsheet can be brought in | Ask 5 quality leads for an anonymised sheet; match its columns to ours on paper |
| One device program per company is enough at first | Ask 10 quality leads how many device programs they run at once |
| People notice new tasks from the in-app count and a short email alert | Clickable mock-up with 5 engineers; add a task while they do other work, and see if they spot it |

## 5. First version scope

**In**

- One device program per company.
- Requirements, lab results, sign-offs and the trace map.
- A full history of every change, with who and when.
- The sealed bundle as one download (14 documents is a placeholder; the list is not known yet).
- Read-only access for outside advisers.

**Out**

- Direct links to lab instruments.
- Sending files to the US regulator (FDA) electronically.
- Patient data from tests in people.
- Rules of countries other than the US.
- Many programs or many companies in one account.

## 6. Path to approval, in plain words

**Is the software itself a medical device?** Our planning model gives two different answers.

- Our planning model says no premarket review by the US regulator (FDA) is needed, because it is quality software, not a device.
- The same model also names a 510(k) review. A 510(k) is a US regulator (FDA) review. It shows a device is like one already allowed for sale.
- We treat the answer as not known yet. A written opinion from a regulatory adviser comes first.

**What the software must meet either way.** Its electronic records and signatures must meet the US rules for them (21 CFR Part 11). This is our reading; source not checked here.

**Evidence it would need**

1. Written tests of the software itself, showing it does what it says each time.
2. A record of every change to the software.
3. Proof that a signature cannot be copied, moved or edited after the fact (to be tested).
4. A sample bundle, built for a made-up device, read by an independent regulatory adviser.
5. A pack that helps each buying team check the software for its own use.

**Payment.** Our plan: the buyer pays from its own budget; no insurer is involved. **Teaching picture** for the prices below.

## 7. Known vs not known yet

**Known**

- 21 CFR 820 (QMSR) is public record. The other two rule sets are named, but their sources are not checked here.
- Only an early bundle builder exists, in our own code. Only we have tried it, on test data. No outside team has used it. The product seal is planned, not built. The seal in the trace map on the page is a page sketch, not the product. There is nothing for anyone outside to inspect yet.

**Not known yet**

- Whether the software counts as a medical device (our data conflicts).
- Our data's claim, not checked: it links 7 tests in people to this idea, as examples of teams facing this paperwork. We cannot yet name the 7 registry numbers. None is ours. None uses this software.
- The list of the 14 documents.
- Whether a sealed bundle matches what reviewers at the US regulator (FDA) expect.
- Whether quality leads would trust a new tool with their records.
- Whether any team would pay, and how much.
- How long a team takes to set up its first program.
- What tools teams use today, and how ours compares.
- Whether the time and fee figures in section 2 hold for real teams. Our notes give 12 to 18 months and about $500,000; neither is measured.

**Money, all Teaching picture (examples from our planning model, not sales or forecasts)**

- Subscription: $2,500 to $6,000 a month per device program (example price, not live). **Teaching picture**
- One-time package to prepare for an early feedback meeting with the US regulator (FDA): $15,000 (example price, not live). **Teaching picture**
- Money needed before first income: $2.5 million (example figure from our planning model, not checked). **Teaching picture**
- Months to first income: not before month 9, when the milestones in section 9 hold the first price test. **Teaching picture** An older model input said 6; we no longer use it, because first volunteer use is months 6 to 9.

We dropped the model's five-year income figure. It had no customers, prices or uptake behind it, and nobody has paid for this idea.

## 8. Top risks and the cheapest first test

| Risk | Cheapest first test |
|---|---|
| Quality leads will not trust a new tool with legal records | Show a clickable mock-up to quality leads and ask what would stop them |
| The bundle does not match what reviewers expect | Build a bundle for a made-up device; pay an independent adviser to mark it up |
| Signatures or history fail the electronic records rules | Have an outside reviewer try to edit a sealed bundle and forge a signature, on test data |
| The software turns out to be a medical device | Get a written opinion from a regulatory adviser before building more |
| Existing quality software already does this well enough | List what each interviewed team uses today and where it fails them |
| Young companies cannot afford it | Offer the example prices on the mock-up and note who stops at which price |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Interviews with quality leads. A mock-up. A written opinion on device status. |
| 3 to 6 | A sample bundle for a made-up device, marked up by an independent adviser. Fix what it finds. |
| 6 to 9 | A first version used by one volunteer team on non-patient records. Outside test of seals and signatures. |
| 9 to 12 | A checking pack for buying teams. A first price test. |
| 12 to 18 | A second team with a different kind of device. Decide whether to continue, based on what we learned. |

## 10. Open questions for the owner

1. Our data names both "no premarket review" and a 510(k) review (see section 6). Which should we plan for until an adviser answers?
2. Which 14 documents does the bundle hold? Our sources do not list them.
3. Our data files this idea under chip design, with chip patent scores. Do those scores matter for software?
4. Our data links three real companies to this idea. Are they possible users or comparisons? None uses this software.
5. Should the software run on our servers or on each customer's computers? This changes the security work.
6. Who holds the keys that make the seal? The customer, us, or an outside service?
7. Our data names one large company as a possible buyer of the business. Should a plan this early mention it at all?
8. Our data says "first income in 6 months". The page now says "not before month 9" to match the milestones. Should the model input be changed too?

## 11. The public page, kept in step with this plan

The page at docs/startups/ide-pilot-qms.html follows the identity brief in IDENTITY.md (voice: exact, sober, checkable; mark: a thread through three eyelets, tied off).

- **Section order:** the claim; where a paper trail breaks; one record drawn; try the thread; four people, one record; the device question; what has a source and what is still a guess; the smallest first version; example prices; how this could fail; 18 months of plans.
- **Working trace map on the page.** Four made-up requirements. Attach a test, sign, then seal with a real SHA-256 fingerprint worked out in the browser. A sign-off reads "Signed: J. Ortiz (made-up reviewer)". Any change after sealing breaks the seal, from any button. Changing requirement 2 also sends its sign-off back to "needs re-check". It runs only on the page; nothing is saved or sent. It is a sketch of the idea, not the product, and the outside test of seals is not done.
- **Change shown where it happens.** When the seal breaks, the added words "within one second" in requirement 2 are bold and underlined, as are the changed fingerprint characters.
- **Who touches a record.** A short path in words, then two folds only: the quality lead's day and what errors say. A short note keeps the not-tested statements (screens, set-up time, signing words against 21 CFR Part 11) and names the nine cheap tests. The other screens, handovers and full test list stay in this plan, which is not published.
- **Left out on purpose** sits in the smallest first version: lab instrument links, sending to the FDA, a phone app, automatic writing of records.
- **Evidence labels.** The "where a paper trail breaks" section carries no label; its lines are marked "our reading; source not checked here". The example prices carry Teaching picture. On the page, the side panel names two labels: Public record (example: the FDA's final rule, US Federal Register, 2 February 2024) and Teaching picture. It says Our calculation is not used on the page. Our unmeasured guesses (adviser fees, 12 to 18 months, the 14 documents, one afternoon) carry no pill there; each sentence names them as a guess or placeholder.
- **Drawing.** The bench drawing, with the sealed bundle as the one part in colour and regulator review drawn as not done. Evidence label: Teaching picture.
