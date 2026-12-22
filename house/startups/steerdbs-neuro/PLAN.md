# SteerDBS Neuro: end-to-end plan

SteerDBS Neuro is a working name. DBS means deep brain stimulation: small electrical pulses sent through a thin wire
placed deep in the brain. This is our untested idea. It is not a company with products. It has not been tested in
people. It is not allowed for sale by the US regulator (FDA), and nothing has been filed with any regulator.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or a public register of tests in people.
- **Our calculation**: our own engineering model or rough score, never measured in a person.
- **Teaching picture**: example numbers for planning, not real prices, sales or plans anyone has agreed to.

Sources used: the `steerdbs-neuro` entry in `docs/atlas_data/startups.json`, and other `docs/atlas_data/*.json` files
that mention it. These are the capital, knowledge graph, literature, regulatory and strategy matrix files. We also used
`docs/memos/steerdbs-neuro.html` and `docs/decks/steerdbs-neuro.html`. Anything else is marked "not known yet". Product screens and first version scope
are our design proposal, not facts from the data.

## 1. What it is, in one line

A deep brain stimulation lead with split contacts, plus clinic software that steers pulses toward the target and away
from nearby nerve pathways.

## 2. Who it is for, and the problem

**Patients.** People with Parkinson's disease or tremor (shaking a person cannot stop) who already qualify for deep
brain stimulation.

**Clinicians.** Movement disorder neurologists and their nurses, who tune the pulse settings. Functional neurosurgeons,
who place the lead.

**Buyers.** Movement disorder clinics, Parkinson's centres and the hospitals around them. Hospitals buy through
purchasing groups that serve many hospitals at once.

**The problem.** A standard lead sends pulses out in every direction. Some reach nearby nerve pathways by mistake.
Patients can then get slurred speech or muscle pulling. Staff tune the settings by hand to avoid this. Our notes say a
tuning visit can take about 3 hours (**Teaching picture**: from our planning notes, not a measured average).

**Why it is hard.** With eight contacts there are many possible settings. Choosing well needs careful maths about which
tissue each setting reaches. A mistake can switch on the motor pathway next to the target. Our notes name it the
internal capsule: a bundle of nerve fibres that carries movement and speech signals.

## 3. The product

**Device (planned, not built).**

- A lead with 8 contacts (**Our calculation**: the design in our computer model). Some contacts are split into
  segments that face different ways. The exact layout is not known yet.
- Separate current control for each contact. Our notes call this multiple independent current control: the current on
  each contact is set on its own, so the pulses can lean one way.
- A chest unit that makes the pulses and holds the battery. Its size, battery type and battery life are not known yet.
- A hardware cut-off: a planned circuit that stops the pulses even if the software fails. Our patent notes cover
  self-adjusting stimulation. They say most 2026 filings there stop at software adjustment and do not claim such a
  cut-off. A patent lawyer has not checked this.

**Software (planned, not built).**

- A tissue model: software that estimates which tissue each setting reaches.
- Suggested settings, each shown with how much reaches the target and how much reaches the pathway.
- A safety line drawn around the nerve pathway. Settings that cross it cannot be sent to the chest unit.
- First model result (**Our calculation**, computer model only, never measured): 82% or more of the pulse field lands
  on the target. 4.5% or less spills onto the internal capsule.

**How it is used.** A surgeon places the lead and the chest unit in an operation, as in today's deep brain stimulation.
A neurologist or nurse then tunes the settings on a clinic tablet. The aim is a 15 minute tuning visit instead of about
3 hours (**Teaching picture**: a goal, never measured). The patient lives with it day to day and uses a small remote.

## 4. Product UX

This is our design proposal. Nothing here has been built or tried with patients or staff. Each screen has one main
action.

### Patient (and carer)

| Step | What the screen or step shows | The one action |
|---|---|---|
| 1. Leaflet from the clinic | The surgery, the risks, and that this would be a test of an unproven device. | Book a talk with the team. |
| 2. Consent | That the device is unproven, what is recorded, and how to leave the test. | Sign or decline. |
| 3. Surgery day | Not a screen. The surgeon places the lead and the chest unit. | None for the patient; the team leads. |
| 4. First tuning visit | The nurse tries settings while the patient moves, speaks and holds out their hands. | Say how speech and movement feel. |
| 5. Home remote | "On" and the battery level, in large words. | Switch to a backup setting the clinic chose. |
| 6. Weekly check-in | A few short questions about tremor, speech and side effects. | Send the answers. |

