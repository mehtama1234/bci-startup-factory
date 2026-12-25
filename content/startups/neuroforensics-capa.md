# NeuroForensics CAPA

> **Category:** Clinical & Operations Software
> **Summary:** Post-explant electrical and microscopy failure-analysis gate paired with FDA 21 CFR Part 7 recall classification, 21 CFR 806 reporting triage, and CAPA closure tracking.
> **Primary API Endpoint:** `POST /api/forensics/audit`
> **Live Path:** `/p/neuroforensics-capa/`

## 1. Step-by-step questions on why post-market brain-implant failures escalate into delayed FDA recalls and compliance findings

- **Why 1 — Why can a single unexplained failure in an implanted brain device halt an entire commercial fleet or clinical trial?** When an active brain implant drops live readings packets, loses stimulation control, or degrades in vivo, regulators require the manufacturer to prove quickly whether the fault is an isolated unit defect or a systemic design hazard threatening every implanted patient.
- **Why 2 — Why do quality teams often miss the connection between what the failure-analysis lab sees on a removed implant and what field engineers log from living patients?** In many device companies, physical explant forensics—micro-CT scans, electrochemical impedance spectroscopy (`EIS`), and scanning electron microscopy (`SEM`)—live in engineering lab notebooks, while field complaints, health-hazard evaluations, and Corrective and Preventive Action (`CAPA`) deadlines live in separate regulatory folders.
- **Why 3 — Why are post-explant electrical impedance drift and coating cracking decisive physical clues?** If post-explant electrode impedance has drifted more than `2.5` times above its pre-implant baseline, or if scanning electron microscopy reveals dielectric cracking or delamination on more than `1.0%` of electrode sites, the underlying cause points to chronic material breakdown inside body fluids rather than a transient wireless glitch.
- **Why 4 — Why does misclassifying harm severity or missing the 10-working-day reporting clock create severe legal exposure under FDA rules?** Under `21 CFR Part 7`, a defect with a reasonable or low probability of causing life-threatening injury triggers a Class I recall requiring immediate field action; under `21 CFR 806`, field corrections or removals taken to reduce a health risk generally require a formal report to the FDA within `10` working days, and late or missed filings trigger warning letters and enforcement actions.
- **Why 5 — Why does NeuroForensics CAPA combine the explant lab file and the field recall file into a single hard-stop case check?** Reading the physical explant limits (`EIS` drift, `SEM` delamination, custody/micro-CT completion, and 30-day underlying cause turnaround) alongside the `Part 7` recall class and `Part 806` reporting trigger ensures that neither a lab hardware failure nor a field hazard can clear vigilance review independently.

## 2. Exact limits and pass/hold rules verified by NeuroForensics CAPA

`NeuroForensics CAPA` exposes `POST /api/forensics/audit` with strict hard-stop parsing (`case_id` up to `128` chars, `event_title` up to `256` chars, `eis_impedance_drift_ratio` strictly `> 0.0` and `<= 1000.0`, `capa_root_cause_days` and `capa_age_days` integers `0` to `36,500`, `affected_implanted_units` `0` to `100,000,000`, `severity_level` in `minor`, `moderate`, or `life_threatening`, and `probability_of_harm` in `remote`, `low`, or `reasonable`). The combined gate `vigilance_clear` returns `True` only when both `explant_forensics["passed"]` and `qms_capa["passed"]` are `True`.

