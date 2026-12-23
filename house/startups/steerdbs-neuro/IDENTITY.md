# SteerDBS Neuro: identity brief

SteerDBS Neuro is a made-up working name for one of our untested ideas, by NeuroForge OS. DBS means deep brain
stimulation. It is a plan on paper. Nothing is built, nothing has been tested in people, and the US regulator (FDA) has
not allowed it for sale. This brief sets how the idea looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this startup has

The safety line. Steerable leads are already sold by large makers, so steering alone is not ours. What we would add is a
line the clinic tablet draws in front of the nerve pathway, so a setting that reaches it cannot be sent, plus a separate
hardware cut-off behind it. Everything on the page follows from that: lean the pulses toward the target, and make the
unsafe setting impossible to send rather than merely discouraged.

## Real user

A movement disorder nurse or neurologist tuning a patient's settings in clinic, with the patient walking and talking in
front of them. Second: the patient with Parkinson's disease or tremor, and their carer, who read the same words at home.
Third: the surgeon who places the lead, and the hospital that buys it.

## Voice: careful, exact, kind

- **Careful.** Every claim carries its limit. Say who checked a fact and who did not. Never sound surer than the evidence.
- **Exact.** Quote the screen word for word. Name contacts, segments and settings the way the tablet would.
- **Kind.** Patients and carers read this page too. Short sentences, no fear words, and a clear "call now" rule.

Words we use: lead, segment, lean, safety line, last safe setting, Main and Backup, cut-off, not tested.
Words we avoid: sales talk, hype words from the banned list (`house/bci-banned-terms.txt`), and any claim of results or users.

## Mark: the leaning lead

A small hand-drawn mark, inline SVG in one ink colour (`currentColor`), no rust, no gradient:

- a slim rounded rod: the lead, with two contact bands;
- one small filled segment on its right side: the one segment switched on;
- three arcs leaning right from that segment: the steered pulses, the last one dashed as it fades;
- a dashed vertical line on the left: the safety line the pulses stay away from.

The wordmark sits beside it in the same SVG: "SteerDBS" in the house serif and "NEURO" in the house mono, set with kit
tokens in a small page-scoped style. The same SVG opens the page and heads the tuning screen section.

## Story: the order of the argument

1. **Opening.** A planned lead, chest unit and tablet that lean pulses toward the target and refuse any setting that
   crosses a safety line. Steering is not new; the safety line is our bet. Where it stands.
2. **Why tuning is hard.** Pulses that calm a tremor can also slur speech, and finding a safer setting by hand takes
   long visits. One plain line on time: we have no reliable figure for tuning today, and 15 minutes is a goal.
3. **The part we think is new (signature drawing).** One segment switched on, leaning away from the speech and muscle
   fibres, with the safety line drawn in.
4. **The tuning screen (signature interaction).** Lean the pulses and see the safety line refuse a setting.
5. **Surgery to home.** From the operating room to the remote at home, in three handoffs, all written as "would",
   because none of it exists yet.
6. **Evidence.** Two published studies on nearby questions, each with one plain line on what it does and does not
   support (neither tested steering or the safety line), and six things nobody has shown yet.
7. **Screens for each person.** Three rules stay in view. Every screen from leaflet to wallet card, with the failure
   words, sits behind one fold ("Every screen, with its exact words: open"), so a quick reader reaches the first build.
8. **The first build.** One lead, one illness, one target area.
9. **Choices not made.** Five choices to settle before anyone outside sees the design.
10. **The regulator.** The longest route to approval, because a brain implant is in the highest risk group.
11. **Side column.** An example price (example price, not live) and our calculated spend and time to first income
    (Our calculation, from our own cost guesses, not checked by anyone outside), six ways it could fail, 18 months of plans,
    two real companies for comparison, and links to the full plan and slide show.

## Signature drawing

FIG. 1, from `scripts/startups/steerdbs-neuro_drawing.py`: the planned lead in a slice of deep brain, with the target
area, the nerve pathway, the chest unit, the clinic tablet and a ghost box for the test in people not yet run. Redrawn to
add H, the safety line, as a dashed fence between the lead and the nerve pathway. The one rust part is the switched-on
segment facing the target. Label: Teaching picture.

## Signature interaction

"Lean the pulses." FIG. 2 is the tuning screen seen from above: the nerve pathway (hatched), the dashed safety line, the
lead with three segments, and the target area. The clinician picks a direction (toward target; up, toward the pathway; down, toward the pathway; all
ways). Up and down lean left, toward the safety line, so they are the ones that can be refused. A line under the
intro says "Try Up at High to see a refusal." so a first visitor sees the safety line work and a strength (low, medium, high). A circle shows the drawn reach. If it crosses the safety line it turns hatched,
the words "Cannot be sent" appear inside FIG. 2 beside the safety line, so the refusal reads at a glance, and the page
shows the exact blocked words from the failure screens: "This setting reaches the nerve pathway. It cannot
be sent. Pick another setting." The last safe setting keeps running. Otherwise it shows the send confirm already
designed for screen 4. The words always match the drawing: "part of the reach" when only part of the circle sits in
the target rings; "most" only where the drawing shows most. Page data only, no API, no numbers. Ink only, no rust. Label: Teaching picture.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture. Every number says what it rests on, such as
  "a rough computer estimate on a lead designed only on paper".
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Labels name drawings and figures, not numbers in running text. Made-up numbers in text say "made up for this example".