### Surgeon

| Screen | What it shows | The one action |
|---|---|---|
| 1. Plan | The scan with the target area and the nerve pathway marked. | Set the lead's path. |
| 2. In the operating room | Which way the split segments face after the lead is placed. | Confirm the direction. |
| 3. Handover | The final lead position, ready for the tuning team. | Send it to the clinic. |

### Neurologist or nurse who tunes it

| Screen | What it shows | The one action |
|---|---|---|
| 1. Patient map | The lead, the target area and the safety line around the nerve pathway. | Open a tuning session. |
| 2. Suggested settings | Three settings, each with how much reaches the target and the pathway. | Pick one to try. |
| 3. Try it | The current setting and a timer. | Record tremor and speech as better, same or worse. |
| 4. Save | The chosen setting and a backup setting. | Send both to the chest unit. |
| 5. Visit record | What was tried and how long the visit took. | Sign it. |

### Hospital that buys it

| Step | What it shows | The one action |
|---|---|---|
| 1. What you need | Staff, training, and the treatment insurers already pay for. | Ask questions. |
| 2. Training | A checklist for surgeons, neurologists and nurses. | Finish the training check. |
| 3. Clinic view | Tuning visits each month and how long they took. | Download the report. |

### When something goes wrong (what the user sees)

- **A setting crosses the safety line.** The send button stays off. The screen names the pathway and how far over the
  line the setting is.
- **A contact stops working.** The chest unit flags it. The tablet says: "Contact not working. Settings using it are
  off."
- **Software fault.** The hardware cut-off stops the pulses. The remote says: "Paused for safety. Call your clinic."
- **Battery low.** The remote shows days left in words, and when to charge or book a visit.
- **Scan cannot be read.** No settings are suggested. The screen says what is missing and asks for a new scan.
- **Remote loses its link.** The chest unit keeps the last saved setting. The remote says: "Not connected. Your
  setting has not changed."

### Accessibility (every user)

- Large text, big buttons and strong contrast, because tremor makes small targets hard to press.
- Status in words and shapes, never colour alone.
- A remote with real buttons, not only a touch screen.
- Screen reader labels on the clinic software.
- Patient words in plain language, offered in more than one language.

## 5. First version scope

**In.**

- One lead with 8 contacts, one chest unit and the hardware cut-off.
- Clinic tablet software with suggested settings and the safety line.
- One illness and one target area. Whether Parkinson's or tremor comes first is not known yet.
- Visit records for the clinic and for the test in people.

**Out.**

- Settings that change by themselves from brain signals (closed-loop stimulation). Our knowledge graph links this idea
  to that approach, but it is left for later.
- Tuning from home over the internet.
- Uses for mental health conditions.
- Wireless designs with no chest battery.

## 6. Path to approval, in plain words

A brain implant falls in the highest risk group, called Class III by the US regulator (FDA). That means the full
approval route.

1. **Computer and bench tests.** Check the tissue model, electrical safety, the seal of the chest unit and the
   hardware cut-off.
2. **Permission to test in people.** The US regulator (FDA) calls this an investigational device exemption. It is
   needed before any test in people in the US.
3. **Full approval.** The US regulator (FDA) calls this premarket approval. It needs proof of safety and benefit from
   tests in people.

**Evidence it would need.**

- Proof the tissue model matches real measurements, first in tissue-like gel.
- Proof the software blocks settings over the safety line, and that the cut-off works on its own.
- Lab tests on long-term safety of the lead. Which tests are needed is not known yet.
- A test in people comparing side effects and tuning time with today's care.

**The bar set by others.** A 2020 study (INTREPID, in The Lancet Neurology) tested a lead with separate current on each
contact in Parkinson's. It was randomised and compared with a sham, a fake setting (**Public record**). Our notes name
directional systems from Medtronic (Percept), Boston Scientific (Vercise) and Abbott (Infinity) as the nearest earlier
premarket approvals. We have not checked each one's exact approval record ourselves.

**Who would pay.** Insurers already pay for deep brain stimulation surgery. US Medicare pays for placing the lead under
surgery code 61867, with hospital stay payment groups 025 to 027 (**Public record**: US Medicare payment rules). That
our device would be paid this way is our planning assumption (**Teaching picture**). No insurer has been asked. The
hardest step our notes name is entering hospital purchasing contracts held by the three large makers.

