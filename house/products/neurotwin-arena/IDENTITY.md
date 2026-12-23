# NeuroTwin Arena: identity brief

NeuroTwin Arena is a software prototype by NeuroForge OS. It runs on our own test server and saves runs there. It has
not been tested with real users, and no regulator has reviewed or approved it. It simulates made-up patients only. This
brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

One made-up patient group, run through seven device types. The arena is a fair race: the same group size, the same
months, the same fixed patient numbers, a different device type each time. Scar tissue grows, the signal fades, and a
few made-up patients have a serious device problem. Two cut-offs, which we chose, mark where a run earns a warning: 85 in
100 problem-free at month 12, and 68% of the signal kept. A run that passes is a planning guess, never proof of safety.

## Real user

A study planner or lead engineer on a brain-implant team, before they plan a first study in people. They want to see,
roughly, how their device type might hold up against the others over one to three years. They will take the result to
their clinical lead and will be asked "where do these averages come from?" The honest answer today is "not published
yet", and the product must say so first.

## Voice: sober, comparative, frank

- **Sober.** A lab-notebook tone. No race-day hype, no "winner", no praise. A warning is "under our cut-off", not "fail".
- **Comparative.** Every number sits next to another: the cut-off, the other device type, the month it was read at.
- **Frank.** Say the gap before the reader asks. "Not published yet", "not checked", "made-up patients" in plain words.

Sentences of 25 words or fewer. Headings say what the section shows or argues, and stand on their own.

Words we use: made-up patients, device type, run, side by side, cut-off we chose, problem-free, signal kept, re-tuning,
planning guess, not checked, not published yet.
Words we avoid: safe, validated, winner, champion, clinical-grade, predicts, any claim of results, users or customers.

## Mark: the twin trace

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a thin implant shank (a short upright needle with a round tip) on the left;
- running away from it, two brain-signal waves that shrink as they go right: one solid line and, just beneath, its dashed
  twin. The shrinking is the signal fading over months; the dashed copy is the made-up twin;
- three small month ticks under the waves.

The wordmark sits beside it in the same SVG: "NeuroTwin" in the house display serif and "ARENA" in the house mono. The
same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** One made-up patient group, run through seven brain-device types, side by side. FIG. 1: the arena.
2. **Counts.** Seven types, 5 to 200 made-up patients, 6 to 36 months, and "checked against real patients: not yet".
3. **Year one is decided by scar tissue and a fading signal.** The team's worry, in our words, and the gap: not an interview.
4. **A fair race: same group, same months, a different device each time.** What one run does, and what it saves.
5. **The arena map: every run as one dot against two cut-offs.** The product screen's signature interaction.
6. **The averages behind each device type are not checked yet.** What is settled, and the open gaps drawn as gaps.
7. **Built now, and left out on purpose.** In and out, with the example prices marked not live.
8. **Side column.** Where it stands (not approved, not for patient care, no sales, no contact route yet), the three
   labels, three choices not made yet.

## Signature drawing

FIG. 1, from `scripts/products/neurotwin-arena_drawing.py`: a drafting slab. On the left, one group of nine identical
made-up patients (short cylinders) is the one rust part. Dashed paths lead from it into seven lanes, one per device type.
Each lane holds a short falling staircase: the share still problem-free as the months pass. A low wall across the lanes is
the cut-off we chose. A ghost box at the end stands for real patient data, which has not been compared. Label: Teaching
picture. The heights are a teaching picture, not computed numbers.

## Signature interaction

"The arena map." On the product screen every finished run becomes one dot on a square map: across is signal kept, up is
problem-free at the last month. The two cut-offs are dashed lines; the corner under either cut-off is hatched, never
coloured. Each dot carries a two-letter code taken from the first two letters of the visible type name: EC (ECoG), In
(Intracortical), En (Endovascular), tF (tFUS), fN (fNIRS), Op (Optogenetics), Re (Retinal). Never use codes a lay reader
cannot trace back to the name. A legend lists all seven device types; a type not run yet shows "not run", drawn dashed,
never 0. "Run all seven types" is a primary (filled ink) button placed above the legend, and the form's sub-line points
to it. It fills the map with one existing `/api/twin/simulate` call per type, one after another, with the same group
and months. Pressing a dot or a row pins it, and the screen says in words how it compares with the latest run. Runs live
only in the browser tab. Ink only; the screen's one rust mark is the "you are here" step. The legend pill, the table's "At the last month" column and
the map description use the same words, all read at the last month: "Under 85 at the last month", "Under 68% signal at the
last month", "Under 85 and 68% at the last month" or "Above both at the last month". The latest-run panel keeps the
month-12 check, asked as "Above our 85-in-100 cut-off at month 12?" so a lay reader never takes "Yes" as a safety
verdict. One plain hint says why the two can differ: "The map shows the last month. The check above
shows month 12. For long runs these can differ." When they differ, the latest-run panel says so in one
line: "The map and table read month 36, so this run shows there as under 85." The map note says what the edge means in
plain words: "Runs under 60% on either scale are drawn on the map's edge." Overlap is explained the same way: "Dots that
would overlap are moved apart a little. A thin line points to where each one really sits."

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.

## Words that must match on the landing page and the screen

- **Where the averages come from.** Both pages say: "Set by the builders. They have not yet published where these
  numbers come from." Never say they come from published papers.
- **One ID per run: the record code.** The screen shows only the record code (the first 16 characters of the saved run's
  receipt) with one plain line: saved on the server, meant to show if the run was changed later, checked only by the
  builders. The landing page says the same. The server's project ID appears only in the folded technical output.
- **The sample company list.** The server sends a fixed list of eight companies with each result. The screen hides it,
  and the landing page says so. Whether to drop it from the server is an open question.
- **Plans have no names.** On both pages: $799 a month for up to 10 people, $2,799 a month for up to 50, each marked
  "example price, not live". The same 5 to 200 patient limit applies to both. No larger groups are offered.
- **Who makes it.** One plain clause: "A software prototype, made by NeuroForge OS, the studio that runs this site."
- **Kept apart by team.** The landing page says accounts keep teams' runs apart, and in the same card that the public
  demo puts every run in one shared test account, so this cannot be seen or tried here. The screen says: "Demo: all
  runs go into one shared test account."
- **Empty counts.** Before any run the screen's count tiles say "0 of 7 run", "No runs yet" and "No runs yet to check".
  "Not run" is kept for the legend only, never in a count tile.
- **The lede** says "a rough computer guess of serious device problems and signal", never "safety".
- **The implant drawing** is background, not part of the arena. On the screen it sits below the plans, folded closed,
  so the arena map is the clear finish.
- **Truth-in-Evidence Charter.** The screen must keep these exact words (a fleet contract). It says plainly that the
  charter is the builders' written rules and is not published yet. No promise beyond that.
