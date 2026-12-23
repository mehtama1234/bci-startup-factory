# NeuroMicro: identity brief

NeuroMicro is a software prototype by NeuroForge OS. It runs on our own test server and saves runs there. It has not
been tested with real users, and no regulator has approved it. Its four limits are guesses: not measured, not taken from
a study, not reviewed by a clinician. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Two very different brain devices, one gate. A tiny magnetic micro-robot that travels through brain tissue, and a
directional DBS (deep brain stimulation) lead whose split contacts aim current. Each brings two numbers. All four meet
one gate of fixed, guessed limits, and the run passes only when both parts pass. The engineer's real question is not
"pass or fail" but "how much room is left before the line, and what happens on the line".

## Real user

An R&D (research and development) engineer at a device company, planning bench tests for a micro-robot or a
directional lead. They read numbers for a living. They distrust sales talk, want the limit named, and want to probe the
edge. Second: the engineering lead who signs off the test plan.

## Voice: exact, dry, candid

- **Exact.** Units every time (mm, mm/s, %). Name the limit, the number typed, and the room left or the amount past.
- **Dry.** No praise, no alarm words, no promise. A fail is "past the limit", not "danger". A pass is "inside the limit",
  never "safe".
- **Candid.** Say what checks nothing yet. Four of the eight rules use made-up values and always pass: say so plainly.

One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: lane, gate, limit, guessed limit, room left, past the limit, on the line, one step past, both parts,
receipt code, not run, not tested, not reviewed.
Words we avoid: safe (as a verdict), validated, cleared, approved, precision-grade, seamless, any claim of results,
users or customers. "Safe" stays out of example run names too: the passing example is "Demo-Robot-inside".

One phrase for a crossed limit, in the preview and in the server's answer: "past the limit". Never "not met" in one
place and "past the limit" in another. A fixed example value states its limit as the result table does, such as
"limit: at least 1.5". The result table says "Past the limit (too high)" or "Past the limit (too low)", never "Too high"
alone, so each row matches its pill. The server pills match the preview pills: "inside its limits on the server" and
"past the limit on the server", never "passed on the server".

One name per rule on every surface, the screen's name: "push on tissue (shear stress)" in pascals, never "tissue
strain". Strain and stress are different quantities.

Saved runs are stored on the server, but no surface may say they can be viewed or looked up. There is no list of past
runs and no lookup by receipt code yet; the landing page and the screen both say so.

The limit is a "guessed limit" on both surfaces: landing page, screen hints, lede, verdict and raw-data note. Never
"placeholder limit" or "rule-of-thumb limit".

A pass or fail only says whether a number crossed a guessed limit. It never says the device is safe or unsafe.

The devices are the engineer's, never ours: "your tiny robot", "your DBS lead". NeuroForge OS makes software only.

The screen's count row says what the four idle rules do, in plain words: "4 more rules use made-up values, so they
always pass and tell you nothing". The row carries the "Our calculation" pill; the warning panel above it carries no
label, since a warning is not a calculation.

Room and overshoot words drop trailing zeros, so they match what the user typed: a typed 0.3 against 0.5 reads
"0.2 mm of room", never "0.20 mm".

Rules keep the screen's names everywhere, the landing page included: "Current adjustment range", never "safe current
range".

Plan names are plain sizes, not product names: "Team, up to 10" and "Lab group, up to 50", each marked planned and with
"example price, not live".

## Mark: the corkscrew and the gate

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a small gate (two posts and a beam): the fixed limits;
- a corkscrew micro-robot (a capsule with a wavy tail) passing under the beam: the robot lane;
- a thin lead with three split contact bands dropping down through the beam: the lead lane;
- a hand-drawn ground line under all three.

The wordmark sits beside it in the same SVG: "NeuroMicro" in the house display serif and "LIMIT CHECK" in the house
mono. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** NeuroMicro: two brain devices, one gate of four guessed limits. Status, try today, what you can do now
   (read how the check works; the screen opens to pilots once terms are set), pilots (no contact route yet). FIG. 1:
   two lanes, one gate.
2. **The four guessed limits inside the gate.** Count row, labelled Our calculation. A number on its limit passes.
3. **Too fast through tissue, or current in the wrong place.** The engineer's worry about their own device ("your
   tiny robot"), in our words, not a quote.
4. **Two numbers per device, and both parts must pass.** A, B, C, D, then where runs go and what is not
   security-checked.
5. **The headroom bench on the check screen.** The signature interaction, shown in FIG. 2 as a still of one track, and
   that it is only a preview.
6. **Four of the eight rules check nothing yet.** What runs, and the open gaps drawn as gaps.
7. **What runs today, and what waits for a live feed.** In and out, and the example prices marked not live.
8. **Side column.** Where it stands, the three labels on NeuroMicro's numbers, five choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neuromicro-robot_drawing.py`: a drafting slab with two lanes. On one, a micro-robot
capsule with a corkscrew tail on a dashed path. On the other, an upright directional lead with three contact bands over
a target ring. Both lanes run through one gate, the single rust part, into a two-part result card. A ghost box stands
for a live scanner or stimulator feed, which is not built. Label: Teaching picture.

FIG. 2, from the same script (`python3 scripts/products/neuromicro-robot_drawing.py track`): a flat still of one track
of the headroom bench, travel speed on a 0 to 5 mm/s scale. The limit at 2.0 mm/s is a dark tick, the side past it a
hatched band, the marker sits at 1.2 mm/s with "0.8 mm/s of room", and the two edge buttons, "On the line" and "One
step past", sit below. No rust part, so FIG. 1's gate stays the page's one rust mark. Label: Teaching picture. It lets
a reader see the interaction, since the prototype is not on the landing page.

## Signature interaction

"The headroom bench." On the product screen each of the four numbers has a track: a scale with the limit as a tick,
the far side of the limit hatched, and a marker the engineer drags (a range input tied to the number box). Each track
says the room left, or the amount past, in words. Two edge buttons per track: "On the line" sets the number exactly to
the limit (it passes, as the server's rule is inclusive) and "One step past" moves it one step over (it fails). Two
pills, robot part and lead part, follow the preview. The preview is marked as a preview; the answer, the run code and
the receipt come only from the existing `/api/micro/verify` call. If a number changes after a run, the result says
"numbers changed since this run" until it runs again. Editing only the run name does not trigger it. Ink only; the screen's one rust mark is the Run button.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
