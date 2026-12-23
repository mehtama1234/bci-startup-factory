# RapidEEG ICU: identity brief

RapidEEG ICU is a made-up working name for one of our untested ideas, by NeuroForge OS. It is a plan on paper. Nothing
is built, nothing has been tested in people, and no regulator has allowed it for sale. This brief sets how the idea
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this startup has

The hub asks; a doctor answers. A dry band, fitted by a nurse, records brainwaves. The bedside hub may flag a possible
seizure, but it never says "no seizure". Only a brain doctor far away can answer, in a signed note, and only for one
stretch of time. Everything on the page follows from that: a flag is a question, an answer covers one stretch, and a
missing stretch is shown as striped, never as a calm flat line.

## Real user

A bedside nurse in intensive care or the emergency room, on a night shift, gloved, with a patient in a coma who cannot
show a seizure. Second: the brain doctor (neurologist) reviewing from far away. Third: the hospital group that decides
what to buy.

## Voice: calm, literal, brief

- **Calm.** No alarm in the words, even about seizures. The page reads like a night handover.
- **Literal.** Quote the hub's words exactly, in quotation marks. Name example numbers as example numbers. Name every gap.
- **Brief.** One idea a sentence, headings that stand on their own, no sales talk.

Words we use: band, hub, flag, stretch, striped, signed note, "This is not a diagnosis", brain doctor on duty.
Words we avoid: breakthrough, real-time insight, seamless, revolutionary, "all clear", any claim of results.

## Mark: the flagged stretch

A small hand-drawn mark, drawn as inline SVG in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly uneven brainwave line, calm, then a short burst of sharp spikes: the possible seizure;
- a small outline flag on a stick above the burst: the hub's question;
- a thin bracket under part of the line: the doctor's answer, which covers one stretch only.

The wordmark sits beside it in the same SVG: "RapidEEG" in the house serif and "ICU" in the house mono, set with kit
tokens only. The same SVG is used in the page's opening and at the top of the "one flag through one night" screen.

## Story: the order of the argument

1. **Opening.** A band a nurse could fit at the bedside, so a remote brain doctor could check for seizures no one sees.
   Where it stands, and one plain line on the rival reported on sale: how this band would differ is not decided yet.
2. **The problem.** A night nurse's worry: seizures with no shaking, and no one to read brainwaves until morning.
3. **The idea (signature drawing).** The nurse fits, the hub asks, a brain doctor far away answers.
4. **The screen (signature interaction).** Follow one flag through one made-up night, from bed to doctor and back.
5. **Every screen in a night.** Nurse, doctor, handovers and buyer: draft designs, none built.
6. **When something goes wrong.** Eleven problem screens in the hub's own words, and its only three sounds.
7. **The evidence.** One rival reported on sale, one finished study, and only our own untried numbers.
8. **The first band.** Adults only, one hub, a fixed-rule flag, a doctor always decides.
9. **Ten choices not settled.**
10. **The regulator's route, eight ways it could fail, eighteen months of plans.**
11. **Side column.** The three labels and the notes behind the page.

## Signature drawing

FIG. 1, from the drawkit script `scripts/startups/rapideeg-icu_drawing.py`: an intensive care bed, the dry band lifted
above the patient's head, the bedside hub that asks, the remote doctor's screen that answers, and a ghost box for the
test in people not yet run. The one rust part is the band's dry sensor pods, the part a nurse fits without gel.
Label: Teaching picture.

## Signature interaction

"Follow one flag through one night." A drawn trace of one made-up half hour, 01:55 to 02:25. The reader picks a moment,
including each of the doctor's three possible answers. The trace is drawn only up to that moment. Beside it, the exact
words the hub would show, what the trace shows, the sound, and what the nurse does. A noisy stretch is striped. The "No
seizure in this stretch" answer draws a bracket over 02:05 to 02:20 only. The answer chips use the doctor's exact
words: "Seizure seen", "No seizure in this stretch", "Cannot tell". No chip, line or caption ever says a bare "no
seizure". The night stays consistent: the doctor is asked at 02:14, and when the link breaks at 02:16 the hub says
"Remote review paused". The doctor already has the flag; only the recording since 02:16 waits for the link. Every line comes from the screen designs
already on the page. Ink only, no rust. Label: Teaching picture. No measured data.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
