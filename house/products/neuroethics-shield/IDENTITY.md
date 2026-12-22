# Neuroethics Shield: identity brief

Neuroethics Shield is a software prototype by NeuroForge OS. It runs on our own computers and saves results there. It
has not been tested with real users or companies, no regulator has approved it, and it is not legal advice. This brief
sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides
that style.

## The one idea only this product has

The promise sheet. A brain-implant company makes promises to its patients: it will not sell brain data, it will ask
for written consent, the device stops fast, data is deleted on request. It also owes them one hard promise most
policies skip: money set aside to take the implants out if the company closes. Neuroethics Shield holds each promise
against a fixed line and says pass or hold. It is also candid about its own reach. Five checks read your answers.
Four more are marked met without asking you anything, and the screen shows them as gaps, not as passes.

## Real user

A privacy or ethics lead at a company that makes a BCI (brain-computer interface). They want a first read of the
patient policy before the company's lawyers see it. Second: the lawyer, data protection officer or ethics board who
reads the PDF report. Hospitals that implant these devices are not the target user yet.

## Voice: careful, candid, plain

- **Careful.** Name the line and the number typed. Say "our line" or "our rule", never "the law requires".
- **Candid.** Say what the tool does not check, next to what it does. A pass covers only what you enter.
- **Plain.** Everyday words. One idea a sentence, 25 words or fewer. Explain every abbreviation once.

Words we use: promise, line, pass, hold, removal fund, not asked, marked met without asking, our rule, first read.
Words we avoid: compliant, certified, guaranteed, approved, legal-grade, seamless, any claim of results or customers.
That holds for names too: the planned plans are "Team" and "Enterprise", never "Compliance Pro". On the screen, say
"the check", not "the server", where a lead reads it. Explain any term of art in plain words where it first appears,
for example "explant escrow (money held aside for implant removal)" and the Truth-in-Evidence Charter (our own rule:
we only state what we have checked, and we name what we have not).

## Mark: the promise sheet

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a page with a folded top corner: the written policy;
- three short ruled lines on the page: the promises;
- a tick box at the end of the first two lines, each with a hand-drawn tick: promises held to a line;
- a dashed, empty box on the third line: a check the form does not ask, shown as a gap.

The wordmark sits beside it in the same SVG: "Neuroethics" in the house display serif and "SHIELD" in the house mono.
Kit tokens set the type. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A first read of the promises a brain-implant company makes to patients. FIG. 1: the promise sheet.
2. **Counts.** Five checks read your answers, four are marked met without asking, $48,000 per patient, tested: not yet.
3. **In 2024, Colorado and California added brain data to their privacy laws.** The privacy lead's worry, in our words, not an
   interview. Say other states may have followed and the page has not checked them; never "only two".
4. **Four promises and two numbers go in; pass or hold comes out.** Fill in, check, download. The fingerprint, explained.
5. **Who pays to take the implants out if the company closes?** The removal fund sum and the promise ledger on the screen.
6. **Four checks pass without asking you anything.** What is settled, what is open, and the sources, in a fold.
7. **The policy check and its report are built; payments and legal advice are not.** Example prices, marked not live.
8. **Side column.** Where it stands, the three labels this page uses, and three choices the owner has not made.

## Signature drawing

FIG. 1, from `scripts/products/neuroethics-shield_drawing.py`: a policy sheet lies on a drafting slab. Five ruled rows
end in raised tick blocks: the checks that read your answers. Four rows end in ghost blocks: checks marked met without
asking. Beside it, coin stacks (the removal fund) stand by a row of small pegs, one per patient with an implant. A
verdict block and a report follow. Lawyer review is a ghost, because the tool does not do it. The one rust part is the
removal fund. Label: Teaching picture.

## Signature interaction

"The promise ledger." On the product screen, every promise row updates as the lead types or ticks. Each row shows a
pill: "inside our line", "past our line" or "not asked". The removal fund row draws a bar: money set aside against
patients times $48,000, with the shortfall or room written in dollars. The four unasked checks sit at the bottom as
hatched rows marked "not asked, marked met by the check". The ledger is marked as a preview. The verdict and the saved
record come only from the existing `/api/ethics/upload-policy` call. If the form changes after a check, the result is
marked "changed since this check" until the lead runs it again. Ink only; the screen's one rust mark is the
"you are here" step.

## Headings and the opening

- One short heading that stands on its own. No second clause after a dot; the qualifier goes in the text below.
- The opening carries one action line beside the status: "The demo is not public yet. This page shows what the screen does."

## Accounts

Accounts are built but not released. The landing page says so, and the screen's account panel carries a "Test build,
not released" pill and says the form is for internal testing only. There is no public sign-up.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance, revenue, customers, users or measured results. Keep every "not tested" line.
