# VenoLink Clinical Suite: identity brief

VenoLink Clinical Suite is a software prototype by NeuroForge OS. It runs on our own test server. It has not been tested
with real users, radiologists or patients, and no regulator has approved it. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One vein, one stent, segment by segment. A planned brain-signal stent (Stent-16, a made-up example design) can only work
if every part of the vein it sits in is the right width, open enough and straight enough. VenoLink lays the vein out as a
row of measured segments and holds each one up against the stent's fit window. The weakest segment decides the answer.
"Pass" means every segment sits inside limits we set ourselves. It never means a patient can have the stent.

## Real user

A stent engineer, or a hospital research team working with a stent maker, before a first study. They have a table of
vein measurements taken by hand from a venogram (an X-ray or CT scan of the veins). They want each check written down
in one report they can show a radiologist (a doctor who reads scans) and an ethics board.

## Voice: exact, cautious, plain

- **Exact.** Millimetres, percent and degrees every time. Name the segment, the number and the limit it is held against.
- **Cautious.** Say what the check does not know. A number outside the limits is "hold", never "danger" or "fail".
  A pass is "inside our limits", never "safe", "fits" or "fits the patient". The pass heading names what it rests on:
  "Inside our limits: every segment, plus the two fixed example checks (computer check only)".
- **Rules hedged, never flat.** US rules are our reading: a human study "would likely need" IRB (ethics board) and IDE
  (investigational device exemption) approval, followed by "This is our reading, not legal advice." Screen and page match.
- **No "safety".** The wear number is a "wear margin", with "a limit we set ourselves" beside its 2 or more.
- **Plain.** Everyday words, 25 words or fewer a sentence, every abbreviation explained the first time.

Words we use: segment, inside width, narrowing, bend, fit window, inside the limits, hold, limit we set ourselves,
fixed example number, not tested, not reviewed by a radiologist.
Words we avoid: safe, safety margin, fits (as a verdict), within limit, validated, clinical-grade, seamless, any claim of results, users or customers.

## Mark: the stent in the vein

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- two slightly wavy lines: the walls of a short vein segment, a little narrower at one end;
- inside them a zig-zag mesh: the stent, drawn as one loose pen line;
- above, a calliper bracket with two end ticks: the width being measured.

The wordmark sits beside it in the same SVG: "VenoLink" in the house display serif and "FIT CHECK" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Does this brain vein fit the planned stent? The first two sentences say who it is for and what they get:
   one report with every segment check, for a radiologist and an ethics board. Then where it stands, and FIG. 1.
2. **Counts.** The three fixed vein limits and the missing source, labelled Our calculation.
3. **A stent only works if the whole vein fits.** The engineer's worry, in our words, not an interview.
4. **Each segment is held up against the same fit window.** Give the numbers, read the weakest segment, keep the report.
5. **Only the fit check reads your file.** What runs on your numbers, what is a fixed example, and the gaps drawn as gaps.
6. **What runs today, and what waits.** In and out, and the example prices marked not live.
7. **Side column.** The three evidence labels, and four choices the team has not made.

## Signature drawing

FIG. 1, from `scripts/products/venolink-clinical-suite_drawing.py`: on a drafting slab, a measurement sheet feeds a vein
laid out as four stepped segments of different widths. The planned stent runs through them; it is the one rust part.
Behind it sit the two fixed example checks (wear, MRI heating), then the report. Two ghost boxes stand for parts that
are not built: the study planning checklist (E), and several sites with a patient model (G). Label: Teaching picture.

## One version of the checklist, everywhere

The study planning checklist is planned but not built. The server returns it as a placeholder, and the screen says so
under every result. The landing page, FIG. 1 and the open choices say the same. Never describe it as "six items".

## Signature interaction

"The segment strip." On the product screen the vein is drawn as a strip of its segments, in file order. Each segment's
drawn width follows its inside width, and the stent's fit window (2.4 to 6.0 mm) is two dashed lines across the strip.
The engineer picks a segment and drags three sliders: inside width, narrowing and bend. The strip, the segment's pill and
the table in step 1 update at once, so the next check uses the new numbers. Copy names "the table in step 1", never
"the box on the left": the text box is folded away and is not on the left on a phone. A segment past a limit is hatched, not coloured.
The strip is marked as a preview. The answer and the saved record come only from the existing
`/api/venolink/upload-vessels` call. If a number changes after a check, the result says "numbers changed since this
check" until it runs again. Ink only; the screen's one rust mark is the "you are here" step.

The strip and its result lead the screen. The strip panel is the wider column with an ink border. The two fixed
example checks sit folded under the main result, and the wear and heating try-out is a quiet, folded panel lower down.

## Where the strip can be seen

The product screen is built but runs only on our own test server. The landing page says so in one plain line, so a
reader knows the strip cannot be tried yet. Change that line only when a public demo exists.

## Fixed lines on the screen

- Intro: "Holds each vein segment up against size limits we set ourselves for a planned brain-signal stent." Never "checks whether it is the right size".
- Hold reasons name the window, not a fit: "The fit window we set for the planned stent ends at 6.0 mm." Stent-16 is unbuilt and made up.
- Closing box: vein size is checked against limits we set ourselves; the 10-year wear result comes from a fixed example number, with your own in the try-out panel.
- Accounts: one plain line, "Your checks are kept on our server, but you cannot open them again from this page yet."
- The two example price tiers are "Hospital pilot" ($0 a month, up to 10 people) and "Several-team licence" ($2,500 a month,
  up to 25 people), both "example price, not live". The landing page uses the same names and says "people", never "users".
- The Hospital pilot card says "These parts run in this prototype; only its builders have tested them." Never "these parts work".
- Heating is never worked out. Wherever heating appears (screen, landing page try-out lines), say the number is only
  compared with the 2.0 °C limit.
- The report holds only the most recent run, so a try-out run replaces a vein check there. That operating detail lives on the screen, beside the try-out button.
  The landing page keeps only "Try-out numbers never change a vein check's "pass" or "hold"."

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
