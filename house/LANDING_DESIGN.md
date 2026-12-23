# Landing page: design record (house method)

Kit: `docs/sd-kit/house-kit/` (vendored from the house kit, MIT, `docs/sd-kit/house-kit/LICENSE`). Built by `scripts/build_landing_house.py`
from `house/index.src.html`. Banned terms: `house/bci-banned-terms.txt` (kept out of `docs/`). Labels: `house/bci-labels.txt`.

## Evidence labels (from the project's three evidence tiers)

| Label | Tier | Means |
|---|---|---|
| Public record | verified_primary_public | Taken from a public filing, trial registry, payment rule or paper |
| Our calculation | in_silico_engineering_model | Worked out by our own model; never measured in a person |
| Teaching picture | illustrative_commercial_model | A teaching drawing or example business numbers, not real sales |

(Round 2 of the review renamed "Engineering model" and "Illustrative" to plainer words; the tiers are unchanged.)

## Step 1: three concepts

**A. Five depths.** First screen: "Five ways to reach the brain, *and what each one costs.*" Signature drawing: the five layers
(scalp, skull, vein, brain surface, brain tissue) as isometric slabs lifted apart, each with a lettered callout. Focus (the one
rust mark): the brain-surface sheet, the default layer the panel opens on. Not run: "human data for our 15 concepts".
Right panel: the heat check (pick a layer, move the power slider, read "within the limit" or "over the limit").
Phone: headline, drawing (callouts wrap), counts, panel below.

**B. Four doors.** First screen: "Pick what you came to do." Drawing: a small isometric floor with four rooms (learn, labs,
companies, team). Focus: the room for the chosen reader. Right panel: the reader picker. Phone: rooms become a list.

**C. One device, five stops.** First screen: a device's road from bench to operating room to hospital bill to home.
Focus: the hospital bill. Right panel: one company's path. Phone: the road turns vertical.

**Pick: A.** The depth a device sits at decides surgery, heat, review time and money. That one idea runs through the whole
site, so the drawing teaches the site's core idea in one look. B only describes the menu. C is one company's story and
cannot hold 38 companies.

## Step 2, round 1: critique of A

- A first-time reader does not know what "BCI" is. Say "brain devices"; the abbreviation only in small text.
- The first draft had both the reader picker and the heat check in the first screen. Crowded. Keep the heat check in the side
  panel; move the reader picker under the counts.
- The old hero claimed "80% shared core" in the caption. That is our model, not a fact. Label it, or cut it. Cut it.
- "38 companies" and "15 our concepts" both appear; a reader may add them. Say "38 companies: 23 real, 15 our concepts".
- At 390 the five callouts crowd. Hide the values under 700px; keep names.
- Dark: hatch must show on near-black; the kit thickens it. Check in screenshots.

## Step 2, round 2: critique

- The headline was long ("Every brain-device company..."). New: "Five ways to reach the brain, *and what each one asks of you.*"
- The 26-tool list was a wall of cards. Group it under four plain headings with the existing filter buttons; show the first
  rows, fold the rest (`hk-tfold`-style fold is for tables, so use a short list per group).
- "Not run" for our 15 concepts must be words in a hatched cell, never 0.
- The heat check result used rust for "over". Rust is focus, never a result: state is words and a dashed edge.

## Step 3: guards

Every guard ran on each build: h1, token, type, terms (`house/bci-banned-terms.txt`), one label (`house/bci-labels.txt`),
words, tap at 390 and 1440, length (budget 12 phone screens), layout (against the real app server at `/home`), one accent
(light and dark, 390 and 1440) and look. The last build gave 0 problems on all of them, at 8.2 phone screens.

## Step 4: review loop

**Readers are not independent people.** Each round started three fresh AI agents with only the page, its screenshots
and (for the journalist) the data files. They had no notes and had not seen earlier rounds.

