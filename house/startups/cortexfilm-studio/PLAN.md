# CortexFilm Studio: end-to-end plan

CortexFilm Studio is a made-up working name for one of our 15 ideas. It is a plan, not a company or a product.
Nobody has tested it in people. It is not allowed for sale by the US regulator (FDA) or any other regulator.

Evidence labels: **Public record** means public sources. **Our calculation** means our engineering models, never
measured in a person. **Teaching picture** means example figures for planning, not sales or measurements. Facts come only from `docs/atlas_data/*.json`,
`docs/memos/cortexfilm-studio.html` and `docs/decks/cortexfilm-studio.html`. Where the data is silent, we write "not known yet".

## 1. What it is, in one line

A film thinner than a hair rests on the brain surface during surgery and helps the team map speech and movement areas.

## 2. Who it is for, and the problem

- **Patients:** people having surgery for epilepsy or a brain tumour. Later, perhaps people who cannot speak.
- **Clinicians:** brain surgeons, and the specialist who reads brain signals during the operation.
- **Buyers:** specialist epilepsy surgery centres and brain-tumour centres. Companies that run brain monitoring during
  surgery, and university speech-surgery teams, are other routes in. *Teaching picture.*

**The problem.** Standard electrode grids (sheets of metal contacts) are thick and stiff. They press on the brain surface
and do not follow its folds. So they can miss the fine borders of speech and movement areas a surgeon needs to see.

## 3. The product

- **Device:** a sterile, single-use film of polyimide (a tough, bendable plastic) with a grid of contact points.
  - Film thickness: 12 microns, a micron being a thousandth of a millimetre. *Our calculation.*
  - Gap between contact points: 0.4 mm, close enough to read fast brain signals tied to speech and movement. *Our calculation.*
- **Cable:** a flat cable from the film's edge to a cart beside the operating table.
- **Software:** mapping software on a workstation (a computer on the cart) that draws a live map of activity under the film.
- **How it is used:** the surgeon lays the film on the open brain, the team maps, and the film is lifted off before
  closing. It stays in the body only during the operation.
- Whether the film can also send small currents to test brain areas: not known yet.

## 4. Product UX

These are design plans. No screen has been built or tried by a surgical team.

### Signal specialist (runs the cart during surgery)

| Step | What the screen shows | The one action |
|---|---|---|
| 1. Start screen | Case name, check list for cart and cable | Start a new case |
| 2. Film check | Each contact point as touching or not touching | Confirm the film is ready |
| 3. Live map | Activity under each contact, drawn on a photo of the brain | Mark an area |
| 4. Report | Marked areas and a time log | Save the report to the patient record |

### Surgeon (reads the map, does not touch the cart)

| Step | What it shows | The one action |
|---|---|---|
| 1. Before surgery | Short guide to laying and lifting the film | Confirm training is done |
| 2. Big wall view | Large map, marked areas named in plain words, readable from the table | Ask the specialist to mark or clear an area |

### Patient (never sees a screen)

| Step | What it shows | The one action |
|---|---|---|
| 1. Consent talk | Plain leaflet: what the film is, what it records, that it comes out before closing | Agree or decline |
| 2. After surgery | The surgeon can share the map in plain words; nothing stays in the body | None needed |

### Hospital buyer

| Step | What it shows | The one action |
|---|---|---|
| 1. Product sheet | Price, the regulator's status in plain words, what the cart needs | Ask for a trial set |
| 2. Order screen | Films in stock and their expiry dates | Reorder films |

### Failure states

- **A contact loses touch:** that point turns hatched with the words "no signal here". It never shows as zero activity.
- **The cable comes loose:** the map freezes; a full-width message says "cable not connected"; the last good map stays, marked as old.
- **The software stops:** saved marks reload on restart; the screen says what was lost, if anything.

### Accessibility

- Maps use patterns and words, not colour alone.
- Large text; every action works by keyboard; a dark view suits a dim operating theatre.
- The patient leaflet is in plain words, with a large-print version.

## 5. First version scope

**In:** the single-use film for mapping during surgery; the mapping software; the cart.

