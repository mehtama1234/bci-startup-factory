# RetinaPulse Clinical: end-to-end plan

This is our untested idea. RetinaPulse Clinical is a working name we made up. Nothing has been built or tested in animals or people.
We have no customers, sales, partners or approval from any regulator.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or the public list of tests in people.
- **Our calculation**: our own score or rough estimate, never measured.
- **Teaching picture**: example money numbers for planning, not real sales.

Sources used: the `retinapulse-clinical` entries in `docs/atlas_data/*.json`, `docs/memos/retinapulse-clinical.html` and
`docs/decks/retinapulse-clinical.html`. Anything else is marked "not known yet".

## 1. What it is, in one line

A tiny chip placed under the retina, powered by invisible light from camera glasses, to bring back some central vision.

## 2. Who it is for, and the problem

**The problem.** Age-related macular degeneration (AMD) is an eye disease of older age. Retinitis pigmentosa is an inherited eye disease.
Both kill the eye's light-sensing cells. People lose central vision, the sharp middle part used for reading and faces.
No drug can grow those cells back.

**The hard part.** The retina is paper-thin and easily harmed by heat. Light from the glasses must stay under eye safety limits.
Each electrical pulse must also be balanced, so no charge builds up in the tissue.

| Who | What they need |
|---|---|
| Patients | People with advanced AMD or retinitis pigmentosa who can no longer read letters. They want to read and move around more easily. |
| Clinicians | Retina surgeons who place the chip. Low-vision therapists who tune the glasses and train patients. |
| Buyers | University eye surgery centres and low-vision clinics. They need the hospital payment to cover the kit and the training. |
| Test monitors | People who run and check tests in people. They need signed, locked electronic records. |

## 3. The product

All parts are planned. None is built.

| Part | What it does |
|---|---|
| Camera glasses | A small camera films the scene. The glasses beam the picture as near-infrared light, just beyond what eyes can see. |
| Chip under the retina | Works like a tiny solar panel. It turns the light into small electrical pulses. It has no wires or battery inside the eye. |
| Safety checks | Software inside the glasses and clinic tools. It keeps light power and heat under safety limits, and keeps pulses balanced. |
| Clinic tuning software | Lets a therapist adjust brightness and contrast for each patient, and track reading scores. |
| Test records software | Keeps signed, locked records of every visit in a test in people. It aims to meet the US rules for electronic records, called Part 11. |

**How it is used.** A surgeon places the chip under the retina in an outpatient eye operation. Later the patient wears the glasses daily.
A therapist tunes the settings over several visits. Surgery length and number of visits for our chip are not known yet.

## 4. Product UX

Patients have very low vision. So every patient step speaks aloud, uses large high-contrast text, and works with physical buttons on the glasses.
Every screen has one main action, works with a screen reader, and never relies on colour alone.

### Patient

| Step | What it shows | The one action |
|---|---|---|
| 1. Find out if I might qualify | A short spoken checklist, read by a clinic or a patient group | Ask for an eye exam |
| 2. Before surgery | A spoken summary of risks and what to expect, also in large print | Sign consent with a helper |
| 3. First wear after surgery | A chime and a voice confirm the chip is receiving light | Press the side button to start |
| 4. Daily use | A voice reads battery level and the current mode, such as reading or walking | Switch mode |
| 5. Check-in | A spoken reminder of the next clinic visit | Confirm or move the visit |

**When something goes wrong.**
- Glasses lose the chip: a voice says "Signal lost; look straight ahead", and the glasses retry.
- Battery low: a voice warning at a set level, then a safe stop.
- Light too strong: the safety check lowers power and says so. The patient never has to judge safety.

### Surgeon

| Screen | What it shows | The one action |
|---|---|---|
| Patient fit | Eye scans, the checklist, and any reasons to stop | Mark suitable or not suitable |
| Surgery day check | The chip's batch, expiry date and the patient's record | Confirm the chip matches the record |
| After surgery | A short form for where the chip sits and any problems | Sign the surgery record |

**When something goes wrong.** If the chip and record do not match, the screen stops and names the mismatch before surgery goes ahead.

### Low-vision therapist

| Screen | What it shows | The one action |
|---|---|---|
| First tuning visit | Brightness, contrast and a live view of what the camera sends | Save the patient's settings |
| Training plan | Reading and walking exercises for the next weeks | Assign the plan |
| Progress | Letter-reading scores over time | Book the next visit |

**When something goes wrong.** The safety check refuses settings above the light limit and explains why in plain words.
If the glasses do not connect, the screen shows the last saved settings and a reconnect button.

### Hospital buyer and test monitor

| Screen | What it shows | The one action |
|---|---|---|
| Kit and payment summary | Kit price, expected hospital payment and the gap between them | Request a quote |
| Test records | Every visit, side effect and signed change | Sign and lock a record |
| Audit view | Who changed what, and when | Export a report for the regulator |

**When something goes wrong.** If a signature fails, the record stays open and flagged, and nothing is lost.

## 5. First version scope

**In**
- Our light and heat safety check: a computer model that tests glasses settings against eye safety limits.
- Our pulse balance check: a computer model that checks each pulse leaves no charge behind.
- Test records software that aims to meet the US Part 11 rules for electronic records.
- Paper designs of the patient, surgeon and therapist screens, tested with real users for clarity.

**Out**
- Our own chip and glasses. They wait until the models are reviewed and a chip maker is chosen.
- Any test in animals or people.
- Any sale.

