# NeuroFederate: identity brief

NeuroFederate is a software prototype by NeuroForge OS. It simulates a shared study across made-up hospital sites. It has
not been tested with real users, research teams or hospitals, and no regulator has reviewed it. This brief sets how the
product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The site wall. Each hospital keeps its raw brain recordings behind its own wall. The only thing that passes is a model
update, and noise is added to it at the gate before it leaves. Round by round, the shared model gains accuracy, the
privacy budget is spent, and raw data that crossed the wall stays at zero, by design. Every number is simulated.

## Real user

A study coordinator on a research team that records brain signals at several hospitals. They must explain a shared
study to an ethics board, a data office or partner sites, before any agreement is signed. They want a plain picture of
what moves, what stays, and what it costs in privacy. Second: the team's regulatory or privacy reviewer.

## Voice: careful, plain, candid

- **Careful.** Say "simulated", "by design", "example" every time a number could be read as real. Name the source of each number.
- **Plain.** Everyday words. Explain each short form once: federated learning, EEG, ECoG, fNIRS, dB, epsilon.
  Say "the privacy budget" first and name epsilon once, as its expert name. Never call the noise proven protection:
  it "is meant to protect patients"; nobody has measured how much.
  A lower budget means "more noise, which is meant to give more privacy (not measured)", never "stronger privacy".
- **No pilot is running.** Speak of a pilot only as an offer: "you would not need either for a pilot". Never point
  a reader to "the person who invited you"; an error says "try again later".
  Judgments that are ours, such as "2 is a middle setting", are marked as the builders' view.
- **Candid.** Say what has not been done, in the same breath as what has. No praise, no fear, no sales talk.

Words we use: site, wall, gate, update, noise, round, privacy budget, stays home, crossed, example plan, made-up, not joined.
Words we avoid: secure, guaranteed, compliant, HIPAA-proof, breakthrough, seamless, any claim of results or customers.

## Mark: the wall with one gate

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- three small squares on the left, each with a dot inside: sites holding their own records;
- a short upright wall with one gap in the middle;
- three wavy dashed lines that leave the squares and pass through the gap: noisy updates;
- one larger square on the far side, ruled with three lines: the shared model.

The wordmark sits beside it in the same SVG: "NeuroFederate" in the house display serif and "DATA" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Practise a shared brain-data study without moving raw data. Mark, status, one line on who builds
   it ("Built by NeuroForge OS, which also runs this guide site."), what a team gets today (a way to show an ethics
   board or partners how a shared study would work; no real results), what a pilot involves, then two buttons:
   the pilot offer and "See the practice study screen" (it needs the prototype's server running).
2. **One hospital rarely has enough recordings, and sending them is hard.** The builders' view, not yet checked with any team.
3. **Raw records stay behind the wall; noisy updates go through one gate.** Three steps and FIG. 1, the site wall.
4. **Counts.** Sites, rounds, a fixed privacy setting, tested with real users: not yet.
5. **Round by round: accuracy gained, privacy spent, raw data kept.** The product screen's round ledger, shown as
   FIG. 2, a still of the ledger drawing at round 5 of 8 (Teaching picture), so the page and the screen read as one product.
6. **Who the example trial plan counts.** The diversity check, its limits in a fold, and where the limits come from.
7. **Made-up sites, simulated gains, and three open questions about real data.** Runs, made-up, not known yet.
8. **In the practice study today, and waiting for later.** In and out; example prices marked not live.
9. **Side column.** Where it stands, where every number comes from (the three labels), choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neurofederate-data_drawing.py`: three sample sites on a drafting slab behind a low wall.
The wall has one gap. The one rust part is the noise gate in that gap. Beyond it: the shared model, the example plan
check, the run record, and a ghost box for real hospitals, which have not joined. Label: Teaching picture.
Callout B reads "raw data stays in, by design (simulated)": only a simulation is built, so never "no way out".

FIG. 2 on the landing page is a hand-drawn still of the round ledger: sites, the wall with one gate, dots per round,
the shared model's tally, the two accuracy lines and the privacy bar, with the same in-drawing words as the screen:
"Accuracy (simulated)" over the chart, a top and a bottom percentage on its axis, and "Privacy spent" with "1.25 of 2"
on the bar (round 5 of 8 of an even spend). Ink only. Its lines are drawn by hand, not taken from a run, and the caption says so. Label: Teaching picture.

## Signature interaction

"The round ledger." After a practice study runs, a slider walks the 8 training rounds the server returned. For each
round it shows: how many more right answers out of 100 the shared model gives than one site alone (the same words
as the result), the privacy budget spent so far out of 2 (spread evenly across the rounds by the simulation, not
measured), updates that crossed the wall (sites times rounds), and raw data that crossed (0 bytes, by design). A small
drawing redraws at once: each site's path to the gate carries one dot per round, filled for rounds sent, faint for
rounds not reached, larger for the chosen round; the tally in the shared model and the two accuracy lines follow it.
Short words sit inside the drawing, at the 14px label size on any width: "Sites (raw records stay here)", "Wall",
"Gate: noise added", "Shared model", the round numbers 1 to 8 and the top and bottom accuracy values on the chart's
axes, and "Privacy spent" with "0.75 of 2" on the bar. Privacy figures are rounded to 2 decimal places. It uses only the existing
`/api/federate/run` response (`round_history`, `epsilon_spent_cumulative`, site records). Nothing is invented. Before a
run, the ledger is a hatched gap reading "not run", never zero. Ink only; the screen's one rust mark is the
"you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live". Plan names are plain, in the product's own words:
  "Study team (up to 10 people)" and "Hospital network (up to 50 people)". Say "people", never "users", and no stock
  tier names such as "Pro" or "Enterprise".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
- The screen footer keeps the words "Truth-in-Evidence Charter" (a server contract) and ends on "we never show a
  simulated number as a real result."
