# BarrierSonix BBB: end-to-end plan

BarrierSonix BBB is a working name. BBB stands for blood-brain barrier: a tight lining in the brain's blood vessels
that keeps most drugs out. This is our untested idea. It is not a company with products. It has not been tested in
people. It is not allowed for sale by the US regulator (FDA).

Every figure carries one evidence label:

- **Public record**: from a public source, such as a public list of tests in people or a published study.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: example numbers or drawings for planning, not real hardware, sales or prices.

Sources used: the `barriersonix-bbb` entry in `docs/atlas_data/startups.json`, other `docs/atlas_data/*.json` files
that mention it, `docs/memos/barriersonix-bbb.html` and `docs/decks/barriersonix-bbb.html`. Anything else is marked
"not known yet".

## 1. What it is, in one line

A sound cap and a pack of tiny gas bubbles that open the brain's blood barrier for about 12 hours (**Our calculation**; never measured in a person). A cancer drug can then
reach a brain tumor. A listener in the cap is meant to hear the bubbles and turn the sound down before it becomes unsafe (not built).

## 2. Who it is for, and the problem

**Patients.** Adults with brain tumors. Later, people with Alzheimer's disease. Their drugs often cannot reach the
brain in useful amounts.

**Clinicians.** Cancer doctors who treat brain tumors, and the nurses who give drugs through a drip. They work in outpatient
clinics, where the patient goes home the same day.

**Buyers.** Brain cancer centers, and drug makers whose brain drugs cannot cross the barrier well. Groups of hospitals
that run brain tumor tests together are a third route (all from our planning notes).

**The problem.** Our planning notes say about 98% of brain cancer and Alzheimer's drugs cannot cross the barrier in
high enough amounts. This is an unsourced claim from our planning notes; not known yet. We need a public source, or we drop it.

**Why it is hard.** Sound and bubbles must stay in a narrow zone. Too weak, and the barrier stays shut. Too strong,
and small bleeds in the brain can happen.

## 3. The product

**Device (planned, not built).**

- A sound ring that rests on the scalp and sends short pulses of ultrasound (sound too high to hear) through the skull.
- An echo listener at the centre of the ring: a small microphone that hears the faint sound bubbles make as they
  swell and shrink. This is the part we would design first.
- A clinic console on a cart that sets the sound level and shows the echo as a live trace.
- A sterile bubble kit, used once, given into a vein before each treatment.
- How the cap is aimed at the tumor without a large scanner: not known yet.
- Whether we make our own bubbles or buy existing ones: not known yet.

**Software (planned, not built).**

- Control software that would turn the sound down at once, or stops it, when the echo shows bubbles near bursting.
- By our model, the planned software would aim to keep a sound-strength score, the mechanical index, between 0.30
  and 0.80 (**Our calculation**). This has never been tested. The mechanical index measures how hard the sound pushes on the bubbles.
- Our model estimates the barrier closes again about 12 hours after treatment (**Our calculation**; never measured in
  a person).
- Treatment logs for the clinic, the drug maker and the test in people.

**How it is used.** A nurse places a drip. The cap goes on with gel. Bubbles go into the vein, the sound runs, and
the cancer drug is given while the barrier is open. Our planning goal is a 15-minute outpatient visit
(our planning goal, never measured).

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff. Every screen, word and
timing below is planned and untested.

### Rules for every screen

- There are two screens at the chair. The nurse uses the console screen on the cart. The patient sees a separate
  tablet on an arm beside the chair.
- One main action on each screen. A big **Stop** sits beside it on every console screen.
- Only the nurse's console moves the visit forward. The patient tablet shows words; the patient's one control is the
  stop ball.
- Safety beats speed. The system turns sound down by itself; a person never has to race it.
- Plain words on screen. No codes, no numbers the user must decode alone. The patient never sees nurse words such as
  "the line". In nurse words, "the line" is the sound level our safe limits say must not be crossed.
- Status shown three ways: a word, a shape and a colour. Never colour alone. The status set to build: Ready (circle),
  Running (triangle), Turned down (down arrow), Paused (two bars), Stopped (square).
