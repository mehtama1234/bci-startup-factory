# NeuroInsure Risk Desk: identity brief

NeuroInsure Risk Desk is a software prototype by NeuroForge OS. It runs on our private test server and saves results
there. It has not been tested with real users, insurers or implant makers, and no regulator has approved it. It gives
no insurance quote or advice; a licensed actuary must review any decision. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The stack and the line. A brain implant's bench-test log is a list of rows, one test per row. Every row the tool counts
as a pass adds to a stack, and the stack must reach a fixed line: 90% of rows. Rows marked fail, error, rejected or
denied are pulled out. Every other word, even "failed" or a blank, stays in the stack as a pass. So a log can reach the
line on rows the count cannot be sure of. The product shows how close a log came, and what its pass rests on.

## Real user

An underwriter at an insurer asked to cover the first clinical trial of a new brain implant. There is no claims history
for devices like it. They hold the maker's bench-test log as a spreadsheet. They want a quick, repeatable first look
that they can hand to an actuary. Second: the actuary, who reads the saved result and its run number.

## Voice: sceptical, exact, plain

- **Sceptical.** Ask what a pass rests on. Name the known flaw (unknown words count as passes) wherever a verdict is
  shown. A pass is "meets the 90% line", never "safe", "approved" or "insurable".
- **Exact.** Rows, failures, percentages and the line, every time. Say how many more failures a log can take. "Not
  run" is never shown as zero.
- **Plain.** Insurance and lab words explained once: bench test, actuary, CSV (comma-separated values), PDF, ZIP
  (a compressed folder, not built), 21 CFR Part 11. One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: test log, row, failure, pass rate, the 90% line, flagged for review, not sure yet, room before the line,
unclear word, run number, tamper check, made-up log, not built, not tested, prototype. The landing page and the product
screen use the same words for the same things.
Words we avoid: risk score, underwriting decision, premium (except "no premium"), safe, validated, guaranteed,
seamless, any claim of results, users, customers or revenue. Also "check number", "fingerprint code" and "pass mark":
say run number, tamper check and the 90% line instead. In-house names such as "Truth-in-Evidence Charter" are never
used alone: the plain sentence comes first, and the saved report carries the plain sentence only.

Three outcomes, said the same way on both surfaces: meets the 90% line; flagged for review (below the line); not sure
yet (it reaches the line only by counting blank or unknown status words as passes, and saving is off until those rows
are fixed). "Not sure yet" shows only when the passed rows minus the unclear rows fall under 90%. A log that still
meets the line without them is shown as "meets the 90% line", with the "Please check first" note kept.

Who set the 90% line, said in one sentence on both surfaces: "The 90% line is a fixed number we chose in the code. No
insurer, actuary or regulator set it."

What the tamper check does, said the same way on both surfaces: it is a code that names the check on our test server.
It cannot yet catch an edited report, so the PDF is not proof against changes. Never say it catches edits.

Who can see a check, said the same way on both surfaces: "Anyone else using the demo workspace can see the checks
you run there." The screen adds that an account keeps your checks separate. Never say this is undecided.

How insurers might act is our guess, never fact. Any sentence about what an underwriter or insurer would do starts
"Our guess, not checked with any insurer:". Never write "in the planned product, cover would…".

Log size, said the same way on both surfaces: up to 5,000 test rows, not counting the header row. The screen tells a
spreadsheet user how to get a CSV: "In Excel or Google Sheets, choose File, then Save as or Download, then CSV."

What you can keep: the on-screen result, saved as a PDF from the browser's print window. The server's own report
file is paused. A ZIP bundle is not built. Never promise either.

## Mark: the ruled log

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly uneven sheet: the bench-test log;
- four short rows, each with a small tick: tests that passed;
- a dashed line drawn across the sheet and past both edges: the 90% line;
- under the line, one row with a small cross: the failure that the line has to absorb.

The wordmark sits beside it in the same SVG: "NeuroInsure" in the house display serif and "RISK DESK" in the house
mono, set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Count a brain implant's bench-test failures against one line, before you cover its trial. Then only
   the lede, one status line (prototype, not tested, not approved, no quote or advice, actuary must review), one
   button ("Explore the other ideas") and one note under it (no public demo, sign-up or contact form; private test
   server). No stack of small caveat paragraphs. "Aimed at insurers for now" lives in the open question on makers;
   the NeuroForge OS and Sense.Silicon sentence lives in the footer; the storage gap lives in step 6.
2. **A first implant trial arrives with no claims history to price from.** The insurer's view, marked as our guess.
   No quotation marks around invented words: they read as a real source. Each claim about insurer behaviour starts
   "Our guess, not checked with any insurer:".
3. **Ten test rows, one stack, and the 90% line it must reach.** FIG. 1 and the counts row (Our calculation).
4. **Paste the log, count the failures, keep the run number.** The three steps, with the failure words, the three
   outcomes (meets the line, flagged for review, not sure yet) and the browser PDF.
5. **Stress a passing log before you lean on it.** The product screen's stress ruler.
6. **Where a simple count can mislead an underwriter.** Known and not known, gaps drawn as gaps, 21 CFR Part 11.
   One gap row says where a test log is stored, who can see it and how long it is kept is not decided, so any
   trial log should be made up or anonymised.
7. **The first screen, and what it leaves to the actuary.** In and out, example prices marked not live.
8. **Side column.** Where it stands (a row counter, not a live service, not a quote, no way to reach us yet), the
   three evidence labels, and four choices we want trial insurers to settle.

## Signature drawing

FIG. 1, from `scripts/products/neuroinsure-risk_drawing.py`: a drafting slab. The test log sheet feeds a stack of nine
row blocks that reach a thin ledge held by a ten-tick post: the 90% line, the one rust part. One block juts out and
is hatched: the row written "failed", counted as a pass. The row marked fail lies crossed on the floor. Then the
saved result (F: "run number, and a tamper check that cannot yet catch edits"), and a ghost box for pricing, which is
not built. Label: Teaching picture.

## Signature interaction

"The stress ruler." On the product screen every row of the pasted log is drawn as a tile: solid for passed, crossed for
failed, hatched for a blank or unknown word. Tap a passed or hatched tile to try it as a failure. A ruler from 0 to 100%
moves at once against the 90% line, and one sentence says how many more failures the log can take, or how many it
must lose to reach the line. One switch counts every hatched row as a failure: the worst case. It is marked as a
preview worked out in the browser, with the same failure words as the server. The screen loads, first, a built-in
example that matches FIG. 1: ten rows, one "fail" and one "failed". So a hatched tile shows at once, and the worst-case
switch says "So this log's pass rests on unclear words." When the worst case still meets the line, it says the
opposite: "Even with every hatched row counted as a failure, this log meets the 90% line." So the switch gives an
answer either way. Two more examples are built in: mostly passing, and too many
failures. The stress panel sits between steps 1 and 2 and is titled "Optional: stress the log before you count it",
with a line saying the user can go straight to step 2; it is not a numbered step. Until Count the failures has run on
the exact log in the box, the ruler key and the sentence say "as the server will count it (worked out here)". Only
after a check on that log do they say "as the server counted it". Only the existing `/api/audit/upload`
call gives the verdict, run number and tamper check. An empty box is drawn as a hatched gap, never as zero. Ink only;
the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet (owner decision pending). The old pilot request button is gone from both surfaces, and both say
  there is no sign-up or contact form. No email, form, phone number or booking link is added.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
