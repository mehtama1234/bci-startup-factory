# IDE-Pilot QMS: end-to-end plan

This is our own untested idea. IDE-Pilot QMS is a working name we made up. It is a plan, not a product for sale.
No outside team has used it. Nothing here is a sales, approval or results claim.

Evidence labels used below (one per figure):

- **Public record**: from a public source, such as the public list of tests in people.
- **Our calculation**: our own design or engineering numbers, never measured with a real team.
- **Teaching picture**: example money numbers from our planning model, not real sales.

Words used in the name:

- **IDE** (investigational device exemption): the US regulator's (FDA) permission to test an unapproved device in people.
- **QMS** (quality management system): the rules and records a device maker keeps to show it builds devices safely.

Sources: our atlas entry for this idea, the linked atlas data files, our memo and our deck for it. Nothing else.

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

**The problem.** Before a first test in people, a device team must hand the US regulator (FDA) a large, linked paper trail. Our notes say teams often build it in loose spreadsheets.

- Time lost per team: 12 to 18 months. **Teaching picture** (from our planning model, not measured).
- Adviser fees per team: about $500,000. **Teaching picture** (from our planning model, not measured).
- Our data does not agree with itself here. Another field says the software would save 6 to 12 months of adviser fees. **Teaching picture**

**Why it is hard.** Three sets of rules ask for links that show if anything was changed:

- US quality rules for device makers (21 CFR 820).
- An international standard for how medical-device software is built (IEC 62304).
- US rules for electronic records and signatures (21 CFR Part 11).

Every requirement must point to a lab test and a named person's sign-off. A change anywhere must show up everywhere.

## 3. The product

**Device.** There is no device. This is software only. It never touches a patient.

**Software.** A workbench on a computer, with four parts:

1. A list of requirements: what the device must do and must never do.
2. Lab test results attached to each requirement. These are bench tests (checks on the device in a lab, not in people).
3. Sign-offs: a named person agrees that a test shows a requirement is met.
4. A sealed bundle: the documents packed into one file, a ZIP file (one compressed file holding many).

The seal is a digital fingerprint. If anyone edits a file after sealing, the fingerprint no longer matches.

- Documents in one bundle: 14. **Our calculation** (our design).
- Our notes describe an early version that builds this bundle using only Python's standard parts (Python is a programming language). It has not been used by any outside team.
- Which 14 documents are in the bundle: not known yet. Our source data does not list them.

**Trace map.** A chart that links each requirement to its test and its sign-off. A missing link is a gap.

**How it is used.** A team sets up one device program. It adds requirements, attaches lab results and collects sign-offs. When the trace map shows no gaps, it builds and downloads the sealed bundle.

## 4. Product UX

Each screen has one main action. Status is always shown in words, never by colour alone. Gaps are hatched and named.

### Quality and regulatory lead (main user and buyer)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Sign in | Company name, a short note that records are kept with a full history | Sign in |
| 2. Start a device program | Device working name, where it sits in the body, the rules it follows | Create program |
| 3. Requirements | Each requirement in a row, with "linked" or "no test yet" in words | Add requirement |
| 4. Trace map | Lines from each requirement to its test and sign-off; gaps hatched and labelled | Open the first gap |
| 5. Bundle check | The 14 documents, each "ready" or "missing parts", with what is missing | Build bundle |
| 6. Sealed bundle | File name, date, who built it, the fingerprint | Download bundle |
| Daily: changes | What changed since yesterday and which sign-offs now need a fresh look | Ask for re-check |

### Engineer

| Step | What the screen shows | The one action |
|---|---|---|
| 1. My tasks | Requirements waiting for a lab result, oldest first | Open task |
| 2. Attach a result | The requirement in plain words, the test plan, a file drop area | Attach result |
| 3. Sent for sign-off | Who will review it and when it was sent | Back to my tasks |

### Reviewer who signs

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Waiting for me | Items to sign, with what changed since the last version | Open item |
| 2. Review | Requirement, test result and the engineer's note, side by side | Sign or send back |
| 3. Sign | Name, date and time, and a box for the reason for signing; password asked again | Confirm signature |