- Each handover between people is a screen, a card or an object, not only a spoken message.

### Who uses it

| Person | Where | What they need most |
|---|---|---|
| Patient, often with a carer | Clinic chair, then home | To know what will happen, and to stop it at any time |
| Cancer doctor | Clinic office, before the visit; reachable by pager during it | To set the target and the drug window once, then trust it |
| Treatment nurse | Beside the chair, often busy | To run the visit with gloves on, while watching the patient |
| Cancer center lead (buyer) | Office | To see if the room, staff and kits are ready |
| Drug maker study team (sponsor) | Remote | Clean treatment logs from every site, with no patient names |

### The patient

**First use: the leaflet and consent, at an earlier visit.**

1. **Leaflet from the cancer team.** Shows what happens and the risks, in plain words and pictures. Action: ask to
   join the test. The risk words would read:
   "The sound could cause small bleeds in the brain. This test is to find out if it is safe. It may not help you."
2. **What it feels like.** The leaflet says what we expect, marked as not known yet where it is. Whether you hear
   clicks: not known yet. Whether you feel warmth: not known yet. Whether hair must be shaved: not known yet,
   because it depends on how the cap is aimed. Total time in the chair: not known yet. Our planning goal is a
   15-minute visit, never measured.
3. **Consent.** A study nurse or doctor explains it in person. It comes on screen, on paper, and can be read aloud.
   It says this is a test of an unproven device with a drug. Action: sign or decline, on paper or on screen.
   Declining never changes the patient's usual care, and the form says so.
4. **Practice with the stop ball.** The nurse hands over the ball. Action: squeeze it once, to feel it work.

**Each treatment day.** The patient tablet shows each step. The nurse's console moves it on.

1. **Welcome.** The tablet shows the patient's first name and the four steps ahead: drip, cap, sound, rest. The
   patient tells the nurse when they are ready. Action: the nurse taps **Patient ready** on the console.
2. **Cap fitting.** The tablet shows a ring that fills in when the cap touches well. The nurse asks if it is
   comfortable. Action: the nurse ticks **Cap comfortable** on the check list.
3. **Treatment.** The tablet shows time left in large numbers, and "You can stop at any time." Action: the patient
   squeezes the stop ball, only if they want to.
4. **Rest and drug.** The tablet shows "Sound finished. Your drug is going in now." Action: none; rest.
5. **Going home card.** A printed card and a text message. It lists signs to report, such as a bad headache, and one
   phone number. It says: "If you cannot speak, or cannot move one side, call 911 now. For a bad headache, being sick
   or new weakness, call this number now. If no one answers, call 911." Action: call if a sign appears.

**Between visits.** The card says when the next visit is. How many visits a course needs is not known yet.

### The cancer doctor

**First use, per patient.**

1. **Plan.** Shows the tumor on the patient's latest brain scan. Action: mark the target spot. How the mark is turned
   into cap aim is not known yet (see the assumptions table).
2. **Drug window.** Shows the planned drug and when to give it while the barrier is open, as [window]. Action:
   confirm.
3. **Sign the plan.** Shows a one-page summary. Action: sign. The plan is then locked and sent to the nurse's list.

**During a visit, only if paged.** The pager message says "[Patient first name], chair [number]: treatment stopped
for safety." Action: come to the chair or call the nurse.

**After each visit.**

1. **Record.** Shows the saved log: sound level, echo, any automatic turn-downs and the drug time. Action: sign it.

### The treatment nurse

**First use.** A 20-minute practice mode with a dummy head and recorded echoes (planned length; untested). No
patient can be treated until it is passed.

**Each visit.**

1. **Today's list.** Shows booked patients with a signed plan. Action: open the next patient.
2. **Patient ready.** Shows the patient's name and photo, and asks "Has the patient said they are ready?" Action:
   tap **Patient ready**.
3. **Confirm the target.** Placeholder until cap aiming is decided. Shows the doctor's marked spot beside the cap's
   planned aim, and "Does the cap match the plan?" Action: tap **Target matches**.
