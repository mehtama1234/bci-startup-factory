# NeuroXR Rehab: identity brief

NeuroXR Rehab is a software prototype by NeuroForge OS. It runs on our own test server and saves results there. It has
not been tested with real users, headsets, patients or clinics, and no regulator has approved it. This brief sets how
the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that
style.

## The one idea only this product has

The blink band. An AR (augmented reality) speech board lets a person spell by looking at letters that blink. A
brain-signal cap picks up which letter they look at, from the blink rate it echoes. Some blink rates can trigger
seizures. The prototype warns about 14 to 26 blinks a second (Hz, hertz). But the rule only fails when letters dim by
more than 30% on each blink, and the prototype always uses 22%. So the band rule cannot fail today. We say that
plainly, every time, and the check screen draws the band as a warning, never as a pass.

The second half is a VR (virtual reality) rehab clinic: the picture must follow a head turn within 20 ms
(thousandths of a second), and one therapist should run at least two patients at once. Seven rules in all; only
three can fail today.

## Real user

First: an engineer on a small team building an AR speech board, before anyone wears it. They have planned numbers: a
blink rate, a typing speed. They want a short written check to take to a seizure doctor or a light safety adviser.
Second: a clinic lead planning a VR rehab room, who wants to know if the headset lag and staffing are even close.

## Voice: careful, concrete, frank

- **Careful.** Seizure risk sits behind the main number. Never call a rate safe. Say "outside the band", not "safe".
- **Concrete.** Blinks a second, milliseconds, words a minute, patients per therapist. Name the number and the limit.
- **Frank.** Say what the screen cannot test, which values are fixed examples, and which rules always pass.

Sentences of 25 words or fewer. Headings say what the section shows and stand on their own.

Words we use: blink rate, blinks a second, dimming, warning band, outside the band, fixed example, our own limit,
cannot fail yet, not tested, not reviewed, source not checked here.
Words we avoid on the landing page and the screen alike: flicker rate, flicker depth, risk range. Lead with "blinks a
second"; give Hz (hertz) and SSVEP only as a hint for finding the number in the board's settings.
Limit wording, the same in both places: "our own limit, a rough rule of thumb; source not checked here". The evidence
pill stays "Our calculation", defined as our own limit, rule of thumb or model, not worked out from a study.
Who can open the screen: only people the team invites. Nobody can sign up, and there is no way to ask for an
invitation yet.
People who can open the screen are "invited testers" on the landing page and the screen alike. We do not say
"pilot" on the screen; the landing page says only that no invited tester has used it yet.
The opening says "a seizure warning band that cannot fail yet", never "seizure risk" as if it were checked.
One line for the blink rule, in the count card, the fixed-values table and the result: "The blink rule always passes
at the fixed 22% dimming, so we mark it not tested." The counts say three rules use fixed example values (B3, B4, C3)
and the blink rule cannot fail at the fixed 22% dimming. Both count cards name the three that can fail: typing speed,
VR screen delay and patients per therapist. The landing card adds that the other four always pass: three fixed example
values, and the blink rule.
Openings put the reader first. The landing page opens with a "For you if" split: speech board engineers check blink
rate and typing speed; clinic leads check headset lag and staffing. AR and VR are explained right after, then the
seven rules. The screen opens with one short line on who it is for, so the form and the blink ruler come into view
sooner.
Saved results: "Each result is saved with a code made from its contents. No one outside the team has tested this."
Never promise that the code proves a result was not changed.
Names on the screen are in our own voice: plans "NeuroXR Rehab, one clinic" and "NeuroXR Rehab, several clinics"
(example prices, not live); the example device is "Example AR speech board". No stock names.
The screen's footer keeps the words "Truth-in-Evidence Charter" (a contract with the fleet server), said frankly:
"We only claim what we have checked, and we mark guesses as guesses. That one rule is all our Truth-in-Evidence
Charter says." No other house slogans.
Words we avoid: safe, seizure-proof, validated, clinical-grade, seamless, any claim of results, users or customers.

## Mark: the blink lens

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a pair of hand-drawn glasses, slightly uneven, with a bridge and one short arm: the AR glasses, or a headset;
- across the left lens, a square wave of three pulses: letters blinking on and off;
- in the right lens, three small tiles in a row, the middle one filled: the letter the person is looking at.

The wordmark sits beside it in the same SVG: "NeuroXR" in the house display serif and "REHAB" in the house mono. The
same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Check a speech board's blink rate, typing speed and a VR room's lag against seven rules. A "For you
   if" split for the two buyers comes first, then AR and VR explained. FIG. 1: the blink ruler.
2. **Counts.** Seven rules, three that can fail, four numbers you type, not tested.
3. **A speech board that blinks, and a VR room that lags.** The two worries, in our words, not a quote.
4. **The 14 to 26 blinks a second warning band, and why its pass means little.** Rule B1, the fixed 22% dimming,
   IEEE 1789 named but not checked.
5. **Seven rules in two checks, and only three can fail today.** The path of one check, and the seven rules in a fold.
6. **The blink ruler on the check screen.** FIG. 2: a still ink drawing of the screen's ruler (0 to 60, the hatched
   14 to 26 band, a marker at 34, "8 a second above the band"). Nothing on the landing page can be dragged, so the
   heading calls it a still drawing. What moves in the browser, and what only the server decides.
7. **What has run on our machines, and what has never met a headset.** Known and open, gaps drawn as gaps.
8. **Built for the first check, and left for later.** In and out, and example prices marked not live.
9. **Three choices still open before a second version.** One product or two; who reviews the seizure rule; money
   rules beside safety rules.
10. **Side column.** A rule check, not a medical device; three labels for where a number comes from.

## Signature drawing

FIG. 1, from `scripts/products/neuroxr-rehab_drawing.py`: a drafting slab. On the left stands a letter board with a
grid of tiles, one tile raised: the letter being looked at. From it runs a long ruler from 0 to 60 blinks a second,
with a tick every 10. The warning band, 14 to 26, is a raised block on the ruler: the one rust part. A post marks the
example rate, 34. A small dial beside the band marks the dimming, fixed at 22%. A ghost box stands for a real headset,
which is never connected. Label: Teaching picture.

## Signature interaction

"The blink ruler." On the product screen the engineer drags a slider or types a blink rate. A ruler redraws at once:
0 to 60 blinks a second, the warning band hatched, a marker at their rate, and words such as "8 a second above the
band" or "inside the warning band". Inside the band the ruler never says pass: it says the server rule cannot fail at
the fixed 22% dimming, so its pass means nothing. The other three typed numbers get short rulers with their limit
line: typing speed, VR lag and patients per therapist. Hatching means only the warning band. On the short rulers the
side that fails is a plain ink tint, named under the ruler, such as "shaded side fails: under 12". The screen never blinks or
flashes anything. On the screen, rule B4 is "gross margin (before other costs)", never "profit". The seizure line
says "some blink rates can trigger seizures; we warn about 14 to 26", so the band itself is not shown as checked.

After a check, a seven-cell tally fills in, one cell per rule: over the limit, within the limit, fixed example, or
not tested. Before a check every cell is hatched "not run", never zero. The answer and the saved record come only
from the existing `/api/xr/verify` call. The result reads like "34 blinks a second at a fixed 22% dimming". The
count card says the blink rule always passes at the fixed 22% dimming, so we mark it not tested. If a number changes after a check, the answer is marked "numbers changed
since this check". Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number, booking link or pilot sign-up link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
