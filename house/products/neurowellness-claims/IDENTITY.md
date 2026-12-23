# NeuroWellness Claims: identity brief

NeuroWellness Claims is a software prototype by NeuroForge OS. It checks the ad copy of brain and muscle-sensing
wearables for 19 listed words and phrases. That count treats forms like "cure" and "cures" as separate entries, and
includes the phrases "FDA approved" and "clinically proven to cure". Say "19 listed words and phrases", never "19 words". It has not been tested with real users or real brands. It gives no legal
advice, and no lawyer has reviewed its word list or its suggested wordings. This brief sets how the product looks and
sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

An ad is a sheet of ordinary words. The check lifts single listed words out of that sheet, holds each one against a
fixed list of 19, and offers a gentler wording from a fixed table. That is all it does. It does not read meaning, so a
risky phrase built from other words, like "reduces anxiety", passes straight through. A lawyer still has to read the ad.

## Real user

The marketing or compliance person at a company that sells an EEG headband (brain-wave sensor) or an sEMG wristband
(muscle-signal sensor) for calm, focus or sleep. Their team writes new copy every week. They want a first pass before
the lawyer sees it, and a way to fix a flagged word without losing the sentence. They are writers, not regulators.

## Voice: plain, careful, constructive

- **Plain.** Words a copywriter uses. "Listed word", "gentler wording", "check again". Abbreviations are spelled out once.
- **Careful.** Every reassurance comes with its limit. "None of the 19 listed words and phrases were found" is followed by "this does not
  mean your copy is safe". No green lights, no "approved", no "compliant". The clean result wears an open circle,
  never a tick. A result with listed words says "Has listed words. Read each one; a lawyer still needs to read the ad."
  It never says "likely needs changes", because the error rate is not measured.
- **Constructive.** A flag always comes with a next step: a gentler wording, a sentence to rewrite, a second check. Never
  a scolding tone; the reader is fixing their own copy.

Sentences of 25 words or fewer. Headings say what the section shows or argues, and stand on their own.

Words we use: listed word, marked, gentler wording, rough draft, use it only if true, check again, not measured, not
tested, a lawyer still needs to read it.
Words we avoid: compliant, approved, cleared, safe (as a verdict), lower-risk or safer (not measured), guarantee, AI, any
claim of users, customers or results. A suggested wording is "a gentler wording from a fixed table in the code. Use it
only if true." It is never called lower-risk, because nobody has measured the risk.

## Mark: the bracketed word

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill, no gradient:

- a headband arc on top, with two small sensor pads at its ends: the wearable whose ad is being checked;
- under it, two lines of ad copy. On the second line, one word is a thicker stroke held in square brackets: the listed
  word the check lifts out;
- under the brackets, a small proofreader's caret: the place a gentler wording goes in.

The wordmark sits beside it in the same SVG: "NeuroWellness" in the house display serif and "CLAIMS" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** Find the words that make a wellness gadget ad sound medical. Right under the h1, a small "What a swap
   looks like" plate shows two tray rows ("treats" and "ADHD" struck, each with its gentler wording and a Swap pill),
   so a one-minute reader sees the signature move first. Then who it is for, its status, no contact route.
2. **The check lifts single listed words out of your ad.** FIG. 1 and the counts row: 19 listed words and phrases; real brand, error rate and
   willingness to pay all shown as gaps.
3. **One word, like "treats", can lead the FDA to treat a calm-focus headband as a medical device.** Only a regulator
   decides that, so the page never states it as fact in its own voice. The worry in our words (not an
   interview) and the FDA general wellness guidance (Public record).
4. **Paste the ad, see the marked words, swap in gentler words, check again.** The three steps, then the rewrite tray in
   miniature, drawn like the screen's tray: numbered rows with the word struck, its gentler wording and a Swap pill
   (solid once pressed, dashed while not pressed), then a "Before" / "After your swaps" pair with the marked words in
   bold and the swapped words underlined. Then "2 of 5 swapped", "5 → 0", the "clinically proven" warning (labelled
   Teaching picture), and the saved-record caveat.
