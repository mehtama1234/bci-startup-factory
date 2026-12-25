# NeuroVAC & Diligence Desk

> **Category:** Clinical & Operations Software
> **Summary:** Runs a hard-stop first-pass check of a brain-device startup's cap table, cash runway to FDA IDE authorization, hospital Value Analysis Committee per-case margin, and 500-trial venture Monte Carlo context.
> **Primary API Endpoint:** `POST /api/diligence/evaluate` (plus `POST /api/diligence/upload-dataroom`, `GET /api/diligence/export.pdf`, `GET /api/diligence/export.zip`)
> **Live Path:** `/p/neurovac-diligence/`

## 1. Step-by-step questions analysis of why clinically promising brain implants stall at hospital procurement or run out of cash before IDE

- **Why 1 — Why do cleared brain-implant startups fail to win hospital adoption even after proving clinical benefit?** Hospital Value Analysis Committees (VACs) reject devices whose average selling price leaves the hospital losing money per surgical case after subtracting operating-room costs from Medicare DRG and New Technology Add-on Payment (NTAP) reimbursement.
- **Why 2 — Why does a high device price also break Center-of-Excellence (CoE) launch math?** Every neurosurgical center incurs fixed setup costs for staff training, surgical navigation daily steps, and prior-authorization infrastructure; when per-case hospital margin shrinks, the annual case volume required to break even climbs past what a specialty brain-implant center can realistically implant in year one.
- **Why 3 — Why do medtech startups miscalculate their own unit economics alongside hospital margins?** Brain implants require Field Clinical Engineers (FCEs) to attend surgeries and manage post-operative programming; if a startup ignores FCE staffing overhead alongside hardware manufacturing cost, gross margin falls below the 65% threshold required to fund ongoing clinical and regulatory operations.
- **Why 4 — Why do pre-IDE neurotechnology companies hit funding walls months before human trials start?** Hardware verification, large-animal GLP studies, and FDA Q-Submission reviews routinely stretch to 20 months or longer; companies that rely solely on dilutive venture equity without non-dilutive NIH BRAIN or ARPA-H grants burn through cash with zero buffer before reaching First-in-Human clearance.
- **Why 5 — How does NeuroVAC & Diligence Desk test all three main blockers before an investor or hospital committee commits?** It ingests either a cap-table CSV or cash-summary JSON, evaluates hospital per-case margin, manufacturer gross margin, and runway-to-milestone buffer against strict numeric gates, and outputs a SHA-256 receipt with a downloadable PDF memo and ZIP dossier.

## 2. Exact limits and pass/hold rules verified by NeuroVAC & Diligence Desk

- **File intake and ownership/runway gates (`POST /api/diligence/upload-dataroom`):** Rejects uploads above 2 MB (`2,000,000` bytes), cap tables exceeding 5,000 rows, missing `shares` columns, or non-finite numbers with HTTP 400. A cap-table CSV passes only when founder and common ownership is `>= 20.0%` of total shares. A cash-summary JSON passes only when implied runway `(available_cash + non_dilutive_grants) / max(0.05, monthly_burn)` is `>= 18.0` months.
- **Hospital VAC and CoE economics gate (`model_hospital_reimburse_ops`):** Using default commercial benchmarks ($64,500 DRG plus NTAP payment, $19,500 operating-room and stay cost, $9,500 device manufacturing cost, $48,000 CoE setup cost, and 20 patients per FCE at $165,000/year), the server computes `hospital_margin = $64,500 − device_asp − $19,500`. Passing requires five conditions: positive hospital margin (`> $0/case`), CoE annual breakeven volume `<= 12.0` cases/year (`$48,000 / hospital_margin`), CMS-0057-F prior-authorization turnaround `<= 14.0` days, commercial denial appeal overturn rate `>= 65.0%`, and manufacturer gross margin after FCE support `>= 65.0%`.
- **Venture runway and capital-efficiency gate (`model_bci_venture_runway`):** Computes `total_capital = equity_raised + non_dilutive_grants`, `non_dilutive_share_pct = (grants / total_capital) × 100`, `runway_months = total_capital / max(0.05, monthly_net_burn)`, and `milestone_buffer_months = runway_months − 20`. Passing requires non-dilutive grant share `>= 20.0%`, total runway `>= 18.0` months, at least `3.0` months of buffer past the assumed month-20 FDA milestone (23.0 months total), post-Series A founder ownership `>= 40.0%`, and R&D burn multiple `<= 1.60×`.
- **Hard-stop composite verdict and Monte Carlo context (`POST /api/diligence/evaluate`):** Runs a 500-trial modality-specific Monte Carlo simulation (`endovascular`, `intracortical`, `ecog`, `wireless_me`, `tfus`, `rapid_icu_eeg`) for context, then sets `investable = true` only if the upload gate, hospital VAC gate, and venture runway gate all explicitly pass with finite numbers.

