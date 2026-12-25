# NeuroWellness Claims

> **Category:** Clinical & Operations Software
> **Summary:** Screens consumer brain and muscle wearable marketing copy for medical claim words that trigger FDA device enforcement, paired with unit-economics scale checks.
> **Primary API Endpoint:** `POST /api/wellness/audit`
> **Live Path:** `/p/neurowellness-claims/`

## 1. Step-by-step questions behind pre-launch claim screening and consumer wearable economics

- **Why 1 — Why do consumer EEG headbands and wrist EMG bands get hit with sudden ad-account bans or regulatory warning letters?** Because a single sentence promising to treat ADHD, reduce depression, or prevent seizures legally reclassifies a low-risk wellness gadget as an unapproved medical device.
- **Why 2 — Why do marketing teams accidentally cross the medical claim line?** Because growth writers copy clinical neuroscience vocabulary from academic papers without realizing that the U.S. Food and Drug Administration determines intended use directly from website copy, packaging, and paid advertisements.
- **Why 3 — Why does losing FDA General Wellness status break a consumer hardware startup?** Because a regulated Class II or Class III medical device cannot legally be sold without premarket clearance (510(k), De Novo, or PMA), halting revenue while forcing years of clinical trials and quality-system audits, while ad platforms suspend accounts on the same day.
- **Why 4 — Why must claim boundaries be checked alongside hardware pricing and subscription math?** Because once a brand strips out disease claims and sells strictly for calm focus or daily relaxation, customer acquisition costs often rise and hardware margins must support ongoing software retention without medical insurance reimbursement.
- **Why 5 — Why does NeuroWellness Claims run a repeatable word screen and an LTV/CAC calculation in one gate?** Because checking both whether the ad copy stays clear of regulated disease terms and whether the retail price supports a sustainable hardware-plus-subscription business prevents teams from launching campaigns that are either legally exposed or unprofitable.

## 2. Exact limits and pass/hold rules verified by NeuroWellness Claims

`POST /api/wellness/audit` accepts a JSON object (maximum 1 MB, rejecting non-finite numbers) with `product_name` (up to 200 characters), `marketing_copy` (up to 20,000 characters), and `retail_price_usd` (`$0.01` to `$100,000.00`, default `$299.00`). It sets `launch_clear = true` only when both checks pass:

- **FDA General Wellness claim boundary via `audit_wellness_vs_device_claims`:**
  - Scans lowercase marketing text against 19 regulated medical trigger words and phrases: `cure`, `cures`, `treat`, `treats`, `treatment`, `diagnose`, `diagnoses`, `prevent`, `alzheimer`, `epilepsy`, `seizure`, `adhd`, `depression`, `parkinson`, `stroke`, `ptsd`, `autism`, `fda approved`, and `clinically proven to cure`.
  - Pass rule: `0` flagged terms (`len(flagged_terms) == 0`). Any match triggers `UNAPPROVED_MEDICAL_CLAIM` (`FDA_WARNING_LETTER_RISK_BLOCK`) and shifts the regulatory classification from General Wellness (Low Risk) to Regulated Medical Device.
- **Consumer neuromotor scale economics via `verify_consumer_neuromotor_scale`:**
  - `hardware_gross_margin_usd = retail_price_usd - bom_cogs_100k_usd` (default 100k-unit manufacturing cost `$82.00`, ceiling `<= $150.00`).
  - `sub_ltv = monthly_sub_usd * avg_retention_months * 0.82` (default `$14.99/month`, `22.0 months`, `82%` software gross margin).
  - `blended_ltv_usd = hardware_gross_margin_usd + sub_ltv` and `ltv_to_cac_ratio = blended_ltv_usd / max(cac_usd, 1.0)` (default CAC `$95.00`).
  - Pass rules: `ltv_to_cac_ratio >= 3.0x`, `bom_cogs_100k_usd <= $150.00`, dry-electrode impedance `<= 500.0 kOhm` (default `180.0 kOhm`), and BLE 5.4 gesture latency `<= 15.0 ms` (default `11.5 ms`).

## 3. Where current practice fails and what evidence reviewers require

Many consumer neuro-wearable teams publish landing pages and paid social ads first and wait for a regulatory lawyer or an ad-platform rejection to catch medical wording. Conversely, a simple 19-term substring list is only a first-pass filter: it misses implied clinical claims such as "FDA cleared", "medical-grade", "therapy", or "reduces anxiety", and it can flag benign words containing a listed root (such as "cure" inside "secure"). Before any commercial launch, brands require formal review by FDA/FTC regulatory counsel, substantiation files for every performance claim under Federal Trade Commission rules, and verified supplier quotes for mass-production bill of materials and customer acquisition costs.

## Plain Definitions for Every Term Used in This Writeup

- **EEG (Electroencephalography):** Measuring electrical brain activity from sensors placed on the scalp.
- **EMG (Electromyography):** Measuring electrical signals from skeletal muscles, often at the wrist or forearm.
- **FDA General Wellness Guidance:** A U.S. Food and Drug Administration policy stating the agency does not intend to enforce medical-device regulations on low-risk products that promote only general health, relaxation, or focus without naming diseases.
- **FTC (Federal Trade Commission):** The U.S. agency that enforces truth-in-advertising rules and requires objective proof for health and performance claims.
- **510(k) / De Novo / PMA:** The three U.S. FDA premarket pathways required before selling a regulated medical device, depending on risk level and whether a similar cleared device already exists.
- **BOM COGS (Bill of Materials Cost of Goods Sold):** The direct per-unit manufacturing cost of parts and assembly at a given production volume (here modeled at 100,000 units).
- **LTV (Lifetime Value):** Total gross profit earned from one customer across the initial hardware sale plus ongoing subscription payments.
- **CAC (Customer Acquisition Cost):** The average marketing and sales spend required to win one paying customer.
- **LTV/CAC Ratio:** Customer lifetime gross profit divided by acquisition cost; a ratio of 3.0x or higher is a common threshold for sustainable consumer hardware.
- **Dry-Electrode Impedance:** Electrical resistance between a gel-free sensor and skin, measured in kilo-ohms (kOhm); high impedance increases motion noise.
- **BLE 5.4 (Bluetooth Low Energy 5.4):** A low-power wireless protocol used to stream sensor data from wearables to phones or headsets.
- **SHA-256 Receipt:** A 64-character digital fingerprint of a saved check that changes if any input or result is edited.
