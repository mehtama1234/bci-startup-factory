# NeuroVAC Diligence Desk: identity brief

NeuroVAC Diligence Desk is a software prototype by NeuroForge OS. It reads a cap table or a short cash summary, plus a
device price, and runs three fixed gates. It has not been tested with real users, and no investor, lawyer or hospital
buyer has reviewed a result. No regulator has cleared or approved it. It gives no investment, legal or medical
advice. This brief sets how the product looks and sounds inside the shared house style
(`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The runway ruler. One ruler of months, and one question: does the cash outrun the go-ahead? Three gates decide the
verdict, and all three must pass for "Worth a closer look". Any one failing gives "Hold".

- **The file gate.** A cap table passes if founders and other common shareholders together own at least 20%. A cash
  summary passes if cash plus grants last at least 18 months.
- **The runway gate.** Cash plus grants must last 18 months or more, and 3 months past the assumed FDA (US Food and
  Drug Administration) go-ahead at month 20. Grants must also be at least 20% of cash plus grants. This third rule
  is named wherever the gates are listed: in the counts row, the steps, FIG. 1's caption and the ruler's words.
  The runway gate also checks two fixed guesses. Founders still own at least 40% after the next funding round, and
  spending is not too high for the progress made. In this prototype both always pass, so their "Hold" lines
  never show. The landing page's gate step and the screen's ruler note both say so, in the same words. (Checked
  in the code: the server passes 46.5% and a burn multiple of 1.25, against floors of 40% and 1.6.)
- **The hospital gate.** Your device price, with fixed example payment and costs. Worked out on the server only.
  It passes only if, at your price, the hospital makes money on each case, breaks even within 12 cases a year,
  and the startup keeps at least 65% of the price after making the device. It also checks fixed example insurer
  figures: approval within 14 days, and at least 65% of refusals overturned on appeal. Those two always pass
  today (9 days, 74%). With the fixed numbers, only prices from about $36,600 to $41,000 pass. The landing page
  names all five rules where the gates are listed, marked fixed example numbers not drawn from real contracts.
  The screen's Hospital gate text says it "also checks fixed example insurer approval times and appeal rates".
  Each result card shows the pass line next to each figure, for example "(12 or fewer to pass)".

A 500-run cash simulation sits alongside and never changes the verdict. All rules are the prototype's own. None is
drawn from real hospital contracts or real startups.

## Real user

Investors and hospital buyers. A hospital buyer is the value analysis committee (VAC) that decides which devices to
buy. Both the landing page and the screen use these same words: "for investors and hospital buyers".
Both ledes also explain the headline word at once: "The go-ahead is FDA (US device regulator) permission to start
a first study in people, assumed at month 20." The open
question stays on the page: one tool may not serve both well.

## Voice: blunt, plain, honest about gaps

- **Blunt.** Say the number, the rule and the distance: "4 months short of the 3 months to spare."
- **Plain.** Everyday words. Each short form (VAC, FDA, CSV, ZIP, SHA-256) is explained once, next to it.
  25 words or fewer a sentence.
- **Honest about gaps.** Fixed example numbers are called fixed. "Not run" is never shown as zero.

Words we use: gate, floor, runway, go-ahead, months to spare, hold, worth a closer look, fixed example, not run, not
built, not tested.
Words we avoid: approved, validated, guaranteed, investable-grade, seamless, any claim of results or customers.

One name for each thing, on both the landing page and the screen:

- the download with the raw numbers is the **ZIP report pack**. The screen notes that the saved file name ends in
  `_dossier.zip`, because the server names it;
- the short written summary is the **PDF memo**;
- the verdicts are **"Worth a closer look"** and **"Hold"**, in full everywhere, including the screen's counts
  tile (never shortened to "Closer look");
- the code that shows whether a ZIP report pack changed is the **fingerprint**. Each page explains SHA-256 once,
  next to it: a standard way to turn every number into one long code. Both pages note that the ZIP's
  "Source Run Receipt SHA-256" line is the same fingerprint. It covers the check's numbers, not the PDF or other
  files, so never say it is worked out "from every file".

## Mark: the ruler and the flag

A small hand-drawn mark in one ink colour (`currentColor`), strokes only, no rust: a ruler of months with ticks, a
stepped line of cash falling month by month, and a small flag on a pole that the cash must reach. The wordmark sits
beside it in the same SVG: "NeuroVAC" in the house display serif and "DILIGENCE DESK" in the house mono. The same SVG
paths are used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** The question, the mark, who it is for, the status line, and FIG. 1.
2. **Counts row.** The four fixed rules: 20% founder and common share, 18 months of cash, 20% grant share, 500
   simulated runs. Label: Our calculation.
3. **Three blunt questions.** The buyer's worry in our words, marked as our guess, not an interview.
4. **Three gates and one verdict.** The steps, including all three runway rules and the five hospital rules. A fold under the steps holds the fixed hospital numbers, the passing price range and the fingerprint, to keep the page within 12 phone screens.
5. **The runway ruler.** What only the server decides; a fold holds what moves as you drag, and the hospital gap.
6. **Your numbers and fixed numbers.** Then the gaps, drawn as gaps.
7. **In the desk now, and left for later.** Then example prices, marked not live.
8. **Side column.** Where it stands, the three labels, and the team's open questions.

## Signature drawing

FIG. 1, from `scripts/products/neurovac-diligence_drawing.py`: a stack of cash and grants drawn down block by block
along a ruler of months, past an 18-month gate, to a flag at the assumed month-20 go-ahead. The three months to spare
after the flag are the one rust part. A hospital payment check and the 500 runs stand to the side. Comparison with
other startups is a ghost box: not built. The caption names the grant rule. Label: Teaching picture.

## Signature interaction

"The runway ruler." On the product screen, sliders for cash, grants and spending redraw a bar of months at once. The
darker end of the bar is grants, with a notch at 20% of the money. Marks sit at month 18, the month-20 flag and month
23. The words say how many months to spare or short. When grants fall under 20%, the words add: "But grants are only
N% of the money, under the 20% the runway gate needs." The legend has a "Grants 20%" entry.

With a cap table, spending is locked at a fixed $0.95 million a month. The note saying so sits right under the
spending slider. The hospital gate is drawn as a gap until the server answers. The ruler is marked "Preview, not the
verdict". If a number changes after a check, the result says "Numbers changed since this check".

Cash, grants and monthly spending appear twice on the screen: as boxes in step 2 and as sliders in the ruler. A line
by each says they are the same numbers and stay in step: "Moving a slider changes the matching box in step 2 too". The ruler's
note names the fixed guesses in plain words: how much the founders will own after the next funding round, and how
carefully the startup spends. In this prototype both always pass.

Ink only on the ruler; the screen's one rust mark is the "you are here" step.

The screen's limits box keeps the words "Truth-in-Evidence Charter", explained in plain words: our own written rule
to say where every number comes from, full text not published yet. The screen also says "Sign-in is built but not
yet tested" wherever it offers a private workspace. Any promise of privacy from signing in carries that caveat in
the same sentence, for example "Signing in is meant to stop this, but sign-in is not yet tested." The limits box
says once, not twice, that each result card names its fixed example numbers.

## What the tests cover

The landing page names it: the team's own automated tests cover the 20% share rule, the 18-month cash rule, and
the PDF and ZIP downloads. They do not say the tests cover the hospital or runway gates.

## Prices

Example prices only, each marked "example price, not live". The landing page says drafts range from $399 to $2,499 a
month. The screen shows two drafts ($399 and $1,499) and says another draft goes up to $2,499. None is settled.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
