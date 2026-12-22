# RetinaPulse Clinical: identity brief

RetinaPulse Clinical is our untested idea, and the name is a made-up working name. Nothing is built or tested.
This brief sets how the idea looks and sounds inside the shared Sense.Silicon house style. The page is
`docs/startups/retinapulse-clinical.html`; the plan is `PLAN.md` in this folder.

## The one idea only this startup has

The light is the power line. Camera glasses beam invisible light into the eye. That light carries the picture
and also powers a tiny chip under the retina, so no wire or battery goes into the eye.
Every choice below comes back to that path: lens, light, retina, chip.

## Mark

- **What it shows.** A side view of the back of the eye. Two cupped lines are the eye wall and the retina.
  A small filled square sits between them: the chip. Three dashed rays come in from a short upright stroke on the
  left, the glasses lens, and meet at the chip.
- **Why.** It is the light path the whole idea depends on. It is not an eye icon, a letter in a circle or clip-art.
- **How it is drawn.** Hand-drawn strokes with slight wobble, round line ends, one stroke weight.
  Single ink colour through `currentColor`. No rust, no raw hex, no gradient.
- **Wordmark.** "RetinaPulse" in bold, "Clinical" in regular weight, set in the page's own font, inside the same SVG.
- **Where.** The same inline SVG sits at the top of the landing page. No product screen exists yet.
  When one is built, it uses this exact SVG, unchanged.

## Voice: steady, spoken, exact

The real users are older people with little central vision, their carers, retina surgeons and low-vision therapists.

- **Steady.** Calm words that never alarm. Bad news is said once, plainly, with the next step.
- **Spoken.** Every line should work read aloud by the glasses. No line depends on seeing a colour or a layout.
- **Exact.** Name the button, the second, the number. Say "not known yet" where we do not know.

Write "reading setting", never "mode". Keep rules and record words out of the patient's journey.

## Story: the order of the page

The argument runs from what the patient loses, to the path the light takes, to what the patient would do with
their own hands, then to the evidence, and only then to what we would build first and why.

1. Hero: a chip under the retina, powered by light from glasses.
2. The middle of what you look at goes first (what patients lose, and who would use it). AMD takes the middle;
   retinitis pigmentosa usually takes the edges first and can later take the middle too.
3. Light carries the power, so no wire goes into the eye (the signature drawing).
4. Hold the square button: the signature interaction.
5. Three buttons and a voice, for people who cannot read a screen. The patient's first day and every day stays
   open as the visible story. The rest sits in folds grouped under the users: patient and carer, clinic staff,
   test monitor and hospital buyer, then what applies to all three.
6. A similar chip has been tried in people with dry AMD; ours has not (sources named, gaps listed). Give the paper's
   own counts: 32 of 38 checked at 12 months, 26 of those 32 improved. Say that no result is for retinitis pigmentosa.
7. Too much light can heat the retina, so our first build is safety software (first version).
8. A chip in the eye is a highest-risk device (approval route).
9. Seven choices we still have to make.

Side column: the closest real chip, example money, ways this could fail, the next 18 months.

## Evidence labels

- Drawings carry **Teaching picture**. Only the signature drawing is a picture.
- The example money list carries **Our calculation**, matching its own words "examples, not sales". It is never labelled as a picture.
- Our own estimates say plainly what they are: "our rough keyword count", "our rough guess". No precise-looking score on the page
  without saying what it counts. Waits name the task, for example "from ordering chip parts to receiving them".
- When we name another company's FDA label, say what it means, and say "not checked here" for anything we have not checked,
  such as which condition the label covers.

## Signature drawing

The drawkit stack in `scripts/startups/retinapulse-clinical_drawing.py`: glasses, retina, chip, eye wall, lifted apart.
The one rust part is the chip. Callouts say the light is the power and the chip runs on that light alone.
Evidence label: Teaching picture.

## Signature interaction

"Hold the square button" on the landing page. A real button the reader presses and holds, as a patient would on the
glasses frame. A short press switches between the reading setting and the large print setting. A hold of 1 second or
more steps the brightness once a second, inside a range a therapist locks. It follows the four-state brightness rule in
`PLAN.md` section 4 word for word, and shows the words the glasses would speak. Its pill says
"Working model, not built", matching its subhead, so it never reads as a static picture. Five steps are for the model only;
the real number of steps is not known yet. The 1-second times are our planning guesses.

## Palette

Coffee, cream and ink from the house tokens. One rust mark per page: the chip in the drawing. Nothing else is rust.
No blue, indigo, purple, neon or green.

## Never

No claim of FDA clearance or approval, revenue, customers, users or measured results. No invented source, person,
quote or contact route. Prices are examples only, marked "example price, not live".
