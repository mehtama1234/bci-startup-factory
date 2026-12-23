# NeuroScale Bench: identity brief

NeuroScale Bench is a software prototype by NeuroForge OS. It runs on our own test computer and saves results there.
It has not been tested with real users, and no regulator has approved it. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One box, several checks. An implant design is a handful of numbers: channels, chip power, data compression and price.
The prototype runs six checks on them: one animal-to-human match check, then five design checks (heat, chip yield,
data rate, trial safety, margin). The boxes are linked to the checks unevenly. Compression feeds both heat and data
rate. Channels feed heat, data rate and margin. Implant type feeds data rate and trial safety. Chip yield has no box: it uses a fixed example chip size of 48 mm².
Trial safety uses a fixed example group of 36 people; only the implant type is yours.
So fixing one number can move another check. The product says which box to change next, and what it moves.

## Real user

An implant engineer at a device company or research hospital. Their implant has spent months in sheep, pigs or
monkeys. Before a first human study is planned, they want a first rough list of what will stop them, box by box.
Second: the team lead who reads the printed list and decides what to test next.

## Voice: practical, candid, exact

- **Practical.** Name the box to change and the direction. "Lower chip power from 60" beats "consider power".
- **Candid.** Say what the formula cannot know. A pass is not approval and not proof of safety.
- **Exact.** Units every time: °C, Mbps (megabits per second), %, US$, days. Say "rule of thumb", never "standard".
- One idea a sentence, 25 words or fewer. Headings say what the section shows, and stand on their own.

Words we use: box, check, limit, room left, past the limit, rule of thumb, fixed example, simple formula, gap, not run.
Words we avoid: certified, validated, safe, guaranteed, seamless, robust, any claim of results, users or customers.
No capitalised slogans or rule names used as chrome (see "Words on the product screen").

## Mark: the five-tine array

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly wavering vertical spine: one implant design, and the backbone of a needle array;
- five tines of different lengths running right from it: the five design checks of that one design;
- a dashed vertical line across the tines: the limits;
- one tine reaches just past the dashed line: a check that needs a box changed.

It reads both as an intracortical needle array (what is being tested) and as five bars against a limit (what the
tool shows). The wordmark sits beside it in the same SVG: "NeuroScale" in the house display serif and "BENCH" in the
house mono. The same SVG markup, with the classes `hk-mark` and `hk-mark__tag`, is used in the landing page's opening
and in the product screen's app bar. Page CSS sets its type with kit tokens only.

## Story: the order of the argument

1. **Opening.** Headline, one lede, status, the sample result, then FIG. 1. Nothing else comes before the drawing.
   - Headline: see which boxes in an implant design to change, before a first human study.
   - Lede: what a box is (one number you type, such as Channels, Chip power, Compression or Price), what the tool
     does, and who it is for, in one sentence: engineers at device companies and research hospitals who test
     brain implants in sheep, pigs or monkeys. The audience is said once, here, not repeated.
   - Status and next step read together, in one paragraph: prototype, not tested, not approved; who is who
     (NeuroForge OS built it and any offer is theirs; Sense.Silicon only describes it); "Can I see the screen?
     Not yet."; no pilot has run; no sign-up or contact route.
   - Sample result, labelled Our calculation because it is real output: the built-in example with problems
     (60 days, 4,096 channels, 60 mW, compression 50, $5,000) gave "Not ready yet: 3 problems found" twice on
     22 December 2026: study length, data rate and margin; heat passes at 0.965 °C. All three are fixable by a
     box. Re-run it if the formulas change.
   - After FIG. 1: "Each fix it can suggest names a box and a direction; the board shows which checks it moves",
     the fixed-example line, what a pilot would be, and the Explore button.
2. **Counts.** Six checks in one run, the heat and data rate limits, tested with real users: not yet.
3. **Fixing one number can break another.** The engineer's worry, in our words, and the gap: not an interview.
   The lines start "We think engineers would say" and are never set in quotation marks, so no one can lift them out
   as real testimony.
4. **One run: your study, your implant, then a list of boxes to change.** The three steps and the six limits in a fold.
5. **Press one box and see which checks it moves.** FIG. 2, a teaching picture of the trade-off board, then what
   moves, and what the server decides. The text says the screen also has a Part 1 match row with no bar, which FIG. 2
   leaves out. The page and the screen share this picture, not just the mark.
