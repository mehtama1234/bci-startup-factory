# NeuroShield RNS: identity brief

NeuroShield RNS is a made-up working name for one of our untested ideas, by NeuroForge OS. It is a plan on paper.
Nothing is built, nothing has been tested in people, and no regulator has allowed it for sale. This brief sets how the
idea looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this startup has

Listen first, answer only at the start. The implant spends its first weeks only listening. The epilepsy doctor reads
every event it logged, beside the patient's diary, before any pulse is allowed. After that, it sends a short pulse only
when a seizure starts, never on a timer. Everything on the page follows from that: patience before action, and a
doctor's judgement between the two.

## Real user

An epilepsy doctor or epilepsy nurse at a specialist epilepsy centre, reviewing logged events between clinic visits.
Second: the adult patient and their carer, often tired or shaken after a seizure. Third: scanner staff at night, and
the theatre team during the operation.

## Voice: patient, careful, plain

- **Patient.** Nothing is rushed. Listening comes before pulsing, and the words say so. No urgency in sales terms.
- **Careful.** Every number carries its label. Every guess is called a guess. Every gap is named, never hidden.
- **Plain.** Words a tired patient or carer can read. One idea a sentence, 25 words or fewer, terms explained.

Words we use: listen, logged event, diary entry, short pulse, seizure start, false alarm, unsure, pulses off, ready check.
Words we avoid: shield as a promise, stops seizures, protects you, smart, breakthrough, any claim of results.

## Mark: a calm trace, a burst, one pulse

A small hand-drawn mark, inline SVG in one ink colour (`currentColor`), no rust, no gradient:

- a calm wavy line: the brain's usual signal;
- a short burst of sharp spikes: a seizure starting;
- one small upright bar: the single short pulse;
- the line calm again, lower;
- a faint dotted line above the calm part: the weeks of listening only.

The wordmark sits beside it in the same SVG: "NeuroShield" in the house serif and "RNS" in the house mono, set with kit
tokens in a small page-scoped style. The same SVG opens the page and heads the Event review screen section.

## Story: the order of the argument

1. **Opening.** An implant that would listen for weeks, then answer a seizure with a short pulse as it starts. One line names the planned
   difference from NeuroPace's approved implant, scanner safety, and says it is untested. Where it stands.
2. **Seizures that drugs do not stop, seen by patient, doctor and hospital.** Three people, three needs.
3. **A strip on the brain that listens first and pulses only at a start (FIG. 1).** Where each part sits, and three model numbers.
4. **Weeks of listening come before any pulse.** One operation, listen only, then pulses. The nine parts in a fold.
5. **Read one listen-only week the way the epilepsy doctor would (FIG. 2, signature interaction).**
6. **An approved implant already works this way; ours is untested.** Public records and named gaps.
7. **Six choices we have not made yet.** The biggest one first, the rest in a fold.
8. **Draft screens for patient, carer, nurse, surgeon and scanner staff.** All folded, none built.
9. **The words on screen when something fails, and the safe fallback.**
10. **Screens for someone just after a seizure, or gloved in theatre.**
11. **The first implant: adults, one strip, one deeper lead.**
12. **The full-approval route a permanent brain implant must take.**
13. **Six ways it could fail, each with a cheap first test.**
14. **The first 18 months, as plans and not promises.**
15. **Side column.** Three labels on every figure here; the full notes, the slides and a word list.

## Signature drawing

FIG. 1, from `scripts/startups/neuroshield-rns_drawing.py` (house drawkit): scalp, skull and brain lifted apart, the
implant set into the skull, two leads, the clinician screen, and a ghost box for the test in people not yet run. The one
rust part is the brain-surface strip, labelled "listens first, pulses later". Label: Teaching picture.

## Signature interaction

"Read one listen-only week." A drawn week, Monday to Sunday, with a calm trace, five logged bursts and diamonds for diary
entries. Below it, the five events as the Event review screen would list them. The reader marks each one seizure, false
alarm or unsure. The mark under each burst changes shape (dot, cross, stripes), the count updates, and the screen words
follow. Only when all five are marked does "Go to the ready check" open. The ending reacts to the reader's choices.
If Event 2 or Event 5 (both with a diary entry naming a seizure) is marked false alarm, or any event is left unsure,
the screen says "Not ready yet", names the clash, and says the doctor would look again before the ready check. If no
mark clashes with a diary entry, it shows the ready check words with the false alarm count and says "No mark clashes
with a diary entry". It never says the marks agree with the diary, since Events 1 and 4 have no diary entry. Either way, pulses are still
off. Ink only, no rust. Label: Teaching picture. Made-up week, no data, no implant.

## Second half: one line before each fold

From "Six choices we have not made yet" onward, every section puts one visible line before its fold. The line carries
the listen-first idea in that section's terms, so the folds never read as a template:

- Draft screens: each screen keeps one order; the implant listens, a person logs, the doctor judges.
- Failures: when in doubt, the implant does less; it keeps listening and holds pulses off.
- Tired or gloved users: just after a seizure, one button; the judging comes later, from the doctor.
- First implant: small on purpose.
- Approval route: like our implant, the route watches before it acts.
- Risks: false alarms come first; the battery and carers' trust depend on them.
- First 18 months: listening first here too; the detector meets public recordings before anything is built.

## Model numbers carry their conditions

The three model numbers (62 ms, under 0.5 °C, 10 years) always sit beside what they rest on: the detector was not run
on real brain recordings and its false alarm rate is not known; the heating was not run to the ASTM F2182 test method;
the battery life depends on that unknown false alarm rate.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim approval by the US regulator (FDA), sales, users or measured results.
