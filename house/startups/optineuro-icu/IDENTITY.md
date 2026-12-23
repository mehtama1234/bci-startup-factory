# OptiNeuro ICU: identity brief

OptiNeuro ICU is a made-up working name for one of our untested ideas, by NeuroForge OS. It is a plan on paper. Nothing
is built, nothing has been tested in people, and no regulator has allowed it for sale. This brief sets how the idea
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this startup has

Timing. The cap sends weak pulses of light and times each one coming back. Light that comes back late has more likely
travelled deeper, past scalp and skull, to the brain surface. Everything on the page follows from that one idea: early
light is mostly the scalp's news, late light is more likely the brain's news, and a reading the system cannot trust is shown as a gap,
never a guess.

## Real user

A bedside nurse in a neuro intensive care unit, often on a night shift, gloved, with many alarms and little time.
Second: the neuro intensive care doctor on rounds. Third: the hospital group that decides what to buy.

## Voice: steady, exact, brief

- **Steady.** No alarm in the words, even about alarms. The page reads like a good handover: what is true, what is not.
- **Exact.** Say what the screen says, word for word. Name stand-in numbers as stand-in numbers. Name every gap.
- **Brief.** One idea a sentence, short headings that stand on their own, no sales talk.

Words we use: light, late light, cap, starting level, striped gap, "No reading", stay, check the patient.
Words we avoid: breakthrough, real-time insight, seamless, revolutionary, any claim of results.

## Mark: the late-light path

A small hand-drawn mark, drawn as inline SVG in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a gently curved line: the scalp surface;
- two small dots on it: the light source and the light detector;
- a short dashed arc between them: early light, mostly turning back in the scalp;
- a deep solid arc between them: late light, dipping to a wavy line below, the folded brain surface.

The wordmark sits beside it in the same SVG: "OptiNeuro" in the house serif and "ICU" in the house mono, set with kit
tokens only. The same SVG is used in the page's opening and at the top of the Watching screen.

## Story: the order of the argument

1. **Opening.** Timed light through a soft cap, to watch brain oxygen at the bedside without surgery. Where it stands,
   what a hospital would buy (one bedside monitor, plus a single-use cap for each stay), how it differs from the light
   monitors our notes say exist (cerebral oximeters; no single device named or checked), and the next step (a hospital interview on what proof a buying
   committee would need). The caveats sit in one set-apart status list after the button, not as loose paragraphs.
2. **The problem.** Our notes say brain oxygen can fall with no outward sign, and today's ways to look need a drill or
   a move. The heading carries the hedge, because the section says none of it is checked. A small unnumbered ink
   drawing (from `--quiet` in the drawkit script) shows a still patient and a steady bedside pulse, while inside the
   head a line drifts down; a dashed "Not checked yet" label sits on it. The note "from our notes, in our words, not
   quotes" comes before the statements, which are plain, never in a nurse's first-person voice.
3. **The idea (signature drawing).** Late light may be the brain's light: the layers lifted apart, one rust part.
4. **The bedside job.** Fit, time, watch: one cap for one stay. Written with "would": nothing is built.
5. **The screen (signature interaction).** Step through one stay on the Watching screen. It never shows a guess.
6. **The evidence.** Three real records nearby, and only computer models of our own.
7. **The screens for each person.** Nurse, doctor, family and buyer: draft designs, none built. Few folds, no
   repeats: the nurse's first screens and their buttons share one fold; FIG. 3 carries the first 30 minutes; shifts,
   alerts, scans and end of stay share one fold. A drawn piece, not a list, carries each idea where it can. The nurse's eight screens are a small ink strip of
   thumbnails (`hk-steps`, one drawn screen each, the main button under the name, Watching marked as the screen where
   the stay is spent), and the four Watching add-ons (Shift check, Skin check, Bedside alert, Follow-up note) branch
   off it in a second row drawn with dashed edges.
8. **When something goes wrong.** The exact words on the screen, and the safe fallback. The fifteen problems are set
   as the screen's own banner strips (`hk-bar`) inside one drawn screen frame (`hk-plate`), each under a small
   numbered kicker naming the problem, so "say what the screen says, word for word" shows on the page. Power loss
   is marked as a design proposal.
9. **The first cap.** Adults only, trends only.
10. **Still open.** Eight choices not settled.
11. **Side column.** The regulator's two routes, six ways it could fail, eighteen months of plans, and the notes.

## Signature drawing

FIG. 1, kept from the drawkit script `scripts/startups/optineuro-icu_drawing.py`: a light cap over scalp, skull and
brain, lifted apart, with the bedside monitor and a ghost box for the test in people not yet run. The one rust part is
the patch of brain surface that late light may reach. Words about depth stay hedged: early light mostly turns back in
the scalp, late light may reach the brain. Neither is certain. Label: Teaching picture.

## Signature interaction

"Step through one stay." A drawn trend of one made-up six-hour stay, both sides of the head, set inside a drawn
Watching screen frame (`hk-plate`): the banner strip on top (`hk-bar`), the light and alerts line under it, the two
lines, and one large main button at the bottom left (`hk-btn`), as in FIG. 3. The nurse picks a moment in the stay.
The trend is drawn only up to that moment, because the screen knows only the past. The frame shows the exact words the
screen would show at that moment. The moments come from the screen designs already on the page: setting the starting level, watching, a striped
gap, the cap lifted, patient is back, and a drop alert. Each chip names its moment ("2:40 · striped gap", "3:40 · cap lifted"), so the
stay reads as a story before any click. Hours 0 to 6 h are labelled under the trend, and each striped box carries the
words "No reading". The shaded band for the starting level sits inside the drawn past too, so at 0:12 it reaches
only to 0:12, not to 0:30. The "No reading" words also sit inside the drawn past, with the lines, and show only once the time line has passed
the whole label: nothing is ever drawn in time that has not happened yet. Ink only, no rust. Label: Teaching picture. No measured data.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
