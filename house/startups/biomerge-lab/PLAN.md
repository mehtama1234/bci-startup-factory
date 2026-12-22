# BioMerge Lab — end-to-end plan

BioMerge Lab is one of our 15 studio ideas. The name is a working name we made up. It is a plan on paper and in
computer models. It has not been tested in people. No regulator has allowed it for sale. It has no revenue, no
customers, no sales and no signed partners. Every figure below carries one evidence label:

- **Public record** — from a public source.
- **Our calculation** — our own engineering model, never measured in a person.
- **Teaching picture** — an example figure for teaching, not real money.

## 1. One line

A living patch of engineered cells, laid on the brain surface, meant to grow a gentle link to brain tissue. A small
reader on the scalp would read its signal by sound.

## 2. Who it is for, and the problem

The problem (Our calculation: it comes from our own idea file, quoted in `docs/atlas_data/startups.json`; that file is
our own model and cites no public source for it): stiff metal electrodes placed inside the brain trigger scar tissue. Scar builds within months. The
recorded brain signal gets weaker as it builds. That can mean repeat surgery to replace a device.

Who it is for, as named in our data (Teaching picture, because these are planned buyers, not customers):

- **Patients.** People who would need a long-lasting brain link, where a repeat operation is a real cost to them. Which
  illness comes first is not known yet.
- **Clinicians.** Neurosurgeons and regenerative medicine centres. Regenerative medicine means growing or replacing
  living tissue.
- **Buyers.** Our data names regenerative medicine centres and drug company research partners as the target buyers.
  Hospitals are not the first buyer, because hospital billing is years away.

Gap: we have no interviews with patients, surgeons or buyers on file. That is not known yet.

## 3. The product

Three parts. All are designs, not built hardware.

1. **The living patch.** Engineered cells or engineered proteins on a soft carrier, placed on the brain surface rather
   than pushed into tissue. The hope is that softness means less scar than a stiff needle. That has not been shown.
2. **The sound reader.** A small reader that sits on the scalp and sends sound through the skull to read the patch.
   Our data names gas-vesicle proteins, which are tiny gas pockets inside cells that show up in sound pictures, and
   acoustic coupling models. Acoustic coupling means how well sound crosses from the reader into the head.
3. **The software.** Three record books, which our data calls the core of the idea: a check that no engineered gene
   sequence is a safety hazard, a check that the proteins stay stable, and clean-room sterilisation records. All three
   go into one filing folder a regulator can audit.

**How it is used (planned).** A surgeon places the patch in an operation. The patient wears or holds the sound reader
over the site for a reading session. The software records every batch, every check and every session. Nothing here has
been tried in a person.

## 4. Product UX

Screens and steps per user. One action per screen. All are designs; none is built.

### Laboratory scientist (the first real user, years before any patient)

| # | Screen | What it shows | The one action |
|---|---|---|---|
| 1 | Batch intake | The cell or protein batch, its source, its date | Start a new batch record |
| 2 | Sequence safety check | Each engineered gene sequence against a hazard list, pass or flag | Send the sequence for checking |
| 3 | Check result | Pass, flag, or "check did not run", with the reason | Accept the result or send it for human review |
| 4 | Protein stability | How stable the proteins stayed over time, as a plain chart | Record the measurement |
| 5 | Clean-room record | Sterilisation run, operator role, equipment, outcome | Sign the run off |
| 6 | Filing folder | Every check for this batch, with gaps shown as gaps | Export the folder |

### Surgeon

| # | Step | What it shows | The one action |
|---|---|---|---|
| 1 | Batch release card | Is this batch cleared for use, in one line | Confirm the batch |
| 2 | Placement guide | Where the patch goes, and the sound reader's matching spot on the scalp | Mark the spot |
| 3 | Placement record | Patch identifier, site, time | Save the record |

### Patient or carer

