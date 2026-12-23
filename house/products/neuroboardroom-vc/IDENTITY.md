# NeuroBoardroom: identity brief

NeuroBoardroom is a private software prototype by NeuroForge OS. It runs on our own demo server. Nobody outside
NeuroForge OS has used it, and it has not been checked against any real company. It is a finance tool, not a medical
device. This brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`).
It never overrides that style.

## The one idea only this product has

The staircase and the flag. A brain-computer interface (BCI) startup spends for years before any sales. Its cash
drains month by month, like a staircase going down. Somewhere on that staircase stands a flag: the next planned step
with the FDA (Food and Drug Administration), such as approval to start a trial. The tool asks one question first:
how many months of cash are left after the flag? Three more warning rules sit beside it (grant share, founder share,
burn multiple). All four limits were set by NeuroForge OS and nobody else has checked them.

## Real user

A founder of a small BCI startup, before a board meeting or an investor round. They know six numbers roughly and want
a quick, written check of whether the money outlasts the next FDA step. Second: a board member who reads the result
and asks the hard question.

## Voice: frank, sceptical, plain

- **Frank.** Say the month the money runs out. Say which rule fails. No soft words round a short runway.
- **Sceptical.** Every limit is ours and unchecked. A pass is not investment advice. A warning is not a verdict.
- **Plain.** Dollars, months and percentages, written out. One idea a sentence, 25 words or fewer. Explain FDA, BCI,
  Series A and burn multiple the first time.

Words we use: cash on hand, monthly spend, the flag, spare months, runs out, warning rule, made-up example, our limit.
Words we avoid: investable, runway-ready, de-risked, best-in-class, seamless, any claim of results, sales or customers.

## Mark: the staircase passing the flag

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill, no gradient:

- a level baseline: the months, left to right;
- a staircase that steps down from top left to the baseline: cash draining, one step at a time;
- a thin post with a small open pennant standing on the baseline part way along: the next FDA step;
- a short stop tick where the staircase meets the baseline: the month the money runs out.

The steps between the post and the stop tick are the spare months. The wordmark "NeuroBoardroom" sits beside it in the
same SVG, in the house display serif. The same SVG is used in the landing page's opening and in the product screen's
app bar. The wordmark is drawn as outlines of Source Serif 4 (regular, 21px, the kit's lede size), not as live text.
The product server blocks font files, so live text would fall back to Georgia there. Outlines make the lockup match
on both pages. The SVG's title still reads "NeuroBoardroom". Only a class name sets its colour, from kit tokens.
The screen's other headings still fall back to Georgia until the shared product server allows the house fonts.

## Story: the order of the argument

1. **Opening.** "Will the cash outlast the next FDA step?" The mark, the lede, one short status line and FIG. 1.
   The status line reads: "A software prototype by NeuroForge OS for brain-computer interface (BCI) startups.
   Untested, not approved by any regulator, and the memo never describes your device." The full caveats (who it is
   for, not tested, not checked against real data, not a medical device, not advice) sit in the side column's
   "Where it stands" rows. FIG. 1 stays above the fold.
2. **The month the money runs out, set against the month of the FDA step.** The founder's worry, in our words.
3. **One made-up company: $29.5M, spent at $0.95M a month.** Counts row and the sums anyone can redo.
4. **Four warning rules, each with a line we drew ourselves.** The limits, what Series A and burn multiple mean, and
   the risky example that trips all four (folded).
5. **On the screen: move the spend and watch the flag.** The signature interaction, what moves and what the server decides.
6. **Three things nobody outside NeuroForge OS has checked.** The open gaps, drawn as gaps.
7. **Built today, and not built yet.** In and out, and example prices marked not live.
8. **Side column.** Where it stands, the three evidence labels, and the choices still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroboardroom-vc_drawing.py`: the safe example as a cash staircase on a month
rail. $29.5M drains at $0.95M a month, one block for every two months. A flag post stands at month 20. A dashed line
marks 18 months, one of the four rules. A stop line marks where the money runs out at 31.1 months. The one rust part is
the blocks after the flag: 11.1 spare months. The drawing holds one idea only: staircase, flag, spare months. Nothing
in it is about anything but cash. The memo about your own device is not built. The page states that gap in its
"not built yet" list and after the lede. It is not drawn on the staircase. Label: Teaching picture.

## Signature interaction

"Move the spend, watch the flag." On the product screen, a strip draws the same staircase from the six numbers in the
form. It is drawn in FIG. 1's style so the two read as one drawing: three-face blocks (top, front and side faces in
the kit's face tokens, ink outline) on a low slab month rail, a slim post with a closed pennant, a dashed 18-month line
and a stop tick. The screen uses a simple slanted view, not FIG. 1's full isometric grid, so it fits a narrow strip. The founder drags a monthly spend slider or a months-to-FDA slider (both mirror the form's own boxes). The
staircase, the flag and the stop line redraw at once, and a sentence says "Cash runs out at month 31.1, 11.1 months
after the flag." The preview uses only the sum the page already prints: (investor money + grants) divided by monthly
spend. It is marked "preview, not a check". The four warnings, the record and the receipt come only from the existing
`/api/boardroom/memo` call. If a number changes after a check, the result is marked "numbers changed since this check"
until the founder runs it again. Ink only; the screen's one rust mark is the main "Check these numbers" button.

Two marks, never shared. Hatched blocks are spare months: cash left after the flag. A dashed empty bar is months
short: cash gone before the flag. Each has its own key line.

The results show six cards for four checks. Each card says which check it belongs to ("Check 1 of 4"). The runway
check has two cards. "Total money" is marked "Not a check". Limits are always called "our limit", never a rule of
thumb.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.

## What both pages must say the same way

- **Example names.** "the safe example" and "the risky example". The screen buttons read "Use the safe example" and
  "Try the risky example". Never "passing example" or "example set".
- **Example buttons.** A note beside the buttons says each one fills the boxes, runs the check and saves these
  numbers on our demo server.
- **Honesty rules.** The screen keeps the words "Truth-in-Evidence Charter" (a fleet contract), but says plainly that
  the rules are the lines in that paragraph, and that no longer version is published yet.

- **Saved data.** The six numbers are saved on our demo server, linked to this browser. They cannot be viewed or
  deleted yet. Never say "saved in your browser only". On the landing page this sentence appears once, in the
  "Memo summary and saved record" row.
- **Real company names.** The sample memo names real companies from a computer match nobody has checked. Both pages
  say this says nothing about those companies.
- **Lede.** Both pages use the same lede, which leads with the result. It reads: "Type six numbers and see the month
  your cash runs out, set against your next FDA step, plus four warning checks." The status line, with the memo caveat, comes next.
- **Limits.** Both pages use one sentence for the limits. It reads: "These four limits are set by NeuroForge OS;
  nobody else has checked them." Never "rule of thumb", which suggests an outside norm.
- **Maker.** Both pages say "A software prototype by NeuroForge OS", never "studio prototype".
- **Name.** One name in public: NeuroBoardroom. The final name is an open choice, stated in one plain line, with no
  code or folder names.
- **Quoting the screen.** When the landing page quotes a warning, it copies the screen's words exactly. For the risky
  example (14.0 months, 6.0 months short of the flag) the screen splits the runway warning into two reasons. The page
  quotes the "Runway is under 18 months" line, not the general line the screen shows only when it cannot tell them apart.
