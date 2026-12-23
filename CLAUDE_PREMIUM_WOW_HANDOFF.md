# Claude Handoff Brief: Sense.Silicon / NeuroForge BCI — Premium Wow Design, Data Visualization, 2.5D Illustration & Product UX Pass

> **Quick-Start Prompt to Paste into Claude:**
> *"Read `CLAUDE_PREMIUM_WOW_HANDOFF.md` in `C:\Users\mehta\.gemini\antigravity\scratch\bci-startup-factory` completely before making any edits. Execute all 5 workstreams cleanly using the existing Sense.Silicon Coffee Espresso & Warm Cream design system, plain everyday zero-background English, and Signal Desk UI icons/components. After editing, run all 3 verification suites (`scripts/audit_platform_release.py`, `tests/verify_bci_atlas.py`, and `tests/verify_fullstack_production.py`) plus DPR-2 desktop (`1440x900`) and mobile (`390x844`) visual checks until everything passes with 0 errors, 0 broken links, 0 clichés, and 0px mobile overflow."*

---

## 1. Repository Overview & Current Verified State

- **Local Path:** `C:\Users\mehta\.gemini\antigravity\scratch\bci-startup-factory`
- **Branch / Head:** `main` (synced with `origin/main` at commit `a653d74`)
- **Stack:** Zero-dependency Python HTTP/FastAPI-compatible gateway (`gateway.py`, `run_neuroforge.py`), SQLite persistence (`packages/bci_platform_store.py`), static/hybrid HTML+CSS+Vanilla JS frontend (`docs/`), and Playwright + Python release verification (`tests/`, `scripts/`).
- **Current Audited Footprint (`111` primary HTML pages, `0` broken links, `0` clichés):**
  - **27 Flagship Hubs & Interactive Workbenches** in `docs/`:
    - Front Door: `docs/index.html`
    - Platform & Solution Guide: `docs/BCI_PLATFORM_SOLUTION.html`
    - Community & Team Workspaces: `docs/BCI_COMMUNITY_HUB.html`
    - Pricing, Pilots & Seed Portal: `docs/BCI_PRICING_PILOT.html`
    - 8-Module First-Principles Course: `docs/BCI_FIRST_PRINCIPLES_COURSE.html`
    - SOTA White Paper (with 2026–2031 Horizon): `docs/BCI_FIRST_PRINCIPLES_WHITEPAPER.html`
    - 15-Chapter Flagship White Paper: `docs/BCI_ATLAS_WHITEPAPER.html`
    - All 18 Core Rules & 38 Companies (5-Whys): `docs/BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html`
    - Interactive Engineering & Payer Labs: `BCI_ASIC_FLOORPLANNER.html`, `BCI_REIMBURSEMENT_PAYER.html`, `BCI_PHYSICS_SAFETY_BENCH.html`, `BCI_DECODER_DRIFT_LAB.html`, `BCI_CYBER_PRIVACY_AUDITOR.html`, `BCI_CLINICAL_OR_LIFECYCLE.html`, `BCI_CAPITAL_HOSPITAL_ROI.html`, `BCI_FDA_TRIAL_PLANNER.html`, `BCI_VENTURE_GRADER.html`
    - Deal Room & Intelligence Hubs: `BCI_INTELLIGENCE_ATLAS.html`, `BCI_HEAD_TO_HEAD.html`, `BCI_PATENT_SCIENCE_RADAR.html`, `BCI_KNOWLEDGE_GRAPH.html`, `BCI_EXECUTIVE_SCORECARD.html`, `BCI_MA_EXIT_MATCHMAKER.html`, `BCI_90DAY_LAUNCH_PLANNER.html`, `BCI_DEVELOPER_MCP_CONSOLE.html`, `BCI_PLAIN_GLOSSARY.html`
  - **44 Presentation-Ready Slide Decks** in `docs/decks/`:
    - 6 Master Decks (`conference-big-picture-deck.html`, `platform-fundraising-deck.html`, `studio-investor-deck.html`, `hospital-acquirer-deck.html`, `technical-regulatory-deck.html`, `real-world-hard-questions-deck.html`)
    - 15 NeuroForge Studio Startup Decks (`spikelink-os.html`, `venolink-stent.html`, `cortexfilm-studio.html`, etc.)
    - 23 External Peer Briefing Decks (`neuralink.html`, `synchron.html`, `precision-neuroscience.html`, `paradromics.html`, `ceribell.html`, `insightec.html`, etc.)
    - Directory: `docs/decks/index.html`
  - **38 Standalone Diligence Memos** in `docs/memos/` (`15` studio + `23` peers) + `docs/memos/index.html`
  - **Canonical Data:** `docs/atlas_data/startups.json` (all 38 companies with `coordinates_2x2`, `playbook`, `regulatory_pathway`, `stage_summary`, `provenance`) plus patent, literature, clinical trial, and CMS billing JSON datasets in `docs/atlas_data/`.
  - **Shared Frontend Kit (`docs/sd-kit/`):**
    - `tokens.css`, `fonts.css`, `signal-desk-ui.css`, `bci-sense-board.css`
    - `sense-cmdk.js` (universal `New Here? 6 Plain Facts` zero-background drawer + `⌘K` Quick Jump)
    - `sense-cloud.js` (persistent Live Workspace Account Pill, Visual Save & Share Modal, `?run=<id>` Shared Run Banner + 1-click Forking, cross-tab theme sync, live footer status)
    - **160+ SVG Icons** in `docs/sd-kit/icons/` (e.g., `cpu.svg`, `compass.svg`, `scale.svg`, `shield-check.svg`, `chart.svg`, `line-chart.svg`, `scatter.svg`, `gauge.svg`, `flow.svg`, `layers.svg`, `pulse.svg`, `thermometer.svg`, `building.svg`, `briefcase.svg`, `team.svg`, `verified.svg`, `warning.svg`, `view-3d.svg`, etc.)
    - **7 Bespoke 2.5D Illustrations** in `docs/sd-kit/illustrations/`:
      1. `platform_01_shared_core.jpg` — Shared 80% core feeding silicon, surgical, hospital-pay, and monograph workstations
      2. `course_01_skull_barrier.jpg` — 5 brain depth layers cutaway (scalp → ultrasound → vein → surface → deep cortex)
      3. `course_02_chip_heat_wall.jpg` — Exploded coin-sized titanium implant & 2.0 °C thermal contours
      4. `course_03_hospital_to_home.jpg` — 5-room Lab-to-Home isometric diorama
      5. `course_04_soft_threads_scar.jpg` — Rigid needle scar buildup vs. flexible threads
      6. `course_05_closed_loop_stim.jpg` — Directional electrode lead & charge-balanced stimulation
      7. `course_06_titanium_mri_seal.jpg` — Watertight titanium/ceramic capsule cutaway

