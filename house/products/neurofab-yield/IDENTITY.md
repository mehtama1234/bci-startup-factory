# NeuroFab Yield: identity brief

NeuroFab Yield is a software prototype by NeuroForge OS. It runs on a test server under a demo account. It has not been
tested with real users, no regulator has approved it, and it cannot release chips. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One wafer, counted die by die, against a floor. A wafer is the silicon disc that brain-implant chips (dies) are cut
from. Each die has one row in the tester's table. The server counts the dies that pass both limits (contact resistance
150 kΩ or less, leakage 5 nA or less) and the tester's mark. If 70% or more pass, the answer is "ready for QA (quality
assurance) review"; below that, "hold". Every answer is a count of dies against that floor, and the margin to it.

What it does not do: three of its four checks use fixed example numbers, blank cells count as met, and the QA sign-off
stays outside the tool. Those gaps are drawn as gaps.

## Real user

A quality engineer or QA lead at a small team that makes brain-implant chips. A wafer has just come back from test as
a long table. They must decide hold or pass it on, then write it up. Second: the QA lead who reads the PDF summary.
Hospitals and clinicians are not users; the tool never touches patients or implanted devices.

## Voice: exact, sober, plain

- **Exact.** Give the count and the floor: "18 of 20 dies pass; the floor is 14". Name the limit a die broke. Never
  "good yield" or "looks fine" on its own.
- **Sober.** No praise, no urgency. Say "the map points to hold", never "your wafer failed". Say what is an example
  number, every time it appears. A pass is never a release.
- **Plain.** Explain each term once where it appears: wafer, die, QA, kΩ, nA, CSV. Sentences of 25 words or fewer.
  Headings say what the section shows.

Words we use: wafer, die, row, count, floor, margin, to spare, short, hold, ready for QA review, blank cell, counted as
met, example only, not built, not tested.

- **One wafer, every time.** The verdict speaks of the wafer, never "this batch": "The count points to hold this wafer".
  "Batch" appears only where it truly means many wafers, such as the lot ID.
- **One term for blanks.** On every surface a missing value is a "blank cell, counted as met": step 1, the map legend,
  the die read-out, the result and the landing page. Where we say the server puts in a typical value (45 kΩ, 0.8 nA,
  pass), we say it is the same blank cell.
- **One count, named.** When the screen shows two counts, it names which is which. With "Count blank cells as fails" on,
  the result says the map matches the server with blanks counted as met, then gives the stricter count.
- **Plain words before names.** The screen's closing line says the rule first: "We only claim what the check can show."
  The name "Truth-in-Evidence Charter" follows, as the name of that rule; the fleet needs those words visible.
- **No untested privacy promise.** The screen never says a workspace is private or that only one tab can open it.
  It says: "Your checks go to a demo workspace made for this browser tab. Whether others can see it has not been tested
  yet." What the server keeps, and where data goes, is tagged as "the builders' reading of the code", not checked by
  anyone outside the team, the same way the landing page tags it.
Words we avoid: release-ready, certified, validated, compliant, guaranteed, private, secure, any claim of results, customers or users.

## Mark: the wafer with one crossed die

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill, no gradient:

- a slightly uneven circle with a flat edge at the bottom: a silicon wafer and the flat cut that shows its direction;
- a hand-ruled grid across it: the dies;
- one die near the centre crossed out: the die that fails, which is what the tool exists to find.

The wordmark sits beside it in the same SVG: "NeuroFab" in the house display serif and "Yield" in the house mono, set
with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** NeuroFab Yield: count the good chips on one wafer, then hold it or send it for review. Status and
   every "not ready" line.
2. **Eighteen of twenty dies pass, and the floor sits at fourteen.** FIG. 1, the arithmetic (Our calculation), the
   pass rules as a counts row, and where those rules come from.
