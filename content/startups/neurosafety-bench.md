# NeuroSafety Bench

> **Category:** Clinical & Operations Software
> **Summary:** Screens implant hardware bench logs and typed peak readings against MRI radio-frequency tip heating, wireless charger thermal caps, and cyclic lead-fatigue margins, exporting fingerprinted PDF and ZIP summaries.
> **Primary API Endpoint:** `POST /api/safety/upload-benchlog`
> **Live Path:** /p/neurosafety-bench/

## 1. Step-by-step questions behind pre-lab thermal and mechanical lead screening

- **Why 1 — Why do implantable brain devices fail late during accredited hardware safety testing?** Implanted leads and wireless power coils face harsh physical stresses from magnetic resonance imaging scanners, daily inductive charging, and millions of neck or skull movements. Discovering an overheated electrode tip or cracked wire at an external test laboratory forces a full mechanical redesign and months of delay.
- **Why 2 — Why does an MRI scanner heat the tip of an implanted electrode wire?** Strong radio-frequency pulses used to create MRI images induce electrical currents along conductive implant wires. Those currents concentrate at the small bare metal electrode tip, converting radio energy into localized heat that can damage surrounding brain tissue if the rise exceeds `2.0 °C`.
- **Why 3 — Why must wireless implant chargers be checked at both the outer skin and the implanted coil?** Inductive power transfer loses energy as heat in both the external transmitter resting on the scalp and the implanted receiving coil under the skin. Skin temperatures above `41.0 °C` risk burns during long charging sessions, while internal coil warming above `2.0 °C` can injure nearby tissue.
- **Why 4 — Why do implant wires fracture months after surgical placement?** Everyday head turning, swallowing, and blood-vessel pulsation flex implanted leads millions of times over a 10-year service life. Even when peak cyclic strain stays well below the metal's breaking strength, repeated bending grows microscopic cracks unless the wire keeps at least a 2x fatigue safety factor.
- **Why 5 — Why does automated bench-log peak screening save money before booking an ISO 17025 lab?** Parsing raw thermal and strain CSV logs internally lets hardware engineers catch out-of-bounds temperature spikes and excessive wire flex immediately on their own bench before paying tens of thousands of dollars for formal compliance testing.

## 2. Exact limits and pass/hold rules verified by NeuroSafety Bench

NeuroSafety Bench exposes `POST /api/safety/upload-benchlog` and `POST /api/safety/verify`, plus `GET /api/safety/export.pdf` and `GET /api/safety/export.zip`, logging a `receipt_sha256` digest in SQLite:

- **Bench log CSV screening (`POST /api/safety/upload-benchlog`):** Accepts CSV files up to `2 MB` and `50,000` rows containing `rf_tip_delta_t_c` (or `rf_dt_c`), `skin_temp_c` (or `skin_surface_temp_c`), `coil_delta_t_c` (or `implant_coil_delta_t_c`), and `strain_pct` (or `peak_cyclic_strain_pct`). Extracts peak values across all rows and holds the run if any peak exceeds: MRI wire-tip warming `<= 2.0 °C`, charger skin temperature `<= 41.0 °C`, implanted coil warming `<= 2.0 °C`, or peak cyclic strain `<= 0.35%`. CSV uploads assume a `3.0 T` MRI scanner, `MP35N_COIL` wire, and a `10`-year service life.
- **Typed peak suite (`POST /api/safety/verify`):** Validates `field_strength_tesla` (`> 0` to `14.0` T, default `3.0` T), `conductor_material` (`MP35N_COIL`, `PT_IR_WIRE`, `POLYIMIDE_THIN_FILM`, or `LCP_FLEX`), `target_service_years` (`1` to `100`, default `10`), and all four peak readings.
- **Failure codes and fatigue margin:** Triggers `ASTM_F2182_RF_HEATING_FAIL` above `2.0 °C` tip rise, `IEC60601_SKIN_BURN_RISK` above `41.0 °C` skin temperature, `ISO14708_COIL_HEATING` above `2.0 °C` coil rise, and `FATIGUE_SF_LOW` when lead fatigue safety margin falls below `2.0x` (for `MP35N_COIL` over 10 years, `0.65%` allowable strain divided by `2x` yields an effective `0.325%` ceiling).
- **Exports:** `GET /api/safety/export.pdf` produces a printable screening summary and `GET /api/safety/export.zip` packages the PDF, JSON payload, and SHA-256 fingerprint for the tenant's latest run.

## 3. Where current practice fails and what evidence reviewers require

Engineers frequently scan thermal logs visually in spreadsheets, missing brief peak spikes or overlooking that a wire passing a single bend test still fails a 10-year fatigue margin. NeuroSafety Bench is an early screening prototype, not a compliance test: missing or blank columns in an uploaded CSV default to `0.0` (or `37.0 °C` for skin), and magnetic pull force, hermetic seal leaks, minimum bend radius, and charging speed are not checked at all. Formal FDA submissions require physical testing at an ISO/IEC 17025 accredited laboratory following ISO/TS 10974 for MRI safety, ASTM F2182 for radio-frequency heating, IEC 60601-1 for skin-contact thermal limits, and ISO 14708-3 for active implantable neurostimulators.

## Plain Definitions for Every Term Used in This Writeup

- **ASTM F2182:** A laboratory test standard for measuring radio-frequency heating near passive and active medical implants inside an MRI phantom.
- **CSV (Comma-Separated Values):** A plain-text data format where each line is a timestamped measurement row and commas separate columns.
- **Cyclic Strain (%):** The percentage by which a wire stretches or compresses during each repeated bending cycle.
- **Fatigue Safety Factor:** The ratio between a material's allowable long-term flexing limit and the actual peak flex measured during testing; a `2x` margin means actual flex stays at half the limit or lower.
- **Hermetic Seal:** An airtight enclosure around implant electronics that prevents body fluids from leaking in and corroding circuits.
- **IEC 60601-1:** The international basic safety standard for medical electrical equipment, including limits on surface temperatures that touch human skin.
- **ISO 14708-3:** The international safety and performance standard specifically governing active implantable neurostimulators.
- **ISO/IEC 17025:** The accreditation standard verifying that an external testing laboratory produces calibrated, regulator-trusted measurements.
- **ISO/TS 10974:** The technical specification governing comprehensive MRI safety evaluation for active implantable medical devices.
- **LCP (Liquid Crystal Polymer):** A moisture-resistant flexible plastic substrate used to manufacture thin-film implant leads.
- **MP35N:** A corrosion-resistant nickel-cobalt-chromium-molybdenum alloy widely used for coiled implantable medical wires.
- **MRI (Magnetic Resonance Imaging):** A medical imaging scanner that uses strong static magnetic fields (commonly `1.5` or `3.0` tesla) and radio-frequency pulses to picture soft tissue.
- **RF (Radio-Frequency):** High-frequency electromagnetic waves emitted by an MRI scanner that can induce heating currents in metallic implant leads.
- **SHA-256:** A tamper-proof hash function that produces a 64-character fingerprint of a report to expose later edits.
- **SQLite:** A local single-file database used by the server to store screening runs and receipts.
- **Tesla (T):** The standard unit measuring the strength of an MRI scanner's magnetic field.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