4. **Check.** Shows a five-item list: no scalp wounds, drip in place, cap touching, cap comfortable, bubble kit
   scanned. Action: start the bubbles. The start button stays grey until all five are ticked and the target matches.
5. **Live.** Shows the echo as a trace inside a marked safe band, and time left. Action: Stop, if needed. A nurse
   Stop opens the restart screen below.
6. **Give the drug.** Shows a countdown for the drug window, [window] long. Action: mark the drug as given.
7. **Hand back.** Shows a short note for the doctor, prints the going home card and sends the text. Action: close the visit.

**Restart, after the patient or nurse stops.** Shows "Sound is off. Ask the patient if they want to go on." It
names who pressed stop.
Action: **Restart** or **End visit**. Restart needs the check list again. End visit goes to **Hand back**, and the
visit is logged as stopped by the patient or by the nurse. Whether the drug is still given: not known yet. Whether a restart needs a second kit or a
second bubble dose is not known yet.

**Resume, after a pause.** Opens after a pause for "Cap not touching well" or "Patient moves or the cap slips".
It opens once the cap is refitted, **Target matches** is tapped and the check list is redone. Action: **Resume**,
which returns to **Live**.

**Visit stopped, after a safety stop.** Opens after "Echo near the line three times in one visit". Shows the reason
and that the doctor was paged. Sound stays off for this visit. The going home card prints and the text is sent, because bubbles and sound were already given. This is our proposal, not decided.
Action: **Close the visit**.

**Visit ended, after the drug window closes.** Opens after "Drug window ran out". Shows the reason: no drug was given
this visit. The going home card prints and the text is sent, because bubbles and sound were already given. This is our proposal, not decided.
Action: **Close the visit**.

### The handovers

| From | To | How it is handed over |
|---|---|---|
| Doctor | Nurse | The signed plan appears on the nurse's list. No signed plan, no treatment. |
| Nurse | Patient | The nurse hands over the stop ball and the patient squeezes it once to practise. |
| Patient | Nurse | The patient says "ready"; the nurse taps **Patient ready**. The tablet moves on. |
| Nurse | Doctor, during a visit | **Page the doctor** button, after a safety stop. |
| Clinic | Patient at home | The going home card and text message, with one number to call. Every visit that gave bubbles gets them, even after a safety stop or a closed drug window. This is our proposal, not decided. |
| Nurse | Doctor, after a visit | The visit record waits on the doctor's list until signed. |
| Clinic | Drug maker | Signed logs go to the study team with no names, once a day. |

### The cancer center that buys it

1. **What you need.** Shows the room, staff and training needed. Action: book a call with us.
2. **Set-up and training.** Shows a checklist for each staff member. Action: mark training done.
3. **Day view.** Shows booked treatments and bubble kits in stock. Action: order more kits.
4. **Month view.** Shows treatments run and any stopped early, with reasons. Action: download the report.

### The drug maker running a test

1. **Study set-up.** Shows the sound plan and drug timing for every site. Action: lock the plan.
2. **Site view.** Shows treatments done at each hospital, with no patient names. Action: flag a site for review.
3. **Data export.** Shows every signed log in one file. Action: send it to the study team.

### When something goes wrong

The exact words on screen are our proposal. The safe fallback is what the system does without being asked.
The drug window is the time in which the drug must be given. "[window]" means its length, which is not known yet. The 12-hour figure is an unmeasured model output
(**Our calculation**), so it cannot set the window.
"[minutes left]" means the time left in the drug window.

