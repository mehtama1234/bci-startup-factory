# VenoLink Clinical Suite

> **Category:** Clinical & Operations Software
> **Summary:** Screens brain-vein measurements segment by segment against planned endovascular stent limits alongside 10-year wire fatigue and 3-tesla MRI heating threshold checks.
> **Primary API Endpoint:** `POST /api/venolink/upload-vessels`
> **Live Path:** `/p/venolink-clinical-suite/`

## 1. Step-by-step questions behind pre-implant vein sizing and chronic mechanical screening

- **Why 1 — Why do endovascular brain-computer interface trials screen out a large share of candidate patients before catheter placement?** Because a sensor-carrying stent placed inside the superior sagittal sinus must match the patient's vein width, narrowing, and bend angles closely; a vein that is too narrow risks blocking blood outflow, while a vein that is too wide prevents electrodes from pressing against the vessel wall.
- **Why 2 — Why can a single tight bend or narrowed segment along the vein stop an implantation plan?** Because advancing a stent-electrode array around a sharp curve or through a narrowed lumen increases mechanical strain on the vessel wall and can prevent the stent from opening cleanly over the motor cortex.
- **Why 3 — Why must vessel geometry be evaluated alongside 10-year wire fatigue?** Because every heartbeat and breath flexes the brain and neck slightly, subjecting implanted lead wires to roughly 350 million bending cycles over a 10-year service life; if cyclic strain approaches the metal's endurance limit, wires fracture and the implant stops recording.
- **Why 4 — Why is 3-tesla MRI radiofrequency heating a critical screening gate for implanted leads?** Because long conductive wires inside a hospital MRI scanner absorb radiofrequency energy and concentrate it as heat at the electrode tips, and warming tissue more than 2.0 °C can injure the surrounding brain or vessel wall.
- **Why 5 — Why does VenoLink Clinical Suite enforce hard segment-by-segment vessel bounds and hard-stop mechanical/MRI checks before exporting study notes?** Because catching an out-of-window vein segment, an unsafe wire strain margin, or an excessive tip-heating figure on a computer screen prevents unsafe surgical planning and creates a SHA-256 fingerprinted screening record for engineering and hospital teams.

## 2. Exact limits and pass/hold rules verified by VenoLink Clinical Suite

VenoLink Clinical Suite runs vessel sizing on `POST /api/venolink/upload-vessels`, standalone wear and MRI checks on `POST /api/venolink/verify`, and exports via `GET /api/venolink/export.pdf` and `GET /api/venolink/export.zip`:

- **Venogram vessel sizing (`_parse_vessels_csv`):**
  - Accepts CSV tables up to `1 MB` and `5,000 rows` with required numeric columns `lumen_diameter_mm` (valid `(0, 100]`), `stenosis_pct` (`[0, 100]`), and `tortuosity_deg` (`[0, 180]`). Rejects blank, non-numeric, or out-of-range cells.
  - Pass rule across all segments: `min_lumen_diameter_mm >= 2.4 mm`, `max_lumen_diameter_mm <= 6.0 mm`, `max_stenosis_pct <= 35.0%`, and `max_tortuosity_deg <= 65.0°`.
- **10-year lead mechanical fatigue (`verify_lead_mech_fatigue`):**
  - Models `35,000,000 * target_service_years` pulsatility cycles (`350,000,000` cycles for 10 years) on `MP35N_COIL` wire with an endurance strain limit of `0.65%`.
  - Computes `fatigue_safety_factor = effective_endurance / peak_cyclic_strain_pct` (default strain `0.22%` yields `2.95x`; any strain above `0.325%` drops below `2.0x` and triggers `FATIGUE_SF_LOW`).
  - Pass rules: `fatigue_safety_factor >= 2.0x`, feedthrough helium leak rate `<= 1.0e-8 atm*cm³/s` (MIL-STD-883 Method 1014), bend radius ratio `>= 1.5x`, and anchor pull retention `>= 2.0 N` (ISO 14708-3).
- **3-tesla MRI RF heating and force screen (`verify_mri_rf_conditional`):**
  - Compares user-entered `rf_tip_delta_t_c` (default `1.15 °C`) against the `<= 2.0 °C` ceiling (`ASTM_F2182_RF_HEATING_FAIL` above `2.0 °C`). Note: this tool compares the supplied number against the limit and does not calculate electromagnetic heating.
  - Fixed baseline rules: magnetic displacement force ratio `< 1.0` (ASTM F2052), torque ratio `< 1.0` (ASTM F2213), gradient-induced voltage `< 0.25 V` (ISO/TS 10974), and passive MRI-Safe mode switch verified.

## 3. Where current practice fails and what evidence reviewers require

Hospital teams often review venogram measurements in unvalidated spreadsheets where a single mistyped cell or one narrow segment can be overlooked, while engineers track fatigue and MRI numbers in separate files. VenoLink Clinical Suite is a computer-only screening prototype: its vessel limits are internal design targets, its upload route uses fixed defaults for fatigue and MRI checks, and its study-planning readiness checklist is marked as an unassessed placeholder. Before any human implantation, teams require independent neuroradiologist review of the raw CT or MR venogram, accredited benchtop flex-fatigue testing (ISO 14708-3), physical RF phantom calorimetry (ASTM F2182 and ISO/TS 10974), Institutional Review Board (IRB) approval, and an FDA Investigational Device Exemption (IDE).

## Plain Definitions for Every Term Used in This Writeup

- **Endovascular Stent-Electrode:** A flexible mesh tube carrying recording sensors that is guided through blood vessels to sit next to the brain without opening the skull.
- **Superior Sagittal Sinus (SSS):** The large vein running front to back along the top midline of the brain, directly adjacent to the motor cortex.
- **Venogram:** A CT or MRI scan using contrast dye to map the exact size and shape of veins.
- **Lumen Diameter:** The clear inside width of a blood vessel, measured in millimeters (mm).
- **Stenosis:** Narrowing of a blood vessel's inside opening, expressed as a percentage.
- **Tortuosity:** How sharply a blood vessel curves or bends, measured in degrees (°).
- **MP35N:** A corrosion-resistant nickel-cobalt-chromium-molybdenum alloy widely used for chronic implantable medical leads.
- **Cyclic Strain and Endurance Limit:** The percentage a wire stretches on each heartbeat or movement cycle, compared with the maximum strain the metal can survive for hundreds of millions of cycles without breaking.
- **Helium Leak Rate (MIL-STD-883 Method 1014):** A bench test measuring whether microscopic gaps exist in a sealed implant housing, expressed in atmosphere-cubic-centimeters per second (`atm*cm³/s`).
- **3-Tesla (3T) MRI:** A standard high-field hospital magnetic resonance imaging scanner.
- **ISO/TS 10974 and ASTM F2182 / F2052 / F2213:** International test standards governing radiofrequency heating, magnetic pull force, torque, and induced voltage on active medical implants inside MRI scanners.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators and recording devices.
- **IRB (Institutional Review Board) and FDA IDE (Investigational Device Exemption):** The hospital ethics board approval and U.S. FDA permission required before testing an unapproved implantable device in human volunteers.
- **SHA-256 Fingerprint:** A 64-character tamper-check code included in exported ZIP packs that changes if any value in the record is altered.
