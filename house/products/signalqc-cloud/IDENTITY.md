# SignalQC Cloud: identity brief

SignalQC Cloud is a software prototype by NeuroForge OS. It runs on our own test server, which is not public. It has not
been tested with real users or labs, and no regulator has approved it. It must not be used for diagnosis or patient care.
This brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

One dead channel, found before the analysis, not after it. An EEG (brain-wave) recording has one channel per sensor. If a
sensor slips off, its line goes flat; if it is loose, the line can overload. SignalQC Cloud checks every channel on its
own, then holds the recording to one rule: at least 85% of channels must be clean. With eight channels, one bad channel
still passes (87.5%) and two do not (75%). Two more checks in the report are stand-ins with fixed numbers, and we say so.

## The two stand-in checks: one name each, everywhere

The landing page, the product screen and the PDF use the same two names and the same words:

- **Drift check.** Would ask whether a lab's recordings shift from one session to the next.
- **Biomarker check.** Would ask whether a brain-signal measure gives the same answer twice, and across sites.

Then one plain line, the same on both surfaces: "Neither is built yet. Both are stand-ins for checks we might add later:
drift for labs, and the biomarker check for a possible multi-site drug-trial version." Never claim what they are "not
about"; say what they stand in for.

Both run with fixed stand-in numbers, not the user's file. The overall verdict needs both to pass, and today they always
pass, so only the channel check decides. The screen shows them with a "Not run on your file" pill, never as zero. The PDF
prints both rows, marked "Simulated, not run on your file"; the screen warns about this next to "Download PDF report".
Never call the second one a "drug-trial check".

## One measure, one name

The size of a channel's signal is called **typical size** everywhere (landing, screen table header "Typical size (µV)").
One definition on both surfaces: "Typical size is how far the signal moves around its own average level. The code
measures it as the RMS (root mean square)." Never "typical swing" or a bare "RMS".

The hum check is described honestly: a channel of pure hum scores only about 0.5, so the 0.45 limit catches only very
strong hum, and milder hum passes.

## Real user

A postdoc, PhD student or research assistant in an EEG research lab. They record sessions, then spend hours on analysis.
They want to know, before that, which channels are bad and whether to re-seat a sensor or record again. They read on a
lab laptop between sessions. Second: the lab manager who keeps a record of each check.

## Voice: practical, exact, candid

- **Practical.** Bench words. Say what to do next: re-seat the sensor, add gel, check the ground lead, record again.
- **Exact.** Name the channel, the number and the limit every time: 0.05 µV, 5,000 µV, 85%, 6 of 8.
- **Candid.** Say what the tool does not do in the same breath as what it does. Stand-in checks are called stand-ins.

One idea a sentence, 25 words or fewer. Abbreviations explained once: EEG, QC (quality check), µV, Hz, EDF, CSV.

Words we use: channel, sensor, flat, overloaded, mains hum, usable, pass line, re-seat, fix list, stand-in, not run,
not tested, prototype.
Words we avoid: accurate, validated, clinical-grade, seamless, robust, any claim of results, users, labs or customers.

## Mark: the dead lead

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- three channel lines stacked like a recording viewer, each drawn by hand with slight wobble;
- the top and bottom lines keep moving; the middle line moves, then goes dead flat;
- a small square bracket at the right end catches the flat line: the check.

The wordmark sits beside it in the same SVG: "SignalQC" in the house display serif and "CLOUD" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Find the flat or overloaded channel before the analysis starts. One example result under the lede
   (the sample with problems: "6 of 8 usable: 75%, under 85%", labelled Teaching picture), and right beside it a small
   fix-list drawing, so the signature interaction is the first thing a reader sees. Status. The main button is
   "What a pilot could involve" (to the pilot note); "Explore the other ideas" is a secondary ghost button.
2. **A loose sensor can cost an afternoon of analysis.** The researcher's problem, in our words, marked as a guess.
3. **Upload a recording, and each channel is checked on its own.** Upload, flags, limits, the hum caveat.
4. **One bad channel in eight still passes; two do not.** The 85% pass line. FIG. 1 and the limits row.
5. **A fix list: which sensors to re-seat to clear the line.** The product screen's signature interaction, with FIG. 2.
6. **Two checks in the report do not read your file.** Known and not known, gaps drawn as gaps.
7. **Checks, reports and demo sign-in work today; payments wait.** In and out. Prices lead with the tag "Example price,
   not live", never with "Our calculation" (they are figures we set, not worked out). Then the pilot note (`#pilot`):
   no pilot on offer, no contact address yet.
8. **Side column.** Where it stands, the three labels, four open choices.

## Signature drawing

Small fix list, from the same script (`fix_list_small()`): the opening's drawing. The FIG. 2 bar and eight tiles, two
callouts only (usable now, 85% pass line), no FIG number. Ink only. Label: Teaching picture.

FIG. 1, from `scripts/products/signalqc-cloud_drawing.py`: a drafting slab. A recording file feeds a tray of eight
channel bars, like the eight-channel sample. One bar is flat: the one rust part, in a dashed halo. One bar is far too tall:
overloaded. A dashed rail marks the pass line. The verdict reads 6 of 8 usable: 75%, under 85%. The two simulated checks
are a ghost box, labelled "Drift and biomarker checks". Then the report, and the trained reviewer you still need. Label: Teaching picture.

FIG. 2, from the same script (`fix_list()`): a face-on still of the screen's fix list, drawn from the sample with
problems. A bar filled to 75% (6 of 8), a hatched stretch on to 87.5% because C3 is marked, and the 85% pass line as a
heavy ink rule. Below, eight tiles: C3 flat, with a dashed edge (marked to fix); O1 overloaded, hatched (not marked).
Ink only: the landing page's one rust mark stays on FIG. 1, so the pass line is not rust on the landing. (On the screen
itself the pass line is the one rust mark.) Label: Teaching picture.

## Signature interaction

"The fix list." After a check, the product screen draws every channel as a tile on a bar, with the 85% pass line marked
in rust (the screen's one rust mark). Flagged channels are buttons: tap one to mark it as a sensor you would re-seat.
The bar, the count and one plain sentence update at once: "If you fix C3, 7 of 8 would be usable: 87.5%. That clears the
85% line. Next, re-seat the marked sensors, record again, then run the check again in step 2." The screen also says the
fewest channels you would need to fix. Channels with no data are drawn as hatched
gaps and cannot be marked. It is labelled a preview worked out in the browser. Only the existing
`/api/qc/upload-recording` call gives a real result, so the user records and checks again. The panel's hint says the
same bench step: re-seat the marked sensors, record again, then run the check again in step 2.

The screen opens with the sample with problems already chosen, listed first, so a first-time user who presses "Run the
check" meets the fix list straight away. The clean sample is still offered, with a note that it passes and leaves the
fix list nothing to mark.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live". Screen tiers: "Lab" and "Multi-site (planned)". Never name a
  tier after clinical use ("Clinical trial" stays only in the server's own plan list, which this brief does not change).
- The screen's opening pill reads "Early prototype · not approved for medical use", never "not a medical device" (a
  legal classification nobody has made).
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
- "Not run" is never shown as zero. A check that was skipped is never shown as run: the screen's mains hum count reads
  "Run" only when every listed channel takes enough readings per second (more than 100 for 50 Hz, more than 120 for
  60 Hz); otherwise "Part run" or "Not run", with the reason.
- The screen's limits panel is titled "How the check decides: what each flag means" (it lists six items, so no count).