---

## 2. Non-Negotiable Design, Copy & Engineering Guardrails

Do **NOT** violate any of these rules during the Premium Wow pass:

### A. Visual Palette (Sense.Silicon — Coffee Espresso, Warm Cream & Burnt Rust)
- **Light Mode (default `research-light`):**
  - Page canvas: Warm Cream (`#f3ede2`), Paper cards (`#fbf7f0`), Sand insets (`#ece4d5`)
  - Primary Ink / Espresso bands: Coffee Espresso (`#241c17`, `#3a2e26`)
  - Primary Accent: Burnt Rust (`#9a4a22`, dark rust `#6e3214`)
  - Warm Highlight on Espresso: Peach (`#e3b98f`)
- **Dark Mode (`research-dark`):** Preserve full dark-mode readability (WCAG contrast ≥ 10:1 verified by `tests/verify_bci_atlas.py`).
- **Strictly Forbidden Colors:** No cold SaaS blue/indigo/purple gradients, no neon cyan/magenta, no generic Tailwind green/emerald badges. Express status using Coffee Espresso, Burnt Rust, Sand, and clean typographic/double-border callouts.

### B. Zero-Background Plain-English Copy Standard
- **Assume zero medical, electronics, or finance background.** Every headline, chart label, and callout must make instant sense to a smart non-specialist.
- **Zero Clichés:** `scripts/audit_platform_release.py` automatically fails on cliché hits. Never use words like *"unlock"*, *"paradigm shift"*, *"game-changer"*, *"revolutionize"*, *"seamless"*, *"cutting-edge"*, *"disruptive"*, *"synergy"*, *"holistic"*, *"leverage"* (as a buzzword), or *"next-generation"*.
- **Zero Analogies:** Explain physical and commercial mechanisms directly (e.g., *"skull bone resists electricity 80× more than brain fluid, spreading currents sideways"* — never *"like listening through a brick wall"*).
- **Truth-in-Evidence Honesty:** Always keep clear boundaries between `verified_primary_public` (FDA/CMS/ClinicalTrials.gov), `in_silico_engineering_model` (our 15 studio safety models), and `illustrative_commercial_model` (revenue/exit scenarios). Never claim our 15 studio concepts have FDA clearance or audited revenue.

