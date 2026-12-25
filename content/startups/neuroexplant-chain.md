# NeuroSterile Explant Check

> **Category:** Clinical & Operations Software
> **Summary:** Hard-stop chain-of-custody and cold-chain verification tool for tracking removed brain implants from the operating room to the failure-analysis laboratory.
> **Primary API Endpoint:** `POST /api/neuroexplant-chain/verify`
> **Live Path:** `/p/neuroexplant-chain/`

## 1. Step-by-step questions on why removed brain implants lose failure-analysis evidence during hospital-to-lab transit

- **Why 1 — Why do brain-implant manufacturers often fail to determine the true underlying cause when an implanted device stops working and is surgically removed?** The physical and chemical clues on a removed implant—such as microscopic insulation cracks, electrode corrosion, and attached brain-tissue scar layers—are frequently damaged or legally invalidated between operating-room extraction and laboratory intake.
- **Why 2 — Why does a single broken handling step ruin an entire explant investigation?** If an operating-room nurse drops the device into harsh chemical fixative instead of sterile saline, if a courier breaks the double biohazard pouch seal, or if the shipment sits unrefrigerated on a loading dock for days, the laboratory can no longer tell whether coating delamination or electrical drift happened inside the patient's brain or during transit.
- **Why 3 — Why do regulators treat an incomplete or ambiguous handling log as a quality-system failure?** Under medical-device complaint-handling and medical-device reporting rules (`21 CFR 820.198` and `21 CFR 803`), a manufacturer must maintain an unbroken chain of custody for returned biohazardous devices; a blank status line or unverified handoff breaks evidentiary traceability and blocks closing the underlying cause investigation.
- **Why 4 — Why do hospital surgical teams and courier handoffs routinely leave gaps in explant logs?** Operating rooms focus on patient safety rather than device forensics, and explant returns cross multiple organizations—the surgical suite, hospital pathology, a third-party biohazard courier, and the manufacturer's failure-analysis lab—each using different paper forms and inconsistent status words.
- **Why 5 — Why does NeuroSterile Explant Check enforce a strict zero-tolerance hold rule across every row and optional cold-chain bounds?** Requiring 100% of logged steps to carry an explicit clear status, counting any blank, unknown, or missing row as an automatic hold, and checking transit time and peak temperature bounds prevents compromised explants from silently entering failure-analysis reports as clean evidence.

## 2. Exact limits and pass/hold rules verified by NeuroSterile Explant Check

`NeuroSterile Explant Check` evaluates handling-log counts and optional cold-chain live readings at `POST /api/neuroexplant-chain/verify` using strict hard-stop validation (`MAX_ROW_COUNT = 10,000,000`, rejecting booleans, negative counts, non-integers, or counts where `passed_rows + blocked_rows + unclear_rows > total_rows`).

- **Row-level status classification (browser parser):** Every CSV handling log must include a `status` column. Explicit clear words are `pass`, `passed`, `done`, and `ok`. Explicit failure words are `fail`, `failed`, `error`, `rejected`, and `denied`. Any blank cell or unrecognized word is classified as `unclear`.
- **Unaccounted-row hard-stop rule (server):** The server computes `unaccounted = total_rows - (passed_rows + blocked_rows + unclear_rows)` and folds any missing rows into `effective_unclear = unclear_rows + unaccounted`. A log cannot pass by omitting rows.
- **Strict 100% clear-row pass gate:** `pass_pct` is calculated as `round((passed_rows / total_rows) * 100.0, 1)`. The server marks `passed = True` only when `total_rows > 0`, `blocked_rows == 0`, `effective_unclear == 0`, `passed_rows == total_rows`, and `cold_chain_ok` is `True`. Even a single failed or blank row places the entire return log on hold.
- **Cold-chain transit and thermal excursion limits:** When optional `transit_hours` (valid range `0.0` to `10,000.0` hours) or `peak_temp_c` (valid range `-100.0` to `200.0 °C`) are supplied to the API, `cold_chain_ok` fails immediately if `transit_hours > 48.0` hours (`MAX_TRANSIT_HOURS = 48.0`) or `peak_temp_c > 15.0 °C` (`MAX_PEAK_TEMP_C = 15.0`).
- **Tamper-proof run receipt and export pack:** Each verified log is stored in SQLite with a `receipt_sha256` fingerprint, and the interface exports a PDF summary and a ZIP bundle containing per-file SHA-256 checksums.

## 3. Where current practice fails and what evidence reviewers require

Most early-stage neurotechnology teams still track returned explants with emailed PDFs, handwritten biohazard labels, and ad-hoc temperature strips that are reviewed days after the package arrives. NeuroSterile Explant Check demonstrates a strict zero-tolerance gate, but it is currently an untested software prototype that has not been used by an implant maker or reviewed by the FDA. In the current web interface, only the row counts are sent to the server, while the 48-hour and `15.0 °C` cold-chain sliders operate as a local screen preview rather than being bound to a live IoT data logger, and the checker does not yet validate timestamps, courier signatures, or biological contamination tests. Production quality-system use requires validated electronic signatures under `21 CFR Part 11`, automated ingestion from calibrated transit temperature loggers, and documented standard operating procedures signed off by hospital pathology and manufacturer quality assurance teams.

## Plain Definitions for Every Term Used in This Writeup

- **21 CFR 803 and 21 CFR 820.198:** US federal regulations requiring medical device manufacturers to report device-related deaths, serious injuries, or malfunctions to the FDA and to maintain formal complaint and failure-investigation files.
- **21 CFR Part 11:** FDA regulations defining the technical and procedural controls required for electronic records and signatures to be legally trustworthy.
- **Biohazard chain of custody:** A chronological, signed record documenting every person who handled, sealed, transported, and received a biologically contaminated medical device after surgical removal.
- **Cold chain:** Temperature-controlled packaging and transport used to preserve biological tissue and delicate materials on a removed implant during shipment.
- **CSV (comma-separated values):** A plain-text table format where each line is a data record and fields are separated by commas.
- **Delamination:** Physical separation or peeling of thin protective polymer or metal layers on an implantable electrode array.
- **Explant:** A medical device that has been surgically removed from a patient's body after implantation and returned for inspection or disposal.
- **Hard-stop:** A verification rule where any missing data, blank field, or ambiguous status automatically blocks approval instead of assuming the step succeeded.
- **SHA-256:** A tamper-proof fingerprint algorithm that generates a unique 64-character code for a file or record so any later alteration is immediately detectable.
- **Thermal excursion:** An event in which a shipped package rises above its allowed temperature limit during transit.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
