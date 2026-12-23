# NeuroVision Sensory: identity brief

NeuroVision Sensory is a software prototype by NeuroForge OS. It runs on our private test server and saves results there.
It has not been tested with real users, devices or patients, and no regulator has reviewed it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Three senses, one verdict. A sight implant in the vision area (V1), a touch implant in the touch area (S1) and a hearing
implant all send small electric pulses into the brain. Each has its own worry: too many channels firing at once, too
much charge per pulse, too slow a delay from sound to pulse. NeuroVision Sensory checks all three in one run, against
14 example limits we chose ourselves. The design is called within limits only if sight, touch and hearing all pass.
One hearing rule cannot fail today. We say so wherever the verdict appears: the landing page, the Pass status on the
screen, the hearing badge ("within limits, partly checked") and the sense board strip.

The count, the same on page and screen: 5 settings you type, 1 locked setting (speech in noise, not checked yet) and
9 fixed example values. The screen's Pass message after a run of all three senses says "9 fixed example
values chosen by us, plus 1 locked setting". The locked box is never counted as a fixed value. Each sense board column
names its three fixed values before a run: sight "picture refresh rate, brain warming and seizure cut-off"; touch
"charge packed across channels, mute time for movement recording and natural-style pulse pattern"; hearing "tinnitus
score drop, charge density at the nerve and face nerve reach".

## Real user

An engineer on a small team designing a sight, touch or hearing implant, before booking lab or bench time. They have a
handful of planned settings. They want to know, in one pass and in writing, which setting crosses which line, and in
which sense. Second: the colleague who reads the saved record and asks where each line came from.

## Voice: specific, level, candid

- **Specific.** Name the sense, the setting, the number typed, the line and the unit. "16 channels or fewer", not "low".
- **Level.** A pass is not a safety finding. A problem is not an alarm. No praise, no fear, no sales talk.
- **Candid.** Say what is fixed, chosen by us, or not built, in the same breath as the claim. 25 words or fewer a sentence.

Words we use: sense, sight, touch, hearing, setting, line, example limit, fixed value, room left, not built, not checked.
The page and the screen use the same words. Screen hints say "Example limit we chose (not checked)", matching the dashed
"line" on the sense board. Where limits come from, in both places: "Example limits we chose ourselves, not worked out
from data. No published source is linked yet." Never "working guess", "unverified" in a heading, or "we believe".
The check code is called "check code" in both places (a SHA-256 hash, a fingerprint of the saved record), never
"receipt fingerprint": "this catches careless changes, not deliberate ones", in both places.
Each limit's reason is said plainly, then "Example limit we chose ourselves; no published source is linked yet."
Never "we think", which hints at a judgement or a source that does not exist.
The screen's honesty panel keeps the words "Truth-in-Evidence Charter" because the fleet contract needs them visible.
It is given only as the list's short name, never as a brand line; the landing page does not use it.
Never suggest pilot users: the screen says "Anyone using this demo shares one workspace".
Words we avoid: safe, validated, clinical, clinical-grade, breakthrough, seamless, pilot users, any claim of results,
users or customers.

## Mark: three strands, one line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- three strands enter from the left: a dotted one (dots of light, for sight), a near-straight one (a touch signal)
  and a wavy one (sound, for hearing);
- they meet and leave as one line: the single verdict;
- a short upright bar crosses that line: the example limit every strand must clear.

The wordmark sits beside it in the same SVG: "NeuroVision" in the house display serif and "SENSORY" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** One run checks sight, touch and hearing settings against the same 14 example lines. Not tested.
2. **Pulses that help one sense can harm the brain around it.** The three worries, in our words; no source linked yet.
3. **Five settings in, three sense checks, one verdict out.** The run, and FIG. 1.
4. **Four of the fourteen lines we drew.** The counts row, labelled Our calculation, with the lab-data gap drawn as a gap.
5. **Fourteen rules run, and one of them cannot fail yet.** What runs, the check code, and the open gaps.
6. **The sense board on the product screen.** FIG. 2, a drawn still of one column, not another numbered list.
   What the engineer can drive, and what only the server decides.
7. **One check screen now, your own limits later.** In and out, and both example prices, not live: $899 a month for
   up to 10 seats and $2,999 a month for up to 40 seats. The screen names them Sensory BCI Pro and Sensory BCI Team.
8. **Side column.** Where it stands, the three labels we put on numbers, and four choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurovision-sensory_drawing.py`: on a drafting slab, a settings form feeds three check
blocks. Each block carries its sense on top: a grid of light dots (sight), fingertip ridges (touch) and a small coil
(hearing). The three feed one verdict block. The one rust part is that verdict, the "all three must pass" idea.
The gap is a ghost: real bench, animal or patient data, not connected. Label: Teaching picture.

FIG. 2, drawn by hand in the page with kit tokens: one sense board column (Sight). It shows a ruler, the dashed line,
"4 channels of room", a "Server said: not run" pill and the hearing column's speech-in-noise gap. Ink only, no rust.
Label: Teaching picture.

## Signature interaction

"The sense board." On the product screen, three columns (sight, touch, hearing) each hold their typed settings as
short rulers with the example line drawn dashed. As the engineer types or drags, the rulers redraw and say the room
left in words and units ("4 channels of room"). A single strip under the columns shows the three senses meeting
in one verdict preview: "all three inside the lines" or "touch is over a line". The preview is marked as a preview.
The verdict and the saved record come only from the existing `/api/sensory/verify` call. After a run, each column
gets a "server said" pill. Before a run that pill reads "not run", never zero. If a number changes after a check, the
board says "numbers changed since this check". The speech-in-noise row is drawn as a gap: "not checked yet".
Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