### C. Preservation Contract (Do Not Break Existing Tests or Live Backend)
Keep these DOM IDs, classes, and behaviors intact so all automated suites continue passing 100%:
- `docs/index.html`: `#nsThemeBtn`, `#ns-role-panel`, `.ns-role-btn`, `#wb-layers`, `#wb-power`, `#ns-search`, `#ns-search-results`, `#sr-count`, `.hub-card`, `.ns-pillar-btn`, `#ns-hub-grid`, `#sd-footer-status`.
- `docs/BCI_COMMUNITY_HUB.html`: `#btn-demo-bootstrap`, `#cm-user-badge`, `#runs-list`, `#org-members-list`, `#inv-email`, `#btn-invite-member`, `#inv-status`, `#btn-export-audit`.
- `docs/decks/platform-fundraising-deck.html`: `#btnNext`, `#seed-pilot-form`, `#sp-name`, `#sp-email`, `#sp-org`, `#sp-status`.
- Global scripts: Keep `sense-cmdk.js` and `sense-cloud.js` loaded on all pages; never remove `#sense-account-pill`, `#sense-save-modal`, or `#sense-shared-run-banner`.
- Mobile guard: Maintain `0px` horizontal overflow at `390×844` viewport across all flagship pages.

---

## 3. Detailed 5-Workstream "Premium Wow" Upgrade Plan

### Workstream 1 — Flagship Landing Pages & SaaS Product UX
**Targets:** `docs/index.html`, `docs/BCI_PLATFORM_SOLUTION.html`, `docs/BCI_COMMUNITY_HUB.html`, `docs/BCI_PRICING_PILOT.html`

1. **Above-the-Fold Editorial Craft (`docs/index.html`)**:
   - Elevate the 2-column hero with subtle architectural gridlines in the espresso header backdrop, crisp interactive metric micro-badges (`38 Companies · 44 Decks · 22 Human Trials · 27 Patent Families`) aligned under the CTAs, and an interactive hover/zoom lightbox on the 2.5D shared-core artwork (`platform_01_shared_core.jpg`).
   - Add a **Live Interactive Mini-Preview Strip** inside the 3-Panel 2.5D Visual Showcase so hovering or clicking each card reveals a real quantitative readout (e.g., *Layer 4 Surface Sheet: 30-day FDA path · 28 mW · +$4,820 hospital margin*).
   - Upgrade the **4-Pillar Directory** so each `.hub-card` displays a clean category tag (`LAB`, `DEAL ROOM`, `COURSE`, `ENTERPRISE`), estimated time or output badge (e.g. `Live Calculator`, `Print PDF`, `Save & Share`), and crisp `sd-kit/icons/*.svg` icon framing.
2. **Product UX Polish Across Workbenches**:
   - Ensure all 7 cloud-connected workbenches (`BCI_ASIC_FLOORPLANNER.html`, `BCI_REIMBURSEMENT_PAYER.html`, `BCI_PHYSICS_SAFETY_BENCH.html`, `BCI_DECODER_DRIFT_LAB.html`, `BCI_CYBER_PRIVACY_AUDITOR.html`, `BCI_CLINICAL_OR_LIFECYCLE.html`, `BCI_HEAD_TO_HEAD.html`) have consistent top-bar spacing, instant visual state feedback when sliders move (smooth SVG gauge transitions), and clear plain-English "Pass / Fail Limit" callout cards.
3. **Community & Pricing Conversion UX**:
   - In `BCI_COMMUNITY_HUB.html`: add a live filter/search box above Saved Runs (`Filter by Silicon / Payer / Physics`), visual avatars/monograms for org members, and a 1-click **"Share Workspace Invite Link"** copy button.
   - In `BCI_PRICING_PILOT.html`: add a clean interactive **Team Size / ROI Estimator** slider showing how much lab/diligence engineering time the shared platform saves vs. building in-house.

---

### Workstream 2 — Rich Custom SVG Charts, Graphs, Diagrams & Iconography
**Targets:** `docs/index.html`, `docs/BCI_PLATFORM_SOLUTION.html`, `docs/BCI_FIRST_PRINCIPLES_WHITEPAPER.html`, `docs/decks/conference-big-picture-deck.html`, `docs/decks/platform-fundraising-deck.html`, and all 38 startup memos/decks.