## 6. Path to approval, in plain words

A chip in the eye is in the highest-risk group of devices. The US regulator (FDA) calls this group Class III.

1. **Early meeting with the US regulator (FDA).** Show our plan and safety models. Ask what proof they want.
2. **Bench and animal tests.** Prove the chip is sealed, safe to leave in the body, and stays cool.
3. **A small test in people.** This needs permission from the US regulator (FDA) first.
4. **Humanitarian Device Exemption.** A US route for devices that help small groups of patients. It needs proof of safety and likely benefit.
5. **Premarket approval later.** The full US route for high-risk devices. It needs stronger proof that the device works.
6. **Europe.** A CE Mark is the sale mark in Europe. Our notes name it as a possible route.

**Evidence it needs.** Seal and body-safety tests, heat tests, long-term ageing tests, and pulse balance tests.
Then results from tests in people, with signed records. The exact list is not known yet; the early meeting would tell us.

**Hospital payment.** Hospitals would need Medicare outpatient payment for costly devices to cover the kit and the training.
Our notes name two such payment types: a payment group for device-heavy procedures, and a temporary extra payment for new devices.
Whether either would cover our kit is not known yet.

**Nearest real example.** Science Corp's PRIMA chip is the closest real device. It has a CE Mark in Europe.
In the US, the regulator (FDA) gave it Breakthrough and Humanitarian Use Device designations, not approval. **Public record**
Breakthrough means the FDA may review it faster. Humanitarian Use Device means it is meant for a rare condition.

## 7. Known vs not known yet

| Item | Status | Label |
|---|---|---|
| A similar chip helped people with AMD read letters, in a 2025 published study | Known | Public record |
| Science Corp's larger test of that chip had 38 people at European eye centres | Known | Public record |
| Science Corp's earlier US test had 5 people with dry AMD (the common, slow-moving form), and is completed | Known | Public record |
| Patent crowding for chip seals, the most crowded of three patent areas we scored: 76 out of 100 (100 is most crowded) | Known | Our calculation |
| Open room for new patents in chip circuits, the most open of the three areas: 72 out of 100 | Known | Our calculation |
| Our score for how risky tests in people would be: 68 out of 100 (100 is riskiest) | Known | Our calculation |
| Wait for thin flexible chip parts from a maker: about 18 weeks; supply risk 86 out of 100 | Known | Our calculation |
| Light power limit for our glasses | Not known yet | |
| How warm the retina gets | Not known yet | |
| Chip size and number of pixels | Not known yet | |
| How long the seal lasts in the body | Not known yet | |
| Whether our chip helps anyone see | Not known yet | |
| Surgery time and training visits for our chip | Not known yet | |
| Which hospital payment would apply | Not known yet | |

**Money examples (Teaching picture, not sales):**
- $95,000 per chip and camera-glasses kit. **Teaching picture**
- $2,500 a year for the clinic tuning software. **Teaching picture**
- $34 million needed before the first sale. **Teaching picture**
- 54 months before any money comes in. **Teaching picture**
- $85 million a year in sales by year five, as an upper example. **Teaching picture**

**Places we might approach (none has agreed to anything):** university eye centres such as Bascom Palmer and Wills Eye,
patient registries such as the Foundation Fighting Blindness, and specialty insurers. Stanford Health Care is named in our notes as a possible test site.
Large device makers that might one day buy such a company, as a guess: Abbott and Boston Scientific. **Our calculation**

## 8. Top risks and how we would test each cheaply first

| Risk | Cheapest first test |
|---|---|
| The retina overheats from the glasses' light | Run our computer model; ask an outside eye safety expert to check it |
| Pulses leave charge behind and harm tissue | Run our pulse balance model; check it against published limits |
| Body fluid gets into the chip over the years | Soak sample seals in warm salt water and watch for leaks |
| A rival already holds the key patents | A patent search, focused on seals, wireless power and chip circuits |
| A real company's chip reaches the US first | Talk to eye surgeons about what would make them choose a second chip |
| Hospitals are not paid enough to cover the kit | Ask hospital finance teams what payment would cover it |
| Chip makers are slow or few | Ask two makers for quotes and wait times |
| Open, shared recipes for thin flexible chips help rivals start faster | Track who uses them; decide what we keep as our own know-how |

## 9. Milestones, 0 to 18 months (plans, not promises)

Months count from the start of work. The start date is not known yet.

| Months | Plan |
|---|---|
| 0 to 3 | Talk with surgeons, therapists and patients. Run a patent search. |
| 3 to 6 | Finish our light, heat and pulse balance models. Get an outside review. |
| 6 to 9 | First version of the test records software, tried on made-up patient data. |
| 9 to 12 | Get quotes from chip makers. Order sample seals for soak tests. |
| 12 to 18 | Ask for an early meeting with the US regulator (FDA). Decide whether to build our own chip. |

## 10. Open questions for the owner

1. Do we build our own chip, or only the safety and records software that other chip makers could use?
2. Which disease comes first: dry AMD or retinitis pigmentosa?
3. Do we aim first for the US or for Europe?
4. Who is our outside eye safety expert?
5. How much money do we raise for the first 18 months, and from whom?
6. Do we name Science Corp as a rival, a possible customer for our software, or both?
7. Our notes say surgery takes about 60 minutes. That is a planning guess, not measured. Do we use it?
