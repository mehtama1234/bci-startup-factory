# NeuroRedTeam Security Desk: identity brief

NeuroRedTeam Security Desk is a software prototype made by the builders, a small team who also make NeuroForge OS,
their shared software for designing and checking brain devices. It runs on the builders' own computers and saves results there.
It has not been tested with real users or devices, and no regulator has reviewed it. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Eight knocks on one wall. The prototype throws the same eight fixed attacks at one wall: the NeuroForge OS safety
checks. Each knock is either stopped at the wall or gets through. The same team built the knocks and the wall,
so "all eight stopped" shows the wall catches these eight, not that it is secure. A real device behind the wall is
never connected. That gap is drawn as a gap, every time.

## Real user

A security engineer at a company that makes a brain-computer interface (BCI), a device that reads or stimulates the
brain. They are building a list of attacks to try before they file with the FDA (the US regulator). They want a quick
first pass in software and a record they can point at. Second: the team's regulatory lead, who reads the printed result.

## Voice: blunt, exact, sceptical

- **Blunt.** Say "stopped" or "got through". Say who wrote the attacks. Never soften a gap.
- **Exact.** Name the attack, the check and the count. "8 of 8 stopped", never "fully protected".
- **Sceptical.** Every pass comes with its limit: the NeuroForge OS safety checks only, fixed cases, no outside review.

**One name for the wall.** On the landing page and the product screen alike, the wall is always "the NeuroForge OS
safety checks". Never "our sample safety checks", "sample software" or "example software rules".

Words we use: knock, wall, stopped, got through, fixed set, the NeuroForge OS safety checks, receipt code, fingerprint,
not connected, not reviewed.
Words we avoid for things not built: signed (no file, log or result is signed yet; say "with a fingerprint").
Words we avoid: secure, hardened, bulletproof, compliant, validated, military-grade, any claim of results or customers.
Words we avoid for plans: stock tier names such as "Pro" or "Enterprise". Name a plan by who it is for
("For a team of up to 10 people"), with "example price, not live" beside every price.
No celebration of a fixed result: no ticks or "Done!" on "8 of 8 stopped". Say "Run finished" and state the count.
The same goes for the checklist: no tick on "no blocking problems". Say "Checklist: no blocking problems, based only
on your 3 answers."

**One name for the run.** The step strip, the panel heading and the button all say "Run the 8 fixed attacks". The
status line says "Running the 8 fixed attacks". Never "example attacks" (the eight are fixed) and never a third name.

**Say where runs are saved, as built.** Each run is saved in a test demo space on the builders' server, with its
receipt code. Each browser gets its own demo space. Never say "team account".

**Plans are ideas.** Every plan line starts "Ideas, not decided:" and repeats that what a paying user gets beyond the
fixed eight attacks is not decided yet. Never "Planned" anywhere, headings included: the screen's price heading is
"Example prices: ideas, not decided". Each example price names the unbuilt ideas it would pay for (team seats, a
downloadable checklist report, checks on every code change), so no number stands alone.

**One story for who made it.** Both pages say "the builders", a small team who also make NeuroForge OS, their shared
software. NeuroForge OS is the software, never the team.

**Say what a run gives today.** Near "Status." the landing page says it plainly: a named list of 8 attacks to adapt,
plus a 3-question checklist with a receipt code.

**Plain words first.** Device types read plain words first, acronym in brackets: "Light sensors on the head (TD-fNIRS)".

**Only actions the user can take.** No contact route exists, so never "tell the team" or "show our team". After a run or
a fault, say "Keep the receipt code; it names this exact run."

**One Charter line, in one place.** The product screen's footer carries the one plain line: "Truth-in-Evidence
Charter: this page shows only what the prototype really ran, and labels every example." It is not repeated elsewhere.

## Mark: eight knocks on a wall

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a tall, slightly wobbly upright stroke: the wall (the safety checks);
- eight short strokes coming in from the left, in two staggered columns, each ending just short of the wall: the knocks, stopped;
- a short dashed outline to the right of the wall: the real device, not connected.

The wordmark sits beside it in the same SVG: "NeuroRedTeam" in the house display serif and "SEC DESK" in the house mono,
set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Eight fixed attacks knock on the NeuroForge OS safety checks, and each one is stopped or gets through. Status, no pilots yet.
2. **Counts.** 8 knocks, 7 device types, 3 checklist questions, tested with real users: not yet.
3. **"Has anyone tried hard to break it?"** The engineer's worry, in our words, not an interview.
4. **Eight knocks, one wall, one receipt.** Pick a device type and answer 3 Yes/No questions, run, read. The 8 cases are
   fixed, so every run gives the same answer: all eight stopped. No hidden run count. FIG. 1: the wall drawing. The receipt code and its limit.
5. **The eight knocks, by name.** The list in a fold, and which ones aim at the device or at the lab rules.
6. **Stepping along the wall.** The product screen's attack wall: what you can drive, and what the server decides.
7. **Why "8 of 8 stopped" proves less than it sounds.** Known limits and open gaps, drawn as gaps. The 3 checklist
   answers start at Yes, so an untouched run reports no blocking problems; nothing checks them against a device.
8. **Built today, and what waits.** What runs now, what is not built, and example prices marked not live. The price
   line says what a paying user gets beyond the fixed eight attacks is not decided yet.
9. **Side column.** Where it stands (not reviewed, no sales, no pilots) and three choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroredteam-sec_drawing.py`: eight lanes on a drafting slab, each with a small block
that stops against one tall wall, labelled "NeuroForge OS safety checks". The wall is the one rust part. Behind the wall, a ghost box stands for the user's own
device, which is never connected. A thin receipt sheet sits at the end of the run. Label: Teaching picture.

## Signature interaction

"The attack wall." On the product screen, the eight attacks are drawn as eight lanes running into one wall. Before a
run, every lane is dashed and marked "Not run", never zero. After a run, each lane ends at the wall (stopped) or passes
through it (got through), straight from the existing `/api/redteam/run` answer. The engineer steps along the wall with
the lanes, the arrow keys, or Previous and Next. Each step shows what the attack tried, why it was stopped, whether it
aims at the device or at the lab rules, and the check's own evidence. If the device type or any answer changes after a
run, the wall is marked "answers changed since this run" until the engineer runs it again. Ink only; the screen's one
rust mark is the "you are here" step.

The screen headline matches the fixed result: "See each knock stopped at the wall, and what that does and does
not prove." The lede follows the real order: answer 3 yes/no questions, then press one button to run.

Beside "Try an unsafe example" the screen says: "The 8 attacks will still be stopped; only the checklist fails."
The wall key gives one short line per lane state (stopped, got through, not run yet). Then a separate sentence says a
broken-wall lane will not be seen today, because the 8 fixed cases give the same answer every run.
The device type changes the example encryption method, wireless link and threats shown; never the 8 attacks.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