**Out:** a long-term implant (for example to help people speak); turning brain signals into words; wireless links; home use.

## 6. Path to approval, in plain words

1. **Surgery-only film: a 510(k) review.** The US regulator (FDA) checks that a device matches one already allowed for
   sale. The data lists this step as Class II, the middle-risk group. This is our plan, not a result.
2. **Nearest match:** Precision Neuroscience's Layer 7-T temporary film is allowed for sale by the US regulator (FDA)
   for up to 30 days. Its file number is K242618, product code GYC (the regulator's device category). *Public record.*
3. **Evidence the review needs:** bench tests for bending, current leaks and corrosion in warm salt water. Proof the
   materials do not harm tissue. Sterility, electrical safety, software checks, and usability tests with surgical teams.
   An early advice meeting with the US regulator (FDA) would come first.
4. **Later long-term implant:** it would need leave from the US regulator (FDA) to test in people (an IDE). Then
   comes the strictest route for high-risk devices (a PMA, Class III). The data names this move as the biggest money bottleneck.

## 7. Known vs not known yet

**Known**

- Target film: 12 microns thick, contacts 0.4 mm apart. *Our calculation.*
- A similar temporary film is already allowed for sale by the US regulator (FDA): K242618. *Public record.*
- Published studies show surface films can read speech signals. For example, a 2025 study in one trial volunteer streamed
  brain signals into a voice. *Public record.*
- Hospitals already get paid for brain mapping during surgery, under payment codes 95829 and 95961. *Public record.*
- Our plan to use those codes is an assumption, not checked with insurers. *Teaching picture.*

**Not known yet**

- Whether our film survives handling in surgery (no film has been made).
- Signal quality in a real brain (no test in people).
- Whether surgeons find it faster or clearer (no surgical team has tried it).
- What a film costs to make (no factory quote).
- Whether the film can also send small currents to test brain areas.
- Who would make the cart, or whether it would work with existing monitoring carts.

## 8. Top risks and the cheapest first test

| Risk | Cheapest first test |
|---|---|
| The film tears, leaks current or corrodes | Bend sample films many times and soak them in warm salt water on a bench |
| Very few factories can make it; example wait 18 weeks (*Teaching picture*) | Order small sample batches from two factories early |
| Surgical teams do not change habits | Interviews, then a mock operation with a model brain and the cart |
| Crowded patents on contacts and materials; rough crowding score 86 out of 100 (*Our calculation*) | A paid patent search before the design is fixed |
| Rivals set a high bar for speech: a 2024 study in one person reported 97.5% word accuracy with implants that go into brain tissue (*Public record*) | Keep the first product on mapping in surgery; review the speech plan later |
| Mapping without surgery may improve: a 2025 study in animals mapped the brain with focused sound from outside (*Public record*) | Follow such studies each quarter |

## 9. Milestones, 0 to 18 months (plans, not promises)

| Months | Plan |
|---|---|
| 0 to 3 | Talk with surgical teams; write what the film and software must do; start a patent search |
| 3 to 6 | Get first sample films; run bending and salt-water soak tests |
| 6 to 9 | Build a first mapping software version; run mock operations with surgical teams |
| 9 to 12 | Start tissue-safety and sterility tests; ask the US regulator (FDA) for an early advice meeting |
| 12 to 18 | Fix the design; run the full set of bench tests; prepare the 510(k) file |

Money, all *Teaching picture*, not sales:

- $4,500 per film, and a $25,000 software licence per cart.
- $12.0 million needed before a first sale, and 18 months to a first sale in our model.
- $46 million yearly revenue example after five years.

## 10. Open questions for the owner

1. Should the film also send small currents for mapping, or only record?
2. Build our own cart, or work with existing monitoring carts and the companies that run them?
3. Which factory, and at what cost per film?
4. Does the 510(k) match to K242618 hold for our film's size, thickness and contact spacing?
5. When, if ever, do we start the long-term implant plan, and how is it paid for separately?
6. Which hospitals would host the first usability tests? None has been asked.
