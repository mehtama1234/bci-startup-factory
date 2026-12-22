# VagusPulse Bio: the end-to-end plan

This is our own untested idea. VagusPulse Bio is a working name we made up. It has not been tested in people.
No regulator has allowed it for sale. There are no customers, sales, partners or measured results.

Every figure carries one evidence label:

- **Public record**: from a public source.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: an example number for planning, not a sale or a result.

Sources used: the `vaguspulse-bio` entry in `docs/atlas_data/startups.json`, the other `docs/atlas_data/*.json` files
that mention it, `docs/memos/vaguspulse-bio.html` and `docs/decks/vaguspulse-bio.html`. Nothing else.

## 1. What it is, in one line

A small neck implant that pulses the vagus nerve to calm inflammation, setting each dose from the nerve's own reply,
with a separate heart-rate check that stops the pulses.

## 2. Who it is for, and the problem

- **Patients:** adults with rheumatoid arthritis (the immune system attacks the joints) or Crohn's disease (it attacks
  the gut).
- **Clinicians:** joint doctors (rheumatologists), gut doctors, and the neck or nerve surgeons who would place the
  implant.
- **Buyers:** specialist arthritis and bowel centres, health plans, and employers who pay their staff's health costs
  directly.

**The problem.** Many patients take biologic drugs, made from living cells. Our notes give an example cost of over
$60,000 a year per patient (Teaching picture). These drugs weaken the immune system. For many patients they stop
working over time.

**Why it is hard.** The vagus nerve also controls the voice box and slows the heart. Too strong a pulse causes a hoarse
voice or a dangerously slow heart. The dose must stay inside a narrow window.

## 3. The product

- **Nerve cuff.** A soft sleeve around the vagus nerve in the neck. It sends each pulse and records the nerve's reply.
- **Reply-guided dosing.** The nerve's combined electrical reply to a pulse is called an ECAP (evoked compound action
  potential). The implant adjusts each dose so the reply stays inside the window the doctor set.
- **Small implant.** A sealed metal case under the skin. It makes and times the pulses.
- **Heart-rate watchdog.** A separate check, apart from the dosing software, that stops all pulses if the heart slows
  below a safe line.
- **Clinician tablet.** Sets the dose window and shows each patient's history.
- **Patient app and tracking service.** A short daily symptom check and a dose record for the clinic.
- **Power.** Battery or outside charging: not known yet.

How it is used: a surgeon places the cuff and implant in a short operation in the neck, not on the skull. A doctor
sets the dose window at a clinic visit. The implant then gives doses on its own, and the patient answers a daily check.

## 4. Product UX

These screens are our design plan. None has been built or tested with users.

### Patient

| Step | What it shows | The one action |
|---|---|---|
| 1. Is this for me? | Who it may suit, the operation, and that it is not proven | Book a clinic talk |
| 2. Before the operation | What happens on the day, what to bring | Confirm the date |
| 3. Pair the app | The implant's name, once the clinic has switched it on | Press "This is my implant" |
| 4. Today | Whether today's dose ran, in words and a tick shape | Answer the daily symptom check |
| 5. Symptom check | Three questions: joint or gut pain, stiffness, tiredness | Send the answers |
| 6. Side effect report | Common side effects, such as a hoarse voice | Tell the clinic |

### Surgeon who places the implant

| Step | What it shows | The one action |
|---|---|---|
| 1. Cuff placed | Whether the cuff reads a clear nerve reply to a test pulse | Accept, or move the cuff |
| 2. Watchdog test | That the heart-rate check can stop pulses | Confirm the test passed |
| 3. Close | A summary for the patient record | Sign and hand over to the clinic |

### Joint or gut doctor

| Step | What it shows | The one action |
|---|---|---|
| 1. Set the window | Nerve replies at rising pulse strengths, with voice and heart limits | Choose the dose window |
| 2. Clinic list | Every patient, any stopped or paused dose at the top | Open a patient |
| 3. Patient history | Doses, nerve replies, watchdog stops, symptom answers over weeks | Change the window, or keep it |
| 4. Visit note | A short summary for the patient record | Save the note |

### Hospital buyer or health plan

| Step | What it shows | The one action |
|---|---|---|
| 1. Evidence summary | What is known and not known yet | Decide whether to talk further |
| 2. Cost comparison | Not known yet: the method is not chosen | None yet |

### Failure states (what the user sees)

- **Heart slowed:** "Dose stopped: your heart rate fell below the safe line. Your clinic has been told." Pulses stay off
  until a doctor checks.
- **No clear nerve reply:** "Dose paused: the implant could not read the nerve's reply." The history shows a hatched
  gap, never a zero.
- **App cannot reach the implant:** "No link to your implant. Hold the phone near your neck and try again."
- **Symptom check missed:** "No answers today." The clinic sees a gap, not a guessed score.
- **Low power:** not known yet; it depends on the power choice.

### Accessibility

- Many patients have painful, stiff hands: large buttons, and every answer can be spoken aloud.
- Alerts use words and a shape, never colour alone.
- Text can be enlarged; every screen works with a screen reader.
- The patient guide is in plain words and says plainly that the implant is not proven.

## 5. First version scope

**In**