Replace any dense text-only blocks with **purpose-built, responsive, inline Coffee & Cream SVG visualizations** (never use external CDN chart libraries—keep everything 100% self-contained and offline-capable):
1. **Interactive 2×2 Modality Landscape Scatter Chart** (`Invasiveness 0–100` vs. `Signal Clarity 0–100`): Plot all 38 companies from `docs/atlas_data/startups.json` with hover tooltips showing company name, regulatory path, and click-to-open Memo/Deck. Highlight our 15 studio ventures in Burnt Rust (`#9a4a22`) and the 23 external peers in Coffee Espresso (`#3a2e26`).
2. **Hospital Margin Waterfall Charts (SVG)**: Visual step-by-step bars showing `Medicare Base DRG` + `NTAP Add-On` − `Implant Price` − `Operating Room Cost` = `Net Hospital Margin` (positive vs. negative).
3. **Thermal & Power Budget Stacked Bars (SVG)**: Visual comparison of `Uncompressed Radio (118 mW — FAILS 2.0 °C)` vs. `18× On-Chip Compression (22.8 mW — SAFE)` with a clear dashed `35 mW` safety threshold line.
4. **3-Wave Cash Ladder & 2026–2031 Horizon Gantt Diagrams (SVG)**: Crisp multi-track visual timelines with milestone diamonds and clear axis ticks.
5. **Consistent Signal Desk Iconography**: Use `docs/sd-kit/icons/*.svg` via `<span class="sd-ico">` across every section header, KPI card, diagram legend, and slide kicker—never mix raw emojis (`🚀`, `🔥`, `💡`) into the UI.

---

### Workstream 3 — Bespoke 2.5D Isometric Architectural Illustrations
**Location:** `docs/sd-kit/illustrations/`

We already have **7 high-resolution 2.5D illustrations** (`platform_01_shared_core.jpg`, `course_01_skull_barrier.jpg` through `course_06_titanium_mri_seal.jpg`).

1. **Maximize Existing 7 Artworks Across All 38 Startups**:
   - Map each startup's `modality` to its matching bespoke 2.5D illustration so every startup Memo and Keynote Deck displays a rich, context-accurate architectural hero visual:
     - `intracortical` → `course_04_soft_threads_scar.jpg`
     - `ecog` / `surface` → `course_01_skull_barrier.jpg`
     - `endovascular` / `stent` → `course_06_titanium_mri_seal.jpg`
     - `tfus` / `ultrasound` → `course_05_closed_loop_stim.jpg`
     - `eeg` / `noninvasive` / `optical` → `course_03_hospital_to_home.jpg`
     - `silicon` / `asic` / `platform` → `course_02_chip_heat_wall.jpg` or `platform_01_shared_core.jpg`
2. **If Generating Additional 2.5D Illustrations** (e.g., for `BCI_COMMUNITY_HUB.html`, `BCI_PRICING_PILOT.html`, or new modality deep dives):
   - Follow this exact art direction so every image looks part of one museum-grade series:
     > *"Clean 2.5D isometric architectural technical illustration in warm editorial monograph style. Fine Coffee Espresso (#241c17) architectural ink linework, Warm Cream (#f3ede2 / #fbf7f0) paper background, subtle Burnt Rust (#9a4a22) and muted brass/copper (#c98a5b) material accents. Soft studio daylight, crisp cutaway cross-sections, zero text labels baked into image, zero neon, zero sci-fi glow, high detail, 16:9 composition."*

---

### Workstream 4 — Systematic "Premium Wow" Upgrade Across ALL 38 Startups (38 Memos + 38 Company Decks + 6 Master Decks)
**IMPORTANT:** Do **not** hand-edit 76 individual HTML files! Write or extend Python generator scripts (`scripts/generate_peer_decks_and_wire_cloud.py` and a companion memo/studio-deck enhancer script) driven directly by `docs/atlas_data/startups.json` so all **38 companies** (`15` NeuroForge studio + `23` external peers) stay 100% consistent and maintainable.

