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
Automatic safety checks can stop the device.

## 2. Who it is for, and the problem

**Patients.** People with severe paralysis, or with ALS (a disease that slowly stops nerves from moving muscles). Many
lose the ability to type or speak.

**Clinicians.** Brain surgeons and the research teams who set up and tune brain implants at teaching hospitals.

**Buyers.** Teaching hospitals with brain surgery units, and groups that pay for tests in people (test sponsors).

**The problem.** Many existing brain implants lose signal quality over time. Some rely on a connector that sticks out
through the skull. Setting up a test in people and preparing papers for the US regulator (FDA) takes years.

**Why it is hard.** Three design rules pull against each other (all **Our calculation**):

- brain tissue must warm by less than 2.0 °C;
- the electric charge sent into tissue must stay inside known safety limits;
- the software must read over 1,000 channels (separate wire contacts) with under 15 thousandths of a second of delay.

## 3. The product

**Device (planned, not built).**

- An array of hair-thin wires placed in the outer layer of the brain.
- A sealed housing that holds the chips, with many wires passing through its sealed wall.
- How the signal leaves the head: not known yet. No choice has been made between a wireless link and a cable.
- Power source and battery: not known yet.

**Software (planned, not built).**

- A decoder: software that turns brain signals into commands, such as moving a cursor or picking a letter.
- The decoder adapts as signals slowly change from day to day (drift). Changes stay inside limits set in advance.
- Eight automatic safety checks (**Our calculation**) that can stop the device, for example when tissue warms too much.
- A folder of 14 documents (**Our calculation**) prepared in the form the US regulator (FDA) asks for before a test in people.

**How it is used.** A surgeon places the wires and housing in one operation. After healing, a research team tunes the
decoder with the patient. The patient then uses a screen to type or move a cursor by trying to move.

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff.

### Patient and carer

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Learn and decide | A plain booklet and short video: what surgery means, the risks, and that this is a test. | Ask the research team a question, or sign consent. |
| 2. First tuning session | A dot moves on screen. The patient tries to follow it by imagining moving a hand. | Try to follow the dot. |
| 3. Daily start | One large status: "Ready" or "Needs a short tune-up". How long a tune-up takes: not known yet. | Start. |
| 4. Typing board | Letters, plus three suggested next words. A spoken voice can read the text out. | Pick a letter or word. |
| 5. Done for the day | What was typed is saved. A reminder of the backup method. | Rest or switch off. |

**Accessibility.** Large targets and high contrast. Works with no hands. Text can be read aloud. A carer view mirrors the
screen. A backup way to communicate that does not use the implant (for example an eye-gaze board) is always offered.

**When something goes wrong.**

- A safety check stops the device. The screen says, in large words: "Paused for safety. You did nothing wrong. Your
  carer and research team have been told." It shows the backup method at once.
- The signal is weak. The screen says: "Signal is weak today. Try a short tune-up, or use the backup board."
- The screen loses its connection. The screen says: "Not connected. Your words so far are saved."

### Clinician (surgeon and research team)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Plan the operation | The patient's scans and where the wires would go. | Confirm the plan. |
| 2. Check during surgery | A grid of all wire contacts, each marked as clear signal, weak, or not checked. | Accept the placement. |
| 3. Tune the decoder | How well the decoder followed the patient during this session, as a simple line over time. | Save these settings. |
| 4. Weekly review | How much the signals drifted this week, and a log of every safety check that fired. | Approve or refuse a decoder update. |
| 5. Safety report | Which check fired, when, and the reading at that moment. | Restart the device, or keep it off and file a report. |

**Accessibility.** Works with keyboard only. Status never relies on colour alone: every state also has a word and a shape.

**When something goes wrong.** A safety check fires: an alert names the check and the reading in plain words. A contact
fails: it is drawn hatched with "not reading", never as zero. A decoder update would cross a preset limit: it is refused,
with the reason shown.

### Hospital and test sponsor (buyer)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Readiness check | The 14-document folder, each marked done, in progress, or not started. | Assign an owner to a missing document. |
| 2. Set up the site | Staff training, kit ordering, and the review board's approval status. | Book training. |
| 3. Running the test | Number of people taking part, harm reports, and device logs. | Export a report for the US regulator (FDA). |

**When something goes wrong.** A missing or out-of-date document is drawn hatched with the words "not done", never hidden.
A harm report opens a fixed checklist with a deadline.

## 5. First version scope

