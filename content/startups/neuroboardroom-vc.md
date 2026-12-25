# NeuroBoardroom VC

> **Category:** Clinical & Operations Software
> **Summary:** Venture runway, non-dilutive grant use, and founder-ownership gate checker that tests whether a brain-computer interface startup's cash will outlast its next FDA milestone.
> **Primary API Endpoint:** `POST /api/boardroom/memo`
> **Live Path:** `/p/neuroboardroom-vc/`

## 1. Step-by-step questions on why brain-computer interface startups run out of cash before clearing their next FDA milestone

- **Why 1 — Why do promising brain-computer interface (BCI) companies stall or fold between Seed and Series B even when their device works on the bench?** Class III implantable medical devices require years of pre-clinical animal testing, biocompatibility studies, quality system audits, and FDA review cycles before generating a single dollar of commercial hospital revenue.
- **Why 2 — Why do standard software startup fundraising schedules fail for implantable neurotechnology teams?** Software companies can raise a bridge round in 60 days on rising user metrics, whereas a BCI startup approaching an Investigational Device Exemption (IDE) submission or first-in-human clinical milestone faces binary regulatory timelines; running low on cash 2 months before FDA clearance forces distressed down-rounds or trial pauses.
- **Why 3 — Why does relying solely on venture equity destroy founder control before pivotal clinical trials begin?** Because pre-clinical and clinical hardware burns roughly `$0.5M` to `$2.0M` per month over multi-year timelines, financing every dollar with dilutive equity pushes founder ownership below `40%` after Series A, reducing long-term alignment and making later Series B syndicates harder to close.
- **Why 4 — Why do founders and boards underestimate the required cash buffer past a planned FDA milestone date?** Regulatory review clocks routinely pause for formal FDA deficiency letters, bench re-tests, or Institutional Review Board (IRB) hospital contracting delays; planning cash to end on the exact target milestone month leaves zero margin to absorb a routine 3-month regulatory slip or to fundraise afterward.
- **Why 5 — Why does NeuroBoardroom VC enforce five simultaneous capital and dilution gates in one hard-stop endpoint?** Checking total runway months, post-milestone buffer months, non-dilutive grant share, post-Series A founder ownership, and burn multiple together on `POST /api/boardroom/memo` surfaces structural cash-and-dilution risk before a board signs off on a financing plan.

## 2. Exact limits and pass/hold rules verified by NeuroBoardroom VC

Every request to `POST /api/boardroom/memo` runs `_hardened_dispatch` (enforcing `MAX_BODY_BYTES = 1,048,576`, rejecting non-object JSON and non-finite JSON tokens) followed by `validate_runway_inputs` and `evaluate_boardroom_gate`, which calls `model_bci_venture_runway` and `generate_boardroom_ic_memo`. Default startup label is `"VenoLink Stent-16"`.

- **Accepted input bounds:** `startup_name` must be `1` to `200` characters. Accepted numeric bounds are `equity_raised_usd_m` (`0.0` to `1,000.0 $M`), `non_dilutive_grants_usd_m` (`0.0` to `1,000.0 $M`), `monthly_net_burn_usd_m` (`0.05` to `100.0 $M`), `months_to_next_fda_milestone` (whole integer `1` to `60` months), `founder_ownership_post_series_a_pct` (`0.0` to `100.0%`), and `burn_multiple` (`0.0` to `10.0x`). Booleans, blanks, decimals for months, or non-finite values return HTTP `400`.
- **Core runway equations:** Total capital is `total_capital_usd_m = equity_raised_usd_m + non_dilutive_grants_usd_m`. Cash runway is `runway_months = total_capital_usd_m / monthly_net_burn_usd_m`. Milestone buffer is `milestone_buffer_months = runway_months - months_to_next_fda_milestone`. Non-dilutive share is `non_dilutive_share_pct = (non_dilutive_grants_usd_m / total_capital_usd_m) × 100`.
- **Five mandatory pass/hold thresholds:**
  - **Non-dilutive grant share floor:** `non_dilutive_share_pct >= 20.0%` (`MIN_NON_DILUTIVE_SHARE_PCT`); failing triggers `GRANT_LEVERAGE_LOW`.
  - **Minimum cash runway floor:** `runway_months >= 18.0 months` (`MIN_RUNWAY_MONTHS`); failing triggers `RUNWAY_UNDER_18`.
  - **Post-FDA milestone cash buffer floor:** `milestone_buffer_months >= 3.0 months` (`MIN_MILESTONE_BUFFER_MONTHS`); failing triggers `BUFFER_UNDER_3` / `RUNWAY_SHORT`.
  - **Post-Series A founder ownership floor:** `founder_ownership_post_series_a_pct >= 40.0%` (`MIN_FOUNDER_OWNERSHIP_PCT`); failing triggers `FOUNDER_DILUTION_SEVERE`.
  - **Burn multiple ceiling:** `burn_multiple <= 1.6x` (`MAX_BURN_MULTIPLE`); failing triggers `BURN_MULTIPLE_HIGH`.
