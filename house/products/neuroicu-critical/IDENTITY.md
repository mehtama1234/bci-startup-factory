# NeuroICU Care Desk: identity brief

NeuroICU Care Desk is a software prototype by NeuroForge OS. It runs on our own test server and saves results there. It
has not been tested with real users, nurses, carers or patients, and no regulator has approved it. This brief sets how
the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One kit, three places. A quick EEG (brain-wave recording) kit is fitted at an ICU (intensive care unit) bed, carried
through a long nursing shift, and later fitted at home by a family carer. The desk asks one question: does the same kit
pass in all three places? Two of its four numbers are minutes on a clock: minutes to a clean signal at the bed, and
minutes for a carer to fit the headset. "Ready" means every place passes our unreviewed planning limits. It never means
clinically ready.

## Real user

A charge nurse or ICU educator who is asked to judge a new quick EEG kit before a trial. They have a vendor sheet or a
small timed trial. They want a calm, plain check of four numbers, to bring to the unit's neurologist and buyer.
Second: the home care team lead who will train family carers.

## Voice: calm, exact, brief

- **Calm.** A night-shift tone. No alarm words, no praise, no sales talk. A fail is "past the limit", not "danger".
- **Exact.** Minutes, percent and score every time. Name the limit, the number typed and the time to spare.
- **Brief.** One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: bed, shift, home, minutes to a clean signal, caught, time to spare, past the limit, planning limit,
fixed example, not tested, not reviewed.
Words we avoid: safe, guaranteed, validated, clinical-grade, seamless, any claim of results, users or customers.
Same words on the landing page and the screen: "quick EEG kit" (never "rapid"), "planning limit" (never "rule of thumb").
The thing being checked is always the "kit" (field "Kit name", card "A. At the ICU bed: kit setup"), never "device".
The landing page describes how the desk works ("A care team types four numbers"), never "you type": outside readers
cannot use the prototype yet.
The family member is always the "carer" (field "Home carer fitting time"), never "caregiver" on screen.
On the screen, never mention pilots or a person to contact. Pilots are not open yet, and the screen says so.
Who sees saved data: "the NeuroForge OS builders". If a check fails twice: "try again later".
The screen's footer keeps the words "Truth-in-Evidence Charter", said as our own promise, not as team jargon.
Receipt codes: the screen shows the first 16 characters. Never claim a reader can recompute or compare them yet.
Plain receipt gap, on the landing page: a receipt code only proves a record is unchanged if a copy is stored
somewhere nobody can edit. We have not set that up yet.
One name for the seizure number everywhere: "Silent seizures caught, in %" (screen field, board and landing page).
Explain it as "seizures with no visible shaking"; never open with a medical term such as "non-convulsive".
Example kits on the screen are plainly made up: "ExampleKit-Pass" (passing example) and "SlowKit-Demo" (failing
example). Never use a name that sounds like a real vendor product.

## Mark: the quiet spike

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a soft headband arc with three electrode dots: the quick kit on a head;
- under it a calm brain-wave line that breaks into a short run of sharp spikes, then goes calm again: a seizure with
  no shaking, seen only on the recording.

The wordmark sits beside it in the same SVG: "NeuroICU" in the house display serif and "CARE DESK" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** One quick brain-wave kit, checked at the bed, across the shift and at home. FIG. 1: one kit, three places.
2. **Counts.** The four planning limits, labelled Our calculation.
3. **Some seizures make no movement at all.** The nurse's worry, in our words, and the gap: not an interview.
4. **One kit has to pass at the bed, across the shift and at home.** Type, check, read one answer, a receipt code is saved.
5. **Two stopwatches and two rulers.** The product screen's live board: what moves, and what only the server decides.
   FIG. 2 shows one stopwatch face and one ruler as a still. The heading says the board is "a preview the check screen
   draws as numbers are typed (not open to outside users yet)". Never suggest the reader can open or move it today.
6. **Ten of the fourteen inputs are fixed today.** What runs, and the open gaps drawn as gaps.
7. **What the desk does now, and what waits.** In and out, and the example prices marked not live.
8. **Side column.** Where it stands (not approved, not for patient care, no sales), the three labels, three open choices.

## Signature drawing

FIG. 1, from `scripts/products/neuroicu-critical_drawing.py`: a drafting slab holding an ICU bed, a nurses' desk with a
shift clock, and a small house. In front sits one kit, a case with a headset, joined to all three by dashed paths. The
kit is the one rust part. A ghost box stands for tests with nurses and carers, which have not been done. Label:
Teaching picture.

FIG. 2, from the same script (`python3 scripts/products/neuroicu-critical_drawing.py board`): a flat still of the
stopwatch board in the screen's ink. One stopwatch face (setup at the bed, 4.2 min, limit tick at 6, hatched band past
the limit) and one ruler (silent seizures caught, 94%, dashed limit at 90, hatched band below it). HTML callouts carry
the words. No rust: the page's one rust mark stays FIG. 1's kit. Label: Teaching picture.

## Signature interaction

"The stopwatch board." On the product screen the nurse drags a slider or types a number. Two stopwatch faces
(setup at the bed, fitting at home) and two rulers (silent seizures caught, shift workload) redraw at once. Each shows
its planning limit, where the number sits, and the time or points to spare, in words. Past the limit is drawn as a
hatched band, not a colour. Each place gets a pill. The board is marked as a preview. The answer and the saved record
come only from the existing `/api/care/audit` call. If a number changes after a check, the result is marked "numbers
changed since this check" until it runs again. Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
