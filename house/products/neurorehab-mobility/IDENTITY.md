# NeuroRehab & Mobility OS: identity brief

NeuroRehab & Mobility OS is a software prototype by NeuroForge OS. It runs on our own test server and saves results
there. It has not been tested with real users, therapists, patients or devices, and no regulator has approved it. This
brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

Three deadlines after one wish to move. A brain-controlled rehab device reads the wish to move, then has to act in
time. In this prototype the muscle pulse for stroke arm therapy must come within 200 ms (thousandths of a second). The
spinal stimulation for a step must come within 80 ms. A brain-steered wheelchair must brake within 250 ms of a stop
signal. The checker races each planned delay against its deadline, with two distance and gain limits and the arm
guess alongside. "Ready" means all fifteen of our own unreviewed limits pass. It never means clinically ready.

## Real user

A rehab device engineer or small device team lead, before a bench test. They have planned or simulated numbers on a
spreadsheet. They want a quick, honest written check of those numbers, to bring to their therapist adviser and their
quality lead. Second: the team's quality or regulatory lead, who reads the saved record.

## Voice: exact, practical, candid

- **Exact.** Milliseconds, metres and points every time. Name the deadline, the planned number and the time to spare.
- **Practical.** Say what to change next, in an engineer's words. A fail is "late by 60 ms", not "danger".
- **Candid.** Say where the limits come from: our own choice, not checked against a study. Say what is a fixed example.

Sentences of 25 words or fewer. Headings say what the section shows and stand on their own.

Words we use: deadline, wish to move, late by, time to spare, planned delay, fixed example, our own limit, bench test,
not tested, not reviewed, check code.
Words we avoid: safe, guaranteed, validated, clinical-grade, seamless, audit-ready, any claim of results, users or
customers.

## Names that stay the same on both pages

- **Check code.** The saved code made from the numbers and the result is the "check code" on the landing page and the
  screen. Never "receipt code". The check code shows in the verdict box itself, so a printout always carries it. It
  also stays in the raw-data fold. The server's project ID appears only inside the screen's raw-data fold.
- **Fixed example.** The nine values the engineer cannot type are "fixed example" values. They still count towards
  the verdict. Their pill reads "Fixed example: Met" or "Fixed example: Not met", as the server returns. Never say they
  are "not checked". Say "part of every verdict rests on numbers that are not yours".
- **Ready.** A pass reads "Ready in this model: all 15 limits met, 9 of them with fixed example values". It never
  credits only the six typed numbers.
- **Next step on a pass.** Print the result with its check code. Bring the printout to the therapist adviser and
  quality lead before a bench test. Only say "your copy includes the check code" while the code sits in the verdict
  box, because browsers do not print a closed fold.
- **Visitors and the screen.** The landing page says plainly that the check screen is not open to visitors yet. It
  does not link to it. The only button is "Explore the other products".
- **Lane letters.** FIG. 1 letters A for the wish to move, then B for the step, C for the arm pulse and D for the
  brake. The screen's timing bench uses the same B, C and D. Its two rulers are keyed "Ruler" and the arm guess row
  "Gap", so no letter means two things.
- **Module questions.** They ask about our own limits in numbers, for example "Does the chair brake within 250 ms and
  stay 0.35 m or more from obstacles?". They never ask whether a design is safe.
- **What the check code can do today.** If any number changes, the code changes. A tool to check a code against a
  saved result is not built yet, and nothing stops edits. Both pages say this.
- **Who pays.** Prices are per engineer on a device team: up to 10 or up to 50 engineers. Hospitals and clinics are
  not the user today. "Records for regulators" is not built yet.

## Mark: the deadline bracket

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- on the left, a short calm baseline that jumps into one spike: the brain's wish to move;
- from the top of the spike, a hand-drawn timing bracket arcs to the right, with a tick at each end: the deadline;
- the bracket lands on a small wheel with four spokes: the movement, and the wheelchair.

The wordmark sits beside it in the same SVG: "NeuroRehab" in the house display serif and "MOBILITY" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Race each planned reaction time against its deadline before a bench test. FIG. 1: three lanes, three
   gates.
2. **Counts.** Three deadlines, fifteen limits, six numbers you type, not tested.
3. **A late pulse can teach the wrong lesson.** The engineer's worry, in our words, not a quote; the three devices.
4. **Three deadlines, counted in thousandths of a second.** The three timing limits, the other three typed numbers,
   and where the limits come from (our own choice, not checked).
5. **The timing bench on the check screen.** The product screen's lanes: what moves, and what only the server decides.
6. **Nine of the fifteen limits use numbers you cannot type.** What runs, the arm guess labelled Our calculation, and
   the open gaps drawn as gaps.
7. **Built so far, and left for later.** In and out, and the example prices marked not live.
8. **Side column.** Where it stands (not a medical device, not approved, no sales), and three open choices.

## Signature drawing

FIG. 1, from `scripts/products/neurorehab-mobility_drawing.py`: a drafting slab with three lanes that start at one
"wish to move" post (time zero). Each lane has a gate at its deadline: 80 ms for walking, 200 ms for the arm pulse,
250 ms for the brake. A small block on each lane marks the example planned delay. At the far end sit a spine, an arm
with a cuff and a wheel. The 80 ms walking gate is the one rust part: the tightest deadline. A ghost box stands for real
patient and device data, which is never connected. Label: Teaching picture.

## Signature interaction

"The timing bench." On the product screen the engineer drags a slider or types a delay. Three lanes redraw at once:
the start line, the deadline gate and the planned delay as a marker, with "time to spare" or "late by" in words. Past
the deadline is a hatched band, not a colour. Each lane gets a pill. Walking speed gain and obstacle distance get the
same treatment as short rulers. The arm guess has no limit the screen can show, because it is only made on the server:
that row is drawn as a gap, "decided by the server check", never as zero. The row and lane C both say the guess uses
sessions per week and the delay to the muscle pulse, so a delay inside 200 ms can still fail the arm check. On the
rulers the double line is the limit and the hatched band is the side that fails. The bench is marked as a
preview. The answer and the saved record come only from the existing `/api/rehab/evaluate` call. If a number changes
after a check, the answer is marked "numbers changed since this check". Ink only; the screen's one rust mark is the
"you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link. No pilot sign-up link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.

## One story about the arm guess

The arm guess rises with sessions per week until about six, then levels off, and falls as the delay to the muscle
pulse grows. The landing page, the screen's bench and the screen's fix text ("Add sessions per week or shorten the
delay to the muscle pulse") all say this. Units always shown: "0.05 times an hour or less" for chair moves by mistake.