- **Post-explant lab forensics rules (`audit_explant_forensics`):** A case fails and enters `EXPLANT_FORENSICS_CAPA_HOLD` if any of four gates fail: missing biohazard chain-of-custody or non-destructive micro-CT (`FORENSICS_CUSTODY_GAP`), post-explant impedance drift ratio `> 2.50x` pre-implant baseline (`EIS_DRIFT_EXCESSIVE`), SEM dielectric cracking or delamination `> 1.00%` of sites (`SEM_DELAMINATION_FAIL`), or underlying cause analysis duration `> 30` days (`CAPA_SLA_OVERDUE`).
- **FDA 21 CFR Part 7 recall classification rules (`audit_qms_capa_and_recall`):**
  - `life_threatening` severity with `low` or `reasonable` probability → `FDA_CLASS_I_RECALL_IMMEDIATE`, `fda_21cfr806_10day_report_required = True`, `capa_sla_days = 10`, and automatic hold (`CLASS_I_RECALL_TRIGGER`).
  - `moderate` severity (any probability) OR `life_threatening` severity with `remote` probability → `FDA_CLASS_II_FIELD_CORRECTION`, `capa_sla_days = 30`, and `fda_21cfr806_10day_report_required = True` whenever no over-the-air firmware fix is available OR `affected_implanted_units >= 50`.
  - `minor` severity → `FDA_CLASS_III_OR_ROUTINE_CAPA`, `fda_21cfr806_10day_report_required = False`, `capa_sla_days = 60`.
- **Overdue CAPA underlying cause escalation rule:** If `root_cause_verified` is `False` and `capa_age_days > capa_sla_days`, the engine raises `OVERDUE_CAPA_SLA` and blocks `vigilance_clear`.
- **Signed run receipt:** Every valid audit stores the sanitized case parameters and dual verdict in SQLite and returns a tamper-proof `receipt_sha256`.

## 3. Where current practice fails and what evidence reviewers require

Small neurotechnology quality teams often triage field complaints by email before the explant lab finishes micro-CT and SEM microscopy, leading to inconsistent Health Hazard Evaluations and missed 10-day `21 CFR 806` reporting deadlines. NeuroForensics CAPA demonstrates unified lab-plus-field triage, but it is currently an untested software prototype that files nothing with the FDA and is not a legal or clinical decision tool. In the current web interface, four underlying values are held fixed (`chain_of_custody_and_microct_done = True`, `sem_delamination_site_pct = 0.4%`, `root_cause_verified = True`, and `ota_firmware_mitigation_available = True`), which means the `SEM` crack check and the overdue `CAPA` age check cannot yet be tripped from the form alone. Real post-market vigilance requires an accredited failure-analysis laboratory report, formal Health Hazard Evaluation sign-off by a qualified clinician and regulatory officer, `21 CFR Part 11` validated electronic records, and direct official submission to FDA MedWatch and district recall coordinators.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 806:** The US federal regulation requiring medical-device manufacturers to report field corrections or removals taken to reduce a health risk to the FDA within 10 working days.
- **21 CFR 820.100 and 820.198:** US quality-system regulations governing Corrective and Preventive Action (`CAPA`) procedures and formal complaint-file investigations (now harmonized with ISO 13485 under the FDA's Quality Management System Regulation).
- **21 CFR Part 7:** US federal rules defining FDA recall classifications: Class I (reasonable probability of serious health consequences or death), Class II (temporary or medically reversible health consequences), and Class III (unlikely to cause adverse health consequences).
- **CAPA (Corrective and Preventive Action):** A formal quality-management investigation and engineering fix designed to eliminate the underlying cause of a device defect and prevent it from recurring.
- **Dielectric delamination:** Separation or cracking of the thin electrically insulating coating protecting an implanted electrode array from body fluids.
- **EIS (electrochemical impedance spectroscopy):** An electrical laboratory measurement across multiple frequencies that quantifies how much an implant's electrode contacts resist current compared to their pre-implant baseline.
- **Explant:** An implanted medical device that has been surgically removed from a patient and returned for failure investigation.
- **Micro-CT (micro-computed tomography):** A high-resolution 3D X-ray scan of a small physical device used to inspect internal wires and seals without cutting the implant open.
- **OTA (over-the-air) firmware mitigation:** A wireless software update sent to implanted or external device controllers to correct a fault without performing surgery.
- **SEM (scanning electron microscopy):** Ultra-high-magnification electron imaging used to inspect microscopic surface cracks, corrosion, or peeling on removed implant coatings.
- **SLA (Service Level Agreement / closure target):** A maximum allowed number of calendar days to finish a underlying cause investigation or CAPA step.
- **SHA-256:** A tamper-proof fingerprint function that generates a unique 64-character code for a saved audit record so any later modification is immediately detectable.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
