# NeuroForensics CAPA: identity brief

NeuroForensics CAPA is a software prototype by NeuroForge OS. It runs on our own computers and saves results there.
It has not been tested with real users, implant makers, failure labs or regulators, and no regulator has cleared it.
This brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`).
It never overrides that style.

## The one idea only this product has

Two files, read as one case. When a brain implant comes back from a hospital, its lab tests sit in one file and the
problem seen in patients sits in another. The prototype reads six typed values from both and runs two rule checks.
Either file alone can put the case on hold. The answer is clear only when both pass. Clear means only that the typed
numbers passed our preset limits. It is never a safety finding.

## Real user

A quality or regulatory manager at a brain implant maker. They own the CAPA (corrective and preventive action) file.
They answer to auditors, so they want every line to say which rule or limit it came from. They are careful, short of
time, and wary of tools that sound sure. Not for hospitals: a hospital that sends an implant back gets the maker's answer.

## Voice: exact, sober, traceable

- **Exact.** Name the limit, the typed number and the gap between them ("1.45 times; limit 2.5"). Say "our guess at
  the recall class", never "the recall class". The FDA (Food and Drug Administration) makes the real call.
- **Sober.** No alarm words, no praise words. Hold is a prompt for the team to review, not an emergency. Clear is not
  "safe". Say what is preset or silent as plainly as what works.
- **Traceable.** Every statement points to its source: a typed value, a preset value, a rule code (C1 to C4, D1 to D4)
  or a public rule. Evidence labels on every claim that needs one. The screen's ledger shows the same codes as the
  landing page: D1, D2 or D3 for the recall-class guess, so every line traces to one rule.
- **Same voice on the screen.** Results say "Hold: for your team to review", never "needs action" or "escalate".
  A hold names the rules that tipped it, by code ("C2: 3.10 times, 0.60 over the 2.5 limit; D1: our guess is
  Class I"). Every result line carries its code (C1 to C4, D1 to D4). Recall-class lines on the result start
  "Our guess:". Hold means the team reviews the case; the tool stops no shipments.
- **Same name for the maker.** The screen says "a software prototype by NeuroForge OS", as the landing page does,
  never "studio prototype". Both pages use one headline: "The lab file and the field file, read as one case".
- **Plain plan names.** Plans are named by size, "Up to 10 people" and "Up to 50 people", never as price tiers.
  The Truth-in-Evidence Charter line stays on the screen, written as a plain rule, not a slogan.
- **No made-up odds.** A report is "flagged by our preset rule" or "not flagged by this prototype", never "likely".
  A flagged report always adds "Ask your regulatory lead to confirm", on a clear and on a hold.
  When nothing is flagged, say the 50-device trigger is our placeholder and to ask the regulatory lead.
- **One clock per line.** The 30-day root-cause limit and the unchecked fix-plan deadline sit on separate fields.
- **Next steps fit the moment.** The lab numbers already came from a failure lab, so a failed check says "Ask your
  failure lab and quality lead to review the failed checks below", not "send it to a lab".

Words we use: case, lab file, field file, limit, preset, hold, clear, our guess, flag, receipt code, gap, not run.
Words we avoid: safe, compliant, validated, audit-ready, instant, likely (for a report), escalate, urgent, any claim of results, users or customers.

## Mark: the returned implant, tagged

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly uneven round disc with two short inner strokes: the implant's housing and its contacts;
- a curved lead running down from it;
- a luggage-style custody tag tied to the end of the lead, with a hole and two written lines.

The tag is the moment a case starts: a removed implant is logged, signed for and sent to the lab. The wordmark sits
beside it in the same SVG: "NeuroForensics" in the house display serif and "CAPA · CASE CHECK" in the house mono, set
with kit tokens only. The same SVG appears in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** The lab file and the field file, read as one case. FIG. 1: two files meeting at one gate.
2. **Counts.** Two rule checks, four implant limits, three recall-class guesses, tried with real teams: not yet.
3. **An implant comes back, and its story is split across two files.** The problem as we understand it, unchecked.
4. **Six typed values, two checks, one clear or hold.** The steps, with the full rule list in a fold.
5. **What would tip this case to hold.** The product screen's hold ledger and recall grid: what moves, what only the
   server decides.
6. **Where the prototype is blind: preset values and silent rules.** Honest status, gaps drawn as gaps.
7. **The first case screen, and what waits.** In and out, example prices marked "example price, not live".
   The landing page links to the case screen beside the pilot button, so a reader can try the ledger.
8. **Side column.** Where it stands (not cleared, no sales, untested) and three choices about the limits still open.

## Signature drawing

FIG. 1, from `scripts/products/neuroforensics-capa_drawing.py`: a bench with two lines of work. On the lab side, a
removed implant on a tray with its custody tag tied on, then the four-slot implant check. On the field side, a problem
form, then three steps for the recall-class guess. Both lines run into one gate, the only rust part. After the gate, a
stack of saved records. Two ghosts are gaps: lab images and reports, which the tool never reads, and the report to the
regulator, which it never sends. Label: Teaching picture.

## Signature interaction

"What would tip this case to hold." On the product screen the manager sees a hold ledger: the six ways a case can go
on hold (C1 to C4, D1, D4), each with a live line. The two typed limits show the gap left ("1.05 under the 2.5 limit") or the overrun.
The two preset limits are hatched, carry a "Preset" pill and say "so it always passes today", once per line.
The late-fix-plan rule is drawn as silent.
Beside it, a three-by-three recall grid (how bad by how likely) shows our guess for each cell. Tapping a cell sets both
answers in the form. A device-count line shows where the 50-device report flag falls for a Class II guess.
The ledger is a preview built only from rules already printed on the screen. The answer and the saved record come only
from the existing `/api/forensics/audit` call. If any value changes after a check, the result is marked out of date.
Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
