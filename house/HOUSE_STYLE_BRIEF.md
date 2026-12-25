# Brief: redesign a page in the house style

Hand this file to any thread that is redesigning pages of this site. It is self-contained: everything it names lives in
this repository. The landing page (`docs/index.html`) is the worked example. Read it, its source and its design record
before you start.

## What the style is

- **Calm ink on warm paper.** Ink `--ink` on paper `--paper`, cards `--card`, quiet rules `--line`. Dark mode follows
  `data-theme="dark"` or the system setting.
- **Rust (`--rust`) marks one thing per page:** the single part in focus, usually the focus part of the drawing. Never
  use it for status, results, warnings, emphasis or links. Links are ink and underlined.
- **No green, blue, indigo, purple or neon. No gradients, glow or stock photos.**
- **Fonts:** Source Serif 4 for headings and reading text, the UI sans for labels, mono for small metadata. All come
  from the kit's `fonts.css`.
- **One hand-drawn isometric line drawing per page**, made with drawkit. The page is built around it. It is the
  "custom handcrafted illustration".
- **Plain English.** Everyday words first. Every sentence is 25 words or fewer. A technical term only appears with its
  meaning right next to it.
- **Honest evidence.** Every figure carries exactly one evidence label. Gaps are drawn as gaps: hatched, dashed, and
  in words, never 0.

## Where the pieces are

| What | Where |
|---|---|
| Design tokens, components, premium layer, fonts (MIT) | `docs/sd-kit/house-kit/` (`tokens.css`, `components.css`, `premium.css`, `premium.js`, `fonts.css`, `drawkit/drawkit.css`) |
| Drawing library (Python, standard library only) | `scripts/house_drawkit/` (`Scene`: `box`, `slab`, `cyl`, `tube`, `path`, `flat`, `ghost`, `halo`, `callout`, `figure`) |
| Example drawing | `scripts/landing_drawing.py` |
| Example page source and build | `house/index.src.html` and `scripts/build_landing_house.py`, which write `docs/index.html` |
| Page-only CSS and JS example | `docs/sd-kit/house-kit/landing.css` and `landing.js` (tokens only, no raw colours or sizes) |
| Guards | `house/guards/` |
| Banned words list | `house/bci-banned-terms.txt` (keep it outside `docs/`) |
| Evidence labels | `house/bci-labels.txt`: **Measured**, **Planning estimate**, **Assumed** |
| Design record, with every reviewer finding so far | `house/LANDING_DESIGN.md` |

Evidence labels map one-to-one onto the project's tiers:

| Label | Project tier |
|---|---|
| Measured | `verified_primary_public` |
| Planning estimate | `in_silico_engineering_model` |
| Assumed | `illustrative_commercial_model` (example money and time figures) |
| Illustrative | a drawing that shows no numbers |

A signature drawing with no numbers is "Illustrative". A drawing that shows example numbers is "Assumed";
one that shows computed numbers is "Planning estimate". `scripts/relabel_evidence.py --check` keeps every page on these.

## Order of work (for each page)

1. **Read** the page you are replacing, its data, and the landing page as the quality bar.
2. **Three concepts.** Write three short concepts. For each, name the one thing in focus (the rust mark) and the
   signature drawing. Pick one, then critique and revise it twice in writing. Record all of this in
   `house/<PAGE>_DESIGN.md`.
3. **Draw first.** Write `scripts/<page>_drawing.py` with drawkit:
   - one `Scene`;
   - solids;
   - exactly one focus part;
   - lettered callouts;
   - anything not done yet drawn as a `ghost` with a `state="notrun"` callout;
   - `figure(title, label, n, caption)` with one label from the approved three and a plain caption.
4. **Build from kit pieces only.** The frame is:
   - `hk-appbar`;
   - `hk-where` ("you are here" strip);
   - `hk-board`, containing `__body` and `__side`;
   - `hk-kicker`;
   - an `h1` with an italic turn in ink;
   - the drawing;
   - `hk-counts`, where a not-run count is a hatched `data-state="notrun"` cell with words;
   - `hk-panel` cards with `hk-rows`.

   Long tables use `hk-tfold`. Add no inline styles, raw hex values or raw font sizes; if you need page CSS, use
   tokens only. Load order in `<head>`:
   1. the page's existing CSS;
   2. kit `fonts.css`, `tokens.css`, `components.css`, `drawkit.css`, `premium.css`;
   3. page CSS;
   4. `premium.js`, without `defer`.
