# BarrierSonix BBB: end-to-end plan

BarrierSonix BBB is a working name. BBB stands for blood-brain barrier: a tight lining in the brain's blood vessels
that keeps most drugs out. This is our untested idea. It is not a company with products. It has not been tested in
people. It is not allowed for sale by the US regulator (FDA).

Every figure carries one evidence label:

- **Public record**: from a public source, such as a public list of tests in people or a published study.
- **Our calculation**: our own engineering model, never measured in a person.
- **Teaching picture**: example numbers for planning, not real sales or prices.

Sources used: the `barriersonix-bbb` entry in `docs/atlas_data/startups.json`, other `docs/atlas_data/*.json` files
that mention it, `docs/memos/barriersonix-bbb.html` and `docs/decks/barriersonix-bbb.html`. Anything else is marked
"not known yet".

## 1. What it is, in one line

A sound cap and a pack of tiny gas bubbles that open the brain's blood barrier for a few hours. A cancer drug can then
reach a brain tumor. A listener in the cap hears the bubbles and turns the sound down before it becomes unsafe.

## 2. Who it is for, and the problem

**Patients.** Adults with brain tumors. Later, people with Alzheimer's disease. Their drugs often cannot reach the
brain in useful amounts.

**Clinicians.** Cancer doctors who treat brain tumors, and the nurses who give drugs through a drip. They work in outpatient
clinics, where the patient goes home the same day.

**Buyers.** Brain cancer centers, and drug makers whose brain drugs cannot cross the barrier well. Groups of hospitals
that run brain tumor tests together are a third route (all from our planning notes).

**The problem.** Our planning notes say about 98% of brain cancer and Alzheimer's drugs cannot cross the barrier in
high enough amounts (**Teaching picture**). The public source is not known yet.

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

- Control software that turns the sound down at once, or stops it, when the echo shows bubbles near bursting.
- Our model keeps a sound-strength score, the mechanical index, between 0.30 and 0.80 (**Our calculation**). The
  mechanical index measures how hard the sound pushes on the bubbles.
- Our model estimates the barrier closes again about 12 hours after treatment (**Our calculation**; never measured in
  a person).
- Treatment logs for the clinic, the drug maker and the test in people.

**How it is used.** A nurse places a drip. The cap goes on with gel. Bubbles go into the vein, the sound runs, and
the cancer drug is given while the barrier is open. Our planning notes picture a 15-minute outpatient visit
(**Teaching picture**; a goal, never measured).

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff. Each screen has one main
action.

### The patient

| Step | What it shows | The one action |
|---|---|---|
| 1. Leaflet from the cancer team | What happens, how long it takes, the risks, in plain words | Ask to join a test |
| 2. Consent screen | That this is a test of an unproven device with a drug | Sign or decline |
| 3. Arrival and drip | The steps ahead | Say you are ready |
| 4. Cap fitting | Whether the cap touches the scalp well | Say you are comfortable |
| 5. Treatment screen | Time left in large numbers | Press the stop button you hold, at any time |
| 6. After the visit | Signs to report, such as headache | Call the number shown if one appears |

### The clinician

| Screen | What it shows | The one action |
|---|---|---|
| 1. Plan | The tumor on the patient's last brain scan and the planned target | Confirm the target |
| 2. Check | Cap contact, drip in place, bubble kit scanned | Start the bubbles |
| 3. Live | Echo trace inside a marked safe band, time left | Stop |
| 4. Drug timing | When to give the drug while the barrier is open | Mark the drug as given |
| 5. Record | Saved log of sound, echo and any automatic turn-downs | Sign it |

### The cancer center that buys it

| Step | What it shows | The one action |
|---|---|---|
| 1. What you need | Room, staff and training needed | Ask questions |
| 2. Set-up and training | A checklist for each staff member | Finish the training check |
| 3. Day view | Booked treatments and bubble kits in stock | Order more kits |
| 4. Month view | Treatments run, any stopped early, with reasons | Download the report |

### The drug maker running a test

| Step | What it shows | The one action |
|---|---|---|
| 1. Study set-up | Sound plan and drug timing for every site | Lock the plan |
| 2. Site view | Treatments done at each hospital, with no patient names | Flag a site for review |
| 3. Data export | Every treatment log in one file | Send it to the study team |

### When something goes wrong

- **Bubbles near bursting.** The sound turns down by itself. The clinician sees "Sound lowered: echo near the line."
- **No echo heard.** The sound stops. The screen says "No bubbles heard. Check the drip and the cap."
- **Cap not touching well.** Treatment will not start. The screen says "The cap is not touching well. Please refit it."
- **Kit expired or already used.** The scan fails. The screen says the kit cannot be used and why.
- **Patient presses stop.** Sound stops at once. The patient sees "Stopped. A nurse is coming."

### Access, for every user

- Large text and strong contrast on every screen.
- Status in words and shapes, never colour alone.
- A real button to stop, not only a touch screen.
- Screen reader labels on the console software.
- Patient words in plain language, offered in more than one language.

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
regulator (FDA). It would also count as a drug and a device used together, so drug rules apply too.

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
- Insightec, Exablate: finished an early barrier-opening test in Alzheimer's. Still testing it in lung cancer that has
  spread to the brain.
- A 2016 published study: pulsed sound and bubbles opened the barrier for a short time in people with brain tumors.

**Who would pay.** An existing payment code covers sound that destroys tissue, not barrier opening (**Public
record**). A new or wider code would be needed. Extra short-term payments for new outpatient devices may help in the
meantime.

**Real companies, for comparison only (Public record).**

- Insightec: allowed for sale by the US regulator (FDA) for essential tremor and Parkinson's. Barrier opening is still
  being tested.
- Carthera: has a faster-review status from the US regulator (FDA), which is not approval. Still being tested; not
  allowed for sale.

## 7. Known vs not known yet

**Known.**

- The barrier can be opened for a while in people with sound and bubbles, shown by others (**Public record**).
- Large tests by Carthera and Insightec are under way (**Public record**).
- Our control model holds the score between 0.30 and 0.80 in software (**Our calculation**).

**Not known yet.**

- Whether it helps anyone. It has never been tested in people.
- How the cap is aimed at the tumor.
- Which drug comes first. No drug maker has been asked.
- Whether we make our own bubbles or buy existing ones.
- Which hospitals would run a test. None has been asked.
- The public source for the 98% figure.

**Example money (Teaching picture; not sales).** A $120,000 system plus $1,800 for each treatment's bubble kit. In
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

- **Months 0 to 3.** Write the safe line. Talk to cancer doctors and drug makers.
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
