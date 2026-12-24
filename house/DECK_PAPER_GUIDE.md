# Slide decks and white papers for the 60 startups

Read `house/HOUSE_STYLE_BRIEF.md` first. Copy the two worked examples, which are the bar:
`docs/decks/spikelink-os.html` and `docs/papers/spikelink-os.html` (an idea),
`docs/decks/neurotms-clinic.html` and `docs/papers/neurotms-clinic.html` (a product).
Your sources: the landing page (`docs/startups/<id>.html` or `docs/products/<id>.html`), `house/<startups|products>/<id>/IDENTITY.md`,
the PLAN or product code, and the memo if one exists. Use only facts already stated there.

## Head block (exact order; a deck adds deck.css and deck.js, a paper adds paper.css)

```html
<title>Name · Slide deck</title>            <!-- or: Name · White paper. Name = landing page title before " · " -->
<link rel="stylesheet" href="../sd-kit/bci-sense-board.css">
<link rel="stylesheet" href="../sd-kit/house-kit/fonts.css">
<link rel="stylesheet" href="../sd-kit/house-kit/tokens.css">
<link rel="stylesheet" href="../sd-kit/house-kit/components.css">
<link rel="stylesheet" href="../sd-kit/house-kit/drawkit/drawkit.css">
<link rel="stylesheet" href="../sd-kit/house-kit/premium.css">
<link rel="stylesheet" href="../sd-kit/house-kit/startup.css">
<link rel="stylesheet" href="../sd-kit/house-kit/deck.css">   <!-- or paper.css -->
<style>/* only if the landing page's mark needs its own rule: copy it, tokens only */</style>
<script src="../sd-kit/house-kit/premium.js"></script>       <!-- no defer -->
<script src="../sd-kit/house-kit/deck.js" defer></script>    <!-- decks only -->
```
Body starts with the drawkit `<defs>` SVG (from `Scene` `defs()`), the skip link, `hk-appbar`, `hk-where` with an `hk-sliver`
(one `li` per slide or section, each slide or section marked `data-hk-step`). Body ends with, exactly:
```html
<div id="sense-account-pill"></div><div id="sense-save-modal" hidden></div><div id="sense-shared-run-banner" hidden></div>
<script src="../sd-kit/sense-cmdk.js" defer></script>
<script src="../sd-kit/sense-cloud.js" defer></script>
```

## Deck skeleton (9 slides; 8 to 10 allowed)

`main.hk-deck` > `div.hk-deck__intro` (one line on who it is for; `p.hk-deck__keys` for the arrow hint) > slides > `nav` with `ul.hk-related`.
Each slide: `section.hk-slide[data-hk-scope][data-hk-step][aria-labelledby]` holding, in order:
`p.hk-kicker` (two `span`s) · `h2.hk-slide__head` (one `em` turn) · optional `p.hk-slide__lede` · `div.hk-slide__body` · `p.hk-slide__foot` · `p.hk-slide__plate` (`03 <span>/ 09</span>`).
Body is two columns at desktop: give it two blocks, or mark a block `hk-slide__wide`. Pieces that fit: `ol.hk-rows`, `ol.hk-slide__steps`
(`li[data-state=notrun]` = dashed, planned), `ol.hk-gates.hk-gates--row`, `dl.hk-kv`, `p.hk-zone`. Slide 1 is `hk-slide--title`, holds the mark and the
page's only `h1` (the landing page headline). The drawing slide is `hk-slide--figure`.

| # | Slide | Must show |
|---|---|---|
| 1 | Title | mark, landing headline as `h1`, `hk-kv` status (stage, built, tested, FDA or regulator), who we are and the conflict |
| 2 | The problem and who has it | `hk-rows`; "our summary, not quotes"; no interviews claimed |
| 3 | What it does | `hk-slide__steps`, 3 steps |
| 4 | How it works | the signature drawing (`figure(..., loupe=False, first=False)`), its rust part is the slide's one rust mark |
| 5 | What exists and what does not | two columns; not-yet rows `data-state="notrun"`; a gates row, each "not started" |
| 6 | Why now and the alternatives | others' public record (only if on our site), today's alternatives as "our summary" |
| 7 | Risks and what would prove us wrong | six rows, each with a cheapest test |
| 8 | The plan | next three steps, each `hk-pill--notrun` "Not started" or plain pill "In progress"; example money as Teaching picture |
| 9 | What we ask for | a meeting or a pilot conversation; no amount. Ideas: an `hk-zone` "No contact route yet". Products: reuse only a route the landing page already links |

