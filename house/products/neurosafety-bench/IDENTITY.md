# NeuroSafety Bench: identity brief

NeuroSafety Bench is a software prototype by NeuroForge OS. It runs on our own test server. It has not been tested
with real users, and no regulator has approved it. It is not a lab test. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

Four peaks, four lines. A bench log for a brain implant holds hundreds of rows. Before a costly lab visit, the test
engineer only needs four numbers from it: the highest wire tip warming in a scanner, the hottest charger skin reading,
the highest coil warming and the largest wire flex. Each one is held up against its own fixed limit line from the code.
One peak through its line makes the whole run a hold. Everything else on the page serves that one comparison.

## Real user

A test engineer or test lead at a company that builds brain-implant hardware. They have a CSV (comma-separated) bench
log from heat and flex rigs. They want a fast, honest first look before booking an accredited lab, and a draft report
to show their team. Second: the regulatory engineer who will later plan the real tests.

## Voice: precise, dry, candid

- **Precise.** Units every time: °C, %, tesla, years. Name the peak, the limit and the headroom (how far under the line).
- **Dry.** Bench-log tone. No alarm words, no praise, no sales talk. A fail is "through its line" or "hold", not "danger".
- **Candid.** Say what the code does not check, in the same breath as what it does. A gap stays a gap.
- **One verdict word on both pages.** The landing page and the product screen both say "Pass" or "Hold". A hold
  line names the peak, the limit line and the amount over, for example "Scanner heat: peak 2.6 °C, limit line 2.0 °C,
  over by 0.6 °C." No line says what harm might follow, and a pass is never called a good sign.
- **No "safety" beside a number.** The wire wear cell says "margin 2x", not "safety margin". A pass says "This is a
  screening pass only", never "not a safety pass". Standard names keep their own words.
- **Accounts said as they are.** Sign-in exists but adds nothing yet. Runs last until the tab is closed. Both pages
  say so the same way.
- **One wire flex line.** For logs it is 0.325 % everywhere. The steps are given once, under the rack: the code
  allows MP35N wire 0.65 % flex over 10 years; half of that (a 2x margin) is 0.325 %, under the code's 0.35 % cap.
- **Margin means distance to the flex limit.** The wire wear margin compares flex with the code's 10-year flex limit,
  never with a breaking point. "2x means it flexes half that limit."
- **The hero uses the rack's words.** Both pages open with "Paste a bench log. See each peak against its limit line,
  and whether the run is a pass or a hold." Short sentences, never two joined by a comma.
- **One set of words for the counts and the rulers.** The counts row says "Peaks through their line" and "Peaks not
  checked", matching the rulers' pills "Through the line" and "Not checked".
- **A hold always says where to look.** If the failed check is not one of the four rulers, the verdict names it when
  it can ("Hold: the wire wear margin is under its 2x minimum.") or says "Hold: another check is through its line.
  See What to do next below."
- **The next step is said once.** The landing page has one pilot button, in the opening, with one plain sentence
  beside it. The pilot is free; the request form is the shared one already on the site. No new contact route.
- **Name what the code names.** The scanner heat check carries two names in the code: ISO/TS 10974 and ASTM F2182
  (the failure code). Both are listed. The check is called a comparison of the highest readings with fixed numbers in
  the code, never an estimate or a model.

Sentences of 25 words or fewer. Headings say what the section shows, and stand on their own.

Words we use: peak, limit line, headroom, over by, hold, pass, not checked, before the lab visit, fixed in the code,
example numbers, not tested.
Words we avoid: safe, certified, validated, compliant, seamless, any claim of results, users or customers.

## Mark: the coil under the line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a coiled implant wire (the MP35N coil the uploads assume), drawn as loops that climb from left to right;
- a dashed limit line above it; the last loop stops just under the line, with a dot at its peak.

The wordmark sits beside it in the same SVG: "NeuroSafety" in the house display serif and "BENCH" in the house mono.
The same SVG (class `hk-mark`) is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A first look at heat and wire wear, before the lab visit. Status and who is behind it.
2. **"Is anything already over a limit?"** The engineer's question, in our words, marked as a guess, not an interview.
3. **Four peaks, four fixed lines.** The four built-in limits as a counts row, with the source the code names, or none.
4. **One peak through its line makes a hold.** FIG. 1, the path a log takes (in, peaks, checks, draft report), and
   FIG. 2, a still of the headroom rack, so the page and the screen read as one product.
5. **Arithmetic we can show, and questions nobody has answered yet.** Known and open, gaps drawn as gaps, the standards fold.
6. **Built today, and kept out on purpose.** In and out, and the example prices marked not live.
7. **Side column.** Where it stands (no demo, not tested, not approved, no sales), the three labels, three open choices.

## Signature drawing

FIG. 1, from `scripts/products/neurosafety-bench_drawing.py`: a drafting slab with a stack of bench log sheets and four
columns. Each column is a peak drawn as a share of its own limit, with a dashed limit ring at the same height round
every column. The scanner heat column pokes through its ring: it is the one rust part. A ghost box stands for the
accredited lab test, which has not been done. Example numbers only. Label: Teaching picture.

FIG. 2, from the same script (`python3 scripts/products/neurosafety-bench_drawing.py rack`): the headroom rack seen
straight on. Four rulers sit under one dashed limit line at the same place. Scanner heat goes past it (over by
0.6 °C); charger skin heat and coil warming stay under; wire flex is hatched, not checked. Ink only, because the
page's one rust part is in FIG. 1. Example numbers only. Label: Teaching picture.

## Signature interaction

"The headroom rack." On the product screen, four horizontal rulers (one per peak) sit under a shared limit line.
Each shows the peak, its limit line and the headroom in words ("0.82 °C under the line" or "over by 0.60 °C").
A row slider replays the log one row at a time, so the engineer sees which row first pushed a peak through its line.
It reads the log already on the screen (pasted, sample or file) or the typed values. It is marked as a preview. The
answer and the saved record come only from the existing `/api/safety/upload-benchlog` and `/api/safety/verify` calls;
after a run the rack shows the server's peaks, with one sentence above the rulers that gives the overall answer in
the rack's own terms ("Hold: Scanner heat is over by 0.6 °C" or "Pass: every peak is under its line. This is a screening pass only."). A missing column is drawn as a hatched gap marked "not checked", never as
zero. If an input changes after a run, the rack says "inputs changed since this run". Ink only; the screen's one rust
mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link is invented.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
- The product screen keeps the words "Truth-in-Evidence Charter" visible.
