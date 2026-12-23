# NeuroHD-tDCS FEM: identity brief

NeuroHD-tDCS FEM is a software prototype by NeuroForge OS. It runs on our own machines and saves each check there.
It has not been tested with real users, and no regulator has reviewed it. It is not cleared or approved by the FDA.
This brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

The window under the centre electrode. HD-tDCS (high-definition transcranial direct current stimulation) sends a weak
current through a ring of small scalp electrodes, so the field gathers under the centre one. The prototype asks one
question of that field: does the number you type land in a window? The floor is 0.25 V/m (volts per metre). The focus
line is 0.28 V/m: twice a nearby field fixed in code at 0.14 V/m. The ceiling is 2.0 V/m. A second, plainer question
sits beside it: does the setup fit a 45-minute operating-room clock? Our team chose every one of these limits.
No expert has reviewed them. The head model in the name (FEM, finite element method) is not built.

## Real user

A methods lead or postdoc in a stimulation research group, writing a session plan before ethics review or a pilot.
They have a target field from their own modelling and, if the session happens in surgery, an estimate of added minutes.
They want a written yes or no, with the broken limit named. Second: the colleague who asks where the limits came from.

## Voice: careful, exact, candid

- **Careful.** A pass is never a safety finding. Say "example limit our team chose" (or "borrowed" for the 45-minute clock), never "safe limit". The raw server reply keeps old internal words like "safety"; the screen says plainly that no limit is a reviewed safety limit.
- **Exact.** Units every time, the line named, the distance to it given ("0.02 V/m short of the focus line").
- **Candid.** Say what is fixed in code, borrowed, or not built in the same sentence as the claim. 25 words or fewer.

The 45-minute clock is borrowed from a rule written for an implant placed through a blood vessel, not chosen for
HD-tDCS. Say so on the landing page and the screen alike. Each check is saved with a fingerprint (SHA-256 record code).
Checking it is not built, and anyone who edits a record could redo it. Never say an edit "would show".

Words we use: field, target, window, floor, focus line, ceiling, clock, fixed in code, example limit, not built, not run.
Words we avoid: safe, validated, clinical-grade, breakthrough, seamless, any claim of results, users or customers.

## Mark: the ring and the window

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no gradient:

- an uneven arc: the scalp, seen from the side;
- five studs sitting on it: one filled centre electrode and four open ring electrodes;
- two field lines that leave the centre and meet a little way down: the field gathering at the target;
- a small open bracket under the meeting point: the window the field must land in.

The wordmark sits beside it in the same SVG: "NeuroHD-tDCS" in the house display serif and "FEM · PLAN CHECK" in the
house mono, set with kit tokens only (`.hf-mark`, `.hf-mark__word`, `.hf-mark__sub`). The same SVG is used in the
landing page's opening and in the product screen's app bar.

## Type on the screen

The landing page loads Source Serif 4 from the kit. The product screen is served alone, and the shared security policy blocks fonts inlined as data.
So the screen uses the same font stacks as tokens.css, falling back to Iowan Old Style, Charter or Georgia. Serving the font there needs an owner decision on the shared server.

## Story: the order of the argument

1. **Opening.** A written check that a draft plan's field lands in its window, for ethics review or a pilot.
   One line says what a pass is good for: a written note that typed numbers meet example limits, not a go-ahead
   to stimulate anyone. Mark, honest status, FIG. 1. Never promise use before people are stimulated.
2. **Counts.** Two rule checks, nine limits, two numbers typed, head model from a scan: not yet.
3. **A field with a floor and a ceiling, and surgery with a clock.** The imagined researcher, then the four field
   zones and the 45-minute clock, labelled Our calculation.
4. **Two numbers in, nine limits checked, one verdict kept.** Type, check, keep; the nine limits in a fold.
5. **On the plan screen, drag the field into or out of its window.** What the signature interaction does, and that the
   verdict still comes only from the server.
6. **Five of the nine limits cannot fail today.** What runs, and the open gaps drawn as gaps.
7. **One plan screen now; a head model from a scan later.** In and out, with example prices marked "not live".
8. **Side column.** Where it stands, the evidence labels used, and three choices the team has not made.

No contact route exists yet, so the page offers only "Explore the other products" and says so plainly.

## Signature drawing

FIG. 1, from `scripts/products/neurohdtcs-fem_drawing.py`: on a drafting slab, a simplified ring of four electrodes
round a centre electrode floats over a block of brain. Field lines run down to a target spot under the centre.
A dashed ring on the brain marks the nearby field, fixed in code. Callout A is titled "Scalp electrodes", kept short so its line "a simplified ring; the code fixes eight" never runs under callout B at 1280px. Beside it, an operating-room dial with 45 of 60
minutes filled. The one rust part is the target spot, where the window applies. The MRI head model is a ghost: not
built. Label: Teaching picture.

## Signature interaction

"The field window." On the product screen, the target field is drawn as one bar from 0 to 3 V/m. The too-weak and
too-strong zones are hatched, the not-focused sliver is ruled, and the window sits between two dashed lines. Dragging
the slider or typing a number moves a pin on both bars. Under the bar, a stretched close-up of 0 to 0.5 V/m (marked "not to
scale", and shown on the main bar by a dark strip) gives the floor (0.25) and the focus line (0.28) their own tick and
names three zones: too weak, not focused, inside the window. The main bar names too weak, inside the window and too strong in a row just above the bar, each centred on its zone, so the pin and the dashed lines never cover a name. The clock bar does the same. The screen says, in words and units, which side of each line it is on and by how
much, with the focus ratio explained in plain words: your target field divided by the nearby field, fixed in code at 0.14 V/m. A second bar does the same for the 45-minute clock. Two gate cards show "Preview" against
"Server said" for the field check and the operating-room check. The verdict, record code and every "Server said" pill
come only from the existing `/api/hdtcs/verify` call. Under the verdict, one line says what a pass is good for
(a written note that your typed numbers meet these example limits) and what it is not (a go-ahead to stimulate). Before a run the "Server said" pills read "not run", never zero; a blank field is
"no number", never zero. If the numbers change after a check, the screen says "Numbers changed since this check".
The nine limits sit below as rows: four move with your numbers, five say "Fixed example value, not your number", and their line says the server checks a fixed value, so it always passes today.
Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Plan names are plain example names, such as "Multi-site teams (example name)". No plan name says "clinical": the screen is a prototype, not for clinical use.
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
- The product screen keeps the words "Truth-in-Evidence Charter" visible.
