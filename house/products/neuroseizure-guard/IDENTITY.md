# NeuroSeizure Guard: identity brief

NeuroSeizure Guard is a software prototype by NeuroForge OS. It runs on our own test server and saves results there.
It has not been tested with real users, and no regulator has approved it. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Two clocks, two windows. An epilepsy implant races a clock that starts when a seizure starts. In our check it must
notice the seizure within 100 ms (milliseconds). A stroke-rehab stimulator races a clock that starts when the arm
moves. In our check its nerve pulse must land within 500 ms. Each typed timing either lands inside its window or
misses it, and one miss blocks the whole design. Seven other limits use fixed example values that the user cannot
change yet. Both windows are numbers we chose; no study is cited for them yet.

## Real user

A design engineer at a company that builds an implant that spots a seizure starting and sends a pulse to stop it, or
a nerve stimulator paired with arm movement for stroke rehab. They have two timings from a design review. Before they
pay for bench tests, they want to know quickly which window a timing misses, and by how much.

## Voice: steady, exact, brief

- **Steady.** Medical device work is slow and careful. No hurry words, no alarm words. A miss is "outside the window",
  never "failure" or "danger".
- **Exact.** Every timing carries ms. Say "a limit we chose", never "the standard". Say which window and by how many ms.
- **Brief.** One idea a sentence, 25 words or fewer. Headings say what the section shows, and stand on their own.

Words we use: clock, window, timing, lands inside, misses, by how much, limit we chose, fixed example value, gap, not run.
Words we avoid: certified, validated, safe, guaranteed, seamless, robust, any claim of results, users or customers.

## Mark: the spike and the bracket

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly wavering flat line: the brain signal at rest, and a time axis;
- a short burst of spikes on it: a seizure starting, the moment the first clock starts;
- a thin bracket under the line, starting at the burst: the window the device has to act in;
- one upright stroke inside the bracket: the pulse, landing in time.

It reads both as a brain trace (what the implant watches) and as a timing inside its window (what the tool checks).
The wordmark sits beside it in the same SVG: "NeuroSeizure" in the house display serif and "GUARD" in the house mono.
The same SVG markup, with the classes `hk-mark` and `hk-mark__tag`, is used in the landing page's opening and in the
product screen's app bar. The landing page sets its type with kit tokens only; the product screen uses its own copy
of the house tokens.

## Story: the order of the argument

1. **Opening.** Check whether two implant timings land inside the windows we set, before paying for bench tests.
   The body is one plain line of what you type and what you get back, plus one caveat: "A pass does not mean a
   design is ready for bench tests." Then the next step under its own heading, "What you could do next: a free
   30-minute pilot (none has run yet)", and the explore link. FIG. 1: two clocks, two windows, one gate. Who it is
   for opens section 3; "The limits are not yet checked for safety." sits in the limits section; the prototype and
   "we means NeuroForge OS" lines sit in the side column.
2. **Counts.** The two windows, nine limits in all, and checked against device data: not yet.
3. **Two devices, two clocks that start at different moments.** The engineer's question, in our words, and why each
   clock matters, marked as our belief with no study cited.
4. **Type two timings and see which window each one misses.** The three steps of one run, a sample problem line and
   a sample receipt. The sample problem line is the screen's own words for a 620 ms gap ("The nerve pulse comes too
   late after the arm movement: 620 ms, which is 120 ms past the 500 ms window, a limit we chose."). The raw code
   label (`PLASTICITY_WINDOW_MISS: 620.0 ms > 500 ms cholinergic pairing window.`) sits on a second, quieter line in
   the house mono, with the note that "cholinergic pairing window" is our wording and no study is cited for it yet.
5. **Slide a timing across its window on the product screen.** One plain line first: the screen runs only on our
   test server and is not public yet, so there is nothing to click. Then FIG. 2, a teaching picture of one ruler, the
   signature interaction, and what the server decides.