| What happens | Nurse console says | Patient tablet says | Safe fallback |
|---|---|---|---|
| Bubbles near bursting | "Sound lowered. The echo was near the line." | "The machine made a small change. The machine does this by itself to keep you safe. Your nurse is watching. You can stop at any time." | Sound turns down by itself. Treatment goes on if the echo settles. |
| Echo near the line three times in one visit (the number three is our proposal, not tested) | "Treatment stopped for safety. Page the doctor." with a **Page the doctor** button | "The sound has stopped. Your nurse is right here and is calling your doctor." | Sound stops for this visit. The log is flagged. Next screen: **Visit stopped**, showing the reason. The going home card prints and the text is sent. Action: **Close the visit**. Whether the drug is still given after a safety stop: not known yet. |
| No echo heard | "No bubbles heard. Check the drip and the cap." | "Paused for a quick check. Your nurse is right here." | Sound stops. It cannot restart until the check list is done again. |
| Cap not touching well | "The cap is not touching well. Please refit it." | "Your nurse is adjusting the cap." | Treatment will not start, or pauses. The nurse refits the cap, taps **Target matches** and redoes the check list. Then the **Resume** screen returns to **Live**. |
| Patient moves or the cap slips | "The cap has moved. Sound paused. Refit and confirm the target." | "Paused. Please keep still while your nurse adjusts the cap." | Sound pauses. The nurse refits the cap, taps **Target matches** (placeholder screen) and redoes the check list. Then the **Resume** screen returns to **Live**. |
| Kit expired or already used | "This kit cannot be used. It expired on [date]." or "This kit was used before." | Nothing changes. | The start button stays grey. |
| Patient squeezes stop | "Patient pressed stop. Sound is off. Ask if they want to go on." **Restart** / **End visit** | "Stopped. Your nurse is right here." | Sound stops at once. Only the nurse can restart, after asking the patient. |
| Drug window running out | "Give the drug in the next [minutes left], or skip this visit." | "Your nurse is getting your drug ready. Your nurse is right here." | Nothing gets louder. If time runs out, the next row applies. |
| Drug window ran out | "The drug window has closed. No drug was given this visit." with a **Close the visit** button | "Today's visit is ending. Your nurse is right here." | No sound starts again. The visit is logged as no drug given. Next screen: **Visit ended**, showing the reason. The going home card prints and the text is sent. Action: **Close the visit**. |
| Console freezes or loses power | Screen blank. The paper card reads "If the screen goes blank, press the Stop button on the console. Then take the cap off and page the doctor." | Tablet blank. The nurse tells the patient: "I am taking the cap off. I am right here." | Do not assume sound has stopped. Taking the cap off is the safe step whatever is decided. Proposed, pending open question 9: the cap cuts sound by itself if it loses the console. |
| Stop ball unplugged, flat or not responding | "The stop ball is not working. Sound will not start." | "Paused. Your nurse is checking your stop ball." | Proposed: sound will not start, or pauses, until the ball works. Whether a spare ball is kept: not known yet. |
| Patient tablet goes blank or loses connection | "The patient screen is not connected." | Tablet blank. The nurse tells the patient: "Your screen has stopped. I am right here, and you can still squeeze the ball to stop." | Whether sound pauses too: not known yet. |
| Bad headache after going home | Not shown. | Card: "If you cannot speak, or cannot move one side, call 911 [local emergency number] now. For a bad headache, being sick or new weakness, call this number now. If no one answers, call 911 [local emergency number]." | The number reaches the cancer team on call. Who answers at night is open question 8. |

### Access, for the real users

- **Patients with a brain tumor.** Some have weakness in one hand, blurred sight or tire fast. The stop button is a
  large soft squeeze ball that works with either hand.
- **Patients who cannot press.** The nurse watches throughout and presses Stop. Proposed, pending open question 7: a
  spoken word agreed beforehand also counts as a stop request.
- **Memory and confusion.** These are common with brain tumors. A carer may stay at the chair. The nurse repeats the
  stop practice at every visit.
- **Low vision.** Patient screens use very large text and strong contrast. The nurse also reads each step aloud. The
  consent comes on paper and can be read aloud.
- **Hair, wounds and scars.** "No scalp wounds" is the first tick on the nurse's check list, before gel goes on.
- **Nurses with gloves on.** Big touch areas that work with gloves, plus a real Stop button on the console.
- **A busy clinic.** The live screen reads from 2 metres away. Status is a word and a shape, not just a colour.
- **Carers and languages.** Leaflet and going home card come in more than one language. A carer gets a copy.
- **Console software.** Screen reader labels on every control.

