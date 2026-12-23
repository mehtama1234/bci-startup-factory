# NeuroTMS Clinic: identity brief

NeuroTMS Clinic is a software prototype by NeuroForge OS. It runs on a test server with example values. It has not
been tested with real users, clinics or patients, and no regulator has cleared or approved it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One plan, two rooms. A patient on a fast course of magnetic brain stimulation (TMS) in the clinic may also use a
weak-current device (tDCS) at home. Most checks look at one room. This one holds both rooms to their limits at once.
The plan says "ready" only when the clinic check and the home check both pass. One broken limit in either room, and
it says stop, with the reason and what the limit asks for. Nothing is measured: typed numbers are compared with fixed limits.

## Real user

The TMS technician or nurse who sets up the day's plans, between patients, with the prescribing doctor nearby. They
know the words "motor threshold" and "neuronavigation". They want one quick look before a plan starts. Second reader:
the doctor who signs off and must still make every treatment decision.

## Voice: brisk, careful, plain

- **Brisk.** Short lines a busy technician can read standing up. Lead with the verdict, then the reason, then what
  the limit asks for.
- **Careful.** Name the number, the limit and the unit: "2.8 mA, limit 2.5 mA". Say who has not checked a limit.
  "Ready" means inside these untested limits, never safe and never cleared.
- **Plain.** Everyday words. Explain each abbreviation once (TMS, tDCS, mA, mm, MRI, IFCN). No alarm on a stop, no
  praise on a ready.

Sentences of 25 words or fewer. Headings that say what the section shows and stand on their own.

Words we use: room, clinic room, home, limit, space left under the limit, ready, stop, typed, fixed sample value, not used,
saved record, fingerprint code, not reviewed, before checking.
"Room" only ever means the clinic room or the home room. Space under a limit is "space left", never "room left".
One word for one idea: every limit is a "limit", never a "ceiling" in a field hint.
Words we avoid: safe, cleared, validated, clinical-grade, smart, seamless, breakthrough, any claim of results, users
or customers.

## The pilot rule, the same words on page and screen

- **Sample plans only.** Both surfaces say: try it on a sample plan, not a current patient's plan. No patient data is
  used. Nobody changes any patient's care because of a result.
- **Stop steps.** Under a stop, each crossed limit says "What the limit asks for", never "Next step". A line says that
  during the pilot nobody acts on these; they are for comparing with the usual check.
- **No condition named.** Neither surface names a condition such as depression. Nothing backs one up, and no use has
  been tested.

## Verdict words and counts, the same on page and screen

- **Verdict.** "Ready", with "inside these untested limits" under it, or "Stop", with the number of limits crossed.
  Each room's pill and count says "ready" or "stop" too. Never "pass", "no limit crossed" or "safe".
- **Counts.** Three numbers typed, two room checks covering nine limits. The fourth number, current per sponge area,
  is worked out from the home current. Say this once on each surface.
- **Saved record.** "Fingerprint code" on both surfaces, never "receipt code".
- **Before checking.** The live bars and room pills say "Before checking: all under the limit" or "Before checking:
  1 over". Never "preview".
- **Sources.** The code names Rossi/IFCN guidance for the 120% TMS limit and the IEC 60601-1 standard for the 41 °C
  coil limit, with no year or section. The other seven limits name no source. Both surfaces say exactly this.
- **Medical device.** Never write "not a medical device". Write "no one has assessed whether it counts as a medical
  device".
- **The worry.** Written as a plain statement in our words, never in quotation marks, and labelled "our guess, not an
  interview".
- **Fast TMS courses.** That some clinics run SAINT-style fast courses is marked "our guess" and "source not checked
  here". It is never stated as fact.
- **Reasons for a stop.** Any medical risk in a stop reason (seizures, burns, shocks, flashes, sleep) carries "the
  builders' reason; no source named", "the builders' reason; source not checked here" or "our own rule" on both
  surfaces. Never plain fact.