## Paper skeleton (1,500 to 2,500 words in the article)

`main.hk-paper` > `header.hk-paper__head` (kicker, mark, `h1`, `p.hk-lede`, `p.hk-paper__by`) > `nav.hk-paper__toc` (`h2` + `ol` of 8 links) >
`article.hk-paper__body` with 8 `section[data-hk-step]`, each starting with an `h2` that stands alone (numbers come from CSS) > `footer.hk-paper__foot`
with `ul.hk-related` and the three-label line. Sections, in order:
1 summary as `ol.hk-paper__summary` (exactly 5 `li`) · 2 the problem · 3 how it works: FIG. 1 signature drawing (`loupe=True, first=False`) plus at least
one more figure (a no-rust drawkit drawing or an `hk-table` in `div.hk-plate`) · 4 evidence, three `h3`: Public record / Our calculation / Teaching picture
(if a tier is empty, say so in an `hk-zone`) · 5 not tested and how we would test it (`li[data-state=notrun]`) · 6 safety, privacy, regulation:
"our reading, not advice", name the likely FDA route · 7 open questions · 8 glossary as `dl.hk-gloss`.
A paper has one rust mark in total: the signature drawing. Extra figures stay ink.

## Labels

- Every `figure` ends with `figcaption.hk-figplate`: `b.hk-figplate__n` "FIG. n", `span.hk-figplate__t`, then
  `<span class="hk-pill hk-label" data-hk-label>Teaching picture</span>`. Exactly one label, nothing after it, no other label word in the figure.
- A number outside a figure sits in an `hk-rows` row with one plain `<span class="hk-pill">Our calculation</span>` (no `data-hk-label`).
- Public record = a public source already cited on our site. Our calculation = our model or code. Teaching picture = drawings, example prices.
- Prices: "example price, not live". Money totals are Teaching picture, never a forecast.

## Words

- One sentence, 25 words or fewer. The guard joins a row's `b` and `span`: end the `b` with a full stop and put a space before `<span>`.
- Spell out each abbreviation once per page. Write "not cleared by the FDA". Ideas: "untested". Products: "not tested with real users".
- Never: customers, users, pilots, revenue, measured results, "safe" as a fact, invented people, quotes, logos, citations or contacts.

## Links (both pages)

Appbar nav and `ul.hk-related`: the landing page, the memo (ideas only, if `docs/memos/<id>.html` exists), the other page
(`../decks/<id>.html` or `../papers/<id>.html`), `../decks/index.html`, `../papers/index.html`. The current page gets `aria-current="page"` in the appbar.
On the landing page, add "Slide deck" and "White paper" to the appbar nav only (keep an existing "Slide show" link; add "White paper" beside it).
The indexes already link every `<id>.html`; do not edit them.

## Checks (from the repository root; all must say 0 problems)

```sh
G=house/guards; L="docs/decks/<id>.html docs/papers/<id>.html"
for g in h1 words token type; do python3 -I $G/${g}_guard.py $L; done
python3 -I $G/one_label_guard.py --labels house/bci-labels.txt $L
python3 -I $G/terms_guard.py --terms house/bci-banned-terms.txt $L
(cd docs && python3 -m http.server <PORT> --bind 127.0.0.1) &   # stop it later by its own process id
export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers; U="http://127.0.0.1:<PORT>/decks/<id>.html http://127.0.0.1:<PORT>/papers/<id>.html"
for g in layout one_accent look; do python3 -I $G/${g}_guard.py $U; done
python3 -I $G/tap_guard.py $U; python3 -I $G/tap_guard.py $U --width 1440
```
Then look at 1440 and 390, light and dark, and print the deck landscape (one slide per page) and the paper on A4 and Letter.
Fix at the source; never loosen a guard. Do not edit `deck.css`, `paper.css` or `deck.js`: report a kit gap instead.
