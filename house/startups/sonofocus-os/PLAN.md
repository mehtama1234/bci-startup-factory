# SonoFocus OS: end-to-end plan

This is our own untested idea, not a company and not a product. "SonoFocus OS" is a working name we made up.
OS means operating system, the software that runs the device. Nothing here has been tested in people.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a public list of tests in people or a regulator's database.
- **Our calculation**: our own engineering model or score, never measured in a person.
- **Teaching picture**: example numbers for planning, not real prices, sales or results.

Facts come only from `docs/atlas_data/*.json`, `docs/memos/sonofocus-os.html` and `docs/decks/sonofocus-os.html`.
Where those files say nothing, this plan says "not known yet".

## 1. What it is, in one line

A headset that aims focused ultrasound through the skull to one deep brain spot, with no surgery, run from a clinic console.

Ultrasound is sound too high to hear. Focused means the sound meets at one small spot.

## 2. Who it is for, and the problem

**Patients.** Adults with long-lasting pain, essential tremor or depression that drugs have not helped.
Essential tremor is a shaking of the hands. Many such people also refuse open brain surgery.
Our notes say "millions" are in this group. The exact number is not known yet.

**Clinicians.** Psychiatrists and pain doctors who already run outpatient procedures, where the patient goes home the same day.

**Buyers.** Pain clinics and depression clinics. Many already offer TMS (transcranial magnetic stimulation: magnetic
pulses through the scalp, used for depression). Hospital outpatient mental-health groups are a third route.

**The problem.** Sound can reach deep brain areas from outside the head. But skull bone bends and scatters sound
differently in every person. Too little sound misses the spot. Too much can heat the tissue.

## 3. The product

| Part | What it does |
|---|---|
| Clinic console | A computer on a cart. It plans each session and stops the sound before set limits. |
| Sound emitter in a headset | Sends the sound through scalp and skull toward the chosen spot. |
| Gel pad, used once | Carries the sound from the emitter into the scalp. A new pad each session. |
| Planning software | Works out how one person's skull bends the sound, then corrects the aim for that skull. |
| Two hard limits | One on sound pressure strong enough to form tiny bubbles (the "mechanical index"). One on tissue warming (the "thermal index"). |

**How it is used.** About 20 minutes per session in an outpatient clinic (Teaching picture: a design goal, never measured).
No large magnet scanner is needed in the room. Our notes compare this with a magnet scanner suite costing about
$3 million (Teaching picture: a rough planning figure).

The exact limit values are not known yet. How the skull is mapped (an existing head scan, or another way) is not known yet.

## 4. Product UX

These screens are plans. None has been built or tried with real users. Each screen has one main action.

### Patient

| Step | What it shows | The one action |
|---|---|---|
| 1. Leaflet from the clinic | What happens and the risks, in plain words | Book a check-up visit |
| 2. Check-up and head map | Why the clinic maps the skull's shape | Agree to the map |
| 3. Consent screen | That this is a test of an unproven device | Sign or decline |
| 4. Fitting | Whether the pad touches the scalp well | Say you are comfortable |
| 5. Session screen | Time left, in large numbers | Press the hand-held stop button, at any time |
| 6. How do you feel | A few short questions on a tablet | Send the answers |

### Clinician

| Screen | What it shows | The one action |
|---|---|---|
| 1. Plan | The skull model and the corrected aim | Pick the spot from a short list |
| 2. Dose check | The planned sound beside both limits | Approve the plan |
| 3. Fit | How well each part of the pad touches the scalp | Start the session |
| 4. Live | Time left, warming estimate against its limit, pad contact | Stop |
| 5. Record | The saved session log | Sign it |

### Clinic that buys it (practice manager)

| Step | What it shows | The one action |
|---|---|---|
| 1. What you need | Room, staff and training needed | Ask questions |
| 2. Set-up and training | A checklist for each staff member | Finish the training check |
| 3. Day view | Booked sessions and gel pads left in stock | Order more pads |
| 4. Month view | Sessions run and any stopped sessions, with reasons | Download the report |

### Failure states: what the user sees

| What goes wrong | What happens | What the screen says |
|---|---|---|
| Pad not touching well | The session will not start | "The pad is not touching well. Please refit it." |
| Warming near its limit | The sound stops by itself | Patient: "Paused to keep you safe." Clinician: which limit, and how close |
| Plan over a limit | The approve button stays off | Names the limit and by how much |
| Head map cannot be read | No plan is made | What is missing, and a request for a new map |
| Pad contact lost mid-session | The sound stops by itself | "Pad contact lost. Session paused." |

### Accessibility

- Large text and strong contrast on every screen.
- Status shown in words and shapes, never colour alone.
- A real, hand-held stop button, not only a touch screen.
- Screen reader labels on the console software.
- Patient leaflets and screens in plain language, offered in more than one language.

## 5. First version scope

**In**

- One headset, one console and the single-use gel pad.
- Skull correction for one person at a time, and the two hard limits.
- One target spot for one illness. Which illness comes first is not known yet.
- Session logs for the clinic and for the test in people.