- One nerve cuff and one small implant, for adults with rheumatoid arthritis.
- Doses set by the nerve's reply, inside a window the doctor chooses.
- The heart-rate watchdog.
- Clinician tablet, a simple patient app, the daily symptom check.

**Out**

- Crohn's disease, until the arthritis version has been tested.
- Children.
- Automatic changes to the dose window; only a doctor changes it.
- Wireless implants placed through a blood vessel. Published lab work points this way; it is out of scope.
- The cost comparison for buyers, until its method is checked.

## 6. Path to approval, in plain words

A lasting implant on a nerve is a highest-risk device for the US regulator (FDA). This group is called Class III.

1. **Permission to test.** The US regulator (FDA) must allow tests in people first. This is called an IDE
   (investigational device exemption).
2. **Full approval.** After the tests, the US regulator (FDA) decides on full approval, called PMA (premarket approval).

The nearest example: SetPoint Medical, a real company, has a neck implant for rheumatoid arthritis. It was approved by
the US regulator (FDA) on 30 July 2025, approval number P240039 (Public record). Its test in people, NCT04539964,
enrolled 242 adults against a sham and met its main goal (Public record). It is not ours.

**Evidence it would need**

- Bench tests of the cuff, the pulses and the watchdog shut-off.
- Proof that the sealed case keeps body fluid out for years.
- Tests that the materials are safe inside the body.
- Animal tests of nerve safety and the heart-rate stop.
- Software and cyber security records, and a quality system for making medical devices.
- A small first test in people, then a large test against a sham. A sham means some people get the implant switched
  off, and nobody knows who. Our notes say this large test (200 or more patients) is the main barrier (Teaching
  picture).

**Payment.** A payment code exists for placing a vagus nerve stimulator: CPT 64568 (Public record). CPT is the US list of
billing codes for medical procedures. Whether insurers would pay for this implant under it is not known yet.

## 7. Known vs not known yet

**Known**

| What | Figure | Label |
|---|---|---|
| Heart-rate watchdog line | Pulses stop below 45 beats a minute; computer model only | Our calculation |
| Wrong-fibre check | At most 6.5% stray activity in thin C-fibres (which can cause side effects); what the 6.5% counts is not recorded | Our calculation |
| Blood flow under the cuff | A model of blood flow in the nerve gave a ratio of 1.29; what it compares is not recorded | Our calculation |
| SetPoint Medical's implant | Approved by the US regulator (FDA), 30 July 2025, P240039 | Public record |
| SetPoint Medical's test in people | NCT04539964: 242 adults, against a sham, met its main goal | Public record |
| Linked public sources | Four are linked to this idea; three are lab work only, one is a medical meeting's programme | Public record |
| Example prices | Implant $32,000, plus $300 a month for dosing and tracking | Teaching picture |
| Example money to first sale | About $55 million over about 60 months | Teaching picture |
| Example part waits | Sealed case connectors about 26 weeks; custom chips about 24 weeks | Teaching picture |
| Example operation | About 45 minutes, without an overnight stay | Teaching picture |
| Payment code for the operation | CPT 64568 exists for placing a vagus nerve stimulator; its use here is untested | Public record |

**Not known yet**

- Whether reply-guided dosing calms inflammation in any person.
- Whether the nerve's reply stays clear for years as scar tissue grows round the cuff.
- Power source: battery or outside charging.
- Cost to make the implant.
- Test sites. Our notes list two US academic centres as possible sites; none has been approached.
- Whether patents block the cuff, the reply sensing or the shut-off.
- How a buyer cost comparison would be worked out.

## 8. Top risks and a cheap first test for each

| Risk | Cheapest first test |
|---|---|
| The nerve's reply is too faint to read inside the body | Record replies on a bench nerve model with body-like noise, before any animal |
| The watchdog reacts too slowly | Play recorded slow-heart signals into a bench unit and time each stop |
| Pulses reach the voice nerve fibres | Check the computer model against published nerve maps |
| It adds little over SetPoint Medical's approved implant | Ten interviews with joint doctors on what reply-guided dosing would change |
| Buyers will not pay up front | Ten interviews with health plans and employers before building a cost model |
| Patents block the design | A patent search on cuffs, reply sensing and heart shut-offs |
| Sealed case parts arrive late | Ask two suppliers for lead times early (example: about 26 weeks, Teaching picture) |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Bench nerve model; doctor and buyer interviews; patent search |
| 3 to 6 | First lab cuff and pulse unit; watchdog timed on the bench |
| 6 to 9 | Choose the power source; first screens tested on paper with doctors and patients |
| 9 to 12 | An early meeting with the US regulator (FDA); quality system started |
| 12 to 18 | First animal safety tests planned; sealed case samples ordered early |

## 10. Open questions for the owner

1. What does the 1.29 blood-flow ratio compare, and what line counts as safe?
2. Who chose the 45 beats a minute watchdog line and the 6.5% wrong-fibre limit, and on what basis?
3. Battery or outside charging for the first version?
4. Rheumatoid arthritis first, or Crohn's disease first?
5. What would reply-guided dosing do better than SetPoint Medical's approved implant, in a way a doctor would notice?
6. Should the first version share a sealed case and chip with our other implant ideas, as our supply notes suggest?
7. Which test sites should we approach, and when?
