# NeuroDecoder Cloud: identity brief

NeuroDecoder Cloud is a software prototype by NeuroForge OS. Its builders have run it only on its own example logs. It
has not been tested with real users, and no regulator has reviewed it. It is not for use with patients. This brief sets
how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that
style.

## The one idea only this product has

The slow end of the log. A decoder is software that turns brain signals into cursor moves or words. Its delay is not
judged by the average trial. It is judged by the slow end: sort the trials by delay, and read the trial that 95 in 100
stay under. In a 20-trial log that is the 19th trial. That one trial is held against a draft limit of 40 ms
(thousandths of a second). Hit rate (85% or more) and word errors (20% or fewer) sit beside it. Miss any one and the
verdict is a hold. The limits are the team's own choice. No research team or clinician has reviewed them.

## Real user

A research engineer on a team building a BCI (brain-computer interface) decoder, in a lab or a small company, before any
study in people. They already log every trial: a delay, a hit or a miss, the words decoded wrong. They want a quick,
honest yes or no from that log, and a file for the team's records. Second: the lead who reads the report and asks which
trials drove the verdict.

## Voice: precise, candid, dry

- **Precise.** Units every time. Say which trial, which number and which limit. "The 19th of 20 trials, 21.1 ms,
  limit 40 ms." Never "fast enough".
- **Candid.** Say what is a stand-in, what is simulated and what nobody has checked. Every gap stays in plain sight.
- **Dry.** No praise, no hype, no alarm. A pass is not a sign-off. A hold is not a failure of the team. Sentences of
  25 words or fewer; headings that say what the section shows.

Words we use: trial, log, slow end, 19th of 20, draft limit, pass, hold, stand-in, simulated, fingerprint, not run.

One verdict, two words. The verdict is always "Pass" or "Hold": in the screen's counter, its result banner ("Pass: meets
our draft limits", "Hold: misses at least one draft limit") and its history rows. Never "Not yet" or "Missed". The
screen's opening heading carries the one idea: "Read your decoder's trial log down to its slow end, then get pass or hold".
No timing claims ("about one second"): nobody has measured them.
Words we avoid: accurate, validated, clinical-grade, real-time AI, seamless, robust, any claim of results or customers.

One term, one maker. The limits are always "draft limits", on the landing page, the ruler, the preview rows and the
verdict; never "prototype limits". The delay is always "slow-end delay"; never "slow-case latency". The maker is always
"NeuroForge OS"; never "the studio". (The server's own PDF text still says "prototype limits"; the screen cannot change it.)

The one caveat a buyer must read: today only the log's three numbers are about the decoder. The four simulated checks
can still turn a pass into a hold. On the landing page it sits in the opening, right under the Status line, before the
steps.

One idea, one wording. The landing page's main heading, its `<title>`, the screen's heading and this brief all say "down
to its slow end". Never "down to its slowest trials": the slowest trial does not decide.

No verdict before the server. Until a check has run, the screen says the example log "meets the three draft limits",
never "it passes". Only the server says Pass or Hold, and the simulated checks can still turn it into a hold.

Name what was counted. The preview row says "Average word errors, all 20 trials", so its 11% is not mistaken for the
11.6% of the one trial the ruler names.

## Mark: the slow end

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- seven short upright strokes that rise from left to right: trial delays, sorted;
- a hand-drawn dashed line across the top: the draft limit;
- a small caret under the sixth stroke: the 95-in-100 cut, the one trial the check reads;
- the last stroke is a touch taller and stands alone past the caret: the slowest trial, which does not decide the verdict.

Type: the landing page loads Source Serif 4 from `house-kit/fonts.css`. The product screen names the same stacks but
cannot load the font: it is served alone, may not link files, and its server's content policy blocks embedded fonts.
There it falls back to Georgia. Serving the font file from the product server is an open owner decision.

The wordmark sits beside it in the same SVG: "NeuroDecoder" in the house display serif and "CLOUD" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Read a decoder's trial log down to its slow end, and get pass or hold. Status, then the one caveat.
   FIG. 1: the slow end of 20 trials. The opening's one main button is "See the slow-end ruler" and goes to FIG. 2, so
   the opening ends on this product. The Explore page is a plain text link, and a quiet outline button in the side
   column.
2. **Counts.** The three draft limits, each marked as the team's choice, and where those numbers came from.
3. **A lab's log, and the write-up nobody has time for.** The engineer's worry, our guess, not an interview.
4. **Paste a log, run it, read pass or hold.** Three steps, and the plain rule for pass or hold.
5. **Why one slow trial sets the delay.** The 19th of 20, why 20 trials are too few, and FIG. 2: the screen's real
   slow-end ruler and preview rows for the builders' example log, so a buyer sees working software exists.
6. **Your file's arithmetic, stand-ins and a simulator.** What is real arithmetic, what is filled in, what nobody knows.
7. **Built today, and left for later.** In and out, and example prices marked not live.
8. **Side column.** Where it stands, how the numbers on the page are marked, and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurodecoder-cloud_drawing.py`: twenty thin upright bars on a drafting slab, one per
trial, sorted by delay. Bar heights follow the example log's delays. A dashed line stands at the 40 ms draft limit. The
one rust part is the 19th bar: the slow-end trial the check reads (21.1 ms). The 20th bar, the slowest trial (26.1 ms),
is clearly taller, as in the mark, and does not decide. A stack of log sheets feeds the row, four small
simulated-check blocks sit at the end, and a ghost box stands for a study in people, which is not done. Label: Teaching
picture.

## FIG. 2: the real screen

The landing page shows the ruler exactly as the screen's own drawing code draws it for the example log (pick at the
19th trial), its line of words, and its three preview rows. Ink only, styled with kit tokens in the page's small style
block. Captioned as the builders' example log, a preview, not the verdict. Label: Teaching picture.

## The example log

The screen's passing example has 20 trials, TR-01 to TR-20. Delays run from 14.5 ms to 21.1 ms, except TR-20 at
26.1 ms. So the 19th of 20 is 21.1 ms and the slowest is 26.1 ms, 5 ms slower. FIG. 1 is drawn from this same log.
"Go to the slowest trial" then shows in plain words why the slowest trial does not set the verdict.

## Signature interaction

"The slow-end ruler." On the product screen, the trial log in the box is drawn at once as bars sorted by delay, with
the 40 ms draft line and the 95-in-100 cut marked. The engineer drags a slider (or uses the arrow keys) to walk from
the fastest trial to the slowest. A line of words names each trial: its ID, delay, hit or miss and word errors, and how
many trials are as fast or faster. Two buttons jump to the slow-end trial and the slowest trial. Beside it, three rows
preview the delay, hit rate and word errors against the draft limits, as the text changes.

The preview uses the same rule the server states and the three limits already on the screen. It is marked "preview,
not the verdict". The verdict and the saved record come only from the existing `/api/decoder/upload-eval` call. If the
log changes after a check, the ruler says "log changed since this check" until the engineer runs it again. A missing
delay column is drawn as a hatched gap with words, never as a row of zeros. Bars over the 40 ms line are hatched, and
the legend says so: "over the 40 ms line (hatched)", with a hatched key square. Ink only; the screen's one rust mark is the
"you are here" step.

## Truth-in-Evidence Charter

The screen names it and says what it is: our own house rule, not an outside standard. It asks two things: say only what
we can back up, and mark every number as from your file, a stand-in, the simulator or a draft limit, showing every gap.
The words "Truth-in-Evidence Charter" must stay visible on the screen.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "Example price, not live" alone, never with an evidence label beside them.
- Say what exists today: a working screen that only the builders have run. The demo is not public yet.
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