## 3. Where current practice fails and what evidence reviewers require

- **Disconnected pitch decks and hospital spreadsheets:** Founders often present high device prices to investors to show strong top-line revenue without modeling whether those same prices leave hospitals underwater on DRG reimbursement, while hospital VACs evaluate device quotes without seeing whether the vendor has enough cash runway to survive past commercial launch.
- **Required real-world evidence beyond this prototype:** NeuroVAC & Diligence Desk uses fixed example DRG, OR cost, prior-authorization, and burn-multiple assumptions and is not financial, legal, or medical advice. Real investment committees and hospital VACs still require audited financial statements, executed cap-table legal schedules, Medicare Administrative Contractor (MAC) Local Coverage Determinations (LCDs), negotiated hospital payer contracts, and formal FDA regulatory correspondence.

## Plain Definitions for Every Term Used in This Writeup

- **ARPA-H:** Advanced Research Projects Agency for Health — a U.S. federal agency that funds high-impact biomedical and neurotechnology programs without taking company equity.
- **ASP:** Average Selling Price — the dollar price a hospital pays the manufacturer for one implantable device system.
- **Burn Multiple:** A capital-efficiency ratio comparing net cash spent to milestone value created; lower values indicate tighter spending discipline.
- **Cap Table:** Capitalization Table — the official ledger listing every shareholder, share class, share count, and dollar amount invested in a startup.
- **CMS-0057-F:** A U.S. Centers for Medicare & Medicaid Services rule setting electronic prior-authorization standards and turnaround deadlines for insurers.
- **CoE:** Center of Excellence — a specialized hospital program with dedicated neurosurgeons, imaging, and follow-up staff certified to implant a complex device.
- **COGS:** Cost of Goods Sold — the direct manufacturing, materials, and assembly cost to build one device unit.
- **DRG / MS-DRG:** Medicare Severity Diagnosis-Related Group — the fixed bundled payment Medicare pays a hospital for an inpatient surgical procedure and hospital stay.
- **FCE:** Field Clinical Engineer — a manufacturer-employed technical specialist who supports surgeons in the operating room and helps program implants during follow-up.
- **FIH:** First-in-Human — the initial clinical study testing a new medical device in human participants.
- **GLP:** Good Laboratory Practice — federal quality standards required for animal safety studies submitted to the FDA.
- **IDE:** Investigational Device Exemption — FDA permission required before starting a human clinical trial of a high-risk device.
- **LCD / MAC:** Local Coverage Determination issued by a Medicare Administrative Contractor — regional rules stating whether Medicare will reimburse a specific procedure.
- **Monte Carlo Simulation:** A mathematical method that runs hundreds of randomized cost and timeline scenarios to estimate the probability of reaching a milestone before cash runs out.
- **NIH BRAIN Initiative:** A U.S. National Institutes of Health grant program funding neurotechnology research with non-dilutive public grants.
- **NTAP:** New Technology Add-on Payment — temporary extra Medicare reimbursement awarded to qualifying breakthrough inpatient medical devices.
- **Q-Submission (Q-Sub):** A formal pre-submission meeting process with the FDA to align on testing requirements before filing an IDE.
- **SHA-256:** A 64-character mathematical fingerprint generated from a diligence run to detect any alteration to the exported record.
- **VAC:** Value Analysis Committee — the hospital committee of clinicians, finance officers, and supply-chain leaders that approves or rejects new medical devices for purchase.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
