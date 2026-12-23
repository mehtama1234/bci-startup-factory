# VagusPulse Bio: identity brief

VagusPulse Bio is a made-up working name for one of our untested ideas, by NeuroForge OS. It is a plan on paper.
Nothing is built, nothing has been tried in people or animals, and no regulator has allowed it for sale. This brief
sets how the idea looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides
that style.

## The one idea only this startup has

Listening before the next dose. A cuff on the vagus nerve in the neck sends a pulse, then reads the nerve's reply.
The implant sets the next dose from that reply, inside a window the doctor chooses. If there is no clear reply, no dose
is given on a guess. A separate heart check stops every pulse if the heart slows. An approved implant already pulses
this nerve for rheumatoid arthritis. Listening to the reply is the difference we would need to show.

## Real user

An adult with rheumatoid arthritis whose drugs have stopped working: stiff, painful hands, often tired, sometimes a
hoarse voice from the pulses. Second: the joint doctor (rheumatologist) who sets the dose window at a clinic visit.
Third: the surgeon in theatre, and the health plan or arthritis centre that would pay.

## Voice: careful, plain, gentle

- **Careful.** Every safety line is said as it is: where it came from, and where we do not know. No number without
  its label. "Not known yet" is said out loud.
- **Plain.** Words a tired patient can read in one go. Short sentences, one idea each. Medical words explained once.
- **Gentle.** No alarm and no sales talk. The page speaks the way a good clinic nurse would: calm, clear about what to
  do next, never chirpy.

Words we use: pulse, reply, dose window, paused, stopped, heart check, call your clinic, not known yet.
Words we avoid: breakthrough, cure, drug-free promise, smart, revolutionary, any claim of results.

## Mark: the pulse and its echo

A small hand-drawn mark, inline SVG in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- two loose parallel lines: the vagus nerve, a bundle of fibres;
- a short rounded band wrapped round them: the cuff;
- above the nerve, left of the cuff: a square step, the pulse going in;
- right of the cuff: a smaller wave with a dip and a rise, the nerve's reply coming back.

The wordmark sits beside it in the same SVG: "VagusPulse" in the house serif and "BIO" in the house mono, set with kit
tokens only in a small page-scoped style. The same SVG sits in the page's opening and at the top of the dosing screen
(the signature interaction).

## Story: the order of the argument

1. **Opening.** A neck implant that would pulse a nerve and set each dose from the nerve's reply. Where it stands,
   the example price, who would pay, and, in the same first screen, that an approved implant already exists and no
   advantage over it has been shown.
2. **When the drug stops working.** The patient's problem, in our words.
3. **The difference: listen first.** One implant like this is already approved. Ours would read the reply first.
4. **Pulse, then listen (signature drawing).** The cuff in rust, with the implant, heart check and tablet.
5. **From the neck operation to the first dose.** Three steps, and the seven parts in a fold.
6. **The dosing screen (signature interaction).** Pick what the nerve and heart do; see what the implant does next.
7. **When the heart slows or the reply is lost.** The first case open; the other eleven in one fold.
8. **Public records, and what nobody has tested.** The labelled facts and our unchecked numbers.
9. **Built for stiff hands, low vision and tired days.** The one place for the access promises (no second copy
   elsewhere), then the "After a stop" screen drawn open as FIG. 3, a designed screen and not a fold. The other
   patient screens sit in one fold.
10. **Theatre, clinic and buyer.** The staff screens, and what is left out on purpose.
11. **The first implant.** One cuff, one illness, adults only.
12. **Questions to settle before building.** Seven open choices.
13. **Side column.** The three labels, the regulator's route, six risks, eighteen months of plans, further reading.

## Signature drawing

FIG. 1, from the drawkit script `scripts/startups/vaguspulse-bio_drawing.py`: the vagus nerve in the neck with the cuff
round it, a lead to the small implant with its heart check, the clinician tablet, and a ghost box for the test in
people not yet run. The one rust part is the cuff, which sends the pulse and listens for the reply. Label: Teaching
picture.

## Signature interaction

"What the implant does with each reply." The reader picks one of four moments: a clear reply, a faint reply, no clear
reply, or a slow heart. A drawn panel shows the nerve's reply after the pulse, where the next dose would sit in the
doctor's window, and the heart rate against the 45 beats a minute line. Beside it, the words from the page's own
screen designs: what the implant does next, what the patient's Today screen says, and what the clinic list shows.
Each panel carries a short drawn label in the house mono ("reply", "dose window", "heart rate", "voice limit",
"45 a minute"), so the drawing reads without its caption. The labels are sized in a small page-scoped style from
kit tokens so they never drop under 14px as the drawing shrinks. When the next dose stays the same, the dashed line
sits just beside the solid one with a drawn "same" mark, so "this dose" and "the next" are both visible.
The dosing rule is our proposal, not decided. Ink only, no rust. Label: Teaching picture. No measured data.

## Folds, used sparingly

Folds hold long lists, not the argument. Fold titles say what is inside in words, without a repeated "N steps"
count. The patient's safety-stop screen and the access promises stay open.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link. "[clinic number]" stays a placeholder.
- Example prices are marked as example prices, not real or live prices.
