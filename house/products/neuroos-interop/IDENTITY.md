# NeuroOS Interop: identity brief

NeuroOS Interop is a software prototype by NeuroForge OS. It compares two timing numbers a team typed in against two
fixed limits that we set ourselves. It has not been tested with real users, no outside team has used it, and no
regulator has approved it. It does not connect to a device or measure anything. This brief sets how the product looks
and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Fifteen milliseconds between a thought and a cursor. A BCI (brain-computer interface) decoder works out an intent, such
as "move left". Then the intent has to reach a phone or computer as ordinary mouse or switch input. NeuroOS Interop asks
one narrow question about that hand-off: is the delay from decoded intent to cursor at or under 15 ms, and is the clock
jitter between devices at or under 1.0 ms? A pass means only that. It never means safe, certified or approved.

## Real user

A software or firmware engineer on a small BCI team. Both the landing page and the product screen speak to this one reader, as "you". They wire the decoder to iOS, macOS, Windows or a headset as
mouse or switch input. They have two numbers from their own bench: clock jitter (from LSL, Lab Streaming Layer) and
input delay (through the system's HID, human interface device, input). They want a quick, plain second look before a
demo or a partner call, and a run ID and fingerprint to quote later.

## Voice: precise, dry, candid

- **Precise.** Milliseconds every time, to one decimal place where the server uses one. Name the limit, the number
  typed and the gap between them ("6.8 ms under", "7.0 ms over").
- **Dry.** An engineer's bench note. No praise, no alarm, no sales words. A hold is "over the limit", not "failed".
- **Candid.** Say what the check skips in the same breath as what it does. The two safety questions it does not ask
  are named on every screen.

One idea a sentence, 25 words or fewer. Headings say what the section shows.

Words we use: decoded intent, cursor, input delay, clock jitter, limit, under, over, pass, hold, run ID, fingerprint,
bench number, not checked, not tested, our own limit, measure again.
Never "ask your engineer": the reader is the engineer.

One word for each result, on both pages. The good result is "pass": the screen's verdict pill reads "Pass (timing only)"
and each timing row reads "Pass" or "Over". Never "inside" or "partly checked" for the result. The other result is
"hold", and the pill names the number that is over: "Hold: input delay over the limit", "Hold: clock jitter over the
limit", or "Hold: both numbers over the limits".
Words we avoid: certified, compliant, seamless, real-time guarantee, safe, validated, any claim of results, users or
customers.

## Mark: the delay bracket

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- on the left, a short brain-wave line with one sharp blip: the moment the decoder settles on an intent;
- across the middle, a measuring bracket with two end ticks: the delay being measured;
- on the right, a small cursor arrow sitting on the bracket's far tick: the cursor moving.

The wordmark sits beside it in the same SVG: "NeuroOS" in the house display serif and "INTEROP" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Two bench numbers, held against two fixed limits. The mark, status, and FIG. 1: the millisecond track.
2. **Counts.** The two limits and "used by an outside team: not yet", drawn as a gap.
3. **A decoded intent has 15 milliseconds to reach the cursor.** The engineer's worry, in our words, not an interview.
4. **Two numbers in, pass or hold out.** Name the bridge, type two numbers, read the result, keep the run ID and the
   12-character fingerprint. A way to check the fingerprint later is not built yet.
5. **The millisecond ruler on the check screen.** The signature interaction, a direct link to the check screen, and
   the Our calculation example.
6. **What the check skips: two safety questions and more.** Gaps drawn as gaps, the public sources, the fold on how to
   measure.
7. **Built, planned and left out.** In, Later, Out, and the example prices marked not live. Saved history of runs
   (look up and compare runs) is Later, on both pages: you cannot look a run up later yet.
8. **Side column.** Where it stands (checked only by its builders), where each number on the page comes from, and
   three choices about the limits that are still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroos-interop_drawing.py`: "the millisecond track". A drafting slab holds a decoder
block on the left and a screen with a cursor on the right. Between them runs a long ruler with millisecond ticks. A gate
stands across the ruler at the 15 ms mark: the fixed limit, and the one rust part. Two ghost boxes stand for what is
not done: the two safety questions (raw-signal access and offline control), and a test on real devices. Label:
Teaching picture.

## Signature interaction

"The millisecond ruler." On the product screen the engineer drags a slider or types a number. Two rulers redraw at
once: input delay from 0 to 30 ms, and clock jitter from 0 to 2 ms. Each ruler shows its limit as a gate line, past the
limit as a hatched band, and where the number sits. Under each ruler, one line in words gives the distance to the limit,
such as "6.8 ms under the limit". A number past the end of the ruler is drawn at the end with "off the ruler". The
rulers are marked as a preview. The pass or hold, run ID and fingerprint come only from the existing
`/api/interop/certify` call. The result shows the run ID and the fingerprint (first 12 characters) side by side. If a number changes after a check, the result says "numbers changed since this check"
until it runs again. Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
- The two safety questions: the server's answer counts both as passed; the screen marks them "Not tested". Say it
  that way on both pages.
- Outside approvals (Apple MFi, Bluetooth qualification) "may" be needed. Bluetooth SIG qualification is needed to use
  the Bluetooth name or logo. We have not checked whether a BCI input device needs MFi. Never "usually needs", and
  never "Bluetooth's approval for input devices". Say it the same way on both pages.
- The "Truth-in-Evidence Charter" words stay on the screen (a fleet contract), said plainly: "We list only what this
  prototype has actually shown. We call this rule our Truth-in-Evidence Charter."
