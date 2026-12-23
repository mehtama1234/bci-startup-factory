# Neurosurgical Sim: identity brief

Neurosurgical Sim is a software prototype by NeuroForge OS. It runs on our own computers and saves results there. It has
not been tested with real users, robots, cadaver labs or patients, and no regulator has cleared or approved it. This
brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

The bar rests on ten posts. A robot implant plan goes to the next cadaver session only if all ten limits hold: five
for robot accuracy, five for cadaver practice. One crossed limit and the verdict is a hold. Today only five of the ten
posts carry numbers the team types. The other five limits rest on six fixed example values that always pass
(removal counts both time and wire breaks), so they are drawn as stand-ins, never as solid posts. Despite the name, nothing is simulated: numbers are compared with limits.

## Real user

The research lead on a team that uses a surgical robot to place hair-thin brain implant threads. They are between
bench tests and a formal cadaver lab. A cadaver session is scarce and costly, so they want a written go-or-hold check
first. Second reader: the surgeon or engineer who reads the printed record at the planning meeting.

## Voice: exact, steady, candid

- **Exact.** Name the limit, the number and the unit, every time: "0.42 mm, limit 0.25 mm or more". Explain each
  abbreviation once (MRI, mm, ms, FDA).
- **Steady.** Theatre calm. No alarm on a hold, no praise on a go. "Ready" only ever means ready for the next
  practice session by these untested limits, never ready for patients.
- **Candid.** Say what is a stand-in, what is not built and who has not reviewed it. Gaps are drawn as gaps.

Sentences of 25 words or fewer. Headings that say what the section shows and stand on their own.

Words we use: limit, room to the limit, go, hold, typed, fixed example value, stand-in, practice session, record,
check code, not connected, not reviewed.
Words we avoid: safe, safety limits, validated, simulated outcome, clinical-grade, breakthrough, seamless, rehearsal
(as a word the reader sees), any claim of results, users or customers. Limits are called working limits, never
safety limits.

## Same words on the landing page and the screen

Both read as one company. Check each line against this list when either page changes.

- The check is the "go-or-hold check". The verdict is "go" or "hold". The screen's form is titled "Check your plan:
  go or hold".
- The count: ten limits, five fed by your numbers, five resting on six fixed example values. Removal counts both
  time and wire breaks, so five limits need six values.
- The room words, quoted exactly: "0.17 mm of room above the 0.25 mm limit".
- The check code is a SHA-256 fingerprint of the saved numbers and result. It is shown in the result and on the
  printout, next to the record number. Checking a code against a record is not built yet; say so on both pages.
- Prices: $1,199 or $3,999 a month, each marked "example price, not live". The real price is not set yet.
- The verdict line, quoted exactly from the screen's filled-in example: "Go for the next practice session: all 5 example
  numbers are within the working limits. This is not a safety approval." The landing page shows it under the counts row.
- The main action on the landing page is "Check your plan: go or hold". The screen runs only on our own computers today,
  so the button goes to the landing page's picture of the screen, and a line beside it says so.
- The limit names match on both pages. The brain-surface limit is "Tissue dent", never "Tissue dent depth".
- The counts lead with the ten-posts idea, in this order: "Limits in all 10", "Numbers you type 5", "Stand-ins 5",
  then "Tested with real users: Not yet". The screen adds "Checks in this browser" and shows its counts below the form.
- The company speaks as "we" and "our": "The limits are our working guesses." Never "the studio". The screen's footer
  closes with a plain line from NeuroForge OS and names the Truth-in-Evidence Charter as where these rules are written.
- Where it stands, said only as far as is known: "Prototype · not cleared by any regulator · not for use on patients".
  Never "not a medical device": nobody has made that call, and a planning check for brain surgery could be one.
- Claims about how teams work that we have not sourced are marked as our own understanding, "source not checked here".
- Plan names on the screen: "Team plan" and "Larger team plan". Never "Hospital plan": the landing page says it is not
  for hospitals doing routine brain surgery today.

## Mark: the thread above the vessel

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a gently curved line: the brain surface;
- a small wavy line just under it, to one side: a surface blood vessel;
- a short upright needle coming down toward the surface, with a thin thread trailing from its top;
- a tiny bracket between the needle tip and the vessel: the gap the check measures.

The wordmark sits beside it in the same SVG: "Neurosurgical" in the house display serif and "SIM" in the house mono
(one text line, so the gap holds whatever font is served), set with kit tokens only. The drawing is scaled up 1.75
times against the wordmark, so it stands about three text lines tall and the vessel, needle and gap bracket read
apart. The same SVG is used in the landing page's opening (320 px wide) and in the product screen's app bar (256 px).

## Story: the order of the argument

1. **Opening.** A go-or-hold check on a robot implant plan, before the next cadaver session. The lede names what the
   team takes away: "a printable go-or-hold record". Main action "Check your plan: go or hold". Counts row led by the
   ten posts, then FIG. 2: the screen's verdict line, word for word (Teaching picture).
2. **A wasted cadaver session is the cost.** The research lead's worry, in our words, not a quote: a written
   go-or-hold check that the plan meets our working limits.
3. **Ten posts hold up one verdict.** FIG. 1, the drawing: the bar on ten posts, five of them stand-ins.
4. **Type five numbers, read go or hold, keep the record.** The three moves, and the ten limits in a fold.
5. **Room to the limit, row by row.** The product screen's margin rulers: what moves, and what the server decides.
   FIG. 3 draws one ruler row exactly as the screen does (Teaching picture).
6. **Five of the ten posts are stand-ins today.** What is settled and what is open, drawn as gaps.
7. **One screen today, the rest later.** Built and later, and example prices marked not live.
8. **Side column.** A rule check, not cleared by any regulator, not for use on patients (where it stands) and three choices the makers still face.

## Signature drawing

FIG. 1, from `scripts/products/neurosurgical-sim_drawing.py`: on a drafting slab, two rows of five short posts hold
one flat bar. The posts fed by typed numbers are solid. The five posts that rest on the six fixed example values are
ghost posts, hatched and dashed. The one rust part is the bar: the verdict, which needs all ten. To the right sit the saved record
and a ghost for real lab reports, which are not connected. Label: Teaching picture.

## Signature interaction

"Room to the limit." On the product screen, each of the five typed numbers has a small ruler. A dashed tick marks its
limit; a dot marks the number; the words say the room left ("0.17 mm of room above the 0.25 mm limit") or how far it
is over. The rulers redraw as the lead types, and the tightest row is named at the top. The six fixed example values,
behind the other five limits, are drawn hatched as stand-ins with "fixed example value, not yours". The landing page's
FIG. 3 copies one row in the screen's own geometry: "Gap to nearest blood vessel", pill "inside", dashed tick at 0.25 mm,
solid dot at 0.42 mm, and "Your 0.42 mm: 0.17 mm of room above the 0.25 mm limit." The preview uses only the limits already printed on the
screen. The verdict and the saved record come only from the existing `/api/surgical/rehearse` call. If numbers change
after a check, the result is marked out of date until the check runs again. When the result on screen is the filled-in
example, the words say so: "This example result no longer matches the numbers above. Press Run the check to check yours." Ink only; the screen's one rust mark is
the "you are here" step.

On the screen, the form comes first. One short line under the heading says what is typed, what is a stand-in and that
the limits are working guesses. The counts row sits below the form, so a lead sees the form and its rulers first.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA (US Food and Drug Administration) clearance, revenue, customers, users or measured results. Keep
  every "not tested" line.
