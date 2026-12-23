# NeuroSonic: identity brief

NeuroSonic is a software prototype by NeuroForge OS. It runs on our own test server and saves results there. It has
not been tested with real users, and no regulator has reviewed or approved it. It is a design-desk tool, not for use on
patients. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Three devices that work from outside the head, one gate. NeuroSonic checks three kinds of design: sound aimed
through the skull at one spot (tFUS, transcranial focused ultrasound), a helmet of small magnetic sensors (OPM-MEG),
and soft sound cues played in deep sleep (SWS, slow-wave sleep). Each part has two numbers and a line each number
must stay behind. The design is "ready" (the software's word) only if all three parts pass. "Ready" never means safe,
tested or ready to build.

## Real user

An engineer in a small company building one of these devices, before a design review. They have a spec sheet and a
lab budget. They want a fast, dry answer to one question: is any number already past a line? Second: the team lead
who decides when to book a water tank or a shielded room.

## Voice: exact, dry, candid

- **Exact.** Name the number, the line and the gap between them, with units. "0.95, under the 1.9 line by 0.95."
- **Dry.** Engineer to engineer. No praise, no alarm words, no sales talk. A fail is "past the line", not "danger".
- **Candid.** Say what the check cannot see: nine fixed values, limits with no checked source, no lab tests.
- One idea a sentence, 25 words or fewer. Headings say what the section shows.

Names of the six numbers, the same on the page, the screen and the drawing (never a second name for one number):

| Part | Number one | Number two |
| --- | --- | --- |
| Sound through the skull (tFUS) | Sound push (mechanical index) | Sound strength at the spot (mW/cm², ISPTA) |
| Sensor helmet (OPM-MEG) | Sensor noise (fT/√Hz) | Head turn allowed (degrees) |
| Deep-sleep sound cues (SWS) | Sound timing (%) | Dream sleep kept (%) |

The house line for the screen footer, which keeps the contract words: "Truth-in-Evidence Charter: we say what is
built, what is planned, and what is not tested or not known yet." No slogan wrapper around it.

Words we use: line, past the line, under the line, gap to the line, gate, ready (its word), hold, fixed value,
source unknown, not tested, not reviewed.
Words we avoid: safe, cleared, approved, validated, guaranteed, seamless, any claim of results, users or customers.

Fixed values: one word, one name each, the same on page and screen. Always "fixed value", never "sample value",
"built-in value" or "hidden value". Users cannot change them; the screen lists them in each part's table after a
check, tagged "fixed value". The count tile reads "9 values set in code; shown after a check, you cannot change them".

| Part | Fixed values (names used on both page and screen) |
| --- | --- |
| Sound through the skull (tFUS) | Leftover skull distortion; Aiming error; Echo build-up inside the skull; Skull warming |
| Sensor helmet (OPM-MEG) | Leftover background field; Brain-signal clarity; Helmet weight |
| Deep-sleep sound cues (SWS) | Sleep spindle boost; Brief wake-ups per hour |

When a part is past a line, the screen's "Next" line points first to the rulers: "Move the numbers marked past a line
on the rulers back behind their lines, then run the check again." A design hint may follow. When only fixed values
fail, it says so and says they cannot be changed here yet.

## Mark: the focused beam

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- the outline of a head, drawn as one open dome line: the skull;
- outside it, two short sound arcs, and two thin lines narrowing through the skull wall to one dot inside: sound
  aimed from outside to one spot.

The wordmark sits beside it in the same SVG: "NeuroSonic" in the house display serif and "LIMIT CHECK" in the house
mono. The same SVG is used at the top of the landing page and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Six design numbers, three devices outside the head, one gate. The lede gives the payoff in its first
   lines: NeuroSonic shows which numbers are past a line, so you catch them before you book lab time. Status, plainly.
2. **Catch a number past its line before you book lab time.** The engineer's worry, our guess, not an interview.
3. **Three devices, two numbers each, one gate.** Type, check, read one verdict, keep a saved record whose record ID is its SHA-256 fingerprint. FIG. 1.
4. **Six lines the numbers must stay behind.** The limits as a counts row. Said in words, the same on page and
   screen: the two skull-sound limits match the FDA's limits for diagnostic imaging ultrasound (source not checked
   here, a stand-in; we know of no FDA brain-stimulation limit, source not checked here); the other four are source unknown.
5. **Drag a number and watch it meet its line.** The product screen's limit ruler: what moves, and what only the
   server decides.
6. **Nine fixed values are part of the check, all set to pass today.** Say it one way on page and screen: nine fixed values are part of the check; today all nine
   are set to pass, so only your six numbers can change the verdict. What the check cannot see, with gaps drawn as gaps.
7. **One form, three checks, one saved record so far.** In and out, and the example price marked not live.
8. **Side column.** Where it stands (test server, one automated test, no regulator, no sales), the one label used,
   three open questions about the limits.

## Signature drawing

FIG. 1, from `scripts/products/neurosonic-noninvasive_drawing.py`: a drafting slab holding a plain head on a stand.
Around it stand the three parts: a sound emitter on an arm, its dashed beam narrowing to one spot inside the head; a
ring of small sensors on the head; and a bedside speaker with sound lines. All three feed one dashed path into a gate
with three slots. The gate is the one rust part. A ghost box stands for lab tests, which are not done. Label:
Teaching picture.

## Signature interaction

"The limit ruler." On the product screen each of the six numbers has a ruler. It shows the number's line, a marker
where the typed number sits, and the side past the line hatched, not coloured. Dragging the slider or typing redraws
the marker and a sentence such as "under the 1.9 line by 0.95". Each part gets a preview pill. The rulers are marked
as a preview: they do not read the nine fixed values, so only the server's answer counts. The verdict and the record
come only from the existing `/api/noninvasive/verify` call. If a number changes after a check, the result is marked
"numbers changed since this check" until it runs again. Before any check, the counts row says "not run", never 0.
Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture. The limits carry no label: two match FDA
  imaging limits (not checked here), four are source unknown, and both page and screen say so in words.
- One story for the record: each run gets a record ID, which is its SHA-256 fingerprint. The screen shows the first
  12 characters and copies the full code. Never describe the record ID and the fingerprint as two things.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
