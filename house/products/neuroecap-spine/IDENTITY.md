# NeuroECAP Spine: identity brief

NeuroECAP Spine is a software prototype by NeuroForge OS. It runs on our own computers and saves results there. It has
not been tested with real users, devices or patients, and no regulator has cleared it. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The listening gap. A closed-loop spinal cord stimulator sends a pulse, then listens for the nerve's reply. That reply
is called an ECAP (evoked compound action potential). Right after the pulse, the sensor is swamped and cannot hear.
The check asks: is the sensor ready again within 150 microseconds, the limit we set? If it is late, the reply is
missed and the loop has nothing to steer by. Two more typed numbers ride along: time in the target range, and the
bladder calming delay. All limits are ours, written in code, not taken from a checked standard.

## Real user

A firmware or test engineer on a small team building a spinal cord or sacral nerve (bladder) stimulator. They have
just changed a setting. Before booking bench time, they want a quick written check of three numbers. Second: the
team's quality or regulatory reviewer, who reads the saved record and its fingerprint code.

## Voice: literal, careful, short

- **Literal.** Say exactly what the code does, and no more. Name the number, the unit and the limit. "Limit we set",
  never "safe limit". "Ready again after 110 microseconds", never "fast".
- **Careful.** Every outside fact carries "as we understand it (source not checked here)". A pass is not a safety
  claim. A fail is not an alarm. No praise, no fear, no sales talk.
- **Short.** One idea a sentence, 25 words or fewer. Headings say what the section shows, in the engineer's words.

Words we use: pulse, listening gap, ready again, the nerve's reply, limit we set, fixed sample, room to spare, over by,
not read, not checked, saved record, fingerprint code.
Words we avoid: safe, validated, clinical-grade, breakthrough, seamless, robust, any claim of results or customers.

## Mark: pulse, gap, reply

A small hand-drawn mark in one ink colour (`currentColor`), stroke only, no rust, no fill colour, no gradient:

- a flat baseline that jumps into one tall, narrow spike: the stimulator's pulse;
- a short bracket over a blank stretch of baseline: the listening gap, while the sensor recovers;
- a small dip and rise after the bracket: the nerve's reply, the thing the sensor must catch.

The wordmark sits beside it in the same SVG: "NeuroECAP" in the house display serif and "SPINE" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Is the sensor ready in time to hear the nerve's reply? FIG. 1: the listening gap.
2. **Counts.** Three numbers typed, eight limits, five fixed samples, real devices read: not yet.
3. **After each pulse, the sensor cannot hear for a moment.** The engineer's worry, in our words; the bladder
   background, each marked "source not checked here"; the gap: no engineer interviewed.
4. **Three numbers in, eight limits checked, one saved record.** The steps, and a fold for the words.
5. **Every limit here is one we picked.** The three limits as counts, the label, and the five fixed samples in a fold.
6. **Moving the gap on the product screen.** What the gap gauge shows, and what only the server decides.
7. **What runs today, and what is still unknown.** Built parts, then the gaps drawn as gaps.
8. **What the first screen holds, and what is left out.** In and out, and example prices marked not live.
9. **Side column.** Where it stands, the three labels, and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroecap-spine_drawing.py`: two upright trace cards on a drafting slab. The front card
shows one pulse, the listening gap after it, the dashed 150 microsecond limit, and the nerve's reply arriving after.
The back card shows the reply's size over time inside a dashed target band. A ghost box stands for a real device,
which is not read. The one rust part is the listening gap. Label: Teaching picture. Example numbers only.

## Signature interaction

"The gap gauge." On the product screen, the engineer types or slides the sensor recovery time. A small trace redraws
at once: the pulse, the listening gap stretching or shrinking, and the dashed 150 microsecond limit. The words beside it
say "40 microseconds to spare" or "50 microseconds over". Whenever the value is over 150, the drawn reply turns
dashed and faded as missed, so the picture and the words always agree. Two plain rulers do the same for time in range and the bladder
delay. This preview uses only the limits already printed on the screen. It is marked as a preview. The verdict and
saved record come only from the existing `/api/ecap/verify` call. If a number changes after a check, the result is
marked "numbers changed since this check" until the engineer runs it again. Ink only; the screen's one rust mark is
the main button, labelled "Run the check", never "safety check".

## Shared wording across page and screen

- The offer is "the three typed checks" on both the landing page and the screen's price card. Never "safety checks".
- Plan names are plain and by team size: "Small team: the three typed checks" (up to 10 people) and "Larger team:
  the three typed checks, plus planned extras" (up to 50). No generic tier names such as "Pro" or "Enterprise".
- One name for the limits, everywhere: "limit we set". Screen field hints say "Limit we set: 150 or less", the
  result table header is "Limit we set", and the verdict says "Passes the limits we set". Never "example limit".
  Each hint keeps its "Where does this limit come from?" link.
- The bladder delay is "the time from a sensed bladder squeeze to the device's calming pulse" on page and screen.
  Never say the pulse calms the bladder: the fail text is "The time from a sensed squeeze to the calming pulse is
  too long". The calming effect itself is not measured or checked here.
- The fingerprint code is for a later comparison: it shows a change only when compared with a copy kept elsewhere.
- The reply is always "the nerve's reply", from our word list, never "the nerve reply".
- Headings are literal: the screen step is "Read how much room is left", not an idiom.
- Limits: "Picked by us. Limits we chose and wrote in our code, not derived from data." No limit claims a source.
- Outside facts on the screen (the nerve's reply, the S3 nerve, charge balance harm, pulse overshoot from a lead
  moving nearer the nerve, a moved or broken wire) carry "as we understand it (source not checked here)".
- Pulse overshoot means "how far the pulse goes above its set level" on both page and screen.
- Fail text never states an outside cause as certain: a reading outside our limit "may mean" a cause. The bladder item says it assumes a stimulator that senses a squeeze, maybe not on sale.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
