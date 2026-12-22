# NeuroSpike Edge: identity brief

NeuroSpike Edge is a software prototype by NeuroForge OS. It runs on our own machines and saves each result there.
It has not been tested with real users, and no regulator has approved it. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

An implant chip's memory is a small tray. The shrunk AI model takes one fixed block of it. Every recording channel on
the probe takes one more thin slice of what is left, as working memory. Add enough channels and the slices meet the
chip's memory limit. In the prototype, channel count moves memory only; speed, power and warming come from the fixed
model size. So the question an engineer brings, "how many channels can this chip carry?", has one plain answer: the
room left in the tray, in channels.

## Real user

A chip or probe engineer at a team that builds brain probes and implant chip software. They are deciding early
whether an AI model can run on the implant itself, or must sit on a wearable chip or a bedside computer. Second: the
team lead who reads the result sheet and decides which chip to plan around. Not for hospitals or patients.

## Voice: terse, exact, candid

- **Terse.** Engineers skim. One fact a line, the number first. "1.98 MB of 4 MB" beats a paragraph.
- **Exact.** Units every time, explained once: MB (megabytes), mW (milliwatts), ms (thousandths of a second), °C.
  Say "estimate" or "formula value", never "measured".
- **Candid.** Say which numbers are fixed placeholders. A pass is a rough estimate, not a chip test or approval.
- One idea a sentence, 25 words or fewer. Headings say what the section shows, and stand on their own.

Words we use: tray, slice, room left, limit, fixed sample value, formula value, estimate, not run, not built yet.
Words we avoid: certified, validated, safe, guaranteed, seamless, robust, production-ready, any claim of results,
users or customers.

One name for each thing, on the landing page and the product screen alike:

| Thing | Our word | Not |
|---|---|---|
| The saved SHA-256 fingerprint of a result | fingerprint code | tamper-check code, record code |
| The saved project ID of a run | run code | fingerprint code |
| The three target devices | implant chip, wearable AI chip, bedside computer | bedside chip |
| The memory picture on the screen | the channel ruler | tray chart |

The fingerprint code is meant to stop matching if the saved result is edited. Checking it is not built yet; say so
wherever the code is named, in price lines too: "(checking it is not built yet)". Spike sorting checks always say
"fixed sample values today", in prices too.

"Working memory" is explained once on the product screen, in plain words, at its first use (the channel field's hint):
the scratch space the chip needs for each channel's signal while the model runs. The model is fixed: say "the fixed
sample model needs 1.6 MB" and "you cannot choose your own model yet", never "whichever model you name".

Engineer-only terms (INT4, 4-bit whole numbers; the raw data rate in Mbps, megabits per second) live only in the
screen's developer fold, "Show the raw data (for developers)". That fold shows the server's answer unedited, and says so.
Code comments never imply pilots or users: demo workspaces exist "so demo runs do not mix".

## Mark: the spike on the chip

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly wavering square with three short pins on each side: the implant chip;
- one spike drawn inside it, a flat line with a sharp up-and-down: the brain signal the model reads;
- a thin probe shank tapering down from the chip's lower edge, with two recording sites as dots.

It reads as "the signal goes onto the chip", which is the whole question. The wordmark sits beside it in the same SVG:
"NeuroSpike" in the house display serif and "EDGE" in the house mono. The same SVG markup, with the classes `hk-mark`
and `hk-mark__tag`, is used in the landing page's opening and in the product screen's app bar. Page CSS sets its type
with kit tokens only.

## Story: the order of the argument

1. **Opening.** Will your brain-signal AI fit on an implant chip? A lede, then one terse status line: a NeuroForge OS
   prototype, not for patients, not tested, not approved, no pilot. No stack of caveats here. FIG. 1: the memory tray.
2. **The fixed limits each check is held against.** Counts: four chip limits, 20 ms, 2 °C, 3 points, real chip test: not yet.
3. **An implant chip holds one small AI model and little else.** The engineer's worry, in our words, not a quote.
4. **Each recording channel takes a slice of the chip's memory.** The one idea, with the prototype's own figures,
   which two inputs move the answer, and FIG. 2: a screen still of the channel ruler after the example run.
5. **From probe and chip to one pass-or-fail sheet.** Three steps, and the limits and words in a fold.
6. **Which figures are placeholders today.** What is known, and the open gaps drawn as gaps.
7. **The one check screen built so far, and what waits.** In and out, a route to the screen ("Open the check
   screen", `../../products/neurospike-edge/`), the plain note that it needs the prototype's server running, and
   example prices marked not live.
8. **Side column.** Where it stands (no regulator, no sales, no users), a route to the check screen beside the route
   to Explore, a plain line on what a buyer can do today (open the screen while its prototype server runs; nothing to
   buy; no pilot or sign-up list), and three chip questions still open.

## Signature drawing

FIG. 1, from `scripts/products/neurospike-edge_drawing.py`: a probe on a drafting slab feeds a low chip. On the chip
sits a memory tray: one fixed block for the shrunk model, a run of thin slices for the channels, empty room, then a
wall for the memory limit. Three short posts beside the chip stand for speed, power and warming, which channel count
does not move. Callout B reads "fixed sample model, 1.6 MB". A ghost box stands for uploading your own recordings, which is not built. The one rust part is the
channel slices. Label: Teaching picture.

## Signature interaction

"The channel ruler." After a run, the product screen draws the chosen chip's memory as one ruler: a solid block for
the model, a hatched block for the channels' working memory, then room left up to a dashed limit line. Both blocks
and the limit come straight from the `/api/edge/compile` answer.

- **Drag the channel count.** A slider moves a projected channel block along the ruler. The cost of one channel is
  read from the run itself (working memory divided by channels), so the projection is a straight line from that run,
  marked "projection, not a run".
- **Room left, in channels.** The screen states how many channels fit before the wall, from the same run figures.
- **Check this count.** One button sends the dragged count through the same API call, so the server, not the screen,
  gives the verdict.

The landing page shows this as FIG. 2, labelled Our calculation and captioned as a screen still from the prototype:
the example run, 1,536 channels on the implant chip, 1.975 MB of 4 MB, 2.025 MB room left, about 9,830 channels.
It is redrawn in ink with the screen's own figures; FIG. 1 keeps the page's one rust mark.

A run under about 195 channels gives too small a working-memory figure to read one slice (the server rounds to
0.001 MB), so the screen asks for 200 or more channels before a drag can project.

Before any run, the ruler is a hatched "Not run" gap, never a zero. If the inputs change after a run, the ruler's own
pill reads "Inputs changed since this run" (dashed ink, the drawing dimmed) until the inputs match the run again or a
new run lands; a line in the result says the same. Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link. No pilot has run.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
