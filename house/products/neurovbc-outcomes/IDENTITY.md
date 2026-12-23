# NeuroVBC Outcomes: identity brief

NeuroVBC Outcomes is a software prototype by NeuroForge OS. It runs on our own test server and saves results there.
It has not been tested with real users, payers or patients, and no regulator has approved it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One line through a batch. A batch of rehab milestone records (one check per row) clears the 85% line, or it does not.
With 20 rows, 17 must pass. The tool reads status words literally: only fail, error, rejected and denied fail a row.
Every other word passes, including a blank, "failed" and "pending". So the product's honest centre is twofold: where
the line falls, and which rows sit on the pass side only because of a loose word. VBC means value-based care: some
payment depends on patients reaching agreed goals (some or all of it).

## Real user

The reimbursement or market access analyst at a brain or nerve device maker that has, or wants, a value-based
contract (our guess; not interviewed). They hold a spreadsheet of milestone checks after rehab (recovery care after a
brain or nerve injury). They want a plain, repeatable count to bring to their own team before any payer talk.
Second: the clinical operations lead who keeps the milestone records tidy.

## Voice: plain, literal, even-handed

- **Plain.** Spreadsheet words: rows, status, count, line. No finance talk, no sales talk.
- **Literal.** Say exactly what the code does. "Failed" is not "fail", and the page says so. Numbers are counts.
- **Even-handed.** A short batch is "below the line", never "bad". A clear batch is "meets the line", never "approved".

Words we use: row, status, batch, the 85% line, rows to spare, short by, counted as passed, fixed example, not tested.
Words we avoid: compliant, certified, guaranteed, audit-ready, seamless, "pass rate floor", "in seconds" or any speed
claim, "pilot users", any claim of results, users or customers.

The answer in one line, used on both pages: "You get one answer: meets the 85% line or below it, with the rows to
spare or the rows short."

VBC, said the careful way on both pages: some or all of the payment depends on patients reaching agreed goals.

## Access, stated the same way on both pages

Said once, in one sentence: "You cannot try or buy this yet: the check screen runs only on the builders' closed test
server." Then: test accounts are not handed out, and there is no way to ask for a pilot. On the screen itself, the Workspace
box says the same thing in one plain line ("Only the builders can make test accounts, and they do not hand them out"), then explains the shared demo workspace and the optional test account sign-in. The screen never tells a visitor to do
something they cannot do, such as sign in with their own account. The shared-demo download hint says instead: "Compare
the Run ID in the report with the one above before you rely on a download." The screen
never addresses "pilot users" and never tells a first-time reader to sign in before the example line.

## Mark: steps over a line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- three slightly uneven steps rising left to right: milestones on the way back after an injury;
- a dashed level line drawn across the steps: the 85% line;
- a small tick on the top step: a milestone check marked pass.

The wordmark sits beside it in the same SVG: "NeuroVBC" in the house display serif and "OUTCOMES" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Does a batch of rehab milestone records clear the 85% line? Status, who is describing it, no way to try.
2. **A batch of 20 clears the line when 17 pass.** FIG. 1, the cards and the line, and the three fixed rules.
3. **Some of a device maker's pay can depend on patients reaching their goals.** The analyst's worry, our guess.
   The worries are written as "A maker might say: ...", never in quote marks, so they cannot read as interviews.
4. **Only four status words can fail a row.** Paste, count, keep a fingerprint. The literal rule, stated once.
5. **The tally bar on the check screen.** The signature interaction, described as a preview.
6. **Where a count of rows can mislead.** Known limits and the open gaps, drawn as gaps.
7. **The batch check today, and what is left for later.** In and out, and the example prices marked not live.
8. **Side column.** Where it stands, the one label on the page, and three rules the builders have not settled.

## Signature drawing

FIG. 1, from `scripts/products/neurovbc-outcomes_drawing.py`: twenty upright record cards stand in a tray on a drafting
slab. A taller divider sits between card 17 and card 18: the 85% line, the one rust part, with a dashed halo. Three
short cards past the line are the fails. One card is a ghost: a blank status, counted as passed without notice. A
ghost box beyond the tray stands for outcome checks and payment, which this tool does not do. Label: Teaching picture.
Caption: "C is in colour: it is the 85% line." B and E are called gaps, never "not run", because a drawing is not run.

## Signature interaction

"The tally bar." On the product screen, one bar shows every row of the pasted batch, sorted: passed rows in solid ink,
rows counted as passed only because of a blank or loose word in hatching, failed rows as open cells. A dark tick marks
the 85% line, and a line of words says the rows to spare or the rows short ("Meets the 85% line (preview)" or
"Below the 85% line (preview). Short by N rows"). The server result uses the same rule (the screen's `minPass`, which
matches the server's rounding), so "Short by N rows" under the bar and in the result always show the same N.
A passing result keeps the same promise: it gives the rows to spare ("No rows to spare: one more fail drops it
below." or "N more rows can fail and it still meets the line."). When rows pass only because of a blank or a loose
word, that line sits directly under the verdict title, so a clear pass is never read without it. Under the bar, each row is a button. Press
it to flip that row between pass and fail in the records box; the bar redraws at once. The bar is marked as a preview.
The answer and the saved result come only from the existing `/api/audit/upload` call. If the records change after a
check, the result is marked "records changed since this check" until it runs again. Before a check, the server result
shows "not run", never zero. Ink only; the screen's one rust mark is the main "Check records" button.

The default example tells the same story as FIG. 1: 20 rows, 17 passing, one of them a blank status, three fails.
So the hatched "counted as passed" cell and the line "only because of a blank or a loose word" show on first load.
The short example (8 rows) carries a "pending" status, a loose word that also counts as passed.

On the screen, "What this is" names the builder and the server: an untested studio prototype by NeuroForge OS, run
on the builders' test server, not a live service. The limits list says only the builders can re-check the result
fingerprint today, matching the landing page.

## Sources, said once

Every behaviour on the landing page is read from the builders' code and not tested outside the builders. That is said
once, in the side column's "Source." line, not repeated under each section.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- The screen must keep the exact words "Truth-in-Evidence Charter" visible (a product contract). Say it once, plainly,
  as the heading the limits are listed under; do not explain it with a slogan.
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