| # | Step | What it shows | The one action |
|---|---|---|---|
| 1 | Plain explainer, before consent | What the patch is, what is unknown, what could go wrong | Ask a question, in writing, with an answer promised |
| 2 | Reading session | Reader placed, "reading" or "not reading", a plain picture | Start a session |
| 3 | Session done | Reading saved, or reading failed and why | Finish, or try again |

### Hospital or research centre administrator

| # | Screen | What it shows | The one action |
|---|---|---|---|
| 1 | Site record | Batches held, sessions run, checks outstanding | Open a batch |
| 2 | Audit export | One folder per batch, for a regulator or an inspector | Export |

### Accessibility

- Every state is in words, not colour alone. Rust marks one thing only, never a result.
- Targets at least 44 pixels across. Works by keyboard alone, in reading order.
- Works with a screen reader, which reads a screen aloud. Every chart has the same facts written out.
- Plain English at a sentence length of 25 words or fewer. Text scales to twice its size without loss.
- The patient's explainer and reading session must work on a phone, at arm's length, with one hand.

### Failure states (what the user sees when something goes wrong)

- **A check did not run.** The screen says "check did not run", hatched and in words, never a zero and never a pass.
- **The sound reader cannot find the patch.** Plain line: "no reading", with what to try, and no signal shown.
- **A sequence is flagged.** The batch is held. A human review is required. The hold shows on every screen that batch
  appears on.
- **Sterilisation record missing.** The batch cannot be released. The folder shows the hole.
- **Stability out of range.** The batch is held, and the reason is named.
- **Software offline.** Readings queue locally and say they are queued, not saved.

## 5. First version scope

**In.** The three record books as working software: sequence safety checks, protein stability checks, clean-room
records, and one auditable filing folder. Bench and laboratory work on the patch. Computer models of the sound
reading. A sound reader test rig.

**Out.** Any use in a person. Any claim of a medical benefit. Hospital billing. A built, sterile, regulator-grade
manufacturing line. Any named illness as the first target.

Why (Teaching picture): our data says early income, before any patient use, could come from selling the checking and
screening work. No buyer has agreed to this.

## 6. Path to approval, in plain words

This idea sits in the hardest lane, because it is both a living thing and a device.

- **The lane** (Our calculation: our own planning file, quoted in `docs/atlas_data/regulatory_reimbursement.json`): a
  combination product. The US regulator (FDA) would review it twice: once as a device, once as a living or biological product.
  Two sets of rules, one product.
- **Precedent** (Our calculation, same planning file): our file notes that no living brain device has yet been approved
  by the US regulator (FDA) on this lane. The earliest step is an early feedback meeting with the regulator, before any application.
- **Typical length and cost on this lane** (Our calculation, from the same file, which marks these as planning
  figures): about 8.5 years to clearance and about 95 million US dollars of evidence cost. These are the lane's
  planning numbers, not a promise about this idea.

**Evidence it needs, in order.** Bench data on the patch. Proof the engineered cells or proteins stay what they are
meant to be. Sterile manufacturing that can be repeated. Animal safety work to the recognised biological safety
standard, including 90-day and 180-day looks at the tissue. Then an application to test in people. Then tests in
people. Then, much later, an approval application.

## 7. Known versus not known yet

**On file** (from our own data files; each item carries its own label):

- The problem it targets (Our calculation): scar round stiff electrodes weakens the signal.
- The lane (Our calculation): a combination product, reviewed twice, with no approved living brain device precedent.
- Patent picture (Our calculation): the electrode and bio-material area scores 86 out of 100 for crowding. The sound
  area scores 74 out of 100 for open room. Both are our scores on our own 0-to-100 scales, not legal advice.
- The sound area is not empty (Our calculation): our patent file lists gas-vesicle reporter genes in a crowded zone.
  Those are the proteins this idea relies on. Thin sheets laid on the brain surface are also in a crowded zone.
- Design-around note on file (Our calculation): avoid hooked mechanical needles that push a thread into tissue. Favour
  surface placement without cutting the brain's covering.
