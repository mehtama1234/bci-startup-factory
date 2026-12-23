# NeuroDrug BBB: identity brief

NeuroDrug BBB is a software prototype by NeuroForge OS. It compares three typed numbers with fixed limits and saves
the result on our own demo server. It has not been tested with real users, devices or patients, and no regulator has
cleared or approved it. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The window, the ceiling and the floor. Each of the three numbers has a different kind of limit:

- **Ultrasound strength (MI, mechanical index)** must sit inside a window: 0.30 to 0.80. Too weak, and the
  blood-brain barrier (BBB) stays shut. Too strong, and small bleeds can happen.
- **Bubble noise** must stay under a ceiling: 3.5 dB (decibels) or less above the background.
- **The brain-signal repeat-test score (ICC)** must stay above a floor: 0.80 or more.

The product answers one question for each number: is it inside its own kind of limit, and by how much? All three
limits are the prototype's own fixed rules. No clinician or regulator has reviewed them.

NeuroDrug BBB is not BarrierSonix BBB. BarrierSonix listens to the bubble echo during a session. NeuroDrug BBB checks
the planned numbers before a session, on paper. So the screen never borrows that name: its pre-filled device label
and both examples use the neutral "Test rig A".

## Real user

Not chosen yet, and the page says so. The two candidates:

- a research nurse or trial coordinator on a focused-ultrasound drug trial, checking a session plan the day before;
- an engineer on an ultrasound device team, checking a test-shot reading against a written limit.

The landing page names both and says the choice is open. The product screen's wording is written for the first
candidate, and its opening line says so ("The first user is not chosen yet").

Both want a quick written check to put in the notes, and both must be told plainly that a pass is not a safety
approval. Second reader: the trial physicist or study doctor who reviews the printout.

## Voice: careful, plain, exact

- **Careful.** A pass is "inside this tool's limits", never "safe". A fail is "outside the limits", never an alarm.
  Every limit is called the prototype's rule, not a medical standard.
- **Plain.** Everyday words first. Each short form (MI, dB, ICC, EEG, PCD, BBB) has its meaning next to it once.
- **Exact.** Name the number, the limit and the distance between them, with units. 25 words or fewer a sentence.
- **Whose limits.** Say "this prototype's limits" or "this tool's limits", never just "its limits". The landing
  headline asks: "is a planned brain drug-delivery ultrasound session inside this prototype's limits?"

Words we use: window, ceiling, floor, inside, outside, room left, test shot, fixed example value, not checked, not
built, not reviewed.
Words we avoid: safe, approved, validated, guaranteed, clinical-grade, seamless, any claim of results or customers.

## Mark: the window in the wall

A small hand-drawn mark in one ink colour (`currentColor`), strokes only, no rust, no fill colour, no gradient:

- a hand-drawn wavy line, broken in the middle: the wall of a brain blood vessel, the barrier;
- two small square brackets standing at the edges of the break: the strength window, held open, no wider;
- a small capsule outline passing through the break: the drug getting in.

The wordmark sits beside it in the same SVG: "NeuroDrug" in the house display serif and "BBB" in the house mono, set
with kit tokens only. The same SVG paths are used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A check that a planned ultrasound session sits inside its window, before the session. The mark, what
   you take away, merged into the first paragraph in plain words ("inside" or "outside" for each number, and a
   receipt code; the rulers stay the per-number preview), the status line, and FIG. 1.
2. **Too weak keeps the barrier shut; too strong can cause small bleeds.** The trial team's worry in our words, with
   no quotation marks (nobody said it), marked as general background claims, source not checked here, with the gap:
   no published study attached yet.
3. **Three numbers, three kinds of limit.** The counts row: the window, the ceiling, the floor, and "tested with real
   users: not yet" as a hatched gap. Label: Our calculation.
4. **The day-before check: type, compare, keep the receipt.** The three steps on the screen.
5. **Watching each number sit inside its own limit.** The product screen's limit rulers, drawn as FIG. 2: what moves
   as you type, and what only the server decides.
6. **Three facts about the code, and three open gaps.** What the rules do, the receipt code, the fixed example
   values, then the gaps drawn as gaps.
7. **In the first screen, and still out of it.** In and Out, then example prices marked not live.
The reading sliver has one segment per step section: the opening, FIG. 1's own section, and steps 2 to 7, eight in
all.

8. **Side column.** Where it stands (not tested, not approved, no sales), what the labels mean, and the founders'
   open questions.

## Signature drawing

FIG. 1, from `scripts/products/neurodrug-bbb_drawing.py`: three rulers laid on a drafting slab, one per number. The
front ruler is the strength scale in three blocks, too weak, the window and too strong; the window block is the one
rust part, with a pin standing in it for the typed MI. Behind it, the bubble noise ruler ends in a raised wall (the
ceiling) and the repeat-test ruler starts with a raised step (the floor). A ghost box stands for a live device feed,
which is not built. A drum at the end is the saved record with its receipt code. Label: Teaching picture.

FIG. 2, from the same script (`rulers` argument): a flat ink still of the screen's three limit rulers, with the
inside-limits example's ultrasound numbers typed in and the brain-signal step skipped. Its title and caption say both, because the
screen's "Fill inside-limits example" button also fills a passing score (0.88, "0.08 above the floor"). The strength marker stands inside the window, the bubble noise marker stands under the
ceiling wall, and the skipped repeat-test ruler is hatched with a dashed edge, never a marker at zero. No rust, since
the page's one rust mark is in FIG. 1. Label: Teaching picture.

## The landing page's next step

The check screen is not public yet, and there is no contact route. So the hero's main button points the one-minute
reader at FIG. 2 ("See the rulers in FIG. 2"), the rulers that move as you type. The Explore link is the second,
outlined button.

## Signature interaction

"The limit rulers." On the product screen, three small rulers sit above the result. As the user types, a marker
moves on each ruler at once: the MI marker inside or outside the shaded window, the bubble noise marker under or over
the ceiling, the score marker above or below the floor. Each ruler says in words where the number sits and how far it
is from the limit, in the screen's own words ("Inside the window, 0.25 from the nearest edge.", "0.7 dB over the
ceiling."). The landing page quotes these exact words. If the brain-signal step is skipped, the
third ruler is drawn hatched with the word "skipped", never as zero. The rulers use only the limits already printed
on the screen. They are marked "preview, not the check". The verdict and the receipt code come only from the existing
`/api/bbb/verify` call. If a number changes after a check, the result is marked "numbers changed since this check".
Ink only; the screen's one rust mark is the "you are here" step. On first load the pre-filled numbers count as example values until the user edits them, so the first result says
"Example numbers inside this tool's limits" and "Enter your own numbers to check your plan." Editing only the device label does not change that: the numbers are still the example values. Only typing in
the MI, bubble noise or score boxes makes them "the numbers you entered". A number outside a limit
is always "outside the limits", never "fail". The example buttons say so too: "Fill inside-limits example" and
"Fill outside-limits example". Every outside-the-limit message opens the same way, naming the prototype's rule:
"Outside this tool's limit (MI below 0.30).", "(MI above 0.80)", "(bubble noise above 3.5 dB)", "(repeat-test score
below 0.80)". Any reason after that is marked as background or a "may", never stated as fact. The tool marks readings; it never tells anyone to stop a session.
Counts that have not run say "Not run" and "filled
in after you press Run check", never zero.

The screen's footer keeps the words "Truth-in-Evidence Charter", explained in one plain sentence as a rule we wrote
ourselves, not an outside seal.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA (US Food and Drug Administration) clearance or approval, revenue, customers, users or measured
  results. Keep every "not tested" line.
