# BioMerge Lab — identity brief

BioMerge Lab is an untested idea by NeuroForge OS. This brief sets how its page looks and sounds inside the shared
house style (coffee, cream, ink, one rust mark). It is written before the page and the page follows it.

## What makes it its own company

Two things only this idea has:

1. **A living patch read by sound.** Engineered cells lie on the brain surface. A reader on the scalp sends sound
   through the skull to read them. Nothing is pushed into brain tissue.
2. **The batch record comes first.** Years before any patch, the business is lab record software. A living batch only
   leaves the lab when every check is in and a second person signs. A gap is never shown as passed.

The page argues in that order: the patch is the far idea; the record book is the near job.

## Real user

The first real user is a laboratory scientist or quality reviewer in a tissue-repair centre or a drug company research
team. They work in gloves, read records for a living, and distrust anything that looks finished when it is not.
Patients and surgeons come much later, and the page says so.

## Voice: exact, candid, unhurried

- **Exact.** Name the check, the batch, the limit. Use the screen's own words. No rounding up of what is known.
- **Candid.** Say what is missing before what passed. "Not known yet" is a full answer. Never claim approval, sales,
  users or results.
- **Unhurried.** Short, calm sentences. No urgency words, no selling. The patch is years away and the page says it plainly.

Every heading states its point on its own, like a line in a lab record.

## Mark

A small hand-drawn mark, inline SVG, one ink colour (`currentColor`), no fill but three cell dots:

- a short bar at the top: the sound reader on the scalp;
- two downward arcs: sound travelling into the head;
- a low, soft lozenge with three dots: the living patch of cells;
- a wavy line with a second fold below: the folded brain surface the patch rests on.

Wordmark: "BioMerge *Lab*" in the house serif, the same ink. No rust, no hex, no gradient, no letters in a circle.
The same SVG appears in the page head and at the top of the release gate, the product screen on the page.

The kit has no piece for a startup mark, so a small page-scoped `<style>` styles it with kit tokens only
(`--ink`, `--font-display`, `--s15`).

## Story (section order)

1. Head: mark, kicker, "A soft living patch for the brain, *and the batch record it needs first.*" The lede leads
   with the record software ("First, lab record software that keeps a living batch in the lab until every check is in
   and a second person signs"). Straight after the lede comes the software offer ("Software first / Who would buy
   it"), so a buyer reads what they could get, when, and that nothing can be bought yet. Then the patch as a later
   hope, with no patient group chosen. Then who we are and the conflict of interest. The software line names the three record books (gene sequence safety, protein stability,
   clean-room record), says they should work 3 to 6 months after we start, and that no start date is set. The buyer
   line says nothing can be bought or trialled yet. The main button is "Try the release gate below"; the notes are the second link.
2. Why a brain implant that worked can go quiet. The problem is stated in our own lab-record voice, never as an
   invented first-person quote, and the page says we have no patient interviews. The lede itself opens with "Not
   sourced" and says "some brain implants", not all. The paragraph under it covers the whole section, scar-tissue
   cause included.
3. A soft living patch on the surface, where a stiff wire would go in (the drawing, then the three parts in a fold).
   The fold names version one's users: lab scientists and quality reviewers. Surgeons come much later. The sound
   reader item says only what the file supports: we hold no paper showing these cells report brain activity in a
   living brain. No wider claim about the field.
4. The living patch today: no tests, no approval, one related paper (counts, named sources, seven unanswered
   questions). The meeting's abstract list is on file but unchecked and not counted as support.
5. The record book comes years before the patch (what version one holds and leaves out). The three record books are
   named where they first appear: gene sequence safety, protein stability, clean-room record.
6. Try the release gate: one open check keeps a batch in the lab (the signature interaction).
7. Who signs what, from lab bench to reading clinic (every screen, in five folds: lab bench people, signing and
   screens; theatre and reading clinic, much later; the 18 failure cases; access, what is left out and open questions;
   the 12 cheap tests). The PIN wording lives once, in failure case L. One line of the screens' own words sits
   above the folds, so a reader who opens nothing still hears the product: "Gaps and flags first" and "Stop. Do not
   open. This batch is not cleared for use."
8. Seven ways the patch could fail, and the cheap test for each.
9. Why a living device faces a long road to the US regulator.
10. The first 18 months: record book, bench test, one animal study.
11. Five choices about the patch we have not made yet.
Side: the three labels on every BioMerge figure; two real companies working with living cells and brain devices (the heading must not imply Cortical Labs makes implants).

## Signature drawing

Kept from the drawkit script `scripts/startups/biomerge-lab_drawing.py`: layers lifted apart (sound reader, skull,
living patch, brain tissue), with a stiff metal wire beside the patch for comparison. The one rust part is the living
patch. Tests in people are a dashed ghost box, a gap, not a part. Label: Teaching picture. It shows the one idea only
this startup has: a soft patch on the surface, read through the skull by sound, where others push a wire in.

## Signature interaction: the release gate

On the page's product screen section. It is framed as a batch record sheet, not as one more explainer list: a ruled title block (`hk-title-block`: batch
record BM-0412, product, asked by, made-up example) over a ruled table (`hk-table hk-table--stack`), check name left
and choice right. No numbered discs. The reader sets four checks on a made-up batch (BM-0412):

| Check | Choices |
|---|---|
| Gene sequence safety check | Passed, Held, Not run |
| Protein stability | In range, Low, No reading |
| Clean-room record | Signed, Missing |
| Who releases it | Second person, Same person |

The gate answers in the screen design's own words, gaps listed before flags. The static markup shown before the
script runs follows the same order: the missing clean-room record first, then the low stability flag. One open item keeps the stamp at "Held"
and the box dashed, and the Release button is shown disabled ("Release is off while items are open"). Only with all
four clear does it say a reviewer may press Release, with badge and PIN, and the button turns on ("Release batch
BM-0412"). Pressing it opens a made-up badge-and-PIN step ("Scan badge and sign", or "Not now"). Signing stamps
"Released" and says "Made-up badge and PIN. Nothing was signed or saved." So the interaction ends in the act the page
is about. Changing any check starts again. It runs in
the browser only, saves nothing, uses no network call, and is labelled Teaching picture. It is the core job of the
software, not decoration.

## Figures with no checked source

Typical figures from our planning file whose outside source is not named (the 8.5 years and 95 million US dollars)
keep the house label but say "source not checked here" in the same paragraph.

## Tense for unbuilt software

Nothing is built, so the record folder is described as a design: "would go into one folder we design for a regulator
to audit", never "a regulator can audit". The inspector test (test 12) is still unrun.

Plain words for buyers: say what a score means (a high crowding score means many patents already exist), and name the
regulator's path as "a combined living product and device", not "this lane".

## Rules kept

No contact route (owner decision pending). No invented sources. Every honest gap, evidence label and "not tested"
statement on the page stays.