Upgrade **every single one of the 38 company Memos (`docs/memos/<id>.html`) and 38 company Decks (`docs/decks/<id>.html`)** with:
1. **Modality-Matched 2.5D Illustration Hero Frame**: Clean framed 2.5D visual on Slide 1 (cover) and at the top of each Memo, with a plain-English caption.
2. **Per-Startup Mini 2×2 Position Chart (Inline SVG)**: Plots this specific startup (large Burnt Rust dot with halo) against all other 37 peers (muted espresso dots) on `Surgical Depth (0–100)` vs. `Signal Clarity (0–100)` so any investor immediately sees *where* the company sits in the entire industry!
3. **5-Dimension Visual Diligence Scorecard Bar (Inline SVG)**: Clean horizontal Coffee & Cream bars for *Signal Clarity*, *Surgical Simplicity*, *Regulatory Speed*, *Hospital Margin Readiness*, and *Evidence Maturity* (explicitly labeled as `verified_primary_public` vs. `in_silico_engineering_model`).
4. **Next 3–5 Year Outlook (2026–2031) Strip**: Clear 3-milestone horizontal timeline tailored to the company's modality & regulatory pathway (2026–2027 → 2027–2029 → 2029–2031).
5. **Interactive Action Footer on Every Memo & Deck**: Direct buttons to `Compare Head-to-Head →`, `Test Chip Heat →`, `Model Hospital Pay →`, and `Save & Share in Team Workspace →`.
6. **Master Deck Polish (`conference-big-picture-deck.html`, `platform-fundraising-deck.html`, `studio-investor-deck.html`, `hospital-acquirer-deck.html`, `technical-regulatory-deck.html`, `real-world-hard-questions-deck.html`)**: Ensure every slide has either a custom SVG diagram, data table, or 2.5D illustration—zero walls of text—and uniform Stage Mode / Grid (`G`) / Fullscreen (`F`) / Speaker Notes (`N`) / Print PDF controls.

---

### Workstream 5 — Distributable Executive White Papers
**Targets:** `docs/BCI_FIRST_PRINCIPLES_WHITEPAPER.html`, `docs/BCI_ATLAS_WHITEPAPER.html`

1. **Magazine / Monograph Layout Polish**:
   - Crisp pull-quotes, numbered figure captions, clean two-column law/comparison grids, and interactive hover highlights on SVG diagrams.
   - Ensure `BCI_ATLAS_WHITEPAPER.html` also has the sticky Quick-Jump Pill Rail, 1-click Copy Section Link buttons, Account Pill (`sense-cloud.js`), and the 2026–2031 Horizon link so both white papers feel like sibling editions of the same flagship publication.
2. **Boardroom Print-to-PDF Perfection**:
   - Test `@media print` layout (`break-inside: avoid` on figures/tables/callouts, clean margins, no sticky bars or interactive buttons leaking into printed pages).

---

## 4. Mandatory Verification & Visual QA Checklist

Before concluding, run **all 4 verification gates** from `C:\Users\mehta\.gemini\antigravity\scratch\bci-startup-factory` and fix any issues until all pass with exit code `0`:

1. **111-Page Release Audit (Broken Links, Clichés, CSS, Zero-Bg Primer, 13 CLI Commands):**
   ```powershell
   python scripts/audit_platform_release.py
   ```
   *Required:* `"status": "PASS"`, `broken_links: 0`, `cliche_hits: 0`, `missing_sense_css: 0`, `missing_zero_bg_primer: 0`.

2. **Playwright 7-Layer Atlas & WCAG Contrast E2E:**
   ```powershell
   python tests/verify_bci_atlas.py
   ```
   *Required:* `"status": "PASS"`, light & dark contrast passing.

3. **Full-Stack Live Backend + Browser Production E2E:**
   ```powershell
   python tests/verify_fullstack_production.py
   ```
   *Required:* `[PASS] Full-stack production E2E verified (Security Headers + Demo Org + Shared Run Banner + Fork + Audit CSV + Seed Deck Pilot Lead)`.

4. **DPR-2 Visual QA & Mobile `390px` Zero-Overflow Verification:**
   - Capture and visually inspect DPR-2 (`device_scale_factor=2`) screenshots at `1440×900` (desktop) and `390×844` (mobile) for:
     - `docs/index.html` (Hero, 2.5D Showcase, 2×2 Scatter Chart, 4-Pillar Directory, Footer)
     - `docs/BCI_FIRST_PRINCIPLES_WHITEPAPER.html`
     - `docs/decks/conference-big-picture-deck.html` & `docs/decks/platform-fundraising-deck.html`
     - At least 1 studio startup deck (`docs/decks/spikelink-os.html`), 1 peer deck (`docs/decks/neuralink.html`), and 1 diligence memo (`docs/memos/neuralink.html`)
   - Confirm `document.documentElement.scrollWidth - document.documentElement.clientWidth <= 0` on `390px` mobile and `0` console/JS errors across every checked page.

