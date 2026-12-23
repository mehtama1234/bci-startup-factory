# NeuroStim Closed-Loop: identity brief

NeuroStim Closed-Loop is a software prototype by NeuroForge OS. It runs on our own test server and saves results there.
It has not been tested with real users, and no regulator has approved it. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One design, three therapies, one gate. A closed-loop stimulator reads a brain signal and fires only when needed. The
same design numbers are held against three sets of draft limits: mood therapy (deep brain stimulation, DBS), long-term
pain therapy, and a child epilepsy implant (responsive neurostimulation, RNS). Each typed number sits some distance
from its line: above a floor, or under a cap. All three checks must pass, so one crossed line blocks the design.
Every limit is our own draft number. No published source or expert review backs them yet.

One run tests one therapy's numbers. The engineer picks a therapy and types its one or two numbers. The other two
checks run on the server's fixed example values and never see those numbers. The landing page says so in its
opening and in step 1, and the screen says so in its opening and next to the gate tile. Never imply that the gate
judged all of the engineer's numbers.

## Real user

A design engineer at a company that builds closed-loop stimulators. They have a few early numbers: how well the
device spots the signal (AUC, a score from 0 to 1), the daily charge, an expected pain drop, a skull thickness. Before
costly bench tests, they want to know which draft line a number crosses, and by how much.

## Voice: level, candid, brief

- **Level.** No hurry words, no alarm words. A number "crosses its line" or "clears it", never "fails badly".
- **Candid.** Say "our draft limit", never "the standard". Say which values are fixed in the code, and that they give
  the same answer every run. Say what nobody has tested.
- **Brief.** One idea a sentence, 25 words or fewer. Headings say what the section shows, and stand on their own.

Words we use: line, floor, cap, clears, crosses, headroom, by how much, our draft limit, fixed example value, gate,
not run. The landing page and the screen use the same words. Result rows say "Clears" or "Crosses", and a plain
reason reads "crosses our draft limit: it is below the 0.80 line". Never "example limit", "met" or "not met".
Words we avoid: certified, validated, safe, guaranteed, seamless, robust, pilot users, any claim of results, users or
customers. Also "failing", "break" and "fast": the screen's button reads "Fill an example that crosses a line", and
its note reads "Example that crosses a line, filled in." The designer's question reads "I want to know which draft
lines they cross, and by how much, before costly tests." Steps say what to change "so each number clears its line".

## Mark: the closed loop

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a dashed line across the top: the draft limit;
- a brain trace that wavers along, then spikes once through the line: the signal the device reads;
- a small dot where the spike crosses the line: the moment the device decides to fire;
- the trace curls down and runs back underneath with one square pulse on it, and a small arrow home: the stimulation
  sent back to the brain, closing the loop.

It reads both as the device (sense, decide, stimulate, repeat) and as the tool (a number crossing a line).
The wordmark sits beside it in the same SVG: "NeuroStim" in the house display serif and "CLOSED-LOOP" in the house
mono. The same SVG markup, with the classes `hk-mark` and `hk-mark__tag`, is used in the landing page's opening and in
the product screen's app bar. The landing page sets its type with kit tokens only; the product screen uses its own
copy of the house tokens.

## Story: the order of the argument

1. **Opening.** Hold one stimulator design up to three therapy checks, and see which line it crosses. The screen's
   headline uses these same words. The next line says that in one run only one check sees the engineer's numbers.
2. **A stimulator that fires only when needed must read the brain well first.** The designer's question, in our
   words, and what each therapy asks of a design.
3. **One therapy's numbers in, three therapy checks, one gate they all must clear.** The three steps of one run, and
   FIG. 1. Step 1 says plainly: pick one therapy, type its one or two numbers; the other two checks use example values.
4. **Five numbers you type, ten values fixed in our code.** The counts row, the typed limits, and the battery note
   that the fixed ten give the same answer every run. All 15 limits, with their values, sit in a fold right there.
5. **Headroom: how far each typed number sits from its line.** The signature interaction, and what the server decides.
6. **The check runs and keeps a receipt; nobody has tested the limits.** What is known, and open gaps drawn as gaps.
7. **One check screen today; editable values and device data wait.** In and out. The screen carries example prices,
   marked "example price, not live", for design teams only: "Design team of up to 10" and "Design team of up to 50".
   Stimulator design companies would pay, not clinics. No branded plan names. (The server's own price list still says
   "Clinic group"; that file is not ours to change, and the screen does not show it.)
8. **Side column.** Where it stands (no regulator, no sales, no designers yet), the three evidence labels, and three
   choices about the three checks that are still open.

## Signature drawing

FIG. 1, from `scripts/products/neurostim-closedloop_drawing.py`: on a drafting slab, the design form and a stack of
fixed example values feed three therapy check blocks, each called out with its typed lines (mood: 0.80 floor and a
15 mC cap; pain: 0.82 floor and a 30% pain drop; child: a 4.0 mm skull). Callout A reads "one therapy's numbers"; callout B says the fixed values are not measured data and run the
other two checks. All three feed one gate, then a result sheet
and a saved record with a receipt. Ghost boxes stand for editing fixed values and for real device data, neither built.
The one rust part is the gate. Label: Teaching picture.

## Signature interaction

"Headroom." On the product screen, each typed number for the chosen therapy is drawn as a ruler with its draft line
and a marker for the number. Two controls:

- **Slide a number.** A slider beside each number box moves the marker. The screen says in words how far it sits
  from the line ("0.07 above the 0.80 floor", "3.0 mC over the 15 mC cap"). This is plain subtraction from the limits
  printed on the screen, and it says so.
- **Run the check.** Verdicts come only from the existing `/api/stim/audit` answer. After a run, each ruler shows the
  server's own result for that line, and a strip shows all three therapy checks and the gate as the server returned
  them. The two therapies not chosen run on the server's example values, and the strip says so. If a number moves
  after a run, the result stays on screen. Only the moved ruler is marked "Changed since this run" and loses its
  verdict. A note above the result names what changed, and the gate tile keeps the last verdict with "Changed since
  this run". Unmoved rulers keep the server's verdict, because the result they match is still shown.

Before any run, each ruler's verdict reads "Not run" on a hatched ground, never a pass or a zero. Ink only; the
screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route of our own yet. The shared pilot request form already linked stays; no new email, form, phone
  number or booking link. No pilot has run.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
