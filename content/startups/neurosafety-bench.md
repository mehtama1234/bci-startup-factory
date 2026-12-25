# NeuroSafety Bench

> **Summary:** Screens lab temperature and wire-bending logs against MRI heating limits, wireless charger skin-burn caps, and 10-year wire-fatigue margins before teams pay for accredited compliance testing.

## 1. An MRI scanner turns a brain implant wire into a tiny radio antenna that can overheat tissue at the metal tip

- **Why 1 — Why do brain implants often fail late during formal safety testing?** Implanted wires and wireless power coils face harsh physical stresses from MRI scanners, daily wireless charging, and millions of neck and head movements. Finding an overheated electrode tip or cracked wire at an outside test lab forces a full redesign and months of lost time.
- **Why 2 — Why does an MRI scanner heat the tip of an implanted electrode wire?** To take a picture, an MRI scanner sends strong radio waves through the body that create electric currents along metal implant wires. Those currents squeeze into the tiny bare metal tip touching the brain, turning radio energy into local heat that can injure surrounding tissue if the temperature rises more than 2.0 degrees Celsius.
- **Why 3 — Why must wireless implant chargers be checked at both the outer skin and the implanted coil?** Wireless charging loses some energy as waste heat in both the external pad resting on the scalp and the receiving coil under the skin. Skin temperatures above 41.0 degrees Celsius risk burns during long charging sessions, while internal coil warming above 2.0 degrees Celsius can damage nearby tissue.
- **Why 4 — Why do implant wires break months after a smooth surgery?** Turning the head, swallowing, and normal blood-vessel pulsing bend implanted wires millions of times over a 10-year lifespan. Even when each bend stretches the wire far less than its breaking point, tiny cracks slowly grow unless the metal keeps at least a 2x long-term flexing safety margin.
- **Why 5 — Why does screening lab logs in-house save money before booking an accredited test lab?** Checking temperature and bending logs automatically on the engineering bench catches brief heat spikes and excessive wire flex right away, before a company spends tens of thousands of dollars at an ISO 17025 certified laboratory.

## 2. Four strict heat and metal-bending limits separate safe long-term brain implants from burns and broken wires

NeuroSafety Bench scans lab measurement spreadsheets (up to 50,000 rows) or typed peak readings across different wire materials and MRI strengths, and holds a design if any one of four physical limits is exceeded:

- **MRI wire-tip heating:** Temperature rise at the bare electrode tip inside a 3.0-tesla MRI scanner must stay at or below 2.0 degrees Celsius, matching ASTM F2182 safety rules.
- **External charger skin temperature:** The scalp surface under a wireless charging pad must stay at or below 41.0 degrees Celsius to prevent skin burns under IEC 60601-1 medical electrical standards.
- **Implanted coil warming:** Heat rising from the implanted receiving coil into surrounding tissue must stay at or below 2.0 degrees Celsius under ISO 14708-3 neurostimulator rules.
- **10-year wire-bending fatigue:** Peak repeated wire stretch must stay at or below 0.35% on bench-log screening, and the wire must keep at least a 2x fatigue safety margin over its planned service life (for coiled medical-grade alloy wire over 10 years, its 0.65% limit divided by 2 sets an effective cap of 0.325%).

## 3. Spreadsheet spot-checks catch obvious heat spikes early, yet accredited physical lab tests remain mandatory before human use

Hardware engineers often scan long temperature logs by eye in a spreadsheet, missing brief heat spikes or overlooking that a wire surviving one sharp bend can still snap after millions of gentle neck turns. NeuroSafety Bench is an early desk screening tool, not a compliance test: blank columns in an uploaded log fall back to safe default numbers, and it does not check magnetic pull force, airtight seal leaks, tightest bend radius, or charging speed.

Formal FDA submissions require physical testing at an ISO 17025 accredited laboratory following ISO/TS 10974 for overall MRI safety, ASTM F2182 for radio-wave tip heating, IEC 60601-1 for skin-contact temperature limits, and ISO 14708-3 for active implanted neurostimulators.

## Plain Definitions for Every Term Used in This Writeup

- **ASTM F2182:** A standard laboratory test method for measuring radio-wave heating near metal medical implants inside an MRI test phantom.
- **FDA (Food and Drug Administration):** The United States government agency that reviews safety and patient evidence before a medical device can be sold.
- **IEC 60601-1:** The international basic safety standard for medical electrical equipment, including maximum safe temperatures on surfaces touching human skin.
- **ISO 14708-3:** The international safety and performance standard for active implanted brain and nerve stimulators.
- **ISO 17025:** The international accreditation standard proving an outside test laboratory uses calibrated equipment and produces regulator-trusted measurements.
- **ISO/TS 10974:** The international technical guide covering full MRI safety testing for active medical implants.
- **MRI (Magnetic Resonance Imaging):** A medical scanner that uses strong magnets (commonly 1.5 or 3.0 tesla) and radio waves to make detailed pictures of soft tissue.
- **Tesla:** The standard unit measuring the strength of an MRI scanner's magnetic field.
