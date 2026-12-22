# NeuroSleep: identity brief

NeuroSleep is a software prototype by NeuroForge OS. It runs on our own test server and saves results there. It has
not been tested with real users, device teams or patients, and no regulator has approved it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Two bars, and the lower one counts. The STAR implant trial (Strollo and others, New England Journal of Medicine,
2014, already cited on the page) counted a success when the AHI (Apnea-Hypopnea Index, breathing stops or shallow
breaths per hour) fell by half or more and ended below 20. So the number with the stimulator on has to pass under two
bars at once: a halfway bar that moves with the before number, and a fixed bar at 20. Below 40 events an hour before
treatment, the halfway bar is the lower one; above 40, the 20 bar is. That is our own arithmetic on the published rule.

## Real user

A test or design engineer at a company building a tongue-nerve (hypoglossal) stimulator for sleep apnea. They have
before and after numbers from a bench or early study, and a dream sleep (REM) detector score. They want a written,
plain check against pass limits before a sleep lab or design review sees the numbers. Not hospitals, sleep labs or
patients.

## Voice: exact, sober, plain

- **Exact.** Events per hour, percent and score every time. Name the bar, the number typed and the room left.
- **Sober.** No praise, no alarm, no sales talk. A miss is "not met" or "over the bar", never "fail" or "danger".
  A pass is "passed on paper", never "safe" or "works".
- **Plain.** Everyday words, one idea a sentence, 25 words or fewer. Each abbreviation explained once.

Words we use: before, with the stimulator on, halfway bar, 20 bar, lower bar, room left, over the bar, not met,
fixed sample value, our example, not tested, not reviewed.
Words we avoid: safe, guaranteed, validated, clinical-grade, seamless, any claim of results, users or customers.

## Mark: the timed pulse

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a breath line that rises and falls, pauses flat (a stopped breath), then rises again;
- under the start of the next rise, one small square nerve pulse: the stimulator firing as the breath begins.

The wordmark sits beside it in the same SVG: "NeuroSleep" in the house display serif and "STIMULATOR CHECK" in the
house mono. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A stimulator's breathing number has to pass under two bars, and the lower one counts. FIG. 1.
2. **Counts.** Two checks, eight limits, two that use typed numbers, real-device tests not yet. Our calculation.
3. **A sleep apnea implant's result has to clear two bars at once.** Apnea, the implant, AHI, the STAR rule, dream
   sleep. The engineer's words are ours, not a quote.
4. **Below 40 events an hour before treatment, the halfway bar is the lower one.** Three worked rows: 34, 40, 60.
5. **From three typed numbers to one saved verdict.** The steps, the fingerprint code's limits, all eight limits.
6. **On the check screen, drag the after column under the bars.** The signature interaction, and that it is a preview.
7. **Six of the eight limits read fixed sample values today.** What runs, and the open gaps drawn as gaps.
8. **What NeuroSleep does today, and what waits for later.** In and out, and example prices marked not live.
9. **Side column.** Where it stands (not approved, not for patients, no sales) and three choices not yet made.

There is no contact route yet. The opening says so: no sign-up or contact address.

## Signature drawing

FIG. 1, from `scripts/products/neurosleep-dream_drawing.py`: a drafting slab with a tall before column (34 an hour),
two pairs of posts holding crossbars like a limbo bar, one at half the before number (17) and one at 20, and a short
column with the stimulator on (9.5) passing under both. That short column is the one rust part. A dashed line carries
half of the before column to the halfway bar. A ghost box stands for real sleep studies, which are not connected.
Label: Teaching picture.

## Signature interaction

"The two bars." On the product screen the engineer drags a slider or types a number. A small chart redraws at once:
the before column, the after column, the dashed halfway bar and the solid 20 bar. The lower bar is drawn heavier, and
the space above it over the after column is hatched, not coloured. A line in words names the lower bar and the room
left, such as "9.5 is 7.5 an hour under the halfway bar (17)". A pill says "Preview: under both bars" or "Preview:
over a bar". A small ruler shows the dream sleep score against its 0.80 limit (our example). The preview uses the same
arithmetic as the server, but the verdict and the saved record come only from the existing `/api/sleep/verify` call.
If a number changes after a check, the screen says "Numbers changed since this check" until it runs again. Ink only;
the screen's one rust mark is the "you are here" step.

## Keeping the page and the screen in step

- **One source for the breathing rule.** Both name the STAR implant trial (Strollo and others, New England Journal of
  Medicine, 2014). No other name for the rule is used.
- **One count.** Eight limits in all. Two use typed numbers (B1 and R1); six use sample readings. The screen's result
  table shows all eight rows, including R4, the ultrasound limit kept for later.
- **One name and one line for each limit.** The page's limit list and the screen's result table use the same
  names and plain lines. "Tongue nerve workload": share of the night the stimulator pulses are switched on (55% or
  less, our example). "Dream sleep kept": dream (REM) sleep on a stimulated night, as a share of a night without
  stimulation (85% or more, our example). No body claims beside a limit that is only our example.
- **One sentence for the sample rows.** Both say the six sample limits "always pass, because they read fixed sample
  values", so no reader thinks a sample row reflects their device.
- **One name for the short column.** FIG. 1's D and the screen's chart both say "Stimulator on", as in "with the
  stimulator on". Never "device on".
- **Sample results look like samples.** The six sample rows are hatched, and their pills say "Sample: pass" or
  "Sample: not met". Only the two typed rows say "Pass" or "Not met".
- **One buyer.** The second example plan is the "several-teams plan", for several device teams. Never a clinic,
  hospital or sleep lab plan.
- **Plain words for the maker.** "Software prototype by NeuroForge OS" and "not tested", never "studio prototype".
  The screen keeps the exact words "Truth-in-Evidence Charter" because the fleet contract needs them, in one plain
  sentence.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