- **One name per feature.** The home device turning its current down when a sponge lifts off is "automatic
  turn-down" on both surfaces. Never "ramp-down".
- **Ready, on the landing page.** The opening line says "ready, inside these untested limits, or stop, with the
  reason". The steps say "ready" only if both checks pass, "inside these untested limits", and
  a stop lists each broken limit with "what the limit asks for".
- **Pulses a day.** The screen's row reads "TMS pulses a day (1,800 x 10 sessions)", so it matches the fixed values
  the form names.
- **Charter line.** The screen footer keeps the words "Truth-in-Evidence Charter" and says in one sentence what it
  promises: no claimed result we have not measured, and each source named or said to be missing.

## Mark: one head, two tools

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a gentle arc: the top of a head, seen from the side;
- above its left shoulder, a figure-eight TMS coil: two slightly uneven loops touching in the middle, with a short
  handle;
- on its right shoulder, a small rounded rectangle lying on the arc: a tDCS sponge, with a thin wire curling away.

The wordmark sits beside it in the same SVG: "NeuroTMS" in the house display serif and "CLINIC" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A quick look at one stimulation plan, clinic and home together. Status line (not tested with real
   users or in a clinic) and pilot buttons.
2. **One patient, two kinds of stimulation, two places.** The clinic team's worry, in our words, not an interview,
   with no quotation marks.
3. **Both rooms must pass before the plan says ready.** FIG. 1, the drawing, and what is saved.
4. **Three numbers you type, two room checks covering nine limits.** The three moves, a counts row of the three
   typed limits only, and the other six limits in a fold with their sources.
5. **Space left under each limit, before you press check.** FIG. 2, a small hand-drawn ink gauge (tick for the limit,
   filled part for the number, "0.5 mA under the 2.5 mA limit", one bar hatched "not used"), then plain prose.
6. **The checks run; nobody has reviewed the limits.** Settled and open items, open ones drawn as gaps.
7. **One form today; device links and exports wait.** In and out, example prices marked not live.
8. **Side column.** Where it stands (including "tested with real users or in a clinic: not yet"), the three
   evidence labels, and three choices the builders still face.

## Signature drawing

FIG. 1, from `scripts/products/neurotms-clinic_drawing.py`: on a drafting slab, two small rooms sit side by side. The
clinic room holds a head block with a figure-eight coil above it. The home room holds a low box with a sponge pad on
top. A dashed line runs from each room to one gate. The one rust part is the gate: the verdict, which opens only when
both rooms pass. After it come the saved record and a ghost for live device data, which is not built. Label: Teaching
picture.

## Rhythm of the landing page

Not every section is a numbered list. Section 2 and the space-left section are plain prose. The settled items in
"The checks run" are prose too; only open questions keep the "?" gap rows.

## Signature interaction

"Two rooms." On the product screen, the clinic room and the home room each get a panel of gauges. Each typed number
has a short bar: a tick marks the limit, a filled part marks the number, and the words say the space left ("0.5 mA under
the 2.5 mA limit") or how far over it is. Current per sponge area uses the fixed 35 cm² sample sponge. The gauges
redraw as the technician types. A room that is not used (no neuronavigation, or no home device) is drawn hatched as
"not used", never as zero. A line above the rooms names the tightest limit. Each room's pill says "Before checking:
all under the limit" or "Before checking: 1 over". These use only limits already printed on the screen; the real verdict and saved record come only from the existing `/api/tms/verify` call. If a
number changes after a check, the result is marked out of date until it runs again. A note that a field still holds
its example value shows only if the technician has not edited that field. Ink only; the screen's one rust
mark is the "you are here" step. The landing page shows the same gauge as FIG. 2, hand-drawn in ink with no rust, so
page and screen share their one interaction.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA (US Food and Drug Administration) clearance, revenue, customers, users or measured results. Keep
  every "not tested" line.
