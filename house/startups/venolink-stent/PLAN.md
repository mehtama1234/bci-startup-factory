# VenoLink Stent-16: end-to-end plan

This is our untested idea. VenoLink Stent-16 is a working name we made up. It has not been tested in people. It is not
allowed for sale by the US regulator (FDA). We plan brain-device companies and raise money for our ideas, so we are not
a neutral judge.

Evidence labels (from `house/bci-labels.txt`), one per figure:

- **Public record**: from a public source, such as a published study or a public test registry.
- **Our calculation**: our own engineering model, never measured in a person or an animal.
- **Teaching picture**: example numbers for planning, not real sales or contracts.

Sources used: the `venolink-stent` entry in `docs/atlas_data/startups.json`, the other `docs/atlas_data/*.json` files
that mention it, `docs/memos/venolink-stent.html` and `docs/decks/venolink-stent.html`. Nothing else.

## 1. What it is

A brain implant that a doctor places through a neck vein into a large vein on top of the brain, with no skull surgery.

## 2. Who it is for, and the problem

- **Patients.** People with severe paralysis, for example from ALS (a disease that slowly stops nerves from moving
  muscles). Many can no longer use a keyboard or phone.
- **Clinicians.** Interventional neuroradiologists: doctors who treat brain blood vessels from the inside. They use
  catheters (thin flexible tubes) and live X-ray video.
- **Buyers.** Hospitals with a stroke catheter lab. This is a room where doctors guide catheters through blood vessels
  using live X-ray. Sales would go through these labs, through makers' sellers of stents and catheters, and through ALS
  clinics.

**The problem.** Many patients and doctors avoid open skull surgery. It carries infection risk and long recovery. Few
brain surgeons can do it, so waiting lists form.

**Why it is hard.** A device in a vein must not cause blood clots. It must not block too much of the vein. It must read
clear signals through the vein wall.

**Why it might matter.** The US has over 2,000 hospital catheter labs. Using them could widen the number of doctors able
to place the device, roughly tenfold by our notes' estimate. **Teaching picture.**

## 3. The product

Planned, not built.

| Part | What it does | Status |
|---|---|---|
| Target vein | The superior sagittal sinus: a large vein running front to back along the top of the brain, above the movement area. | Chosen in our model |
| Stent-electrode | A stent (a small mesh tube that rests against a vessel wall) with metal contacts that pick up brain signals. | Number of contacts not known yet. The name says 16; our notes do not confirm it. |
| Delivery kit | A catheter that carries the folded stent up from the jugular vein in the neck. | Planned |
| Electronics and power | A sealed titanium and ceramic case keeps body fluid away from the chips (memo picture). | Where it sits and how it is powered: not known yet |
| Home decoder | Software on a home computer that turns brain signals into clicks and simple commands. | Planned |
| Safety checks | Automatic checks for clot risk and for how much of the vein the stent fills. | In our computer model only |

**How it is used.**

1. A doctor places the stent in a catheter lab, guided by live X-ray. No skull opening is needed.
2. The patient takes two blood-thinning medicines for a set period.
3. After healing, a care team tunes the decoder with the patient.
4. The patient then controls a home computer by trying to move.

**Design limits in our model.** Each is **Our calculation**, not measured:

- The stent may fill 25% or less of the vein's open space.
- The model covers 180 days of two blood-thinning medicines taken together.
- The model also covers the stent's outward push on the vein wall, and X-ray dose during placement. Their limits are
  not stated in our sources: not known yet.

## 4. Product UX

Our design proposal. It has not been tried with anyone.

### Patient and carer

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Learn and decide | A plain booklet and short video: the procedure, blood thinners, risks, and that this is a test. | Ask a question or sign consent |
| 2. Medicine reminder | Today's blood-thinning doses and days left in the planned course. | Mark a dose taken |
| 3. First tuning session | A large target lights up; the patient tries to move to select it. | Select the target |
| 4. Daily start | One large status: "Ready" or "Needs a short tune-up". | Start |
| 5. Click board | Big tiles for typing, messages and the web, chosen one click at a time. | Pick a tile |

- **Accessibility.** Large targets, high contrast, no hands needed, adjustable click speed, a carer view, and a screen
  reader option.
- **When something goes wrong.** "Signal paused. You did nothing wrong. Your carer has been told." A backup board that
  needs no implant appears at once. A missed dose shows "dose not marked", with a call button for the care team.

### Catheter lab doctor and care team

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Plan the route | The patient's vein scans, the planned route, and the vein's width. | Confirm the stent size |
| 2. Check during placement | How much of the vein the stent fills, against the 25% line. X-ray time so far. | Accept the placement |
| 3. Contact check | Each contact marked clear, weak or not checked. | Save the baseline |
| 4. Follow-up review | Vein scan results, blood-thinner record, and how well the decoder followed the patient. | Sign off the visit |

- **Accessibility.** Works with a keyboard only. A state never relies on colour alone; each also has a word and a shape.
  Readable from across a dim catheter lab.
