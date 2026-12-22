# NeuroExit: identity brief

NeuroExit is a software prototype by NeuroForge OS. It runs on a test server under a demo account. It has not been
tested with real users, it is not legal advice, and no patent attorney has checked it. This brief sets how the product
looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The year ruler. A founder's own first public showing (a talk, paper, poster, demo or web page) plants a flag at day 0.
From that day, US law gives about 365 days to file. Europe and most other countries give no general grace period, so
the same showing can already block a patent there. NeuroExit counts the days used and the days left, and names the
last US day. Every answer is a count of days from a date.

What it does not do: it does not search other people's papers or patents, and its draft claims are fixed templates.
Those gaps are drawn as gaps.

## Real user

A founder of a small brain-computer interface (BCI) startup, often a scientist, who has already shown the work in
public. They are about to call a patent attorney or meet a buyer. They want a first, dated answer before they pay for
advice. Second: an investor or buyer who types the startup's dates for a first look. There is no buyer view yet.

## Voice: dated, careful, plain

- **Dated.** Every answer is tied to a date or a count of days. "About 125 days left", "last US day: about
  14 March 2027". Never "soon" or "in time" on its own.
- **Careful.** Say "likely still open", never "you can patent this". Name the attorney every time a next step is given.
  The drafts are templates; say so beside them.
- **Plain.** No legal Latin. Explain each term once, right where it appears: provisional patent, grace period, claim.
  Sentences of 25 words or fewer. Headings say what the section shows.

Words we use: showing, clock, days used, days left, last US day, likely, template, not searched, not checked yet.
Words we avoid: guaranteed, protected, patentable, safe, any claim of results, customers or users.

## Mark: the flag and the year ruler

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a slightly bent flag pole with a small pennant on the left: the first public showing, day 0;
- a hand-drawn ruler running right from the foot of the pole, with three small ticks: the months passing;
- a taller upright stroke at the right end: day 365, the end stop;
- a small arrow pin dropping onto the ruler between them: today.

The wordmark sits beside it in the same SVG: "NeuroExit" in the house display serif and "IP" in the house mono, set
with kit tokens only. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Count the days your own public showing has left you to file a US patent. FIG. 1: the year ruler.
2. **Counts.** Three details used (the EU risk class is saved but not used yet), a 365-day US limit, three template
   claims, tried by real users: not yet.
3. **One talk or poster can start a patent clock.** The founder's worry, in our words, and the gap: not interviewed.
4. **From one date to a count of days left.** What you type and what comes back, with one example result.
5. **Drag the showing date along the year ruler.** The product screen's interaction: what moves, what the server decides.
6. **The claims are templates, not your invention.** What the check reads and does not read; open gaps drawn as gaps.
7. **Built today, and what waits until a buyer looks.** In and out, and example prices marked not live.
8. **Side column.** Where it stands (not legal advice, no sales) and three choices before the drafts read a real invention.

## Signature drawing

FIG. 1, from `scripts/products/neuroexit-ip_drawing.py`: a long, low ruler on a drafting slab, one year from a flag at
day 0 to an end stop at day 365. A plain strip shows the days used on one example date (240). The one rust part is the
stretch still left (about 125 days): the only number that changes with the founder's own date. A short second bar for
Europe stops at the flag. A ghost box behind the ruler stands for other people's earlier papers, which are not searched.
Label: Teaching picture. Example date only. The product screen opens on the same example date (240 days ago), so the
landing page's example is the first thing the founder sees.

## Signature interaction

"The year ruler." On the product screen the founder drags a slider or picks the date of the first public showing. The
ruler redraws at once: the flag, the days used, the days left (the screen's one rust mark), the end stop, and today's
pin. Below it, in words: days used, days left or days past day 365, and the last US day as a date. A second line shows
that Europe and most others have no general grace period, so the showing can already block a patent there unless the
founder filed before it. The tool never asks about filing, so it never says a patent is blocked. With no date, the
ruler and the date hint both read "clock not started", drawn dashed, never as zero.

The screen ruler is drawn like FIG. 1 and the mark: hand-drawn edges, no plain boxes, and short labels lettered on the
ruler itself ("day 0", "today", "day 365", "Europe") instead of a legend sentence. The labels are HTML text over the
drawing, so they stay at least 14px on a phone. "Today" rides above the pin. Only the slider under the ruler moves;
the words say "drag the slider", never "drag the ruler".

This preview is simple date arithmetic on the screen, marked as a preview. The verdict, claims and saved record come
only from the existing `/api/exit/audit` call. If the date changes after a check, the result is marked "date changed
since this check" until the founder runs it again.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- The demo account is shared: say "Anyone using this demo account can see records saved under it." Never suggest
  pilot users exist.
- The draft claims and the patent-or-secret list are fixed example lists, the same for everyone. Say so wherever
  they are named, on the page and on the screen.
- Example prices are marked "example price, not live". Two plans, named the same on the page and the screen:
  the Founder plan ($999 a month, a team of up to 10) and the Buyer review plan ($3,499 a month, teams of up to 50
  who need shared folders for buyer review, not built yet). The patent-or-secret list is "an example list", never
  "advice".
- On day 365 the ruler says "Today is about the last US day. Talk to a patent attorney today.", as the result does.
- The screen footer names the Truth-in-Evidence Charter (a fixed contract string) only after a plain sentence that
  says what it means: gaps are never shown as results.
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
- The only source is the one already on the page: 35 U.S.C. 102(b)(1), the US one-year grace period. Add no others.