**Out**

- Use at home.
- Several target spots in one session.
- Opening the barrier that keeps drugs out of the brain (another idea of ours covers that).
- Destroying tissue, as some large scanner-based systems do.

## 6. Path to approval, in plain words

This idea is not allowed for sale by the US regulator (FDA). Nothing has been filed with any regulator.

1. **Bench tests.** Measure sound strength and warming in skull models. A skull model is a copy made of materials that act like bone.
2. **Permission to test in people.** The US regulator (FDA) calls this an investigational device exemption.
   Our notes say the study might be judged lower risk or significant risk. Which one is not known yet.
3. **New device type request.** The US regulator (FDA) calls this De Novo. It is for a new kind of device with moderate risk.
   Our notes say the device could fall in the moderate (Class II) or high (Class III) risk group.

**Evidence it would need**

- Bench data on sound strength, warming and electrical safety.
- Proof the software stops the sound at each limit.
- A small test in people focused on safety.
- A larger test against a sham, a fake session that looks real.

**Nearby real examples (Public record)**

- ONWARD Medical's ARC-EX got a De Novo decision from the US regulator (FDA) in 2024.
  It stimulates the spinal cord through the skin, with no surgery. The decision followed a 65-patient test.
- Insightec's Exablate Neuro is allowed for sale by the US regulator (FDA) for essential tremor and Parkinson's.
  The regulator approved it in 2016 for essential tremor, then added Parkinson's.
  It works inside a large magnet scanner. Its other uses are still being tested.

**Other real groups working on sound and the brain (Public record)**

- Nudge: a company. Its own site describes early research studies in people. Not allowed for sale.
- Forest Neurotech, now named Arbor Neuroscience: a non-profit research group.
  It runs an early UK study through an opening in the skull. Not allowed for sale.

**Who would pay (Teaching picture)**

- Patients would pay the clinic directly at first.
- Next, a temporary insurer code that tracks new procedures (a "Category III" code).
- The hardest step is a permanent code insurers pay for (a "Category I" code), for low-intensity ultrasound in depression and pain.
- Our notes also list an existing code for focused ultrasound surgery (61715). Whether it would apply is not known yet.

## 7. Known vs not known yet

| Known | Label |
|---|---|
| Published papers say skull bone bends sound differently in each person; our skull model starts from this | Public record |
| Two 2025 papers support the approach; both are lab only, with no tests in people | Public record |
| Four sources set a high bar: two studies and two medical meetings. One is a 2020 sham-controlled study of implanted stimulation in Parkinson's | Public record |
| A first test in people of low-intensity focused sound for opioid addiction is listed publicly | Public record |
| An Alzheimer's test of focused ultrasound to open the brain's drug barrier is listed as completed | Public record |
| Patent crowding 58 out of 100 in the focused ultrasound patent group, with open room 74 out of 100 | Our calculation |
| The highest crowding score in our notes, 68 out of 100, is for a wireless power patent group, not ultrasound | Our calculation |
| Emitter arrays take about 16 weeks to make, with supply risk 70 out of 100 | Teaching picture |

| Not known yet |
|---|
| Whether it helps anyone: never tested in people |
| The exact sound pressure and warming limits |
| How the skull is mapped for each patient |
| The first illness and the first target spot |
| Whether any hospital would run a test in people: none has been asked |
| How many patients are in the target group |
| Which risk group the US regulator (FDA) would choose |

## 8. Top risks, and a cheap first test for each

| Risk | Cheap first test |
|---|---|
| Sound misses the spot or overheats tissue | Skull models in a water tank, measured with a hydrophone (an underwater microphone that measures sound) |
| No clear benefit over a sham | Read past studies; design the sham with clinicians before building anything |
| Insurers will not pay | Ask clinic owners whether patients would pay directly |
| Few makers of the emitter parts | Get quotes from two makers |
| Other firms' patents, mainly Insightec's | A patent lawyer checks our design. Our notes say wearable, low-intensity emitters are on different ground |
| Doctors prefer implants they know | Interview pain and depression doctors |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Write the two limits. Build the skull model in software. Talk to clinicians. |
| 3 to 6 | Build a bench emitter. Test it on skull models in water. |
| 6 to 9 | Build the screens. Try them with clinicians on a mock-up, with no patients. |
| 9 to 12 | Ask for an early meeting with the US regulator (FDA). |
| 12 to 18 | Pick the first illness. Prepare the request to test in people. |

**Example money (Teaching picture).** $85,000 per console plus $180 per session for the pad and software.
About $22 million spent before any income. About 34 months to first income. A peak yearly income of $64 million within five years.
There are no customers, sales or partners.

## 10. Open questions for the owner

1. Which illness comes first: long-lasting pain, essential tremor or depression?
2. How should the skull be mapped: an existing head scan, or a new method at the clinic?
3. Who sets the exact sound and warming limits, and from which published rules?
4. Should we aim for the lower-risk study route first, and is that realistic?
5. Can we share skull models and water-tank test gear with our other ultrasound idea?
6. Is direct patient payment a fair first step, given the illnesses involved?