### Left out of the first version, and why

- **A patient app.** A card and a text message are enough for a first test, and easier to check.
- **The live echo trace on the patient tablet.** It could worry people and it needs training to read.
- **Remote control from another room.** A nurse must be beside the patient while sound runs.
- **Planning on the console.** Targets are set once by the doctor, away from the busy chair.
- **Live data streaming to the drug maker.** A daily signed log is safer and simpler.
- **Several targets or several drugs in one visit.** One target and one drug keep the screens simple.

### UX assumptions not tested yet, and the cheapest test for each

| Assumption | Cheapest test |
|---|---|
| Patients understand the leaflet and consent | Read-back test with 5 carers from a brain tumor charity: can they explain it in their own words? |
| Patients with memory problems can follow the steps and the stop | Read-back with 5 patients who have memory problems, with a carer present |
| A squeeze ball works for patients with a weak hand | Try three button shapes with 5 people with one-sided weakness, no device attached |
| Nurses can run the check list with gloves in under 2 minutes | Paper prototype on a cart with 5 oncology nurses, timed |
| The live screen reads from 2 metres | Print the screen full size; ask 5 nurses to read the status from across a room |
| Plain error words lead to the right action | Show 5 nurses each error card and ask what they would do next |
| The patient lines calm people and do not confuse them | Show the patient lines to 5 carers and ask what they think is happening |
| The doctor's mark can be turned into cap aim, and the nurse can confirm it | Not testable until cap aiming is decided (open question 2). First: sketch the confirm screen with 3 nurses |
| Doctors accept signing the plan away from the chair | Walk through paper screens with 3 brain tumor doctors |
| A daily log is enough for drug makers | Show a sample log file to 2 drug maker study teams and ask what is missing |
| A drug window countdown helps, not harms | Role-play a visit with 3 nurses, with and without the countdown |

## 5. First version scope

**In.**

- One sound cap with its echo listener, one console and the single-use bubble kit.
- Automatic turn-down and stop when the echo nears the line.
- One illness and one partner drug. We lean toward brain tumors, because the buyer list starts with cancer centers.
  This is not decided.
- Treatment logs for the clinic and the test in people.

**Out.**

- Alzheimer's disease, until brain tumor work is further on.
- Several targets in one treatment.
- Destroying tissue with heat, as some large scanner-based systems do.
- Use outside a hospital clinic.

## 6. Path to approval, in plain words

Nothing has been filed with any regulator. Our notes place the idea in Class III, the highest risk group at the US
regulator (FDA). It could also count as a drug and a device used together, depending on how it is labelled.

1. **Bench and animal tests.** Measure sound strength in skull models. Check safety in large animals in a certified
   lab. Our notes say these labs are few, with long waits.
2. **Permission to test in people.** From the US regulator (FDA), called an investigational device exemption. First a
   small safety test, then a larger one.
3. **Full approval request.** Called premarket approval at the US regulator (FDA). It needs proof that the device plus
   the drug helps patients, for example by longer life.

**Evidence it would need.**

- Bench data on sound strength, warming and electrical safety.
- Proof the software turns the sound down before the line, every time.
- Animal safety data showing no bleeding.
- A large test in people that shows longer life or another clear gain, run with a drug maker.

**Real tests nearby (Public record).**

- Carthera, SonoCloud-9: a skull implant in a large test against usual care for returning brain cancer. About 560
  people planned.
- Insightec, Exablate: finished an early barrier-opening test in Alzheimer's (US trial registry number NCT03671889).
  Still testing it in lung cancer that has spread to the brain (NCT05317858). Public record.
- A 2016 published study: pulsed sound and bubbles opened the barrier for a short time in people with brain tumors.

**Who would pay.** An existing payment code covers sound that destroys tissue, not barrier opening (**Public
record**). A new or wider code would be needed. Our view, not public record: extra short-term payments for new outpatient
devices may help in the meantime.

**Real companies, for comparison only (Public record).**

