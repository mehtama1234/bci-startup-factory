# BarrierSonix BBB: identity brief

BarrierSonix BBB is a working name for one of our untested ideas, by NeuroForge OS. It is a plan on paper. Nothing is
built, nothing has been tested in people, and no regulator has allowed it for sale. This brief sets how the idea looks
and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style. It is written
before the page, and the page follows it.

## The one idea only this startup has

Listening. Others have already opened the brain's blood barrier with sound and tiny bubbles. The hard part is the
narrow zone between too little sound and too much. Our idea is a small listener in the middle of the cap. It would
hear the bubbles ring, and software would turn the sound down before they burst. Everything on the page follows from that: the
sound goes down, the echo would come back up, and the machine is meant to back off by itself so no person has to race it.

## Real user

A drip nurse in an outpatient cancer clinic, with a patient in the chair and a stop ball in that patient's hand.
Second: the cancer doctor who signs the plan away from the chair. Third: the patient, often frightened, sometimes
with memory problems or a weak hand. Fourth: the cancer center and the drug maker that would pay.

## Voice: careful, plain, candid

- **Careful.** Safety first in every line. Say what stops the sound before saying what the sound does.
- **Plain.** Words a patient's carer would use. Explain every short form once: BBB, FDA, CPT.
- **Candid.** Say "not known yet" and "never measured" out loud, next to the number it belongs to.

Words we use: sound, bubbles, echo, listener, the line, turn down, stop ball, drug window, not known yet.
Words we avoid: breakthrough, game-changing, seamless, any claim of results, any word that hides a gap.

## Mark: the echo from a bubble

A small hand-drawn mark, drawn as inline SVG in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a gentle curved line along the top: the cap on the scalp, with a small block on it, the listener;
- three short arcs that narrow as they go down: the sound pulses, focusing;
- a blood vessel drawn as two wavering lines, with a break in the top wall: the barrier, opened for a while;
- one small open circle inside the vessel, under the break: a bubble;
- a dotted curve from the bubble back up to the listener: the echo.

The wordmark sits beside it in the same SVG: "BarrierSonix" in the house serif and "BBB" in the house mono, set with
kit tokens only. The full mark and wordmark appear once, in the page's opening. The echo screen section shows the
small mark glyph alone, with no wordmark, set inside its kicker, so that section opens with one clear header.

## Story: the order of the argument

1. **Opening.** A cap that listens to the bubbles while sound opens the barrier, so a cancer drug could reach a tumor.
   The mark, headline and lede carry the first screen. The memo button and the slide-show link share one line. One
   plain line then says where it stands today (a paper plan and screen designs; no customers, sales or partners) and
   the first step (months 0 to 3: write down the safe sound limits, talk to cancer doctors and drug makers). The
   "not a neutral judge" disclosure sits in the side column, under the three labels.
2. **Why a good cancer drug can miss a brain tumor.** The patient's problem, in our words, not a quote.
3. **Others have opened the barrier; our cap has opened nothing yet.** Real records first, then our gaps. Each
   trial registry number sits beside the study it belongs to, and each real record is marked Public record.
   Every outside claim, here and in the nearby-tests list, ends with Public record and gives its source in one form:
   authors, journal, year, or the trial registry number.
4. **The one part we would build first (signature drawing).** Sound down, echo up, the listener in rust.
5. **One visit, from drip to drug.** Bubbles, sound, listening.
6. **Drive the echo (signature interaction).** Step through one made-up visit on the nurse's screen.
7. **Five people, one visit, a stop always in reach.** The planned screens and the words on them.
8. **The first cap.** One illness, one partner drug.
9. **Six choices still open.** From a skull implant to who answers the phone at night.
10. **The road to the US regulator (FDA).** Steps, evidence, nearby tests, who would pay.
11. **Seven ways it could fail.** With the cheapest first test for each.
12. **Eighteen months of plans.** Not promises.
13. **Side column.** The three labels (with a note that goals and proposals are marked as ours in the text, and our
    disclosure), example money, two real companies. The money panel shows one line without opening anything: the
    example price, not live, and that no US billing code covers barrier opening yet.

## Signature drawing

FIG. 1, kept from the drawkit script `scripts/startups/barriersonix-bbb_drawing.py`: the cap over scalp, skull and
brain, lifted apart, with the console, the bubble kit and a ghost box for the test in people not yet run. The sound
paths go down to the tumor spot; the echo path comes back up the middle. The one rust part is the echo listener.
Label: Teaching picture.

## Signature interaction

"Drive the echo." A drawn gauge of the echo, from silent to past the line, with the marked safe band in the middle
and three small circles that fill each time the echo comes near the line. The nurse steps through seven moments of
one made-up visit: before the bubbles, sound running, echo near the line with the sound turned down, the pointer back
in the middle of the safe band, no echo heard, near the line a second time with the sound turned down again, and
near the line a third time. Every near-line event is shown, so the circles fill one, two, three and never skip. The fourth moment is there so the
back-off the heading describes can be seen on the gauge. The heading itself says "see how the machine is meant to
back off by itself", not "watch it back off". Machine actions are worded as design hopes ("would turn",
"is meant to", "would hear"), never as fact. This holds for every unbuilt part, the listener included, in the
interaction and in the FIG. 1 intro.

The gauge is hand-set, not a bare widget: small mono labels sit on the drawing itself ("silent", "safe band", "the
line", "past the line", and "near the line" over the three circles). The strip past the line is hatched, so the
danger zone shows on the drawing and not only in the screen-reader text. On a phone the labels grow so they never drop under label size.
Status is a word and a shape, never colour alone. The shape is drawn as a small ink glyph beside the word, in the
status row, at the top right of the gauge and in the status list: Ready (circle), Running (triangle), Turned down
(down arrow), Paused (two bars), Stopped (square). The shape name is also kept in words for screen readers. For each moment the page shows the status word and shape, what the echo means, the nurse's console words, the
patient tablet words and what happens next. All words come from the screen designs already on the page. Ink only, no
rust. Label: Teaching picture. No measured data.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