| Round | New engineer | Non-native plain reader | Sceptical journalist | Main changes after the round |
|---|---|---|---|---|
| 1 | 6 | 6.5 | 7 | Plainer tool rows; FDA and payment codes explained; site owner said earlier |
| 2 | 6 | 7 | 7 | Labels renamed to plain words; "Who are you?" moved to the top of the side; who runs the site under the headline; "Not run" became "not tested" |
| 3 | 7 | 7 | 7 | "38 companies" split into 23 real and 15 ideas everywhere; data date shown; heat check lists what the sum leaves out |
| 4 | 7 | 7.5 | 7.5 | Milliwatt explained; the rule of thumb shown; 2 °C limit attributed to implant safety rules; one quiet tour button |
| 5 | 7 | 7.5 | 7 | Heat result framed as "our rough sum", not a pass; unsourced time and payment rows removed; peer line no longer implies approval |
| 6 | 7 | 8 | 7 | Trial count no longer says "all run by companies" (four are university or hospital trials); patents "not legal advice"; heat shown as a range; counts strip gets its Public record label |
| 7 | 7 | 7.5 | 7.5 | Verdict follows the range ("Over limit at the middle figure" when the range crosses the line); heading "How warm might it get?"; default first steps in the start panel; verdict badge no longer overflows |
| 8 | 8 | 8 | 8 | Trial wording fixed (some trials are run by universities); counts strip labelled Public record; header tour button removed |
| 9 | 8 | 8 | 7 | Founder link keeps "Knowledge Graph" as a sub-label; peer statuses checked against the data |
| 10 | 8 | 8 | 8 | Vein row wording; side buttons removed |
| 11 | 8 | 8.5 | 8 | Heat result shows one range; one word for the threshold; FDA spelled out in the box |
| 12 | 8 | 8 | 8 | Meta description stops counting our ideas as companies; blood-flow note no longer contradicts itself; "allowed for sale" for FDA status |
| 13 | 8 | 8 | 7.5 | Headline shows the range, not a one-decimal figure; caption says some devices sit outside the five places |
| 14 | 7 | 8 | 8 | Ghost box F removed from the drawing (four rounds read it as a sixth place); the gap stays in the hatched count cell; verdict says "either side" when the range crosses |
| 15 | 7 | 8 | 8 | One start point: the tour button under the intro; side card is the role picker only; our ideas no longer listed beside real companies' FDA status |
| 16 | 7 | 8 | 8 | "Tests in people we track, tied to the 23 real companies"; "the middle is over/under the 2 °C limit"; spine example removed |

**Result after 16 rounds: the bar was not met.** Scores settled at 7 to 8 (engineer / plain-language / journalist; every
reader was a fresh AI agent, not a person). Late findings mostly flip earlier fixes ("line" then "limit", "sealed" then
"closed") or ask for structural changes: one first step instead of five, the heat check in the main column, a page that is
only a guide. Those clash with the elements the tests and the brief require on the home page (role picker, search, heat
check, tool grid, saved-work pill). Further gains need an owner decision on that structure, not more wording passes.

## Privacy and claims review

One review, run by an agent (not a person): names, emails and internal codes PASS; gaps drawn as gaps PASS; no approval,
sales or measured claims for our ideas PASS; real-company claims within the data PASS; banned words PASS. It failed one
point, an unlabelled counts strip, which now has a Public record line. The build comment was removed from the public page.

Kit pieces readers questioned but that stay as the kit defines them: the "FIG. 1" plate, "Magnify: off", the progress
sliver and the "[+ Show all ]" fold control.

## Slim home (owner decision, 22 December 2026)

After round 16 the owner chose to slim the home page. The home page is now the guide only: headline, who we are, one
start button (the four-step tour), the drawing, the counts and the trust key, plus four plain links to Explore. The role
picker, tool table, search and heat check moved to a new page, `docs/explore.html` (source `house/explore.src.html`,
drawing `scripts/explore_drawing.py`), served at `/explore`. The atlas test now runs the role, heat and search checks
on `/explore` with the same assertions, and checks that the home page links to it. Home: 4.6 phone screens (was 8.7).

### Slim home review rounds (agents played the readers)

| Round | Engineer | Plain-language | Journalist | Main fixes after the round |
|---|---|---|---|---|
| 17 | 7 | 8 | 7.5 | identity split into guide line and "who we are"; counts before drawing; trial tile says 13 of 23 |
| 18 | 7 | 8 | 7.5 | Public record narrowed to official papers, trial list, studies; "None" tile; drawing heading |
| 19 | 8 | 8 | 8 | trust key before drawing on phone and top of side; pill scoped to 23 and 22; 2 °C limit named (ISO 14708-1); phone drawing shows its words |
| 20 | 8 | 8 | 7 | Public record pill limited to the 22 tests; list may miss tests; tests linked to (not run by) companies; ideas untested in people, animals or lab |
| 21 | 7 | 8.5 | 8 | tab bar names match header (Start, Search); pill text names who keeps the test list; surgery sentence fixed for A and B; D caption says no product shown; FDA spelled out |
| 22 | 7 | 8 | 8 | B corrected (helmet or skull implant); "brain devices" defined; paid line moved out of the conflict sentence; caption describes the drawing |

Stopped after round 22: since round 17 scores sit between 7 and 8.5, and new readers began asking to undo earlier readers' fixes (for example where the trust key sits). The bar of 9 from every reader is not met. Owner decisions (22 December 2026): company named NeuroForge OS in "Who we are"; university-run tests stay in the 22 but the tile says they use the companies' devices; company-website facts get no new label, and the page says so.
