# NeuroCaregiver Ops: identity brief

NeuroCaregiver Ops is a software prototype by NeuroForge OS. A test screen runs on our own computer and saves results there.
Anyone can try it with made-up lists, or send us one.
It has not been tested with real users, caregivers, study coordinators or patients, and no regulator has approved it.
This brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

The week at the kitchen table. In a home study of a BCI (brain-computer interface, a device that reads brain signals),
a family member charges, fits and fixes the headset every day. That work is rarely seen by the study team. The product
turns one week of it into a short list, one row per task, and holds the week to one line: 85% of tasks done means
"on track". Fewer means "needs a closer look". One open slot in the week is one task not done, and with a short list
one task can move the share by 12.5 points.

## Real user

A study coordinator or research nurse running a home study of a BCI. They hold a caregiver's task list for the week,
in a spreadsheet or on paper. They want a plain, quick sign of a caregiver falling behind, before that person leaves
the study. Second: the caregiver, whose only part is to share the list.

## Voice: kind, plain, steady

- **Kind.** The caregiver is doing unpaid work at home. A missed task is "not done", never "failure" or "non-compliance".
  We name what a task list cannot show: how the week felt.
- **Plain.** Kitchen-table words: charge the headset, fit it, fix a lost connection. Abbreviations explained once:
  BCI, CSV, PDF, ZIP, IRB, FDA.
- **Steady.** No alarm, no praise, no sales talk. A hard week is "below the line", and the next step is a talk, not a
  score. One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: week, task, done, not done, open slot, the 85% line, on track, needs a closer look, fingerprint code,
made-up data, not tested, prototype.
Words we avoid: compliance, adherence score, burnout score, failure, validated, seamless, any claim of results, users
or customers.

## Mark: the week card

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a soft headset arc, drawn by hand, with a short charging lead curling off one side: the device the caregiver tends;
- under it a row of seven small hand-drawn day boxes, Monday to Sunday;
- six boxes hold a tick; the fifth box is left open: one task not done.

The wordmark sits beside it in the same SVG: "NeuroCaregiver" in the house display serif and "OPS" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** See how a family caregiver's week of home device tasks went. Status and the pilot offer.
2. **The headset work that happens at the kitchen table.** The problem, marked as our belief.
3. **Seven days of tasks, held to one line.** FIG. 1 and the counts row, labelled Our calculation.
4. **Send one week's list, get one verdict, keep a fingerprint code.** The three steps, with the CSV caveats.
5. **Tap a task that was not done, and watch the week move.** The product screen's signature interaction, shown in
   FIG. 2, an ink still of the strip (solid ticked tiles, one hatched tile, the bar against the dashed 85% mark).
6. **A week can be on track while the caregiver is worn out.** Known and not known, gaps drawn as gaps.
7. **What the weekly check does now, and what waits.** In and out, the ethics note, example prices marked not live.
8. **Who acts on a hard week is still an open question.** The team's open choices.
9. **Side column.** Where it stands (a test screen on our computer, try it with made-up lists; not approved, not for
   medical use, no sales) and the two labels used.

## Signature drawing

FIG. 1, from `scripts/products/neurocaregiver-ops_drawing.py`: a drafting slab with a row of seven day trays, Monday to
Sunday. Each tray holds two task blocks: charge and fit. Wednesday has one open, dashed slot: a task not done. The week
feeds a counter, then the verdict against the 85% line: the one rust part, in a dashed halo. Then the saved result.
Device app logs, a strain survey and a social worker alert are ghosts, because they are not built. Label: Our
calculation.

FIG. 2 is a small hand-built ink still of the week strip, in the landing section on the signature interaction: the
steady sample week, Mon to Sun, 8 tasks. Seven solid ticked tiles, Wednesday's hatched tile with a question mark, and
the bar at 87.5% just past the dashed 85% mark. No text inside the SVG, no rust. Label: Our calculation.

## Signature interaction

"The week strip." On the product screen, the pasted list is drawn as a strip of task tiles grouped by day. Done tasks
are solid ink tiles. Tasks not done are open, hatched tiles, and each one is a button. Tap one to ask "what if this had
gone fine?" The share bar, the count and one plain sentence update at once, for example: "If Wed, Fix lost connection
had gone fine, 8 of 8 tasks would be done: 100%. That is at or above the 85% line." It also says how many more done
tasks the week needs to reach the line. Both sample weeks run Mon to Sun with 8 tasks (one a day, two on Monday), so
the strip matches the seven boxes of the mark and one task moves the share by 12.5 points. The steady week is 7 of 8
done (87.5%); the hard week is 5 of 8 (62.5%). Two keys, so hatching means one thing: a tile key ("solid tick is done;
hatched ? is not done, tap it; outlined tick is your what-if") and a bar key ("solid is done, outlined is your
what-if; dashed mark: the 85% line"). The bar's ground below the line is plain sand, not hatched.
It is marked as a preview worked out in the browser, using the same not-done
words as the server. Only the existing `/api/audit/upload` call gives the real verdict and the saved record. An empty
list is drawn as a hatched gap, never as zero. Ink only; the screen's one rust mark is the "you are here" step.

## Screen words

- The screen asks for made-up data: "Paste a made-up week of a caregiver's device tasks."
- The tab's test space is described only as what it is: "Each browser tab gets its own random test space, so your
  checks are kept apart from other visitors' checks." No security promise.
- Footer in plain words: "NeuroCaregiver Ops is a prototype that has not been tested. We only say what it does today."
  The words "Truth-in-Evidence Charter" stay visible, named as our rule for this.
- Software tests: "It has automated software tests; the results are not shown here, so treat this as unchecked."

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
- "Not run" is never shown as zero.