### Outside regulatory adviser

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Invite link | Which program, read only, and when access ends | Open program |
| 2. Read and comment | The trace map and documents; comments stay apart from the records | Leave a note |

### Accessibility

- Every action works with a keyboard alone.
- Every status uses words, so a screen reader and a colour-blind reader get the same meaning.
- Hatched gaps also carry text, such as "no test yet".
- Text can grow to twice its size without content being cut off.

### When something goes wrong

- **A requirement changes after sign-off.** Its test and sign-off show "needs re-check" in words, hatched. The bundle cannot be built until they are re-signed.
- **A file was changed after sealing.** The bundle shows "seal broken", the file name and the date. It cannot be sent until it is rebuilt.
- **A lab result file cannot be read.** The screen says why, keeps the earlier version and asks for a new file.
- **A signature fails the password check.** Nothing is signed. The screen says so and records the failed attempt.
- **The connection drops.** The screen says work is not saved yet and keeps it on the screen until it saves.

## 5. First version scope

**In**

- One device program per company.
- Requirements, lab results, sign-offs and the trace map.
- A full history of every change, with who and when.
- The sealed 14-document bundle as one download.
- Read-only access for outside advisers.

**Out**

- Direct links to lab instruments.
- Sending files to the US regulator (FDA) electronically.
- Patient data from tests in people.
- Rules of countries other than the US.
- Many programs or many companies in one account.

## 6. Path to approval, in plain words

**Is the software itself a medical device?** Our data disagrees with itself.

- One field says no premarket review by the US regulator (FDA) is needed, because it is quality software, not a device.
- Another field names the 510(k) path (a review showing a device is like one already allowed for sale).
- We treat the answer as not known yet. A written opinion from a regulatory adviser comes first.

**What the software must meet either way.** Its electronic records and signatures must meet the US rules for them (21 CFR Part 11).

**Evidence it would need**

1. Written tests of the software itself, showing it does what it says each time.
2. A record of every change to the software.
3. Proof that a signature cannot be copied, moved or edited after the fact.
4. A sample bundle, built for a made-up device, read by an independent regulatory adviser.
5. A pack that helps each buying team check the software for its own use.

**Payment.** No insurer pays for this. The buyer pays from its own budget. **Teaching picture** for the prices below.

## 7. Known vs not known yet

**Known**

- The US rules named above exist and are public.
- Tests in people our data links to this idea, as examples of teams facing this paperwork: 7. **Public record** (registered on the public list of tests in people). None is ours. None uses this software.
- Our notes describe an early version of the workbench. No outside team has used it.

**Not known yet**

- Whether the software counts as a medical device (our data conflicts).
- The list of the 14 documents.
- Whether a sealed bundle matches what reviewers at the US regulator (FDA) expect.
- Whether quality leads would trust a new tool with their records.
- Whether any team would pay, and how much.
- How long a team takes to set up its first program.
- What tools teams use today, and how ours compares.
- Whether the time and fee figures in section 2 hold for real teams. Our data gives both 12 to 18 months and 6 to 12 months.

**Money, all Teaching picture (examples from our planning model, not sales or forecasts)**

- Subscription: $2,500 to $6,000 a month per device program. **Teaching picture**
- One-time package to prepare for an early feedback meeting with the US regulator (FDA): $15,000. **Teaching picture**
- Money needed before first income: $2.5 million. **Teaching picture**
- Months to first income: 6. **Teaching picture**
- Yearly subscription income after five years: $24 million. **Teaching picture**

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

1. Our data names both "no premarket review" and the 510(k) path. Which should we plan for until an adviser answers?
2. Which 14 documents does the bundle hold? Our sources do not list them.
3. Our data files this idea under chip design, with chip patent scores. Do those scores matter for software?
4. Our data links three real companies to this idea. Are they possible users or comparisons? None uses this software.
5. Should the software run on our servers or on each customer's computers? This changes the security work.
6. Who holds the keys that make the seal? The customer, us, or an outside service?
7. Our data names one large company as a possible buyer of the business. Should a plan this early mention it at all?
8. Our data says "first income in 6 months". Should we keep that example, given nothing has been tested?