**In:**

- the wire array and sealed housing as bench prototypes;
- the decoder for cursor control and typing only;
- the eight safety checks, tested on a bench;
- the clinician tuning and review screens;
- the evidence folder for a first request to test in people.

**Out (for later):**

- speech synthesis (a spoken voice made from brain signals);
- sending signals back into the brain, such as a sense of touch;
- home use without a research team present;
- control of robot arms or wheelchairs;
- any sales.

## 6. Path to approval, in plain words

The data puts this idea in Class III: the US regulator's (FDA) highest-risk group, for permanent brain implants.

1. **Bench tests.** Heat, electric charge, sealing and software safety, all tested outside the body.
2. **Animal tests.** Tests that tissue tolerates the materials, and 90-day and 180-day studies in large animals.
   These must follow fixed public lab rules (**Public record**). Only a few labs can run them.
3. **Permission to test in people.** An IDE (investigational device exemption: permission to test an unapproved device in
   people) from the US regulator (FDA).
4. **A small early test in a few people.** Mainly to check safety.
5. **A larger test at several hospitals.** To show real benefit to patients.
6. **Full approval.** A PMA (premarket approval: the US regulator's full review for highest-risk devices).

**Typical length and cost for this path:** about 6.5 years and about $65 million (**Teaching picture**, planning medians;
real programmes vary widely).

**Evidence it needs:** bench heat and charge data, animal safety data and a written software change plan.
It also needs a quality system, and safety and benefit data from tests in people. A software change plan (a PCCP: a plan agreed in advance for how
self-updating software may change) would be needed for the adapting decoder.

**Getting paid.** Existing payment routes include a hospital payment group for brain surgery with a major implant
(MS-DRG 023), and an extra new-technology payment.
The extra amount is set device by device; one recent device won up to $2,171 per case (**Public record**).
No lasting Medicare payment category for brain implants of this kind exists yet; that is the main payment hurdle.

## 7. Known vs not known yet

**Known (Public record, about others, not us):**

- Research teams have decoded speech from wires in brain tissue in tests in people. One study reported 97.5% word accuracy
  in a person with ALS after 30 minutes of tuning (**Public record**).
- Real companies are further ahead. Neuralink and Paradromics are in early tests in people under US regulator (FDA)
  permission; neither is allowed for sale (**Public record**).
- Blackrock Neurotech sells a research recording system allowed for sale by the US regulator (FDA) through the 510(k) route
  (**Public record**). That route clears a device as close to one already on sale.

**Known (Our calculation, our model only):** the design rules in section 2, eight safety checks, a 14-document folder.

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
| Tissue warms past 2.0 °C (**Our calculation**) | A bench model in warm salt gel with temperature probes. |
| The adapting decoder changes in an unsafe way | Replay recorded brain signals through it and check it never crosses its limits. Suitable public data: not known yet. |
| Sealed housing parts take about 26 weeks to arrive and have few makers (**Teaching picture**) | Ask three makers for quotes and lead times now. |
| Crowded patents in wire arrays: crowding score 86 out of 100 (**Our calculation**) | A patent lawyer's review of the three most crowded areas. |
| No lasting payment for the device | Short talks with payment advisers to map it to existing payment groups. |
| Competitors are years ahead | Write down plainly what the safety checks and folder add that others lack; test it with five surgeons. |

**Money picture (Teaching picture, examples only):** $45,000 to $65,000 per implant kit, plus $600 a month for the
decoder and remote monitoring software. About $78 million and about 72 months before any first income.

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Confirm the first version scope. Build the bench heat model. Start the patent review. Get maker quotes.
- **Months 3 to 6.** Run the safety checks in software on recorded signals. Draft the evidence folder.
- **Months 6 to 12.** Build bench prototypes of the wire array and housing. Run heat and charge tests. Ask the US regulator
  (FDA) for an early pre-submission meeting.
- **Months 12 to 18.** Choose how the signal leaves the head. Book animal safety studies; slots take about 22 weeks
  (**Teaching picture**).

## 10. Open questions for the owner

1. Should the first version be the whole implant, or the safety checks and folder offered to existing implant makers?
2. Wireless link or cable through the skin for the first version?
3. Cursor and typing first, or speech first?
4. Which teaching hospital do we approach first, and who makes that contact?
5. How do we fund the roughly $78 million picture (**Teaching picture**): grants, investors, or both?
6. Should "OS" stay in the working name, since it needs explaining every time?
