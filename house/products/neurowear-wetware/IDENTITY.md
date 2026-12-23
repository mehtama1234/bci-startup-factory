# NeuroWear Lab Check: identity brief

NeuroWear Lab Check is a software prototype by NeuroForge OS. It runs on our own test server and saves runs there. It
has not been tested with real users or real labs, it is not a medical device, and no regulator has approved it. There
are no sales. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Three very different bench objects, one ruler. A muscle-signal wristband (skin), an implanted light probe (light) and an
organoid chip (living cells) each give two bench numbers. Each number is held against one fixed line in the code.
The honest twist: the verdict counts 14 rules, and 8 of them use fixed example values set to pass. So "meets the
lines" is a first look at six numbers, never a verdict on the design.

## Real user

A bench engineer in an R&D (research and development) lab with early numbers for a new design. They want a dry first look at six numbers
before the next round of tests. The check never stands in for those tests. Not hospitals, not patient care.

## Voice: dry, exact, candid

- **Dry.** A lab-notebook tone. No praise, no alarm, no sales talk. A miss is "past the line by 4 points". No alarm words such as "may harm" or "users may feel lag": only the fact and the distance.
- **Exact.** Every number with its unit, its line and the room to spare. "Line 94% or more, 2.4 points to spare."
- **Candid.** Say what the check does not test, in the same breath: lines we drew ourselves, 8 rules set to pass.

Words we use: bench number, line (never "limit"), meets the lines, misses a line, room to spare, past the line, set to pass, fixed example value, not reviewed,
not tested, desk check, receipt code, our builders (never "the pilot team": there is no pilot).
On both surfaces the verdict reads "Meets the lines" or "Misses a line"; the rust part of FIG. 1 is the "line bar".
Fixed values read "line", never "limit": "2.1% drop (line 4% or less)". The organoid number is "days of healthy firing"
on both surfaces, never "days alive". The room left is always "to spare", in the preview and in the server answer alike:
"You have 2.4 points to spare." Where the lines come from, in every place: "lines we set ourselves; no one has reviewed
them". Never "rules of thumb", which suggests experience we cannot show. Example price cards are titled "(example)", never "(planned)".
The closing box keeps the words "Truth-in-Evidence Charter" visible: the product contract requires them.
Words we avoid: safe, validated, clinical, compliant, certified, seamless, any claim of results, users or customers.

## Mark: three rods to one line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- one slightly wavy line across the top, with small end ticks: the fixed line in the code;
- three rods rising through it, each standing on its object: a flat ring (the wristband), a probe tip (the light
  probe) and a cluster of three dots (the organoid).

The wordmark sits beside it in the same SVG: "NeuroWear" in the house display serif and "LAB CHECK" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Mark, then: hold six early bench numbers against fixed lines we drew ourselves. Status and who builds it.
   One plain link to the screen: "Try the desk check (prototype, example numbers filled in)".
2. **A first look at six bench numbers, before the next round of tests.** The hero says "for a dry first look before the next round of tests", never "before you pay for more tests". The engineer's worry, marked as our guess.
3. **Each of the six numbers is held against one line we drew ourselves.** Three steps, the designs fold, FIG. 1, sample
   lines labelled "The lines are our own choice, typed into the code", and the gap: no one has reviewed the lines. Never
   write that a number "meets" its line where it could read as a pass for every number.
4. **Eight of the fourteen rules are set to pass and do not test your design.** Counts row: numbers you can type, rules
   in the code, and the screen's own rule-cell row (14 cells, 6 filled, 8 hatched as the gap), drawn with the kit sliver.
   One paragraph on the 8 fixed values, ethics consent set to yes, then the receipt code set apart in an open (dashed)
   kit seal: the same server could rewrite it.
5. **Settled by the code, and open until a real lab tries it.** The example numbers (Teaching picture) and three
   open questions drawn as gaps.
6. **On the bench now, and still on the shelf.** In and out, with example prices marked "example price, not live".
7. **Side column.** Where it stands today, the one evidence label used, and three choices the owner has not made.

## Signature drawing

FIG. 1, from `scripts/products/neurowear-wetware_drawing.py`: a drafting slab with the three designs. Each sends up two
rods (its two numbers) to one long line bar. The line bar is the one rust part. A ghost box stands for the 8 rules set
to pass, which do not test the design. A result card sits at the end. Label: Teaching picture.

## Signature interaction

"The line sheet." On the product screen (lede: "watch each one against its line") each number has a box and a slider. As the engineer types or drags, a ruler for
each number redraws: the line, the side past the line as a hatched band, a mark at the number, and the room to spare in
words. Each design gets a pill. Under the rulers, a row of rule cells shows the whole choice: filled cells meet their
line, double-ruled cells miss, hatched cells are set to pass and not tested (14 cells for all three designs: 6 live, 8
hatched). An empty number gets its own blank, dashed gap cell, never a hatched one, so the row never shows a false
count. Under the counts row one plain line says a pass means only your numbers are inside our lines. A counts row shows numbers typed, lines met (preview), rules set to pass, and the server answer as "not run"
until a check runs. The counts row reads in plain grammar for one design ("the design misses a line") and for several ("1 of 3 designs misses a line"). Under it, one line links the screen to the landing page count: "With all three designs chosen, there are 14 rules: 6 use your numbers, 8 are set to pass." Each next step after a miss reads "Next step (our suggestion, not reviewed):". Fixed values never say "safe": skin safety reads "set to pass, not tested". The sheet is marked as a preview. The answer and the saved run come only from the existing
`/api/frontier/verify` call. If a number changes after a check, the answer is marked "numbers changed since this check"
until it runs again, and so is the counts-row "Server answer" tile (dashed, italic, same words). Each miss in the server
answer gives the number, the line and "Past the line by X", matching the line sheet. The demo notice says "Our builders can see them too." Future plan features that are not built
are marked "not built, not decided", never "planned". Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
