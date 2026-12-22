# SpikeLink OS: identity brief

SpikeLink OS is our untested idea for a brain implant that helps people with paralysis type.
Its one idea that is its own: in our design, every command would pass a set of safety checks that could stop the device.
Once stopped, it stays off until the research team restarts it in person, with a second person confirming.
Nothing here is built or tested in people. It is not cleared or approved by the US regulator (FDA).

## Who reads it

- Hospital research teams and surgeons, who want exact numbers and plain limits.
- Implant makers, who want to know what the checks add.
- Patients and carers, who need calm words when something stops.

## Voice: steady, exact, frank

- **Steady.** Calm words when the device stops. "You did nothing wrong." No alarm, no hype.
- **Exact.** Numbers with units and their source label: 1.8 °C stop point, 2.0 °C limit, check 3 of 8.
- **Frank.** Every gap is said out loud: "not known yet", "not tested", "not designed yet".

Sentences of 25 words or fewer. Abbreviations explained once on the page. Headings say this startup's point.

## Mark

A short hand-drawn line of brain spikes that ends in a typing cursor (an I-beam).
It reads as "from a firing brain cell to a typed letter", which is the whole job.
One ink colour (currentColor), drawn with round-capped strokes. No rust, no gradient, no letters in a circle.
The wordmark "SpikeLink OS" sits beside it inside the same inline SVG, with "OS" lighter.
The same SVG appears in the page hero and at the top of the framed bedside patient screen in the safety-stop rehearsal.
There it is held to the kit spacing token height by one page-scoped rule (.hk-slmark), since the kit has no piece for a startup mark.

## Story: the order of the page

1. What it is: a typing implant plan that would stop itself for some faults. None of it tested.
2. What stands between a thought and a typed word today (patient, surgeon, hospital).
3. One signal, from wire to word, with one place to stop it (the signature drawing).
4. Warm the implant until check 3 stops it (the signature interaction).
5. From one operation to typing by trying to move.
6. What others have shown in people, and what our wires have not.
7. Six ways this plan could fail, and the cheapest test for each.
8. Six gates before an implant like this could be sold in the US. The example money sits here, after the $65 million studies example.
9. A first build on the bench, for typing only.
10. Every screen, from the patient's bed to the sponsor's desk.
11. Six choices the owner has not made yet.
Side panel: three labels mark where each number comes from.
Above each grey fold in the second half, one specific line stays open, so the voice shows without clicking:
risk 6 (others may already have similar safety checks); step 2 (book animal studies early);
the screens rule (a person must be in the room after a safety stop); the first open choice (whole implant, or only the checks).
The reading-progress bar has 11 parts, one per section above. One skip link.

## Signature drawing

The house drawkit drawing (scripts/startups/spikelink-os_drawing.py): parts A to F follow one signal.
The one rust part is E, the safety checks, labelled "every command would pass here".
The caption stays in the conditional: "in our design, every command would pass the safety checks, which would stop the device for some faults".
The link out of the head (C) is drawn as a ghost, because it is not chosen yet. Evidence label: Teaching picture.

## Signature interaction

A safety-stop rehearsal on the page. The reader warms or cools the implant surface in 0.1 °C steps.
At 1.8 °C, check 3 stops the device, before the 2.0 °C limit. The patient and research team screens show our proposed words.
The patient screen is drawn as a small framed bedside screen (hk-plate): the mark at the top, one large status word (hk-answer), then one main line.
On: "Ready" and "Pick Start on the backup board." Paused: "Paused", then "Paused for safety. You did nothing wrong." as the main line, then the carer and backup board lines.
Once the device is off, the readout never climbs past the stop point: the page says the off device adds no more heat.
Cooling does not switch it back on. The reader then tries to restart it:
a night nurse is refused; the research team needs a second person to confirm, and the surface must be under the stop point.
It uses only numbers and words already on the page. Labelled Teaching picture. Check 3 has not been tested.

## Words we keep the same

- Headline in two short beats: "a typing implant plan for people with paralysis. It would stop itself for some faults, such as running too warm."
- One name for the papers: "14-document folder", defined in the hero as our list of the papers an FDA request to test in people needs.
- Two cost figures, each said with what it covers: $78 million and 72 months for the whole company; $65 million and 6.5 years for the studies alone.
- A DRG is named as "a Medicare payment group (a DRG, diagnosis-related group)". Prices carry "example price, not live".

## Rules kept

- House palette only: coffee, cream, ink, and one rust mark per page (the drawing's part E).
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet (owner decision pending). No customers, revenue or measured results claimed.
