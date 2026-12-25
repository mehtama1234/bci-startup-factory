# SonoFocus OS: identity brief

Written before the page was rebuilt; kept in step after review rounds 1, 2 and 3, and the later round 1 of the fresh review. The page (`docs/startups/sonofocus-os.html`) is built from this brief.
SonoFocus OS is our own untested idea and a made-up working name. Nothing here has been built or tested in people.

## What it actually does, in one line

A clinic headset would aim focused sound (ultrasound, too high to hear) through the skull to one deep brain spot.
Each skull bends the sound its own way, so the aim would be corrected for that one head. Two hard limits cap the dose.

## The one idea only this startup has

**The aim would be corrected for each skull.** Other systems either work inside a large magnet scanner or do not correct per
head. Everything on the page leads back to this: a skull map, a corrected aim, and two limits that stop the sound.

## Who it is for (the real user, which sets the voice)

- Nurses and clinicians in pain, tremor and TMS clinics, at the end of a long day, reading one screen at a time.
- Patients who have tried pills for years, may shake, may be low in mood, and are lying still with a headset on.

## Voice: steady, exact, kind

| Word | What it means on the page | Example |
|---|---|---|
| Steady | Calm words, no alarm, no hype, no exclamation. Short sentences that do not rush. | "Paused to keep you safe. A nurse is coming." |
| Exact | Name the number, the limit, the person who acts and what is not known. Anything not built takes "would". | "Sound would pause by itself at 95% of the warming limit. The exact limits are not known yet." |
| Kind | Speak to people who are ill and tired. Never blame. The patient is always in control. | "You did nothing wrong. A nurse will talk with you." |

Never use a stronger word than the page's own state rules: warming leads to "Paused", never "stops".
Rules: every heading says something true about this idea on its own. Sentences stay at 25 words or fewer.
Abbreviations are spelled out on first use (FDA, TMS, PMA), including in the opening block. We never claim approval, sales, users or results.

## The mark

**Idea: three lines of sound bend as they cross a band of bone, then meet at one dot.** It is the corrected aim, drawn
small. The two curved strokes are the skull. The dot is the deep brain spot.

- Single ink colour through `currentColor`. No rust, no raw colour values, no gradients, no letters in a circle.
- Wordmark: "Sono" upright, "Focus" in italic, then "OS" upright, in the house display serif, set as SVG text beside the mark.
  The drawn wordmark reads "SonoFocus OS", the same as the name and the aria-label.
- The same SVG is used in the page's opening block and in the mock nurse console on the same page.
- Beside the heading sits a larger ink-only crop of FIG. 1 (class `hk-sfcrop`): the hatched skull band, three corrected
  paths meeting at a filled dot, and one dotted uncorrected path ending at an open ring, wide of the spot. No rust, no text
  inside it; it is what makes the opening unlike the other idea pages. Page-scoped style, kit tokens only, smaller under 760px.
- The product screen at `apps/sonofocus-os/app.html` was outside this pass's edit list. To keep one mark everywhere,
  paste the SVG below into that screen's header unchanged.

```html
<svg class="hk-mark" width="204" height="44" viewBox="0 0 204 44" role="img" aria-label="SonoFocus OS"><title>SonoFocus OS</title><g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 17.5c6.2-4.1 12.4-5.6 18.6-5.5 6.1.1 12.2 1.8 18.3 5.7"/><path d="M4.2 22.6c6-3.7 12-5.1 17.9-5 6 .1 11.9 1.7 17.7 5.3"/><path d="M11.6 2.8l1.5 11.4 8.1 22.4"/><path d="M22.1 2.2l-.1 12.1.2 22.3"/><path d="M32.5 2.9l-1.6 11.5-7.9 22.2"/></g><circle cx="22.2" cy="39.2" r="2.6" fill="currentColor"/><text x="50" y="30">Sono<tspan font-style="italic">Focus</tspan> OS</text></svg>
```

A small page-scoped style gives the wordmark the display font with kit tokens only:
`.hk-mark{color:var(--ink);overflow:visible}` and `.hk-mark text{font:400 var(--t-lede) var(--font-display);fill:currentColor}`.

## Story: the order of the page

The page argues one thing: pills failed, the scanner room is out of reach, and a corrected aim plus hard limits might
bring the treatment to a clinic chair. The sections follow that argument.

1. Opening: what it would be, who it is for, what a clinic would get (headset, console on a cart, single-use gel pad,
   planning software; marked as our design proposal, with "Example price, not live: $85,000 a console plus $180 a session"),
   what "OS" means (operating system: the software that plans the aim and stops the sound), and where it stands
   (never tested, nothing built, not approved).
2. Pills have not helped, and the approved no-incision option, for tremor and some Parkinson's symptoms, needs a large magnet scanner.
   Exablate is always named with what it is approved for, so no reader thinks it is approved for pain or depression.
   Where Exablate is first named, one plain line says it destroys tissue; ours would not, and whether gentle sound helps is unknown.
   SonoFocus is never set up as a stand-in for Exablate.
3. The idea in one drawing: every skull bends sound its own way, so the aim would be corrected for each head.
4. One session, from a skull map to a short session in a clinic chair.
5. Try the safety rules: two hard limits, one stop button, and who may restart the sound.
6. One action per screen, for a nurse, a clinician and a patient who may shake. The stop rule is shown in full;
   only three folds follow (the exact words when something goes wrong, every screen person by person, not tested yet),
   so the section reads as a page, not a spec dump. The full notes do not hold the screen detail, so it stays here in one fold.
   The restart rules are numbered rows, one per cause: automatic stop, patient stop or let-go, nurse stop, second patient stop.
7. Three public records we lean on, and the gaps we cannot fill yet.
8. Seven choices to settle before any headset is built.
9. Three gates before any clinic could buy it, none started. Written as "The FDA has not approved or cleared it; nothing has
   been filed with any regulator", never "not allowed for sale", which could read as a refusal.
10. Side column: example money (marked "Example prices, not live"; the three numbers sit in a fold, since the price is now in the opening), the risks most likely to end it, plans for 18 months, real groups nearby, more to read.

## Signature drawing

The head drawn as lifted layers: scalp and headset, skull, brain. **The skull is the one rust part**, because the
bending happens there. Three solid paths are the corrected aim and would meet at the deep spot. One faint dotted path is the
same sound with no correction, and it lands wide of the spot. The gap (no tests in people) is a ghost box.
Label: Assumed. Callouts run A to G in reading order, top to bottom: A emitter, B scalp and gel pad, C skull, D console,
E deep spot, F no correction, G tests in people. Callout words use "would" for anything not built or tested.

## Signature interaction

**The live console, in miniature.** The reader picks how warm the tissue is (40%, 80% or 95% of the limit) and what
the patient does ("Holds", "Lets go", "Squeezes", "Squeezes again"). The page shows:

- the state word in large type: Sound on, Paused, Stopped or Session ended;
- the warming bar, which gets a thick outline at 80%, as the plan says, with one line saying the bubble limit would work the same way and is not shown;
- the exact nurse words and patient words already written in the plan;
- who may restart the sound.

At 95% the automatic stop wins over any squeeze: the sound has already paused by itself (state "Paused", never "stopped"), so restart needs a clinician.
"Squeezes again" still ends the session. The demo never shows a looser restart rule than the plan.

It uses only the rules and words the page already has. No new number, limit or claim. It is marked as our design
proposal, not built, and the exact limits are not known yet.

## Label key in the opening block

Written as plain sentences, not a template line: Labels: "Measured" means it comes from a public source.
"Assumed" means example numbers for planning, not real prices, sales or results. "Illustrative" means a drawing with no numbers.