5. **Git Commit & Push (on Windows):**
   ```powershell
   git status -sb
   git add -A
   git commit -m "feat(premium-wow): rich SVG charts, 2.5D artwork parity across all 38 startups, and executive UX polish"
   git -c http.sslBackend=openssl push origin main
   ```

---

## 5. Premium Visual Layer — How to Regenerate (added by the Premium Wow pass)

All new visuals are generated from `docs/atlas_data/*.json` and are idempotent (re-running gives byte-identical pages). Injected blocks sit between `<!-- pw:NAME:start/end -->` markers in HTML and `/* pw:NAME:start/end */` markers inside `<style>`.

```bash
python scripts/enhance_startup_pages.py   # 38 memos + 38 company decks: 2.5D hero, 2x2 position chart, scorecard, 2026-2031 outlook, action footer
python scripts/build_premium_visuals.py   # landing page, platform guide, both white papers, 7 workbench limit strips
python scripts/enhance_master_decks.py    # 4 static master decks: per-slide visuals + speaker notes (N)
python scripts/plain_headings_pass.py     # plain-English headings + doubled-word cleanup (run after the generators)
python scripts/insert_spot_art.py         # hand-drawn spot illustrations beside chapter headings and on every master-deck slide
```

- Hand-drawn illustration and icon library: `scripts/spot_art.py` (17 drawings, 16 line icons, coloured only by CSS so dark mode follows).
- Heading rule: every heading must make sense read alone, in everyday words, with no acronyms or insider terms. Add new rewrites to `HEADINGS` / `SUB_EXACT` in `plain_headings_pass.py`.

- Shared styles: `docs/sd-kit/premium-wow.css` (coffee scale `--pw-c900 … --pw-c100`, rust reserved for one accent per chart).
- Shared SVG builders: `scripts/premium_svg.py` (scatter, scorecard, outlook, hbar, flow).
- Community Hub and Pricing additions (run filter, member monograms, invite link, savings estimator) are edited in place in those two pages.

### House finish (borrowed from the Sense to Silicon house style)

`docs/sd-kit/house-finish.css` is linked LAST on every page by `python scripts/apply_house_finish.py` (idempotent; re-run after adding pages).
It sets the binding palette (light #211a16 ink / #9b4019 rust / #f4ede1 page / #fbf8f2 paper / #8f7d69 rules; dark #0f0b09 page / #ef8a57 rust / #f1e6d6 ink),
the three house fonts bundled in `sd-kit/fonts/` (Fraunces display cut, Inter Tight, JetBrains Mono; licences alongside), light Fraunces headlines,
mono kickers, quiet buttons with no rust fills, ink underlined links, hairline cards with one sheet shadow, and neutral status badges.
Rust marks only the one thing in focus. `docs/ux-kit/` holds the gateway chrome so the 40 gateway pages are styled on static hosting too.

## 6. Landing page built with the house method

- Source: `house/index.src.html`. Build: `python3 scripts/build_landing_house.py` writes `docs/index.html` (drawing from
  `scripts/landing_drawing.py`, tool rows from the TOOLS list in the build script). Never edit `docs/index.html` by hand.
- Kit (MIT, vendored): `docs/sd-kit/house-kit/` (CSS, fonts, `premium.js`); page code `landing.css` and `landing.js` sit beside it.
  Drawing kit: `scripts/house_drawkit/`. Guards: `house/guards/`.
- Project lists: `house/bci-banned-terms.txt` (kept out of `docs/`) and `house/bci-labels.txt`
  (Public record = verified_primary_public, Our calculation = in_silico_engineering_model, Teaching picture = illustrative_commercial_model).
- Guards: `python3 -I house/guards/<name>_guard.py docs/index.html` for h1, words, token, type, terms (`--terms`), one_label (`--labels`);
  browser guards take the served URL (run the gateway, then `http://127.0.0.1:<port>/home`) with `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`.
- Design record and reader scores: `house/LANDING_DESIGN.md`.
- The role picker, heat check, tool table and search now live on `docs/explore.html` (`/explore`); the home page is the guide only. The heat check marks the over state with `data-state="over"` on `#wb-output`.