- Supply chain (Teaching picture, planning estimates, not vendor quotes): the animal safety laboratory slot is the
  slowest step at about 22 weeks. Sound transducer arrays take about 16 weeks. A transducer is the part that turns
  electricity into sound.
- Science on file (Public record): two supporting sources, one lab paper and one conference track, neither
  clinic-ready. Three papers threaten the idea, because they show faster or competing routes. One is a 2025 paper in a
  major medical journal on a retinal implant restoring reading vision.
- Nearest real companies named in our data (Public record): Cortical Labs and Science Corp. Their status is only what our data says.
  Cortical Labs ships living-neuron computers for research, which our data says are not human medical implants.
  Science Corp has European authorisation for a retinal implant and runs biohybrid research. Our data says its US
  approval is still pending. Neither is an approval for anything described on this page.

**Not known yet:**

- Which illness or patient group comes first.
- Whether a living patch actually scars less than a soft synthetic thread in the same animal.
- Whether sound can read the patch through a human skull at a useful quality.
- How long the cells or proteins keep working once placed.
- How the two regulator reviews would be sequenced in practice.
- Whether any buyer would pay for the checking work alone.
- What the patch and reader would cost to make.

Money figures in our data are **Teaching picture** examples. They are about 95 million US dollars from start to first
income, and about 160 million US dollars of peak yearly income within five years. They also include 75 thousand US
dollars per patch and delivery kit. They are not sales, orders, or quotes from anyone.

## 8. Top risks, and the cheap test for each

| Risk | Cheap first test |
|---|---|
| The living patch scars as much as a stiff wire | A side-by-side animal study: patch, soft thread, stiff wire, same animal. The tissue is read by someone who does not know which sample is which |
| Sound cannot read the patch through a human skull | A bench test through real or printed human skull bone, before any animal work |
| The two-review lane makes this too slow to fund | Pay for one early feedback meeting with the regulator and write down what they ask for |
| The cells or proteins drift over time | A long shelf and bench test of stability, months before any animal work |
| A faster, synthetic route wins | Read the three threatening papers on file against our own targets, in writing, and set a bar we must beat |
| Nobody pays for the checking work | Show the filing folder to ten research groups and ask what they would pay, with the answers written down |
| The patent-crowded electrode area blocks us | Ask a patent lawyer whether surface placement and our sound proteins would break anyone's patents |

## 9. Milestones, 0 to 18 months (plans, not promises)

- **Months 0 to 3.** Pick one illness and one patient group as the first target, in writing. Write the reading quality
  the sound link must reach. Book the animal safety laboratory slot, because it runs about 22 weeks.
- **Months 3 to 6.** The three record books as working software, with the filing folder exporting. Skull-bone bench
  test of the sound reading. The patent lawyer's check.
- **Months 6 to 10.** Patch batches made to a repeatable recipe. Stability test running. Early feedback meeting with
  the US regulator (FDA) requested.
- **Months 10 to 15.** Side-by-side animal study, with tissue read blind to which sample is which. First full filing folder for one batch.
- **Months 15 to 18.** Write up what the animal study showed, including anything that failed. Decide whether to go on,
  change the idea, or stop. Nothing here puts a device in a person.

## 10. Open questions for the owner

1. Which illness and patient group is the first target? Nothing can be sized until this is chosen.
2. Is selling the checking and screening software a business of its own, or only a way to fund the implant?
3. Do we have the money for an 8.5-year lane, or should this idea be re-scoped to the software alone?
4. What reading quality, in plain numbers, would make the sound link worth building? We have no bar on file.
5. Would a soft synthetic thread get most of the benefit? It might need one regulator review instead of two. We have
   not checked this.
6. Who signs off on the sequence safety hazard list, and against which public list?
7. Can we share an animal safety laboratory slot with our other ideas, as our supply chain file suggests? That is a
   planning idea; no laboratory has agreed to it.
8. Should the patch go on the brain surface only, or is inside tissue still on the table?