5. **A word list catches "treats" but not "reduces anxiety".** What is settled, then the gaps numbered 2 to 5 as hatched
   rows, each with a dashed pill ("Not measured", "Not known", "Not tested", "Not asked"), never a "?" in place of a
   number. Two folds: extra
   checks that do not read the ad (with Our calculation), and the rules named in the code.
6. **One screen and one word list are built; sign-up, payment and lawyer exports are not.** With the example prices
   marked not live.
7. **Side column.** Where it stands (not tested, no legal advice, no sales, no pilots, no contact address), the three
   labels, three choices the builders have not made (numbered 1 to 3, each with a "Not decided" pill).

## Signature drawing

FIG. 1, from `scripts/products/neurowellness-claims_drawing.py`: a drafting slab. A sheet of ad copy made of small word
blocks has one empty dashed slot. Above the slot, the lifted word is the one rust part, with a dashed rust ring. A
dashed path leads to a stack of 19 thin tiles (the fixed list), then to a small card with two lines (the gentler
wording). Two ghosts: phrases not on the list, lying beside the sheet, and a lawyer review at the end. Label: Teaching
picture.

## Signature interaction

"The rewrite tray." After a check that marks words, the result panel shows one row per marked word: the word struck
through, its gentler wording, and a Swap button (Remove, where the table says to drop the word). Each row has a number disc, on the screen and in the
landing page's miniature alike. Pressing it updates a
before-and-after pair live: the original ad with marks, and the edited ad with swaps underlined. A tally pill reads
"2 of 5 swapped". "Check the edited ad" puts the draft in the text box and runs the same `/api/wellness/audit` call
again. The result then opens with "Before: 5, After: 0", and the counts row shows "5 → 0". Until a re-check runs, that
count reads "Not run", hatched, never 0. The tray says every swap is a rough draft, to be used only if true. Beside
"After your swaps" it says plainly: "This will not read well yet. Rewrite each sentence by hand." If the edited ad still
says "clinically proven", a pill beside "After: 0" says the list does not catch this. Ink only; the screen's one rust
mark is the "you are here" step. The landing page shows the same tray in miniature, so both feel like one company. The miniature says the second check runs only when the user
presses "Check the edited ad"; it never says the check runs by itself.

## How matching is described, on both pages

The server looks for each list word anywhere in the text, so it finds "cure" inside "secure". The product screen then
sorts the results: whole words are marked and counted, and a list word inside a longer word is listed apart. Whether
the server itself should match whole words only is still an open choice.

## Steps and names on the screen

The "you are here" strip has four steps: paste the ad, see marked words, swap in gentler words, check again. The form
panel is "Step 1"; its two fields are lettered A and B, so no second count competes with the strip. The FDA line copies
the landing page: the FDA "says it does not plan to enforce device rules on low-risk general wellness gadgets". The
shared demo note reads "Everyone who tries this demo shares one server". The words "Truth-in-Evidence Charter" stay
visible on the screen (a fleet contract), explained in the same sentence as the rule they name.

At desktop width the opening sits beside a small "What a swap looks like" preview: the bracketed-word mark and two tray
rows ("treats" and "ADHD" struck, each with its gentler wording from the table, a number disc and a Swap pill, like the real tray rows).
On a phone the preview drops below the
opening text. The "What the check looks for, and what it misses" list is numbered 1 to 5 with no skipped number. The
plain-word-match limit and the saved-copy question are hatched rows with a pill ("Limit", "Not decided"), never a "!"
or "?" in place of a number.

The screen opens with the risky example already in the text box, so a first press of "Check my copy" shows marked
words and the rewrite tray. The second example button reads "Try an example with no listed words", never "safe".
The counts row names the list "Listed words and phrases: 19", counting forms like "cure" and "cures" separately.

"Check the edited ad" never loses the user's copy. The note above the button says the original stays shown. After the
re-check, the result opens with "Your original ad, before swaps" and a "Put my original back in the text box" button.
If the re-check fails, the original goes back into the text box.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.
