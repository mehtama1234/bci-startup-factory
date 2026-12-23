# NeuroSterile Bench: identity brief

NeuroSterile Bench is a software prototype by NeuroForge OS. It compares six typed entries with nine fixed limits, of which
eight run today, and saves each result on our own demo server. It has not been tested with real users, devices or lab data, and no
regulator has cleared or approved it. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Two clocks. An implant has to outlast two stretches of time, one after the other:

- **The shelf clock.** Months in a sealed pouch on a hospital shelf. The pack must stay sterile for 12 months or more
  (our assumption). Five more sterilization values are fixed examples, not the user's. The radiation dose is fixed at
  zero, so the radiation limit (S4) is not run yet; every page and screen says so.
- **The body clock.** Years inside the body, charging a few times a week. The battery must still hold 78% or more of
  its starting charge at the end (our assumption), stay under 2 °C of warming, and swell 8% or less.

The verdict needs both clocks to pass. Nothing else in the house checks a pack's shelf months and a cell's body years
in one sitting.

## Real user

A quality or reliability engineer at a small implant company, before booking sterility tests and battery aging tests.
These tests cost a lot and take months. They want a written first pass to put in the design file. Second: the quality
lead who signs off the lab budget.

## Voice: sober, exact, traceable

- **Sober.** Quality-file tone. No praise, no alarm. A fail is "crosses the 78% line", not "danger".
- **Exact.** Name the number, the limit and the unit. "84.3% at year 10, 6.3 points above the 78% line."
- **Traceable.** Say where each number comes from: your entry, our fixed example, or our assumption. Say what was
  not checked.
- One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: shelf clock, body clock, limit, line, crosses, holds, fixed example value, our assumption, not checked,
not run, fingerprint code.
Words we avoid: safe, sterile-certified, compliant, validated, approved, cleared, guaranteed, robust, seamless, any
claim of results, users or customers.

## Mark: the sealed pouch and the cell

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill, no gradient:

- a peel pouch, its top edge drawn as a zigzag peel seal with a seal line under it: the shelf clock;
- inside it, a small battery cell with a terminal nub and a charge line drawn part-way down: the body clock.