- Insightec: allowed for sale by the US regulator (FDA) for essential tremor, and for tremor and some movement symptoms of
  Parkinson's. Barrier opening is still being tested.
- Carthera: has a faster-review status from the US regulator (FDA), which is not approval. Still being tested; not
  allowed for sale.

## 7. Known vs not known yet

**Known.**

- The barrier can be opened for a while in people with sound and bubbles, shown by others (**Public record**).
- A large test by Carthera, and a further test by Insightec, are under way (**Public record**).

**Our design target, not a result.**

- Our model is designed to hold the score between 0.30 and 0.80 in software (**Our calculation**; never tested).

**Not known yet.**

- Whether it helps anyone. It has never been tested in people.
- How the cap is aimed at the tumor.
- Which drug comes first. No drug maker has been asked.
- Whether we make our own bubbles or buy existing ones.
- Which hospitals would run a test. None has been asked.
- The public source for the 98% figure.

**Example money (Teaching picture; not sales).** A $120,000 system plus $1,800 for each treatment's bubble kit (example price, not live). In
our example, $68 million is spent and 68 months pass before any income. There are no customers, sales or partners.

## 8. Top risks and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| The echo is too faint to hear through bone | Bubbles in a tube behind a skull model, in a water tank |
| Turn-down is too slow | Time the software's reaction on recorded echo traces |
| No drug maker wants to join | Talk with five brain drug teams |
| The test in people is long and costly | Read the design of the large tests nearby |
| Other firms' patents | A patent lawyer checks our design against Insightec's and Carthera's patents |
| Few labs for animal safety tests | Ask two certified labs for a slot and a quote |
| Few makers of the sound parts | Get quotes from two makers |

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Write down the safe sound limits the software must keep to. Talk to cancer doctors and drug makers.
- **Months 3 to 6.** Build a bench cap with an echo listener. Test it on skull models in water.
- **Months 6 to 9.** Build the screens. Try them with clinicians on a mock-up, with no patients.
- **Months 9 to 12.** Book an animal safety lab. Ask for an early meeting with the US regulator (FDA).
- **Months 12 to 18.** Pick the first illness and drug. Run first animal safety work.

## 10. Open questions for the owner

1. Brain tumors or Alzheimer's first? The plan leans toward brain tumors.
2. How is the cap aimed without a large scanner?
3. Do we make our own bubbles, or use bubbles already sold for scans?
4. Which drug maker, and which drug, would we approach first?
5. What is the public source for the 98% figure in our notes?
6. Is a cap on the scalp enough, or would a skull implant be needed, as Carthera uses?
7. Should a spoken word count as a stop request, or only the button and the nurse?
8. Who answers the phone number on the going home card at night and at weekends: the cancer team, or a line we run?
9. If the cap loses contact with the console, should it stop the sound by itself? That would mean changing the hardware.

## 11. The public page, kept in step

The page `docs/startups/barriersonix-bbb.html` follows the identity brief in `IDENTITY.md` (voice: careful, plain,
candid). It opens with the problem, then what others have shown and what is not known for our cap, then the drawing
(FIG. 1, the echo listener in rust), one visit, and "Drive the echo": a made-up visit in seven moments on the nurse's
console (FIG. 2, Teaching picture), including the pointer settling back into the safe band after a turn-down,
and every near-line event shown, so the count goes one, two, three. Its
heading says how the machine "is meant to" back off, because none of it is built. FIG. 2 carries small labels on the
drawing itself ("silent", "safe band", "the line", "past the line", "near the line"), and the strip past the line is hatched. Each status word on the page, in the status row,
on the gauge and in the status list, has its shape drawn beside it in ink. Its words come only from the screen
designs in section 4. It is a demo of our design proposal, not built, not tested and not measured.
The opening says where the idea stands (a paper plan and screen designs; no customers, sales or partners) and the
first step (months 0 to 3). The full mark and wordmark appear once, in the opening; the echo section shows the mark glyph alone in its kicker.
Every outside claim in the nearby-tests list ends with Public record and its source (authors, journal, year, or registry number). The money panel shows the example price, not live, and the billing-code gap without a fold.
