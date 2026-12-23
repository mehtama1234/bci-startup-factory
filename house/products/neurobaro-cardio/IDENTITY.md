# NeuroBaro Cardio: identity brief

NeuroBaro Cardio is a software prototype by NeuroForge OS. It runs on our own computers and saves results there. It has
not been tested with real users, devices or patients, and no regulator has cleared it. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The dip and the line. When a baroreflex or vagus nerve stimulator switches on, blood pressure and heart rate dip.
The check asks one question of each dip: how much room is left before it reaches a fixed example limit? Top blood
pressure may drop by 35 mmHg (millimetres of mercury) or less. Heart rate must stay at 45 beats a minute or more.
If either dip crosses its line, the verdict is a hold. The limits are examples that no heart doctor has reviewed.

## Real user

An engineer on a small team building a blood pressure or vagus nerve stimulator, before any test. They have a bench
result or a model that predicts two numbers. They want a written check of those numbers, quickly, to show a reviewer.
Second: the team's clinical or regulatory reviewer, who reads the printed result.

## Voice: exact, sober, brief

- **Exact.** Units every time. Name the limit, the number typed, and the room left. Say "example limit", never "safe limit".
- **Sober.** A pass is not a safety approval. A hold is not an alarm. No praise, no fear, no sales talk.
- **Brief.** One idea a sentence, 25 words or fewer. Headings that say what the section shows.

Words we use: dip, line, limit, room left, hold, within the example limits, fixed example, not connected, not reviewed.
Words we avoid: safe, guaranteed, validated, clinical-grade, breakthrough, seamless, any claim of results or customers.

## Mark: the dip above the line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a short tick on the left: the moment stimulation starts;
- a hand-drawn trace that runs level, dips in a soft curve, and climbs back: pressure or pulse responding;
- a dashed line under the dip: the example limit;
- a tiny two-headed gap between the bottom of the dip and the dashed line: the room left.

The wordmark sits beside it in the same SVG: "NeuroBaro" in the house display serif and "CARDIO" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

The page title matches the H1: "NeuroBaro Cardio · The room left above each example limit, before a stimulator is
tested". It never says a setting dips: the two numbers are expected effects on the body, not device settings.

1. **Opening.** Who it is for and what it gives, in the lede: the room left above each example limit, before testing.
   Short sentences carry the caveats: for device makers before animal or human tests, not for clinics or patients;
   that point of use is our proposal, not decided. FIG. 1: the dip and the line.
2. **Counts.** Two checks, eight limits, two of eight values typed, tested with real devices: not yet.
   The "six fixed values are set to pass, so only your two numbers can cause a hold" caveat is said here and once
   more at the end of the eight-limits fold. Nowhere else: saying it three times reads like a template.
3. **Stimulation can pull pressure and pulse down too far.** The engineer's worry, in our words, and the gap: not interviewed.
4. **Two dips, two lines, one hold.** Type, check, keep. Step 3 ends with what the engineer does next: "Print the
   result and take it, with your bench or model results, to your reviewer." The eight limits in a fold. Untested parts are written as a
   plain product state ("This input checking is built but not yet tested"), never as a review note.
5. **Reading the room left above the line.** The product screen's dip gauge: what moves, and what the server decides.
   One line says the screen runs only on our computers and cannot be tried online yet. FIG. 2 is a small ink still of
   the blood pressure gauge for the passing example: the dashed line, the room-left arrow and "17 mmHg of room".
   Label: Our calculation (35 minus 18). Ink only, no rust.
6. **Six of the eight numbers are fixed today.** What runs, and the open gaps drawn as gaps.
7. **The first screen, and what waits.** In and out, and example prices marked not live. Plans are named plainly,
   "Team of up to 10" and "Team of up to 50", on the page and on the screen alike. No branded plan names.
8. **Side column.** Where it stands (not cleared, not for patients, no sales) and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurobaro-cardio_drawing.py`: two upright trace cards on a drafting slab. The front card
shows the blood pressure dip and its dashed limit line; the back card shows the heart rate dip and its floor. A ghost
card stands for a real device trace, which is not connected. The one rust part is the room left between the bottom of
the pressure dip and its line. Label: Teaching picture. Example numbers only.

## Signature interaction

"The dip gauge." On the product screen the engineer drags or types the two numbers. Two small traces redraw at once:
each dip falls toward its dashed example line, and the room left is written in words and units ("17 mmHg of room").
This preview uses only the two limits already printed on the screen (35 and 45). It is marked as a preview. The
verdict and the saved record come only from the existing `/api/baro/verify` call. If the numbers change after a check,
the result is marked "numbers changed since this check" until the engineer runs it again. Ink only; the screen's one
rust mark is the "you are here" step.

The example buttons are "Use passing example" and "Use failing example", side by side. On a pass, the next step tells
the engineer to bring "your bench or model results" to the reviewer, since the screen is used before testing.
On a hold, the next step points to the example limits and to review, never to a device decision: "take it to your
clinical or regulatory reviewer before you change or test anything." The landing page says the same in step 2.

The heart rate start is not asked. It is drawn in short dashes at 90 a minute, or at the typed rate if higher, and the key says
plainly that it is a placeholder, not the engineer's heart rate. A value past either drawn scale (70 mmHg, 120 a minute)
is drawn at the edge, and the room-left line says so.

## Words on the product screen

- No pilot is running and no one has been invited. The screen says "There is no pilot yet" and never "pilot users".
- The plain-words reasons for a crossed limit are our plain reading of the rule names in the code. The screen says they
  are not reviewed medical advice. They never state a medical effect as fact.
- "Truth-in-Evidence Charter" is our name for one rule: mark what is built, what is planned and what is not known. The
  screen says exactly that, and does not point to a document nobody can see.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
