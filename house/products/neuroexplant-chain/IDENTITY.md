# NeuroSterile Explant Check: identity brief

NeuroSterile Explant Check is a software prototype by NeuroForge OS. It has not been tested with real users, implant
makers or labs, and no regulator has approved or cleared it. This brief sets how the product looks and sounds inside
the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One broken link holds the whole chain. A removed brain implant (an "explant") travels from the operating room to the
maker's failure lab. Each handling step is a row in a log, and each row is a link in one chain of custody (the record
of who held the device, when, and how it was sealed). The server reads only the status column. One step marked fail,
error, rejected or denied puts the whole log on hold. There is no partial pass.

The honest twist: the server and the screen do not read a log the same way. The server counts a blank status, the word
"pending" and even the word "failed" as passed. The screen flags those and holds back the record files until both
agree. We say this plainly, on the landing page and on the screen.

Who said what is always labelled. The screen's result panel is titled "Result: what the server saved and what this
screen says". It shows two rows: what the server saved, and what this screen says. When they disagree, it says why in
plain words ("this screen holds the log because line 6 reads 'pending'. The server counts that line as passed.") and,
inside the verdict, why the record files are locked and what to change.

Claims from the builders' notes (sealed, tracked return; why one broken seal matters) are always marked as their notes,
not checked by us, on both the landing page and the screen.

## Real user

A quality engineer or quality lead at a brain-implant maker. They own the return log for a removed device, often in a
spreadsheet. They need to know, before the device is opened in the failure lab, whether any handling step is broken,
and who to ask about it. Second: the failure lab lead who receives the device.

## Voice: strict, exact, plain

- **Strict.** The rule is the rule: one failed step holds the log. No softening, no "mostly fine". We name every gap.
- **Exact.** Line numbers, step names, counts and the exact status words. "Line 9, seal checked on arrival, marked fail."
- **Plain.** Everyday words, one idea a sentence, 25 words or fewer. Abbreviations explained the first time.

Words we use: step, link, line, held, on hold, failed, unclear, who to ask, record, fingerprint, not checked, not built,
not tested.
Words we avoid: safe, compliant, audit-ready, validated, guaranteed, seamless, any claim of FDA clearance or approval,
results, users or customers.

## Mark: the open link

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- three chain links drawn by hand, the first two closed and joined;
- the third link drawn open, with its loop broken on the right and two short tick strokes at the break.

It is a chain of custody with one broken step: the product's rule in one picture. The wordmark sits beside it in the
same SVG: "NeuroSterile" in the house display serif and "EXPLANT CHECK" in the house mono. The same SVG is used in the
landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** One failed step in a removed implant's return log holds the whole log. Before the first button: who it
   is for, the hold rule and the honest state only. The lede carries the state in the same sentence: "Once the screen is
   public, you paste the log of every handling step." One company name, NeuroForge OS, before the buttons. The sentence
   that explains NeuroForge OS and Sense.Silicon sits below the fold, in the side column. Definitions and notes come
   after the buttons. FIG. 1: the broken chain.
2. **Counts.** What it reads, the hold rule (a setting, not a result) and real use (not yet, drawn as a gap).
3. **A removed implant passes through many hands before the failure lab.** The quality lead's worry, in our words.
4. **One failed step holds the whole log, by design.** Paste, check, read the failed lines and keep a record.
5. **Where the server and the screen read a log differently.** Blank, pending, "failed" and a missing status column.
6. **What the saved record shows, and what it cannot.** The fingerprint, no official filing, no handling of the device.
7. **Late steps and real use are still unanswered.** The date check is not built; no maker has tried it.
8. **Built so far: one check, one set of record files, one API.** In and out, and example prices marked not live.
   The price line carries only the house price label ("Example price, not live"), never an evidence label.
9. **Side column.** Where it stands (not approved, no sales, no users) and the owner's open questions.

## Signature drawing

FIG. 1, from `scripts/products/neuroexplant-chain_drawing.py`: on a drafting slab, the handling log unrolls into a row
of six step blocks joined by flat chain links. The fifth step, the seal check on arrival, is the one rust part: its
block and the two links beside it are drawn open. The chain runs on to one result block (the whole log on hold) and the
record files. A ghost box under the row stands for the date check, which is planned and not built. Label: Teaching
picture.

## Signature interaction

"The custody chain." On the product screen the log in the box is drawn as a chain, one link per row, in order. It
redraws as the user types or loads an example. A passed step is a closed link. A step marked fail, error, rejected,
denied or failed is an open link with a double outline. A blank or unknown status is a dashed, hatched link: a gap,
never a pass. Each link is a 44px button; arrow keys walk the chain. Choosing a link shows its line, step, who handled
it, its status and the next person to ask, and "Show this line in the log" selects that row in the box so it can be
fixed. The chain is marked as a preview from the screen. The saved answer, the server's failed count and the saved record come only
from the existing `/api/audit/upload` call; the screen's stricter reading is labelled as the screen's. If the log changes after a check, the result is marked as changed until it
runs again. Ink only; the screen's one rust mark is the "you are here" step.

## Words on the product screen

- Downloads are named after the product: "neurosterile-explant-check.pdf" and "neurosterile-explant-check.zip". No
  internal slug reaches a customer.
- The screen must keep the words "Truth-in-Evidence Charter" visible. They sit as a quiet note after the plain rule:
  "We only list what the prototype really does today. Internal name for this rule: Truth-in-Evidence Charter."

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link is invented.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
