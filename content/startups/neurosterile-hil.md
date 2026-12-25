# NeuroSterile Verification Bench

> **Category:** Clinical & Operations Software
> **Summary:** Pre-clinical sterilization, packaging shelf-life, and rechargeable battery aging desk check pairing hospital inventory timelines with 1-to-15-year in-body battery fade, charging heat, and canister swelling rules.
> **Primary API Endpoint:** `POST /api/sterile/verify`
> **Live Path:** `/p/neurosterile-hil/`

## 1. Step-by-step questions: active implants fail pre-clinical qualification when sterilization chemistry and battery aging are checked in isolation

- **Why 1:** Active brain and nerve implants regularly lose six to twelve months before human trials when a sterilization cycle damages onboard electronics, leaves toxic gas residue on polymers, or pairs with a battery that cannot survive a decade in the body.
- **Why 2:** Two separate clocks govern every implantable device: a shelf clock from the day the pouch is sealed until surgery, and a body clock from implantation through thousands of inductive recharges at `37 °C` body temperature.
- **Why 3:** Gamma radiation sterilizes sealed packages quickly without gas residue, but doses above `15 kGy` can corrupt active CMOS circuits and degrade lithium-ion cells, pushing most active implants toward ethylene oxide (EtO) gas—which in turn demands strict aeration to remove toxic EtO and ethylene chlorohydrin (ECH) residues.
- **Why 4:** Inside the body, frequent inductive charging warms nearby tissue and accelerates capacity loss and gas buildup inside the battery cell; if the cell swells past the headspace of its welded metal canister, internal pressure can crack hermetic feedthrough seals.
- **Why 5:** Evaluating both clocks in one hard-stop check forces quality engineers to test whether their chosen sterilization method, shelf-life claim, battery chemistry, and weekly recharge schedule stay inside physical and regulatory bounds before booking accredited wet-lab aging chambers.

## 2. Exact limits and pass/hold rules verified by NeuroSterile Verification Bench

Calling `POST /api/sterile/verify` rejects non-finite numbers, payloads over 1 MiB, unknown methods or chemistries, and out-of-range inputs (`astm_f1980_shelf_life_months` must be `1.0` to `120.0`; `target_years` integer `1` to `15`; `recharges_per_week` `0.5` to `14.0`). The `preclin_ready` verdict passes only if every sterilization and battery gate holds, and every run receives a SHA-256 receipt.

- **Shelf clock: sterilization and sterile-barrier packaging (`verify_sterilization_and_packaging`):**
  - Sterility Assurance Level (SAL) must reach `10^-6` or lower (`sal_exponent <= -6`; fixed at `-6` in the prototype).
  - For `EtO_ISO11135`, chemical residuals must stay within ISO 10993-7 permanent-implant caps: ethylene oxide `<= 4.0 mg` per device (fixed example `1.2 mg`) and ethylene chlorohydrin `<= 9.0 mg` per device (fixed example `2.5 mg`).
  - For `Gamma_ISO11137` on devices with active CMOS or batteries, radiation dose must stay `<= 15.0 kGy` (fixed at `0.0 kGy` in the prototype, meaning real gamma dose compatibility is not yet modeled from user input).
  - Packaging shelf life under ASTM F1980 must be `>= 12.0` months (default `24.0` months), and the sterile Tyvek/foil pouch must pass the ASTM F2096 bubble-leak test (fixed `True` in the prototype).
- **Body clock: rechargeable implant battery aging (`model_implant_battery_aging`):**
  - Total recharge cycles = `round(target_years * 52.14 * recharges_per_week)`. Chemistry multiplier `chem_factor` is `1.0` for `medical_li_ion_lco` and `0.65` for `solid_state`.
  - Yearly State-of-Health (SoH) equation at year `y`: `calendar_fade = 0.9 * y * chem_factor`; `cycle_fade = 0.0028 * cycles * (1.0 + 0.35 * max(0.0, charge_c_rate - 0.5)) * chem_factor`; `SoH = max(40.0, 100.0 - calendar_fade - cycle_fade)`. End-of-life SoH must stay `>= 78.0%`.
  - Inductive charge temperature rise = `0.45 + 1.15 * (charge_c_rate ** 1.4)` °C (with fixed `charge_c_rate = 0.5`, giving `0.89 °C`), capped at `<= 2.0 °C` per ISO 14708-3.
  - Cell swelling = `(100.0 - end_soh) * 0.28` for lithium-ion or `* 0.12` for solid-state, capped at `<= 8.0%` with canister headspace verified.

## 3. Where current practice fails and what evidence reviewers require

Early implant startups often pick a 24-month shelf life and a 10-year battery target in pitch decks without checking whether daily recharging pushes a lithium-ion cell below 78% capacity or past 8% swelling by year eight. Others select gamma sterilization late in manufacturing only to discover radiation-induced threshold voltage shifts in their custom analog front-end chip.

This bench is an early desk model with fixed defaults for gas residuals, leak tests, charge rate, and radiation dose. Before FDA Investigational Device Exemption (IDE) approval, reviewers require accredited ISO 11135 or ISO 11137 sterilization validation reports, ISO 10993-7 gas-chromatography residual measurements, ASTM F1980 real-time and accelerated shelf-life aging with ASTM F2096 pouch-integrity data, and multi-year physical cell cycle-life and calorimetry tests at `37 °C`.

## Plain Definitions for Every Term Used in This Writeup

- **ASTM F1980:** An industry standard for accelerated aging of sterile medical device packaging to estimate how long a sealed pouch stays intact on a hospital shelf.
- **ASTM F2096:** A bubble-leak test that submerges a pressurized sterile pouch in water to detect microscopic pinholes.
- **Charge C-rate:** How fast a battery is charged relative to its full capacity; `0.5 C` means a full charge takes about two hours.
- **CMOS:** Complementary metal-oxide-semiconductor, the standard transistor technology used to build microchips inside implants.
- **ECH (Ethylene chlorohydrin):** A toxic chemical by-product formed when ethylene oxide gas reacts with trace chlorine on device materials.
- **EtO (Ethylene oxide):** A sterilizing gas used at low temperatures to kill microbes on heat-sensitive or radiation-sensitive medical implants.
- **Hermetic feedthrough:** An airtight, welded electrical pass-through that carries signals out of a sealed metal implant case without letting body fluids in.
- **IDE (Investigational Device Exemption):** FDA authorization allowing a non-approved medical device to be tested in a human clinical study.
- **Inductive charging:** Transferring power wirelessly across intact skin using magnetic coils to recharge an implanted battery.
- **ISO 10993-7:** The international standard setting maximum safe limits on ethylene oxide and ethylene chlorohydrin residues left on sterilized medical devices.
- **ISO 11135 / ISO 11137:** International standards governing validation and routine control of ethylene oxide (`11135`) and radiation (`11137`) sterilization.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, capping tissue temperature rise during operation or charging at `2.0 °C`.
- **kGy (Kilogray):** A unit of absorbed radiation dose (`1,000` grays) used to measure gamma or electron-beam sterilization exposure.
- **SAL (Sterility Assurance Level):** The probability that a single live microbe survives sterilization; implants require `10^-6`, or at most one in a million.
- **SHA-256 receipt:** A 64-character digital fingerprint computed from a run's inputs and outputs to verify record integrity.
- **SoH (State of Health):** The percentage of a battery's original energy capacity that remains usable after calendar aging and recharge cycles.
- **Swelling percentage:** The fractional expansion of a battery cell caused by internal gas and electrode growth during aging.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
