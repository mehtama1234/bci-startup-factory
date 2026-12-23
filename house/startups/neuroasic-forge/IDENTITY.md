# NeuroASIC Forge: identity brief

NeuroASIC Forge is a working name for one of our untested ideas. Nothing has been made, sold or tested in people.
This brief sets how the idea looks and speaks inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`).
Write it first; build the page from it.

## The one idea only this startup has

Most small implant makers, in our reading, spend about two years and $5M to $10M or more on the same hard part: a chip that hears a
few millionths of a volt beside a stimulation pulse a thousand times stronger, without warming the brain
(Teaching picture, from our planning notes). NeuroASIC Forge would design that listening part once and let many
implant makers license it.

## Real user

- Buyer: the founder or head of engineering at a small brain-implant firm.
- Daily user: their chip and circuit engineer at a bench, then their quality lead building a file for the US
  regulator (FDA).
- They read datasheets for a living. They distrust a number with no source and a promise with no test.

## Mark

- **Idea:** a faint signal goes into a chip and comes out larger. A small, wobbly wave on the left enters a
  hand-drawn square die with pins on top and bottom. Inside is the amplifier triangle engineers draw on every
  schematic. A bold, taller wave leaves on the right. It is the amplifier rows, the part this idea sells.
- **Wordmark:** "NeuroASIC" upright, "Forge" in italic, in the house serif (Source Serif 4), set as plain SVG text
  at 21 px with no `textLength` or `lengthAdjust`, so the glyphs are never stretched or squashed. The SVG is 248 wide
  to leave room if a fallback serif loads. It echoes the italic turn
  in every house headline.
- **Rules:** inline SVG, single ink colour through `currentColor`, round line ends, no fill. No rust, no raw hex,
  no gradients. No letters in a circle.
- **Where:** the same SVG, unchanged, at the top of the page and in the head of the fit check preview (the product
  screen).

## Voice: exact, sober, practical

- **Exact:** units every time, with plain words beside them (mW, milliwatts). Say which numbers are ours, which are
  public and which are examples.
- **Sober:** no excitement. A gap is stated flat: "Not made yet." "Not checked."
- **Practical:** headings say what a chip engineer gets from the section, in bench words: run, fit, chip, part,
  batch.

Example lines: "Most small implant teams, in our reading, build this chip themselves." "This preview shows no heat number. No chip exists,
so nothing has been measured."

## Story: the order of the argument

1. The hard listening chip, designed once, for small implant makers to license (what it is, who runs the site, the
   conflict of interest, and one plain next step: interviews with implant teams in months 0 to 3; no evaluation kit
   exists yet). One line says what a firm would license: the chip design, a test board and screened chips (example
   price, not live: about $250,000 per program, then $45 to $120 per chip).
2. The problem: one hard listening chip, built again by many teams (who buys and uses it). It opens with the line
   "Most small implant teams, in our reading, build this chip themselves." A note names the source (our planning
   notes, not a survey) and that MintNeuro already designs such chips. Then a set-off quote, marked as our example: An engineer
   might say, in our words: "Our implant needs..." (Teaching picture).
3. One chip, many implants: the parts we would design once (the signature drawing, then three counts). Its tag
   reads "four chip blocks, B to E in FIG. 1, none made yet", so the count agrees with the drawing (A is the whole
   chip, F the carrier). The channel
   count reads "1,024 channels on the brain's surface; 256 for deep implants", so it agrees with the fit map. The
   warming count reads "The design limit: the implant's surface may warm by no more than 2.0 °C. Set by an implant
   safety standard. Not measured; no chip exists." It carries Public record: the limit is from the standard.
   The third count is the power budget, "5 to 50 mW", the range the fit map takes (planned, not checked; Our
   calculation). The short line under the drawing says the check is on the implant's outer surface, not the chip.
   No count uses a generic example that ties to nothing else on the page.
4. Fit map: would your implant sit inside our heat model? (the signature interaction).
5. From a web check to screened chips on the bench (the path, with the example price, not live). The web tool
   "would give our model's heat estimate as a range"; the model is not yet checked against a real chip.
6. What the engineer, buyer, quality lead and factory would see. Only two folds: the engineer's first day (1 to 3),
   then four more screens that show this product's own character, numbered on (4 to 7): the pulse test, a hot test
   that stops itself, "Accept this batch", and "Chip 37 did not pass. Do not seal it." No kit-style lists of every
   screen; the rest stays in the plan. The story stays fit map, then path, then evidence.
7. Studies and firms on public record, and our own gaps.
8. Four decisions about the chip we have not made.
9. The first chip run: what goes in, what waits.
10. How a chip part reaches the US regulator (FDA). "The chip is a part" is our reading, not checked with the FDA or a lawyer.
11. Five ways the chip business could fail, each with its cheapest first test.
12. Eighteen months from paper to first bench reports.

Side panel: where the idea stands; three labels on every number here; notes and the start page. No link to the
slides until they stop mentioning hospital sales, which do not fit a chip sold to device makers.

## Labels

Only three: Public record, Our calculation, Teaching picture. Our calculation covers our own computer model or
scoring, never measured in a person and never checked by a lawyer. The patent scan carries it, with the words
"our own reading, not checked by a lawyer".

## Signature drawing

`scripts/startups/neuroasic-forge_drawing.py`. One planned chip lifted off its carrier, its amplifier rows in rust
(the only rust on the page). Beside it, two dashed outlines of different implants other firms might fit the same chip
into: a low, wide case and a slim, tall one. Both are drawn as gaps, with a not-made callout. Label: Teaching picture.

## Signature interaction: the fit map

A working preview of the planned fit check, the first screen an engineer would meet. The engineer picks where the
implant sits (surface, deep, scalp), a channel count (16 to 1,024) and a power budget (5 to 50 mW). The same 5 to 50 mW range is used in every screen and error message. A five-by-five
map of channels against power reads as an instrument, not a data table. Hatching marks the squares outside, and an
ink line is drawn on the map at the model's edge for the chosen site (for Deep: after 256 channels and after 20 mW;
for Scalp: after 30 mW; none for Surface). Only the picked square carries a word: "in" in a filled disc, or "out" in
a dashed disc. Other squares carry their state for screen readers only. Tapping a square picks it too. The line and
the disc are ink, never rust.

For an outside square the preview says the real screen would offer "Ask for a check", and adds "We have no
engineers yet; reply time not known yet." Never name staff who do not exist.

It uses only rules already on the page and in the plan: deep implants above 256 channels or 20 mW, and under-scalp
implants above 30 mW, get no estimate (our proposal, not checked). It never shows a heat number.

## Honesty that must stay

- No FDA clearance or approval, sales, customers or measured results. Prices only as "example price, not live".
- Every "not known yet", "not made" and "not tested" statement on the page stays, moved or reworded at most.
- Sources stay as they are: Lancet Neurology 2019 (Benabid and others), MintNeuro's website, ClinicalTrials.gov
  NCT06429735 and NCT07357428, ISO 14708-1 clause 17.1.
- No contact route exists yet. Do not add an email, form, phone number or booking link.
