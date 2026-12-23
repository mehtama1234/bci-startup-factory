# CortexFilm Studio: identity brief

CortexFilm Studio is a working name for one of our untested ideas, by NeuroForge OS. Nothing is built, tested or allowed
for sale. This brief sets how the idea looks and sounds. The page is
`docs/startups/cortexfilm-studio.html`; the plan is `PLAN.md` in this folder.

## What it actually does

A planned film, with a target thickness thinner than a hair, laid on the open brain during epilepsy or tumour surgery.
Its contacts would record the brain's own signals so a signal specialist can mark speech and movement areas.
Each mark is read aloud to the surgeon, who agrees or asks for a change. The film is counted out like a swab.

The one idea only this startup has: **a sheet thin enough to follow the brain's folds**, where today's thick, stiff
grid rests on the high points. Everything else (the cart, the read-back, the count) serves that sheet.

## Real users

- Signal specialist: runs the cart, marks areas, reads each mark aloud.
- Surgeon: reads the wall view from the table, never touches the cart.
- Scrub nurse: opens the pack, counts the film out.
- Patient and family: never see a screen; read a plain leaflet.

They work in a dim, loud theatre, gloved and often tired. They trust short, spoken, checkable words.

## Mark

A small hand-drawn cross-section: one heavy wavy line for the folded brain surface, and a thin line just above it that
follows every rise and dip, with five contact dots on it. Beside it, the wordmark "CortexFilm Studio" set in the house
display face. Inline SVG, one ink colour through `currentColor`, no rust, no fill areas, no gradients.
The same SVG sits in the page header and at the top of the practice film-check screen.

## Voice: steady, exact, spoken

- **Steady**: no alarm and no hype. Say what happens next.
- **Exact**: numbers carry their unit and their label (Public record, Our calculation, Teaching picture).
- **Spoken**: every line should work read aloud across a theatre, like the read-back "Mark A, speech, keep clear. Agree?"

Headings are short statements a specialist could say out loud. No sales words.

## Story order (the argument)

1. What it is. The headline is one short spoken line: "a planned film thin enough to follow the brain's folds".
   "Target thickness thinner than a hair" goes in the lede below it, with who it is for.
2. The problem: today's grids are thick and stiff, and the brain is folded.
3. The idea, drawn: a film thin enough to follow the folds (FIG. 1), its three target facts, what it leaves out.
4. One operation, start to finish: lay it, map and read back, count it out.
5. Practise the film check: the signature interaction.
6. The evidence: grids can read speech; our film exists only on paper.
7. The path to approval: why we expect a 510(k) review, if one match holds.
8. The risks: three ways the film could fail, and the cheapest test for each.
9. Every word on the cart, the wall and the leaflet (our proposal, folded).
10. Nine choices for whoever leads CortexFilm.
11. Eighteen months, as plans, not promises.
Side: example prices, real companies nearby, the three labels.

## Signature drawing

FIG. 1, drawn with the drawkit (`scripts/startups/cortexfilm-studio_drawing.py`): a block of folded brain. On the
left the thin film (the one rust part) lies on the folds and follows their curve. On the right a stiff grid rests on
the high points, with the gap under it hatched. Label: Teaching picture. Caption says it is not to scale and that how a
real film settles is not tested.

## Signature interaction

A practice film check, built only from what the page already states, and drawn like FIG. 3. The 24 contacts sit in a
grid of dots (rows A to D, columns 1 to 6): a solid ink dot is touching, a hatched dot is not touching.
One wording everywhere (dot key, grid label, FIG. 3): "Hatched: not touching (no signal, never zero)".
The "Film ready" button turns a clearly greyed, flat grey when too few touch, with a flag "Greyed out: too few contacts
touch"; pressing it then only explains the refusal. That refusal is the moment to remember. The planned prototype's
stand-in minimum is 75 percent ("not a clinical value"). The reader taps dots to lift them. The count, the words on screen ("No signal here", "Too few contacts are
touching...") and the button follow. No server, no saved data. Marked "PRACTICE. NOT A PATIENT."
The note under it is two or three full spoken sentences, not fragments: 18 of the 24 must touch; the 75 percent
is a stand-in, "not a clinical value", our proposal, not decided; the real contact count is not set; nothing is saved.

## Must stay true

- Never claim clearance, approval, sales, customers, users or measured results.
- Prices only as "example price, not live".
- Only three evidence labels: Public record, Our calculation, Teaching picture. An unchecked view gets the words
  "our view, not checked" in its own text, and any label beside it says what it covers (risk 3: the example wait only).
- Do not state, without a source, what fine signals are used for. The 0.4 mm gap is an aim: whether it helps find
  speech areas is not known yet.
- Keep every "not known yet", "not tested" and evidence label. A label must fit what it labels: an unchecked view is
  called "our view, not checked", never a calculation or a picture. Say what a figure comes from: no computer model of the film exists yet.
  Keep the sources already on the page; add none.
- The made-up surgeon's line is softened ("I worry it presses...") and marked "our view, not checked".
  Untested safety claims are worded as expectations: "We expect spoken read-back ... to be safer; not tested."
- Every Public record fact says where it comes from. The nearest-match file number K242618 comes from Precision's own
  news release, as listed in our data, and is not checked against the FDA's public 510(k) list. Say so beside it.
- No contact route: no email, form, phone or booking link.
- House palette: coffee, cream, ink; one rust mark per page (the film in FIG. 1).
