# The three most-opened pages after the home page: design record (house method)

The home page (`docs/index.html`) and Explore (`docs/explore.html`) were already built on the house kit
(`house/LANDING_DESIGN.md`). This pass covers the three pages the home page sends people to most:
its first button ("Start here: a four-step tour") and two of its app-bar links ("Where devices sit", "Companies").

| Page | How it looked before this pass |
|---|---|
| `docs/BCI_PLATFORM_SOLUTION.html` (the four-step tour) | Espresso slab hero, Title Case, about 12 rust marks (buttons, step boxes, chart bars, a rust left-border card), 12.5px bar links, light only. |
| `docs/memos/index.html` (Companies) | Old Signal Desk frame: espresso band with a rust top edge, 38 links in rust, 11px bar links, light only, no figure. |
| `docs/BCI_INTELLIGENCE_ATLAS.html` (Where devices sit) | A long data page (38 company cards, trials, patents). About 900 rust or rust-dark marks, 3,381 text runs under 14px, about 600 targets under 44px, light only. |

Evidence labels: the project's own three (`house/bci-labels.txt`): Public record, Our calculation, Teaching picture.
When unsure, the lower label was used.

## Platform page: three directions

- **A. Editorial tour (picked).** Paper hero, the headline's last clause in italic, and beside it a drawing of the four steps
  as four stations on one floor. Focus (the one rust mark): station 2, the body-limit check.
- **B. Board.** The home page's board layout, with the evidence labels in a side panel. Repeats the home page; says less about the tour.
- **C. Gate list.** The page as four gates that must pass. Strong for engineers, but it hides the page's cards and table.

Why A: the page is "the four-step tour", so the drawing is the tour itself. It keeps every section and sentence in place.

## Companies page: three directions

- **A. Count first, then the two lists (picked).** A hand-made chart, one square per memo, grouped by the kind of device in
  `atlas_data/startups.json`, then the two existing lists. Focus: the outline round our 15 ideas.
- **B. Card grid.** One card per company. Adds words a reader must scan, and the page has no text for each card.
- **C. One table.** Name, kind, ours or real. Clear, but it loses the page's two headings.

Why A: the reader's first question is "which of these are real and which are ideas?" The squares answer it at a glance.

## Atlas page: three directions

- **A. Frame pass (picked).** Keep the page; fix its bar, type floor, tap targets and dark mode, and make the depth
  cross-section its labelled figure. Focus: the layer the reader picks.
- **B. Full rebuild on the board.** Too much risk to the many browser checks in `tests/verify_bci_atlas.py` that read this page, in one pass.
- **C. Split into chapters.** Changes the page's structure and links; out of scope.

Why A: it brings the page into line without touching its data, words or test hooks.

## What was built

- `docs/sd-kit/house-pages.css` and `docs/sd-kit/house-theme.js`, wired by `scripts/build_house_pages.py` (Platform, Atlas).
  `scripts/apply_house_finish.py` now keeps `house-finish.css` just before this layer.
- `scripts/platform_drawing.py`: the Platform drawing (house drawkit), labelled Teaching picture.
- `scripts/build_static_atlas_site.py --index-only` writes the Companies page on the house kit, with `docs/sd-kit/memos-index.css`.
- No sentence, heading, number or claim was changed. Captions and labels were added.

## Not done in this pass

- Platform, section 03B: the three charts drawn by `scripts/build_premium_visuals.py` still have 10 to 12px labels.
  Raising them in CSS makes labels collide, so the fix belongs in that generator's drawings.
- Atlas: 276 chart labels inside SVG drawings are under 14px, and about 100 chart points (SVG groups) are under 44px.
  The page is also about 190 phone screens long (168 before this pass, as bigger targets add height); the budget is 12.
