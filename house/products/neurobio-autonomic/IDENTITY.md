# NeuroBio Autonomic: identity brief

NeuroBio Autonomic is a software prototype by NeuroForge OS. It has not been tested with real users, devices,
animals or patients, and no regulator has approved it. It is not a medical device. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One design, two sides. A nerve-stimulation implant can fail on the nerve side (stimulated too long, cuff squeezing
too hard) or on the interference side (upset by static shocks or radio signals). In our understanding, not checked with any
team, most teams check these in separate labs, months apart. This desk check reads both sides of the same four typed numbers at once. One gate gives "pass"
only when both sides meet NeuroForge OS's starting limits. One miss on either side turns the answer to "hold".

The limits are starting figures, not an official standard. The nerve limits have no source in the code. The static
and radio limits borrow numbers from IEC 60601-1-2 (source not checked here). The tool does not test compliance.

## Real user

An engineer at an early bioelectronic medicine startup, before booking a costly nerve tissue study or an
interference lab. They have four design numbers and want to know none of them is plainly out of line. Second: the
team lead who reads the printed result and decides whether to book the lab.

## Voice: practical, exact, guarded

- **Practical.** Say what to change next ("use a looser cuff"), not what the tool believes. Lab time is the cost.
- **Exact.** Units every time, with the unit spelled out once (mmHg, kV, V/m, dB). Name the side, the limit and the
  number typed. "Starting limit", never "safe limit".
- **Guarded.** A pass is not a safety result. Fixed inputs are called assumed, not your data. Gaps are written as
  gaps: "not yet", "not built", "not tested", never zero.

Words we use: nerve side, interference side, starting limit, room left, miss, hold, assumed, not built, not tested,
fingerprint code.
Words we avoid: safe, compliant, certified, validated, clinical-grade, any claim of results, sales or customers.

**Same words on page and screen.** The landing page and the product screen name things the same way: "starting
limit" (never "simple limit", "rule of thumb" or "floor"), "fingerprint code" (never "run code"), "closed-loop
dosing" (never "closed-loop control") and "voice or cough side effects of 2%" (plain percent, as the prototype's code
gives it; never "of pulses", which the code does not say). The line "in separate labs, months apart" appears both
under the landing page's lede and in the screen's hero, each time marked as our understanding, not checked with
any team. The IEC 60601-1-2 note carries "(source not checked here)" on page and screen alike. Every assumed row
gives its value and its limit, closed-loop dosing included ("It must be on."). Each next step is given once: the landing page's side column
points to the Explore page, and the spot under FIG. 1 is a button, "Try the two-sided preview", that opens the product
screen (`../../products/neurobio-autonomic/`), with a note that the screen needs the prototype's server running.
Every limit is written as a "starting limit" with its unit, on page and screen alike: field help reads "Starting
limit: 15 mmHg or less"; the result table's column is "Starting limit" and its results are "Meets starting limit" or
"Misses starting limit"; the assumed rows read "10 beats per minute or less", "8 kV or more", "5% or less". Error messages point to
something true ("Check your connection and try again. If it repeats, the checker may be down; try later."), never to a pilot or a contact that does not
exist. After a pass, the next step is real lab tests "to test your design", never "to confirm" it.

## Mark: the cuff and the pulse

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a short pulse train on top: on for a quarter of the time, off for the rest. That is the duty cycle the check reads.
- a two-strand nerve drawn by hand, entering a short band: the cuff the check reads.
- the cuff's open end drawn as a slightly uneven ring, so the nerve can be seen coming out of it.

The wordmark sits beside it in the same SVG: "NeuroBio" in the house display serif, italic, and "AUTONOMIC" in the
house mono capitals. It is sized by the SVG's own width and height (1 unit = 1 pixel), so kit type tokens apply. The
same SVG is used at the top of the landing page and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Check both sides of a nerve implant design before booking a lab. FIG. 1 sits here.
2. **Counts.** Four numbers typed, six assumed, pass or hold, tried by real users: not yet.
3. **Why a desk check comes before a costly lab booking.** The engineer's worry, in our words; not a real quote.
4. **The nerve side: stimulation time and cuff squeeze.** Two typed limits, three assumed inputs.
5. **The interference side: static shocks and radio signals.** Two typed limits, three assumed inputs, the IEC note.
6. **One miss on either side turns the answer to hold.** The gate, the saved record and its fingerprint, and the
   product screen's two-sided preview.
7. **Where the starting limits stop being useful.** Typed numbers only; open gaps drawn as gaps.
8. **What you can run today, and what waits.** In and out.
9. **Side column.** Where it stands (not approved, no sales, no pilots, no contact) and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurobio-autonomic_drawing.py`: on a drafting slab, the typed form (A) feeds a nerve in
its cuff (B, the nerve side) and a test box with a static spark and radio marks (C, the interference side). Both lines
meet one gate (E). The gate is the one rust part, because it reads both sides at once. Assumed inputs (D) and the
regulator export (G) are drawn as ghosts. Label: Teaching picture.

## Signature interaction

"Both sides, one gate." On the product screen, each of the four numbers has a slider beside its box. As the engineer
drags or types, a two-column board redraws at once: the nerve side on the left, the interference side on the right.
Each row shows the typed value against its starting limit and the room left in words and units, in one pattern
for every row: "13 points of room under the 25% starting limit", "5 kV of room above the 15 kV starting limit",
"3 kV short of the 15 kV starting limit". A value exactly at the limit reads "0 kV of room above the 15 kV starting
limit. It still meets it." Each side's pill reads "All met", "1 miss" or "Not set". Between the columns, the gate reads "Preview: pass" or "Preview: hold, 1 miss on the interference side". The word
"Preview" is part of the verdict itself, so it cannot be mistaken for the server's answer.
The preview uses only the four limits already printed on the screen. It is marked as a preview. The verdict and the
saved record come only from the existing `/api/autonomic/verify` call. If a number changes after a check, the result
is marked "numbers changed since this check" until it is run again. That notice has its own dotted, quiet pill;
the double-bordered "hold" look means a miss and nothing else. Ink only; the screen's one rust mark is the
"you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