5. **Keep what the site needs.** Every page keeps `sense-cmdk.js` and `sense-cloud.js`, plus `#sense-account-pill`,
   `#sense-save-modal` and `#sense-shared-run-banner`. Keep every id and class the tests click (see
   `tests/verify_bci_atlas.py`). Never weaken a test to pass. If a test checks wording you changed for plain
   English, change it to check behaviour (for example a `data-state`), and say so.
6. **Fast guards while building**, then all of them:

   ```sh
   G=house/guards
   python3 -I $G/h1_guard.py docs/<page>.html
   python3 -I $G/words_guard.py docs/<page>.html
   python3 -I $G/one_label_guard.py docs/<page>.html --labels house/bci-labels.txt
   python3 -I $G/terms_guard.py --terms house/bci-banned-terms.txt docs/<page>.html docs/sd-kit/house-kit
   python3 -I $G/token_guard.py docs/sd-kit/house-kit docs/<page>.html
   python3 -I $G/type_guard.py docs/sd-kit/house-kit docs/<page>.html
   # browser guards need the real app server (python3 gateway.py, then the page URL)
   export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
   for g in layout one_accent look; do python3 -I $G/${g}_guard.py http://127.0.0.1:<port>/<route>; done
   python3 -I $G/tap_guard.py <url>; python3 -I $G/tap_guard.py <url> --width 1440
   python3 -I $G/length_guard.py <url> --budget 12
   ```

   Then run the project suites:
   - `python3 tests/verify_bci_atlas.py`
   - `python3 tests/verify_fullstack_production.py`
   - `python3 scripts/audit_platform_release.py`

   Check for no sideways scroll at 390, 800, 1100, 1280 and 1440.
7. **Screenshots** at 1440 and 390, light and dark, at device scale 2. Compare them with the landing page's first
   screen.
8. **Review loop.** Start three fresh reader agents each round, given only the page, its screenshots and (for the
   journalist) the data files:
   - a new engineer: can I tell what this is, what state it is in and what to do next in one minute?
   - a non-native plain-English reader: is any word jargon, an abbreviation or a code?
   - a sceptical medical-device journalist: does any number, label or drawing claim more than the data?

   Fix, then run a new round with new readers. Repeat until every score is 9 or more. Record the scores per round in
   the design record. Say that agents played the readers; never call them independent people.
9. **One privacy and claims review** before you commit:
   - no personal names or internal codes;
   - one label per figure;
   - gaps drawn as gaps;
   - no approval, sales or measured claims for our ideas;
   - claims about real companies no stronger than `docs/atlas_data/*.json`.

## Lessons the landing page's 13 review rounds taught (apply from the start)

- Say **who runs the site and what it is** right under the headline, including the conflict of interest. For example:
  "We plan brain-device companies. Reading is free. We raise money for our ideas, so we are not an independent judge."
- Keep **our 15 ideas and the 23 real companies apart** in every count. Write "23 real, 15 ours", never "38 companies".
  Say the idea names are made-up working names.
- **One main next step** per page, as a single primary button. Everything else is secondary.
- **Regulatory words:** say "allowed for sale by the US regulator (FDA)". Spell out FDA in every box a reader might
  read alone. Never write "FDA-cleared" or "FDA-approved" about our ideas. State each real company's actual status
  from the data. Never imply approval where the data says it is still being tested.
- **Models:** call them "our calculation" or "our rough estimate". Show the rule and its uncertainty, and say who chose
  the uncertainty. Make the verdict agree with the range. Use one word for a threshold ("line") throughout. Never
  present a model result as a safety pass.
- **Sources:** "Measured" only for public sources. Our own notes are "our research notes", not "company files".
- **Plain words:**

  | Instead of | Say |
  |---|---|
  | trial | test in people |
  | billing code | treatment insurers already pay for |
  | mW, MRI, OS, EEG, ICU | spell them out on first use |

  Avoid idioms ("asks of you"), "studio", and stacked numbers without meaning.
- **Drawings:** a gap marker must say it is not a place or part. Captions describe only what the drawing shows.
- **Kit pieces stay as the kit defines them:** "FIG. 1", "Magnify", the progress strip, and the fold control.

## Git

- Work on a feature branch and never push to `main`.
- Add files by name.
- End commits with the session's attribution trailer.
- Put no AI model names in content or commits.
- Open no pull request unless asked.