6. **Seven of the nine limits are numbers you cannot change yet.** The full list of limits and the battery note.
7. **The windows are ours, and no study backs them yet.** What is known, and the open gaps drawn as gaps.
8. **One check screen today; editing values and device data later.** What is built, and what is planned but not built.
9. **Side column.** Where it stands (no regulator, no sales, no users), the three evidence labels, and three choices
   still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroseizure-guard_drawing.py`: two rulers on a drafting slab. The seizure ruler starts
at a burst of spikes and carries a short window block (100 ms). The pairing ruler starts at a small block for the arm
movement and carries a longer window block (500 ms). Each ruler has one upright post: the typed timing. Both rulers
feed one gate (both must pass, plus seven fixed values), then a saved record with a receipt. A ghost box stands for
real device data, which is not connected. The one rust part is the detection-time post. Label: Teaching picture.

FIG. 2, drawn by hand in the landing page (inline SVG, kit tokens only, ink only): one ruler as the product screen
draws it. The seizure window head with a hatched "Not run" pill, the 100 ms window shaded, a dashed limit line, a post
at 62 ms, and the line "62 ms: 38 ms inside the 100 ms window." Label: Teaching picture. It uses the same ruler
geometry as the product screen, so the page and the screen read as one company.

## Limit names: one name for each limit, on both surfaces

Use these names, word for word, on the landing page, the product screen and its result table:

1. Detection time (100 ms or less)
2. Seizures caught (92% or more)
3. Unneeded pulses a day (2 or fewer)
4. Battery life (8 years or more)
5. Movement-to-pulse timing (500 ms or less)
6. Hand brace grip force (25 N or less)
7. Movements per session (150 or more)
8. Expected arm-score gain (5 points or more)
9. Hand release time (300 ms or less; how fast the brace lets go in an emergency)

## Signature interaction

"The two windows." The product screen draws each clock as a millisecond ruler with its window shaded and the typed
timing as a post. Two controls:

- **Slide a timing.** A slider beside each number box moves the post along its ruler. The screen says in words how
  far the post sits from the window edge ("38 ms inside the 100 ms window", "120 ms past the 500 ms window"). This
  is plain subtraction from the limits printed on the screen, and it says so.
- **Run the check.** The verdict comes only from the existing `/api/seizure/verify` answer. After a run, each ruler
  shows the server's own result for that window. If a timing moves after a run, that ruler is marked "changed since
  this run", and the verdict is not shown until the check runs again. The result panel hides its verdict and tables
  behind a note, "Changed since this run. Run the check again.", and the "Last run" count reads "Changed" on a
  hatched ground. Changing the choice of check counts as a change: each ruler that ran then reads "Changed since this
  run" too, so the rulers, the hidden result panel and the "Changed" count all agree. Moving back to the run's exact values shows the
  verdict again. Filling an example clears the last run.

In the result table, the two typed timings use the ruler's words: "Inside the window" or "Misses the window". The
seven fixed values say "Within limit" or "Over limit". Each check's line says "Passed" or "Blocked".

Picking one device still runs and saves both checks. The screen says so plainly: the other check uses its example
timing (62 ms or 240 ms), not the number in its hidden box.

Before any run, each ruler's verdict reads "Not run" on a hatched ground, never a pass or a zero. Ink only; the
screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link. No pilot has run.
- Example prices are marked "example price, not live". Plans speak to device makers, the same reader as the landing
  page: "Team" for a small implant maker with one design team, "Company" for a device company with several implant
  programs. Never clinics.
- Never write as if a pilot or users exist. Say "anyone using this demo" and "No pilot has run yet".
- A pass is never clearance for bench tests. The pass screen's next step says the pass is against limits we chose,
  not yet checked, that it does not clear the design for bench tests, and that the team should review the limits
  before any bench test.
- The landing page says plainly that the product screen runs only on our test server and is not public yet.
- Problem lines give the gap in ms for both windows ("140 ms, which is 40 ms past the 100 ms window"). The landing
  page quotes the screen's own problem line, so a miss is said in one voice on both surfaces. A pass of both
  checks says "both timings you entered land inside their windows".
- Never call the check a "model": it compares numbers with fixed limits. Say "our check" or "limits we chose", so
  nothing suggests the numbers were worked out.
- Every problem line that states a limit carries "a limit we chose".
- Every limit is "a limit we chose". Any medical reason carries "we believe, no study cited yet". No MCID gloss
  ("smallest gain a patient notices") without a source.
- The words "Truth-in-Evidence Charter" stay on the screen as one plain line: we never claim a result we have not
  measured; every limit is a limit we chose, never a standard.
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