3. **Every wafer comes back from test as one long table.** The quality lead's view, our guess, not an interview.
4. **From a die table to one of two answers.** Load, run, read and download; the fingerprint is not a signature.
5. **Step through each failed die on the wafer map.** FIG. 2, the screen's own map and tally drawn flat, then the
   product screen's interaction in four numbered steps: every die gets a square, step through the dies to check,
   see the margin to the floor, the server still decides. The open gap, "Blank cells are drawn as gaps", follows step 4
   as a hatched "?" row, so the numbers read 1 to 4 without a break.
6. **What the die count can show, and five gaps still open.** Blank cells, the limits, time saved, the out-of-date US
   rule, release. The rule's evidence and the three simulated checks sit in folds.
7. **On the check screen today, and left for later.** In and out; example prices marked not live.
8. **Side column.** Where it stands, the three labels on this page, and four choices about limits and checks the team
   has not made.

## Signature drawing

FIG. 1, from `scripts/products/neurofab-yield_drawing.py`: an example wafer of 20 dies on a drafting slab. 18 dies
stand up; the 2 that fail lie flat. Beside it, a tally rail of 20 slots holds the 18 passing dies; slots 19 and 20 are
empty outlines. The one rust part is the yield floor, a thin plate across the rail at slot 14 (70% of 20). The gap
from 14 to 18 is the margin: 4 dies to spare. The QA sign-off is a ghost box at the end of the rail.
Label: Teaching picture. One example wafer, not real data.

FIG. 2, from the same script (`python3 scripts/products/neurofab-yield_drawing.py 2`): the check screen's wafer map,
drawn flat from above in the screen's own grid, so the page and the screen visibly belong to one company. 20 squares
on a round wafer with a flat edge: solid for "Passes", open with a cross for "Fails" (dies 7 and 18, as in the ready
example), and one hatched square for "Blank cell, counted as met". Beside it, the tally bar holds 18 of 20 with the
floor line at 14. The floor line is ink here, not rust: the page keeps its one rust mark on the floor in FIG. 1.
The caption says the hatched square shows how a gap is drawn, and that the screen's hold example has two.
Label: Teaching picture. Not real data.

## Signature interaction

"The wafer map." On the product screen, the table chosen in step 1 (one of two example wafers or the user's own CSV) is drawn
at once as a round wafer, one square per row: solid for a pass, open with a cross for a fail, hatched for a die with a
blank cell. "Previous die to check" and "Next die to check" step through failed dies, then dies with blank cells; a tap
on a square also picks it. Each pick reads out its row: resistance, leakage, tester mark and the limit it broke.

Beside the map, a tally bar sets passing dies against the floor (the screen's one rust mark) and says how many dies are
to spare or short. A switch, "Count blank cells as fails", shows the stricter count; the server counts blanks as met,
and the words say so. Before any table is read, the map is a hatched gap and the counts read "None read", never zero.

Two built-in examples make the whole interaction visible in one click each. The ready example (20 dies, dies 7
and 18 fail, no blank cell) clears the floor with 4 to spare. The hold example (20 dies, 7 fail, blank cells on dies
9 and 20) counts 13 of 20, one short of the floor of 14; with blanks as fails it is 11. It shows the hatched square,
the stricter count, "short of the floor, so the map points to hold" and a die that "Passes, but only because a blank
cell counts as met." The landing page's step 2 says the buttons step through failed dies, then dies with a blank cell.

The map is a preview made in the browser with the server's own rules. The answer, the record and the files come only
from the existing `/api/fab/upload-wafermap` call and the two export calls. After a check, the result says whether the
server's count matches the map. If the table changes after a check, the screen says so until the check is run again.

## The out-of-date US rule, said wherever the PDF is handed out

One warning in the shared checking code names 21 CFR 820.184, a US rule replaced on 2 February 2026. In the builders'
own test the screen's PDF did not show that warning, so no surface says the PDF names it. Every surface that hands out
the PDF says the code names it: the screen's step 4, the "ready" next step, and the landing page's gap and its fold.
No timing claims ("takes about a second") without an evidence label.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
- The only source is the one already on the page: the FDA final rule "Medical Devices; Quality System Regulation
  Amendments", Federal Register, 2 February 2024. Add no others.
