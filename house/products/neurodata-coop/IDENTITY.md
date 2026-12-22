# NeuroData Co-Op: identity brief

NeuroData Co-Op is a software prototype by NeuroForge OS. It reads the status column of a consent log for brain
recordings and holds the whole share if one row says no. It has not been tested with real users, biobanks or hospital
teams, and no regulator has reviewed it. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One row holds the whole list. The check reads one column, `status`. If a single row says fail, error, rejected or
denied, the whole list goes on hold, not just that row. Everything else about the product (the saved run, the
fingerprint, the report) follows from that one rule. The rule is deliberately narrow: only four words count, so
withdrawn, revoked and blank rows are not caught by the server. That gap is said out loud wherever the rule is.

## Real user

A research data manager at a biobank or a hospital research team that pools brain recordings. Before a recording
leaves the building, they must show that the donor agreed. Today that lives in a spreadsheet. They read every word,
they are wary of any tool that says "all clear", and they answer to an ethics board (IRB) and a privacy officer.
Second: the IRB coordinator who asks to see the proof.

## Voice: literal, guarded, plain

- **Literal.** Say exactly which words count, which column is read, and what a result means. Never round "no blocking
  status found" up to "consent confirmed".
- **Guarded.** Every clear result comes with what it did not check. Every claim names who made it. "Not known yet"
  stands next to what is known.
- **Plain.** Everyday words. Explain each short form once: CSV, EEG, IRB, HIPAA, SHA-256, API, 21 CFR Part 11.

Words we use: row, status, hold, clear, check needed, blocking word, consent log, fingerprint, saved run, not caught.
Words we avoid: compliant, verified consent, secure, guaranteed, seamless, any claim of users, customers or results.

## Mark: the status column with one cross

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill, no gradient:

- a ruled sheet, slightly uneven, with four row lines: the consent log;
- a thin upright rule near its right edge that sets off the status column;
- in that column, three small ticks and one cross on the third row: three clear rows and one blocking row;
- a hand-drawn bracket outside the sheet that runs from the cross down the whole edge: one row holds the list.

The wordmark sits beside it in the same SVG: "NeuroData Co-Op" in the house display serif and "CONSENT" in the house
mono, set with kit tokens only. The same SVG sits in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Read the status column, hold the whole share if one row says no. Mark, the gate's exact words
   ("Hold: do not share", "No blocking status found") beside the opening line, status, the pilot link.
2. **One missed "withdrawn" row is enough to share a recording without permission.** Our guess, not an interview.
3. **One blocking row puts the whole list on hold.** The rule, three steps and FIG. 1, the hold gate.
4. **Counts.** Four blocking words, one row is enough, one column read (scope and expiry hatched as not read).
5. **Flip one row and watch the whole list go on hold.** The product screen's row strip.
6. **Only four words count, so withdrawn and blank rows still pass.** What is known, the gaps, the open questions.
7. **The consent check is built; the co-op around it is not.** Built and later, example prices marked not live.
   The screen offers a PDF report only; a ZIP bundle on the screen is in the Later list.
8. **Side column.** Where it stands, why FIG. 1 carries one label, three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurodata-coop_drawing.py`: a consent log drawn as five row slabs on a drafting slab.
One row is lifted out of line. It is the one rust part: the row marked denied. Ahead of the rows, a closed gate bar
spans the whole path, because that one row holds every row. Beyond the gate: the saved run with its fingerprint and
the report. Two ghosts: brain recordings (not read yet) and scope and expiry checks (not built yet). Label: Teaching
picture.

## Signature interaction

"Flip one row." After the consent log loads, the product screen draws one tile per row in a strip, in the order of
the list, each tile showing its status word. Pressing a tile changes that row's status in the list (pass, denied,
withdrawn, blank, then back to pass) and runs the same `/api/audit/upload` check at once. The strip and a gate line
above it redraw from the server's answer: "Clear to share" or "Hold: do not share", with rows that block drawn
solid-crossed and rows the server does not know (withdrawn, blank) drawn hatched as "check needed", never as clear.
It uses only the existing call and the list on screen. Ink only; the screen's one rust mark is the "you are here" step.

## Said the same way on both pages

- **Maker.** "A software prototype by NeuroForge OS", the code project that builds the prototypes on Sense.Silicon.
  Never "a small startup team".
- **Who can see runs.** "Other testers in the shared demo may be able to see your runs. Use made-up rows only."
  The workspace is a random ID kept in the browser, not a lock, so never say other testers cannot open runs.
- **Who decides what.** "The server counts any other value as clear; the screen marks a blank or unknown word 'check
  needed'." On the screen, the legend leads with what to do: "Check needed: not cleared, check this row yourself".
- **The hold line.** "Hold: do not share", word for word, on the landing page, the screen's gate line, the screen's
  result heading and the PDF report. The server's own text is outside these pages and is not changed here.
- **Prices.** "Example price, not live": Pro, $799 a month for 10 user seats; Enterprise, $2,999 a month for 50 user
  seats. Same names and seat counts on both pages.
- **Workspace.** Never say only invited teams can open the demo. Anyone who loads the screen gets a token.
- **Speed and size.** No unmeasured claims such as "about a second" or "any number of rows". Say "Up to 10 MB".
- **Product screen footer.** No investor or business-plan link on the working screen; it stays on task.
- **Downloads.** "PDF report". No ZIP promise until the screen has the button.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No new contact route. No email, form, phone number or booking link is added.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
- The screen footer keeps the words "Truth-in-Evidence Charter" (a server contract). It names the builders' own
  writing rule and says no one outside has checked it. It never promises more than that.