**Time and money (all Teaching picture, not plans anyone has agreed to).**

- About 58 months to first income.
- About $48 million spent before first income.
- Example price: a $38,000 hardware kit plus $1,500 a year for the tuning software.
- Example income five years after launch: $95 million a year at its highest.
- Clinical risk score: 74 out of 100 (our planning model's rough score).

## 7. Known vs not known yet

**Known.**

- Our computer model's first result: 82% or more on target, 4.5% or less on the internal capsule (**Our calculation**).
- Separate current per contact has been tested in a randomised, sham-controlled study in Parkinson's (2020,
  **Public record**).
- Deep brain stimulation reduces one measure of linked brain rhythms in Parkinson's (2015 study, **Public record**).
- Steerable leads from three large makers already exist, according to our notes. We have not checked their approval
  records ourselves.
- Real companies nearby (**Public record**): NeuroPace's brain implant for epilepsy is allowed for sale by the US
  regulator (FDA). Inbrain Neuroelectronics has a Breakthrough Device designation from the US regulator (FDA) for
  Parkinson's; that means faster talks with the regulator, not approval.

**Our own estimates (not facts, never measured).**

- Patent crowding: the highest of our rough scores is 86 out of 100, for electrodes. The highest open room score is
  54 out of 100, for sealed packaging (**Our calculation**: our rough patent scores, not legal advice).
- Slowest part: sealed titanium or ceramic wire passes take about 26 weeks to get (**Teaching picture**: a planning
  estimate, not a quote). Their supply risk score is 92 out of 100.
- Implant chip runs at a chip maker take about 24 weeks (**Teaching picture**: a planning estimate, not a quote).
  Their supply risk score is 78 out of 100.

**Not known yet.**

- Whether it helps anyone. It has never been tested in people.
- Whether the tissue model matches real tissue.
- Real tuning time. 15 minutes is a goal.
- Contact layout, chest unit size, battery type and battery life.
- First illness and first target area.
- Which lab safety tests the US regulator (FDA) would ask for.
- Whether any hospital would run a test. Our notes list two academic centres we might approach; none has agreed.
- Real price, real costs and real demand.

## 8. Top risks and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| The tissue model is wrong in real tissue. | Measure a bench lead in tissue-like gel and compare with the model. |
| Clinicians do not trust suggested settings. | Five neurologists try the screens on a mock-up, with no patients. |
| Hospitals stay with the three large makers. | Interview ten clinic buyers about their purchasing contracts. |
| Crowded patents (highest score 86 out of 100, **Our calculation**). | A patent lawyer checks the design, starting with the hardware cut-off. |
| Slow, scarce sealed wire passes (about 26 weeks, **Teaching picture**). | Get quotes and lead times from two makers. |
| Newer methods compete: battery-free implants, or sound aimed into the brain from outside. | A twice-yearly check of new papers, which costs almost nothing. |
| The cost before income is large ($48 million, **Teaching picture**). | Ask whether the software could first work with leads already on the market. |

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Write down the safety line rules. Talk to neurologists, nurses and surgeons. Order the patent check.
- **Months 3 to 6.** Build a bench lead. Compare the tissue model with gel measurements.
- **Months 6 to 9.** Build the tuning screens. Try them with clinicians on a mock-up, with no patients.
- **Months 9 to 12.** Build and test the hardware cut-off on the bench. Ask for an early meeting with the US regulator
  (FDA).
- **Months 12 to 18.** Pick the first illness and target. Plan the lab safety tests and the request to test in people.

## 10. Open questions for the owner

1. Parkinson's or tremor first? It decides the target area and the first test in people.
2. Build our own lead and chest unit, or start with software that works with leads already on the market?
3. Is the hardware cut-off worth its own patent filing before we talk to anyone outside?
4. Where does the "about 3 hours" tuning figure come from? We need a public source before we use it widely. Our
   other notes say "cutting visits in half", which does not match 3 hours to 15 minutes.
5. Should the first version include sensing brain signals, since our knowledge graph links this idea to closed-loop
   stimulation?
6. Which centres should we approach first, and who makes the first contact?
7. Our data links two trials to this idea as benchmarks: one in spinal cord injury and one in epilepsy. Neither tests
   deep brain stimulation. Should they be removed from the memo and slide show?