6. **The formulas are fixed, and the animal does not count yet.** What is known, and the open gaps drawn as gaps.
7. **Built today, and left for later.** In and out, and example prices marked not live.
8. **Side column.** Where it stands (no regulator, no sales, no users), the three evidence labels, and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroscale-bench_drawing.py`: an animal study card and an implant design sheet with
four round boxes on a drafting slab. Two tubes run from one box, compression, to two of five check posts: heat and
data rate. A checklist card follows. A ghost box stands for real animal tissue reports and the human trial permit,
which the tool does not make. The one rust part is the compression box. Label: Teaching picture.

FIG. 2, from the same script with the `board` argument: a flat, hand-drawn still of the trade-off board. Five bars,
each against its own dashed limit. "Compression" is pressed, and the heat and data rate rows carry a dot. The data
rate bar runs past its limit, and that part is hatched. Ink only, no rust. Example numbers only. Label: Teaching
picture.

## Signature interaction

"The trade-off board." After a run, the product screen draws the five design checks as five bars, each against its
dashed limit, with the room left in words and units ("1.03 °C of room", "12.4 Mbps past the limit"). Two controls:

- **Box buttons.** Press "Compression" and the rows it feeds are marked, with a sentence: "Compression feeds 2 of 5
  checks: heat and data rate." The links are read from the prototype's code and stated as such.
- **Before and after.** If the run returned a suggested fix, flip between "Your design" and "With the suggested fix".
  Both sets of numbers come from the same `/api/scale/codesign` answer; nothing is worked out on the screen.

- **The Part 1 row.** Above the five bars sits the animal-to-human match row (study length against 90 days), with
  a pill: "Within the limit" or "Past the limit". The "Study length" button marks this row, so every button marks
  something.

Before any run, every bar and the Part 1 row is a hatched "Not run" gap, never a zero. If a box changes after a run, the board is marked
"numbers changed since this run". Ink only; the screen's one rust mark is the "you are here" step.

## Words on the product screen

- One name per box, everywhere: Implant type, Channels, Chip power, Compression, Price, Study length. The board
  buttons, the form labels (name first, unit after: "Price (US$ per implant)"), FIG. 2 and the fix lines
  ("Compression in Step 2: raise it from 50") all use it. The landing page uses the same names.
- The result splits "Boxes you can change" (numbered) from "Checks no box can fix yet" (chip yield and trial
  safety, which use fixed examples). The counts row matches: "Checks to fix with a box" and "Checks no box fixes
  yet". The verdict "Not ready yet: N problems found" counts both and then says how many each list holds.

- No pilot has run and no one has been invited. The screen says so plainly.
- The checks list, the board note, the result table and the landing page's list of six checks say the fixed examples the same way. Chip yield: "a fixed
  example chip size of 48 mm²". Trial safety: "Uses a fixed example group of 36 people; only the implant type is
  yours". So the tag and the board's "Fed by: Implant type" line never disagree.
- The Implant type hint on the form names both checks it feeds: "This choice changes the wireless data rate and
  trial safety checks." The form, the board links and the brief agree.
- The landing opening never says every fix names a box, and never says a fix line names every check it moves. It
  says "Each fix it can suggest names a box and a direction; the board shows which checks it moves", then that two
  checks use fixed examples no box changes yet.
- Fix lines that state a link from the code say it is the prototype's formula, not a measured or general fact:
  "In this prototype's formula, surface sheets (ECoG) send less data than needle arrays." Where cheap and true,
  a fix line names the other checks a box moves ("Price moves only this margin check").
- In the landing list of six checks, the Our calculation label sits after the trial safety estimate, not on the
  85% limit. The limit is called a rule of thumb; the share is the calculation.
- "Truth-in-Evidence Charter" is our name for one rule: every line says whether it is built, planned or unknown. The
  screen says the rule plainly first, names it second, and says the reader does not need to do anything about it.
  The name stays visible because the fleet checks for it.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen: FIG. 1's compression box on the landing
  page, the "you are here" step on the screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link. No pilot has run.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
