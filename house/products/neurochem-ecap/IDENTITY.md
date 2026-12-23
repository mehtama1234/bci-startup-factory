# NeuroChem Safety Check: identity brief

NeuroChem Safety Check is a software prototype by NeuroForge OS. Its public demo runs on a NeuroForge OS server
and saves each run there. A setup that keeps numbers on the user's own computer is planned for the pilot; it is not
built or checked yet. Say both wherever data is mentioned.
It has not been tested with real users, labs, animals or patients, and no regulator has cleared it. This brief sets how
the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

One probe, two jobs, two ways to go wrong. The design it screens puts a dopamine sensor and a light-based gene therapy
in the same brain implant. The sensor must keep listening: its signal can fade as tissue coats the carbon tip, and it
must still hear small dopamine changes. The light must not harm: too much light on tissue, or the gene landing outside
its target, can cause damage. The check asks four plain questions of one tip, then gives one pass or hold.

## Real user

A scientist on an early brain-implant research team, in a university lab or a small company. Often two people share
the design: an electrochemist who builds the sensor and a gene therapy scientist who plans the virus and the light.
They have bench numbers or planned numbers. They want a fast first screen for obvious red flags before months of lab work.
Not for clinics treating patients.

## Voice: precise, candid, plain

- **Precise.** Units every time, with the unit explained once (nM, mW/mm²). Name the limit, the number typed and the
  room left. Say "starting limit chosen by NeuroForge OS", never "safe limit".
- **Candid.** Say what the screen does not know as plainly as what it does. Six of ten values are fixed examples; say so
  wherever a pass appears. A pass is not a safety finding. A hold is a prompt to look, not an alarm.
- **Plain.** Lab words only with their meaning beside them. One idea a sentence, 25 words or fewer. Headings that say
  what the section shows.

Words we use: listen, shine, tip, limit, room left, over by, hold, fixed example, starting value, not checked, not run.
Words we avoid: safe, validated, clinical-grade, breakthrough, seamless, any claim of results, users or customers.
The main button reads "Run the check", never "Run safety check": the screen compares numbers, it does not judge safety.
The limits are "rough starting values chosen by NeuroForge OS, not official limits".

## Mark: the scan and the light at one tip

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a thin upright shaft: the implant probe;
- on its left, a hand-drawn triangle wave of two peaks: the up-and-down voltage scan the sensor uses to read dopamine
  (FSCV, fast-scan cyclic voltammetry);
- at the foot of the shaft, three short strokes fanning down: the light the gene therapy uses.

The wordmark sits beside it in the same SVG: "NeuroChem" in the house display serif and "SAFETY CHECK" in the house
mono, set with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** One probe that listens for dopamine and shines light, screened in a minute. The lede says what a rail
   is: each typed number sits on a rail that shows the room left before its limit. Right under the lede, one primary
   button, "Try the four rails", opens the product screen, with one line saying the demo saves runs on a NeuroForge OS
   server. Then FIG. 1: one probe, two jobs. Status (not tested, not approved) and "Who we are" (one project, not an
   independent review) come right after FIG. 1, then the pilot terms. Nothing else sits between the button and FIG. 1.
2. **Counts.** Ten limits, four typed, under a minute (a goal, never timed), tried with real teams: not yet.
3. **One probe can fail in two different ways.** The sensor fades or goes deaf; the light or the gene lands wrong.
   The imagined team line is labelled inline, "What we imagine a team might say (not a real quote)", with no quotation marks.
4. **Four numbers from you, six held fixed.** Type, check, read. The four limits you can test in a fold.
5. **Room left before each limit.** The product screen's headroom rails: what moves, and what only the server decides.
   FIG. 2 is a small ink drawing of one rail: the hatched side over the limit, the dashed 65% floor, a marker at 78.5%,
   and a two-headed gap, with the words "13.5 points above the 65% floor". Ink only, no rust. Label: Teaching picture.
6. **What the check can and cannot tell you.** Honest status of the ten limits, gaps drawn as gaps.
7. **The first screen, and what it leaves out.** In and out.
8. **Side column.** Where it stands (not cleared, not for patients, no sales, example prices not live), the three
   evidence labels, and three choices about the limits still open.

## Signature drawing

FIG. 1, from `scripts/products/neurochem-ecap_drawing.py`: one probe standing on a block of tissue. A carbon sensor
shaft and a light fibre run down to one shared tip. A small upright card beside it shows the sensor's triangle scan.
A ring on the tissue marks the gene's target, with a few specks outside it. The one rust part is the shared tip, where
both jobs meet tissue. Two ghosts are gaps: the six fixed example values, and lab or animal data, which is not connected.
Label: Teaching picture.

## Signature interaction

"Room left at the tip." On the product screen the scientist drags a slider or types each of the four numbers. Each
number has a rail with its limit drawn on it. The rail redraws at once and says the room left in words and units
("13.5 points above the 65% floor", "over by 6 nM"). The six fixed values appear under the four as dashed, hatched rails marked
"fixed example, not yours", with a hollow mark at the fixed value and the limit as a dashed line (two with no scale
show no mark). The rails are a preview built only from the four limits already printed on the screen. The verdict
and the saved record come only from the existing `/api/neurochem/verify` call. If a number changes after a check, the
result is marked "numbers changed since this check" until the scientist runs it again. Ink only; the screen's one rust
mark is the "you are here" step.

## Words on the product screen

- AAV is described with the landing page's wording: "a virus not known to cause disease, emptied of its own genes".
  Never "made unable to cause disease".
- Each "Why this limit?" line is marked "General background; source not checked." It uses "may" and names the
  reason the starting limit was chosen. It never states a medical or chemical effect as fact.
- Fix tips also use "may" for effects ("The sensor may lose too much signal", "The sensor may miss small dopamine changes").
  No fix tip states a cause as fact.
- Fix tips speak to a research team, not a clinic. They never send the reader to a clinical team it may not have
  ("Write one before any study in people").
- Any code written as a ratio is glossed where it first appears. The antibody cutoff rail says beside it: "A patient is
  left out if antibodies still show after their blood is diluted 5 times."
- Prices never sit inside the check flow. One quiet hint line under the results reads: "Nothing is on sale. Possible
  future prices: $999 a month for up to 10 people, $3,499 a month for up to 40 (example price, not live)." The landing
  page side column gives the same prices in the same words.
- Wherever saved data comes up on the screen (the data note and the saved-result hint), both facts appear: results
  are saved on the demo server, and a setup that keeps numbers on your own computer is planned for the pilot, not
  built or checked yet.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