- **When something goes wrong.** An alert names the check in plain words, such as "vein fill over the line". A missing
  scan shows "not done", never zero. A contact that fails shows "not reading".

### Hospital and test sponsor

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Readiness check | Required documents and staff training, each marked done, in progress or not started. | Give a missing item an owner |
| 2. Book the lab | Catheter lab dates, kit ordering, and the hospital review board's decision. | Book a date |
| 3. Running the test | People taking part, harm reports, and vein follow-up results. | Export a report for the US regulator (FDA) |

- **When something goes wrong.** An overdue follow-up is drawn hatched with the words "not done", never hidden.

## 5. First version scope

**In**

- Bench prototypes of the stent-electrode and delivery catheter, tested in model veins outside the body.
- Safety models: vein blockage, outward push on the vein wall, X-ray dose, and the blood-thinner period.
- The home decoder for clicks and simple commands only.
- The doctor, patient and hospital screens as clickable mock-ups.

**Out**

- Speech made from brain signals.
- Fine hand or finger control.
- A sense of touch sent back to the patient.
- Any sales.

## 6. Path to approval

The device would be Class III: the highest-risk group of medical devices in the US.

1. **Bench tests.** Blockage, outward push on the vein wall, clot risk, sealing and software safety, all outside the body.
2. **Animal tests.** 90-day and 180-day studies in large animals, checking veins and tissue under a microscope. Only a few
   labs run these. Booking may take about 22 weeks, an operating estimate. **Teaching picture.**
3. **Permission to test in people.** An IDE (investigational device exemption: permission to test an unapproved device
   in people) from the US regulator (FDA).
4. **A small early test in a few people.** Mainly to check safety, with vein scans at follow-up.
5. **A larger test at several hospitals.** To show real benefit to patients.
6. **Full approval.** A PMA (premarket approval: the US regulator's (FDA) full review for highest-risk devices).

**Evidence each step needs.** Bench data that the stent stays under the blockage line. Animal data that veins stay open
and tissue stays healthy. Early data in people on harm, open veins and daily use. Later data on real benefit.

**Payment.** A new-technology add-on payment pays hospitals up to $2,171 per case for qualifying devices. **Teaching
picture.** No lasting payment category for vein-based brain implants exists yet. That is the main payment hurdle.

**Example money.** About $62 million and 66 months before any income. **Teaching picture.**

## 7. Known vs not known yet

**Known**

- Synchron, a real company, is testing a vein-based brain implant in people with US regulator (FDA) permission. It is
  not allowed for sale. **Public record.**
- Synchron's US test (registry number NCT05035823) in 6 people reported no device-related harm causing death or lasting
  disability at one year. **Public record.**
- An earlier Australian test (NCT03834857) in 4 people with ALS reported open veins and independent home computer use at
  12 months. **Public record.**
- A 2025 study recorded movement signals from inside this vein in two people with ALS. **Public record.**
- A published speech implant study, with sensors placed in the brain, reached over 60 words a minute. It had one
  person, in a lab. Vein implants have not met that bar. **Public record.**

**Not known yet**

- The number of contacts and the stent size.
- Where the electronics sit, and how they are powered.
- Whether our safety models hold on a bench or in an animal.
- The real cost to build, whether insurers pay, which hospital goes first, and who is on the team.

## 8. Top risks and cheap first tests

| Risk | Cheapest first test |
|---|---|
| Blood clots or a blocked vein | Flow model veins on a bench and measure how much the stent blocks. |
| Signals too weak for useful control | Review published recordings from inside this vein before building anything. |
| Other implants do more, such as fluent speech | Ask ten patients and carers whether reliable clicks are enough. |
| Crowded patents. Contact and material patents score 86 out of 100 for crowding. **Our calculation.** | A patent lawyer reviews that area first. |
| Slow parts with few makers. Makers of thin, flexible contact sheets may take about 18 weeks. **Teaching picture.** | Ask three makers for quotes now. |
| A competitor is years ahead | Write down what our safety checks add, and ask five catheter lab doctors if it matters. |

**Example money.** $55,000 per stent and delivery kit, plus $500 a month for the home decoder. **Teaching picture.**

## 9. Milestones, 0 to 18 months

Plans, not promises.

| Months | Plan |
|---|---|
| 0 to 3 | Confirm the first version. Review published vein recordings. Start the patent review. Get quotes from makers. |
| 3 to 6 | Build a bench flow model of the vein. Run the blockage and clot-risk checks on it. |
| 6 to 12 | Build stent and catheter prototypes. Test placement in model veins. Ask the US regulator (FDA) for an early meeting. |
| 12 to 18 | Choose where the electronics sit. Book animal safety studies, since slots take months. |

## 10. Open questions for the owner

1. Where should the electronics sit: in the chest, under the scalp, or powered from outside the body?
2. How many contacts? The name says 16, but our notes do not confirm it.
3. Do we build the whole implant, or offer the safety checks to makers already in this field?
4. Is clicking enough for a first version? Implants on or in the brain have decoded speech in published studies.
5. Which hospital catheter labs should we approach first? Our notes name candidates, but none has been contacted.