The wordmark sits beside it in the same SVG: "NeuroSterile" in the house display serif and "BENCH" in the house mono.
The same SVG is used at the top of the landing page and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Will the sealed pack outlast the shelf, and the battery outlast the years in the body? FIG. 1. Status.
   One plain line on inputs, worded the same on the page and the screen: "Today only your sterilization method, shelf
   life and battery entries change the result; the other sterilization values are our fixed examples." The method
   sets which limits run (a gamma plan runs three).
   The hero holds three short paragraphs before the button: the two clocks, what the buyer gets ("one written
   verdict, saved with a fingerprint code, to put in the design file before you book lab tests"), and the inputs
   line. It does not repeat "prototype, not tested, not approved": the eyebrow and the Status column carry that.
   Who NeuroForge OS is sits in the Status column's Stage row, not in the hero.
2. **Counts row.** Two checks, eight limits run today (radiation not run yet), six entries, seven fixed values,
   real-user tests not yet.
3. **Months sealed on a shelf, then years charging in a body.** The engineer's worry, our words, not a quote.
   Any claim about how teams work is marked "our assumption".
4. **Two clocks, eight limits run, one verdict.** Type, check, read and keep. The nine limits in a fold, with
   sources; S4 is marked not run.
5. **Drag through the battery's years on the check screen.** The signature interaction, and what only the server
   decides. FIG. 2, a still of the timeline (Teaching picture), sits beside the three steps so a reader sees it.
   Step 2 of the "two clocks" list says up to five sterilization limits, three for a gamma plan.
6. **Seven values you cannot change yet, and three open gaps.** What is known, what is not, gaps drawn as gaps.
7. **On the bench today, and still off it.** What is built, what is not, the example price marked not live.
   Plans are counted in people on the page and the screen alike: "up to 10 people" ($899) and "up to 50 people"
   ($2,999). The screen's pricing cards are titled "Up to 10 people" and "Up to 50 people". No branded plan names.
8. **Side column.** Where the bench stands (no users, no regulator, no sales, no customers) and three open choices.

## Signature drawing

FIG. 1, from `scripts/products/neurosterile-hil_drawing.py`: a drafting slab. On the left, a shelf on four legs holds a
sealed peel pouch, with twelve month ticks along its edge (A, the shelf clock). It feeds a block with six slots (B,
the sterilization limits; label "up to five run; radiation not run yet", since a gamma plan runs three). Below, a rechargeable cell feeds six year bars stepping down towards a dashed 78% line (C,
the body clock). Both feed one verdict block (D), the one rust part. Then a saved record (E) and a ghost box for real
lab tests (F), which are not run. Label: Teaching picture. Labels A and B are placed apart so neither covers the
other at any width.

FIG. 2, from the same script (`timeline` argument): a flat still of the screen's two-clock timeline for its starting
plan (gas, 24 months, 10 years). The shelf stretch as one bar with a dashed 12-month line, ten year bars over a dashed
78% line, and the marker at year 6. Its numbers are copied from one run of the demo server. Ink only, no rust.
Label: Teaching picture.

## Signature interaction

"The two-clock timeline." After a check, the product screen draws one line from the day the pack is sealed to the last
year in the body. The first stretch is the shelf, in months; the second is the body, in years. A slider (and the arrow
keys) moves a marker along it. On the shelf it reads, for example, "Month 9 on the shelf: inside the 24 months you
typed; the check needs 12 or more." Past month 12 it reads "Beyond 12 months, the shortest shelf life the check
accepts", never "past the limit", which a lay reader takes as a fail. In the body it reads the server's own yearly capacity, for example "Year 6 in the
body: holds 90.2% of its new charge, 12.2 points above the 78% line." Capacity is shown to one decimal, and the
points gap is worked from that rounded figure, so FIG. 2 ("holds 90.2%, 12.2 points above 78%") matches the screen. The year where the curve first falls under 78%,
if any, is marked on the line. All numbers come from the existing `/api/sterile/verify` reply; nothing is recomputed in
the browser. Before any check, the timeline is a hatched gap that says "not run", and the counts row says "not run",
never 0. If an entry changes after a check, the result is marked "entries changed since this check". Ink only; the
screen's one rust mark is the "you are here" step.

The timeline is the screen's only drawing of the yearly battery numbers. There is no second wear chart.

Capacity and swelling are shown to one decimal everywhere on the screen: the counts row, the body-clock box, the
timeline and the technical record. If rounding would carry a value across its limit, the shown value stays on the
side the check used (77.96% shows as 77.9%, never 78.0%).

## Words on the product screen

- Facts without a source are marked "our assumption" or cut. The 12-month limit is our assumption about hospital
  stock time. That a real gamma dose could damage a chip or battery is also our assumption.
- The warning box uses the same inputs line as the page: "Only your sterilization method, shelf life and battery
  entries change the result; the other sterilization values are our fixed examples." It must not say every
  sterilization result is a fixed example, since the shelf life is the user's.
- Warming rests fully on our fixed charging speed and is labelled a fixed example. Swelling rests partly on the
  user's battery entries and partly on our fixed case space. The page's gaps list says the same.
- The fingerprint code claim carries its limit, as on the page: a change is caught unless the code is changed too,
  because the code is saved alongside the record, not kept apart.
- The "Technical record (for engineers)" fold shows a plain-words copy of the server reply, and says so. The shared
  engine's internal verdict codes and reason strings (one says "SAFE" and "10YR" for any plan length; one states
  the 12-month limit as a hospital fact) are swapped for our own words. The fold says the saved original keeps those
  codes and more decimals, and that the receipt code was made from the original. Nothing on the screen says "safe"
  or a fixed 10 years.
- "Truth-in-Evidence Charter" is our name for one rule: mark what is built, what is planned and what is not known. The
  screen says exactly that, in the quality-file voice, and does not point to a document nobody can see.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- The limits are loosely based on published standards named on the page; the page says no expert has checked them.
- No contact route yet. No email, form, phone number or booking link.
