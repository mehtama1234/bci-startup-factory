# NeuroTrial Ops: identity brief

NeuroTrial Ops is a software prototype by NeuroForge OS, the small team that runs the Sense.Silicon site. It runs on our own test server. It has not been tested with
real users or in a real trial, and no regulator has approved it. This brief sets how the product looks and sounds inside
the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

A screening list is an early clock. Each row is one person checked for a brain-implant trial at one of several
hospitals. From who qualified and how many hospitals there are, the prototype draws a month-by-month climb of people
enrolled. It asks one question: does the climb reach the full number by the target month? For an upload, the full
number is the list's own qualified count, raised to at least 20, and the target month is fixed at 18. An upload has no
box for the trial's real enrollment target, so it cannot say whether the list is big enough. The planning form lets
the lead type the number to enroll and a target month from 1 to 48. Then it adds two rule checks
(the public trial listing and follow-up once the device is on sale) and writes a report. Every check says pass or
hold. "Pass" means within limits we chose. It never means approved, and the forecast uses fixed guesses, not your list's own rate.

## Real user

A trial operations lead (or a clinical research coordinator) for a brain-implant trial run at several hospitals. They
have a screening list in a spreadsheet and a target month from the sponsor. They want an early, plain look at whether
enrollment will finish in time, to bring to the trial manager. Second: the regulatory lead who owns the listing deadline.

## Voice: orderly, candid, plain

- **Orderly.** The tone of a good trial log. Things come in the order the lead works: list, count, climb, deadline,
  report. Name the month, the count and the limit every time.
- **Candid.** Say what the prototype does not read. When a check runs on built-in example numbers, say so beside it.
  "Hold" means past a limit we chose, nothing more.
- **Plain.** One idea a sentence, 25 words or fewer. Explain every short form (IRB, DSMB, IDE, CSV, FDAAA 801).
  Headings say what the section shows.

Words we use: screening list, qualified, hospital, the climb, target month, month 18 (for an upload), full number, pass, hold, limit we chose,
built-in example numbers, public trial listing (the ClinicalTrials.gov item), follow-up registry (only the after-sale
study), not tested, a gap.
Words we avoid: ready (on its own), compliant, approved, validated, guaranteed, seamless, "within limits" or "needs
attention" as a verdict (say pass or hold), "registry" for the public trial listing, any claim of results, users or
customers.

One maker line, the same on the landing page and the screen: "NeuroForge OS, the small team that runs the Sense.Silicon
site". One question, the same on both: "will this screening list fill the trial by its target month?"

One file rule, the same on both: a blank "eligible" cell counts as qualified; yes, y, true, 1, pass or eligible also
count; any other value does not. With no "eligible" or "included" column, the server counts every row as qualified.
The screen warns about that, and about a missing "site_id" or "arm", and turns off downloads for the missing
"eligible" column. The server itself checks no columns: that is a gap, and both pages say so.

Do not set a "we only claim what we have tested" line beside the untested model. Say instead: "Nothing here has been
tested in a real trial." The screen keeps the words "Truth-in-Evidence Charter" (a contract), next to that plain
statement.

## Mark: the ticked list and the climb

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- on the left, four short ruled rows, like a screening list; three carry a tick, one is struck through (did not
  qualify);
- from the rows rises a hand-drawn stepped line, the enrollment climb, which meets a short dashed upright: the target
  month.

The wordmark sits beside it in the same SVG: "NeuroTrial" in the house display serif and "OPS" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Mark, then the question: will this screening list fill the trial by its target month? Then a short
   lede (the month your qualified people would all be enrolled, pass-or-hold checks, a report) and ONE status line:
   the maker line, not tested, not approved. Then FIG. 1. The fuller status sits in the side column, and what an
   upload checks sits in step 5; do not repeat them as a stack of bold lines in the opening.
2. **Eight hospitals, and one month that matters.** The operations lead's worry, in our words, and marked as our
   guess, not an interview.
3. **From screening list to the month the last person joins.** The steps and the ZIP fingerprint note. Step 3 says
   what the full number is for an upload (the qualified count, at least 20) and that month 18 is fixed only for uploads.
4. **The four limits written into the code.** Count row, labelled Our calculation, with the "not yet tried in a real
   trial" gap. Month 18 is "fixed for an upload; the planning form lets you choose 1 to 48", never "cannot be changed".
5. **Where the numbers come from, and where they stop.** Plain arithmetic, fixed guesses (with the plain sentence:
   for an upload, the full number is just the people your list already qualified, so it cannot tell you if the list is
   big enough), file problems the screen
   warns about but the server does not check, and
   the three open questions drawn as gaps. The rules fold (Public record).
6. **What you can run today, and what waits.** In and out, FIG. 2 (a small static climb with its readout, drawn in
   the screen's style), and the example prices marked not live.
7. **Side column.** Where it stands, the three evidence labels, and three decisions still open.

## Signature drawing

FIG. 1, from `scripts/products/neurotrial-ops_drawing.py`: on a drafting slab, a stack of list sheets (A) feeds a
counting box (B). From it rises a row of month blocks that climb step by step (C, the forecast). They meet a tall
post at the target month (D), the one rust part, because every check is judged against that month. A ghost box stands
for the real approvals (ethics board, safety board, FDA permission to test a device), which are a gap. Label:
Teaching picture.

FIG. 2, drawn by hand in the landing page (no drawkit): the screen's own stepped climb for the made-up example list
(28 qualified at 8 hospitals, all enrolled by month 8), the dotted full-number level, the dashed target month 18, the
hatched months past it, and a marker at month 5 with the screen's readout: "By month 5: about 13 of 28 enrolled. 8
hospitals open. 13 months before the target month." Ink only. Label: Our calculation.

## Signature interaction

"The enrollment climb." After a check or a plan runs, the product screen draws the server's own month-by-month curve
(`enrollment.curve`) as a stepped line, with the target month as a dashed upright and the full number as a dashed
level. The months past the target are hatched. The lead drags a month slider (or uses the arrow keys) and reads, in
words: "By month 9: 14 of 40 enrolled, 8 hospitals open, 9 months before the target." The previous run's climb stays
as a faint dashed line, with its own full number drawn as a faint level and named ("Last run: all 28") and in the
key, so switching from the example list to the list with problems shows the change. After a list check, a plain line
sits beside the climb: "Fewer qualified people make a smaller target here, so this climb cannot show a list that is
too short." The forecast card says the raised numbers in the open, not only in a fold: "Your list had 4 hospitals and
16 qualified; the model uses at least 6 and 20, so here it uses 6 and 20." Before any run
the climb is drawn as a gap ("Not run"), never as zero. Only the existing `/api/trial/upload-cohort` and
`/api/trial/orchestrate` calls feed it. Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No new email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