- **Defense-in-depth verdict (`ic_ready`):** Any single failed threshold or non-finite output sets `passed = false` and `verdict = "VENTURE_RUNWAY_DILUTION_HOLD"`. The response returns `ic_ready = true` only when all five gates pass and `ic_memo_sha256` is a valid 64-character hex digest.

## 3. Where current practice fails and what evidence reviewers require

Early neurotechnology pitch decks frequently present optimistic cash-out dates without modeling FDA review clock stops, or they omit non-dilutive federal grant programs (such as NIH BRAIN Initiative or SBIR awards) that preserve founder equity during long pre-clinical phases. NeuroBoardroom VC is a prototype finance screening tool, not investment, legal, or tax advice: its six typed numbers drive the runway and dilution checks, while the generated Investment Committee (IC) memo text describes a fixed sample stent device rather than the user's real company. Before signing a term sheet, venture partners and boards require audited bank statements, cap-table schedules verified by corporate counsel, signed grant award notices, and formal FDA Pre-Submission feedback confirming the clinical milestone timeline.

## Plain Definitions for Every Term Used in This Writeup

- **Brain-computer interface (BCI):** A medical device that records electrical signals from the brain or delivers pulses to restore lost movement, speech, or sensory function.
- **Burn multiple:** Net monthly or annual cash spent divided by net new annual recurring revenue added in the same period; lower values mean more efficient spending.
- **Cap table (capitalization table):** The official ownership ledger listing every shareholder's percentage stake, stock class, and option pool in a company.
- **Class III medical device:** The FDA's highest-risk regulatory category, covering life-sustaining or implanted devices that require full clinical trial proof of safety and effectiveness.
- **Dilution:** The reduction in existing founders' ownership percentage when a company issues new shares to investors.
- **Institutional Review Board (IRB):** An independent hospital ethics committee that must review and approve a clinical study protocol before any patient can enroll.
- **Investigational Device Exemption (IDE):** Formal FDA permission allowing an unapproved high-risk medical device to be studied in human patients.
- **Investment Committee (IC) memo:** A formal written evaluation reviewed by a venture capital firm's partners before voting on whether to fund a startup.
- **Milestone buffer:** The number of spare months of cash remaining after the startup reaches its next planned FDA regulatory milestone.
- **Monthly net burn:** Total cash leaving a company each month minus any cash coming in from revenue or reimbursements.
- **Non-dilutive grant:** Government or philanthropic research funding (such as NIH or SBIR grants) that provides cash without taking equity ownership in the company.
- **Runway:** The number of months a startup can continue operating before its bank balance reaches zero at its current monthly net burn.
- **Series A / Series B:** Sequential rounds of institutional venture capital funding used to finance pre-clinical validation, clinical trials, and commercialization.
- **SHA-256:** A tamper-proof hash function that produces a 64-character fingerprint verifying the exact contents of a saved check or memo.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
