# NeuroCochlear Hear: identity brief

NeuroCochlear Hear is a software prototype by NeuroForge OS. It runs on our private test server and saves results there.
It has not been tested with real users, devices or patients, and no regulator has reviewed it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The coil and the stop. A cochlear implant (a hearing implant placed in the inner ear) goes in as a thin wire that winds
along the coiled inner ear. Push it too hard and it can tear the soft wall inside. A skin-pad stimulator for migraine or
ADHD (attention deficit hyperactivity disorder) has the same shape of worry: too much current on too little pad.
The check asks one question of each: is the number inside the limit we set? The limits are 30 mN
(millinewtons) of push and 0.50 mA (milliamps) per square centimetre of pad. We chose both. No one has reviewed them.

## Real user

A design engineer on a small hearing implant or skin-pad stimulator team, before bench or lab tests. They have a planned
push force and a planned peak current. They want to know, fast and in writing, if either crosses a limit, and by how much.
Second: the colleague who reviews the result and asks where the limits came from.

## Voice: exact, steady, frank

- **Exact.** Units every time. Name the limit, the number typed and the room left. Say "limit we set", never "safe".
- **Steady.** A pass is not a safety finding. A problem is not an alarm. No praise, no fear, no sales talk.
- **Frank.** Say what is fixed, made up or not built, in the same sentence as the claim. 25 words or fewer a sentence.

Words we use: push, wire, coil, pad, limit we set, room left, fixed example, made up, not built, not connected.
Words we avoid: safe, validated, clinical-grade, breakthrough, seamless, any claim of results, users or customers.

One name for each thing, on the landing page and the product screen alike:

| Thing | Our word | Not |
|---|---|---|
| The second device | skin-pad stimulator | head-worn skin stimulator |
| The seven thresholds | limits we set | lines we drew, example limits |
| The saved SHA-256 fingerprint | check code | receipt |
| The main button | Check against our limits | Run safety check |
| The shared demo store | Demo | Pilot |
| The larger example plan | Team (planned) | Clinical team |
| The number typed for the implant | push force (peak push force) | insertion force |
| The thin lead that goes into the inner ear | implant wire, wire | electrode |
| The points along the wire that send signals | contacts on the wire | electrodes |
| Board row 1 | Implant push force | Push force, insertion force |
| Board row 2 | Skin current density | Skin current |
| Board row 3 | Sound processing delay | Processing delay, sound delay |
| Board row 4 | Signal overlap between wire contacts | Wire contact overlap, crosstalk |
| Board row 5 | Microphone signal over noise | signal-to-noise ratio, microphone noise |
| Board row 6 | Nightly use rate | adherence |
| Board row 7 | Share of users who improve | Improvement rate, responder rate |
| Tests on donated inner-ear bone | tests on donated ear bones | temporal-bone tests |

The seven board names are the same on the landing page's limit list, the screen's board, its limits table, its
result boxes and its problem text.

The opening line is word for word the same on both surfaces: "Check an implant wire's push and a skin pad's current
against limits we set, before the lab." (On the landing page it follows "NeuroCochlear Hear:".)

The honesty rule is said in the house voice, not as a document title: "We say what is built, what is planned and what
is not known yet." The screen then names it once, because the fleet contract needs the words: "We call this rule our
Truth-in-Evidence Charter. It is not published yet."

"Line" means only the dashed mark drawn on a ruler or in FIG. 1. A pass is "inside the limits we set" and
"not a safety finding". A harm we name without a source says "can" and "no source linked yet".
The push harm has one wording everywhere (landing page, limits table, problem text): too much push "can tear the soft
wall inside the inner ear and harm hearing". The pad harm: too much current "can irritate" the skin, on both pages; name no other pad harm (no "burn") until a source is linked.
Prices: no real price is set. The screen shows two example prices, $799 and $2,799 a month, each marked "example price,
not live", and the landing page says so. Where a pilot team's numbers would be stored, and who could see them, is not
decided yet; today every run goes into one shared demo account.
The check code is a fingerprint of a run's saved inputs and results. Keep a copy: if the saved record changes, it no
longer matches. Checking a code on the screen is not built yet. Each run gets a new project ID, so codes differ per run.

## Mark: the coil and the stop

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a spiral of about two and a half turns, drawn as one uneven stroke: the coiled inner ear;
- a straight lead coming in from the lower left and running into the mouth of the coil: the implant wire;
- a short bar across the lead, just outside the coil: the stop, the push limit we set.

The wordmark sits beside it in the same SVG: "NeuroCochlear" in the house display serif and "HEAR" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Check an implant wire's push and a skin pad's current against limits we set, before the lab. FIG. 1.
   One sentence says who made it and where it runs: a NeuroForge OS prototype, not public, not tested, not approved.
2. **Counts.** Seven limits, two numbers typed, six fixed example values, checked against lab data: not yet.
3. **A wire pushed too hard, a pad driven too hard.** The two harms, in our words, and the gap: no source linked yet.
4. **Two numbers in, seven limits checked, one record out.** Type, check, keep the check code.
5. **The seven limits, and the two you can move.** Each limit, and what is fixed.
6. **Reading the limit board.** The product screen's live board: what moves, and what the server decides.
7. **Five of the seven limits cannot fail today.** What runs, and the open gaps drawn as gaps.
8. **One screen now; editable values and lab links later.** In and out, and the pilot offer (no pilot has run).
9. **Side column.** Where it stands, the three evidence labels, and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurocochlear-hear_drawing.py`: on a drafting slab, an insertion tool pushes a thin wire
into a coiled duct (the inner ear, simplified). A flat 16 cm² skin pad sits beside it with current lines spreading.
The one rust part is the wire's tip against the coil wall, where the 30 mN limit applies. Two gaps are ghosts: other pad
sizes (the pad is fixed today) and real bench or lab data (not connected). Label: Teaching picture.

## Signature interaction

"The limit board." On the product screen, all seven limits sit in one board, each with a short ruler and its limit drawn as a dashed line.
The engineer drags or types push force and peak current. Rows 1 and 2 redraw at once and say the room left in words
and units ("11.5 mN of room"). Rows 3 to 7 stay still and say "fixed example". The live rows are marked as a preview.
The button reads "Check against our limits". The verdict and the saved record come only from the existing `/api/cochlear/verify` call, which then fills a
"server said" pill on every row. Before a run that pill reads "not run", never zero. If the numbers change after a
check, the board says "numbers changed since this check". Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
