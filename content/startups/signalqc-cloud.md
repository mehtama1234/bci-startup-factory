# SignalQC Cloud

> **Category:** Clinical & Operations Software
> **Summary:** Inspects uploaded EEG CSV and EDF recordings channel by channel for flatlines, amplifier overload, and 50/60 Hz powerline hum, and exports fingerprinted PDF and ZIP reports.
> **Primary API Endpoint:** `POST /api/qc/upload-recording`
> **Live Path:** `/p/signalqc-cloud/`

## 1. Step-by-step questions behind chair-side EEG quality control in multi-site studies

- **Why 1 — Why do multi-site brain-recording clinical trials lose 15% to 30% of their collected EEG sessions during central analysis?** Because loose scalp sensors, dried conductive gel, clipped amplifiers, or ungrounded power cables corrupt individual channels during the visit, yet technicians do not catch the defects until weeks later when files reach a central core lab.
- **Why 2 — Why do recording technicians miss bad channels while the patient is still in the chair?** Because visual scrolling through 16 to 64 live traces under clinic time pressure easily misses a single flat sensor, brief rail saturation, or strong 50/60 Hz mains hum hidden under raw drift.
- **Why 3 — Why is catching bad channels weeks later so expensive for pharma trials and BCI labs?** Because re-booking a patient for a repeat clinical visit costs over a thousand dollars per session, breaks longitudinal baseline timing before drug dosing, and shrinks statistical power in Phase II and Phase III trials.
- **Why 4 — Why do standard file exports alone fail to guarantee usable trial data?** Because European Data Format (EDF) files can be exported with truncated headers, non-standard versions, or uncalibrated channels, and multi-site studies also face cross-session signal drift and site-to-site headset variance.
- **Why 5 — Why does SignalQC Cloud run automated channel amplitude and Goertzel powerline checks immediately on upload?** Because scoring every channel against fixed microvolt and mains-hum thresholds in seconds lets a technician re-seat specific sensors before the patient leaves the room, while archiving a SHA-256 fingerprinted report for audit review.

## 2. Exact limits and pass/hold rules verified by SignalQC Cloud

SignalQC Cloud exposes two analysis routes plus binary exports (`GET /api/qc/export.pdf` and `GET /api/qc/export.zip`):

- **Real recording channel QC (`POST /api/qc/upload-recording`):**
  - Accepts `csv_text` (multi-channel microvolt tables, skipping a leading time column) or `edf_base64` (binary EDF version `0` files, decoding up to 4 data records of 16-bit ADC samples scaled from digital min/max to physical min/max).
  - **Flatline rule:** Channel root mean square (`rms_uv`) `< 0.05 µV`, or no readable numeric samples in the column.
  - **Overload (saturation) rule:** Peak absolute amplitude `> 5000.0 µV`.
  - **Mains hum rule (EDF files only):** Pure-Python Goertzel discrete Fourier transform power at `50.0 Hz` and `60.0 Hz` divided by channel variance exceeds `0.45` (checked when sampling rate exceeds `100 Hz` for 50 Hz or `120 Hz` for 60 Hz).
  - **Recording pass rule:** Usable channels `>= 85.0%` of total channels (and `edf_version == "0"` for EDF uploads).
- **Cross-session drift and pharma companion-diagnostic models (`POST /api/qc/analyze`, simulated with fixed defaults during upload):**
  - **BIDS 1.9 / NWB 2.7 drift calibration (`simulate_bids_nwb_drift_calibration`):** Models unaligned accuracy loss from manifold rotation `(1 - cos(theta)) * 42.0`, impedance creep (`* 0.14`), and channel dropout (`* 0.55`), then applies Procrustes alignment recovery scaled by `min(1.0, recalibration_minutes / 1.5)`. Pass requires recalibrated accuracy `>= 85.0%`, recalibration time `<= 3.0 min`, channel dropout `<= 20.0%`, and impedance creep `<= 100.0%`.
  - **Pharma biomarker audit (`audit_pharma_biomarker_cdx`):** Pass requires test-retest ICC `>= 0.80`, cross-site CV `<= 8.0%`, blinded central-reader usable epoch yield `>= 95.0%`, responder effect-size enrichment lift `>= 1.5x`, and 21 CFR Part 11 audit trail active.

## 3. Where current practice fails and what evidence reviewers require

Many labs rely on ad-hoc scripts that vary by site and leave no traceable record of why a session passed or failed. In this prototype, SignalQC Cloud checks only the first 4 data records of an EDF file, assumes physical units are stored in microvolts, and runs the drift and pharma biomarker checks on fixed stand-in values during file uploads rather than on the uploaded recording. Clinical trial sponsors and regulators still require full-recording artifact review by a trained neurophysiologist, validated 21 CFR Part 11 electronic audit trails, prospective multi-site harmonization studies, and FDA Biomarker Qualification Program review for companion-diagnostic claims.

## Plain Definitions for Every Term Used in This Writeup

- **EEG (Electroencephalography):** Recording electrical brain activity through sensors placed on the scalp.
- **CSV / TSV:** Plain-text table files where columns of numbers are separated by commas (CSV) or tabs (TSV).
- **EDF (European Data Format):** A standard binary file format used by hospitals and research labs to store multi-channel brain and sleep recordings.
- **ADC (Analog-to-Digital Converter):** Hardware that turns continuous voltage from scalp sensors into stored digital integers.
- **RMS (Root Mean Square) in µV:** A measure of how much a signal fluctuates around its average level, expressed in microvolts (millionths of a volt).
- **Mains Hum (50/60 Hz):** Electrical interference picked up from wall power lines, oscillating at 50 cycles per second in Europe/Asia or 60 cycles per second in North America.
- **Goertzel Algorithm:** A fast mathematical method for measuring signal power at one specific frequency (here 50 Hz and 60 Hz).
- **BIDS / NWB:** Standardized folder and file schemas (Brain Imaging Data Structure and Neurodata Without Borders) used to share neural datasets cleanly.
- **Procrustes Alignment:** A geometric rotation method that realigns shifted neural signals across recording days back to a baseline coordinate map.
- **ICC (Intraclass Correlation Coefficient):** A 0-to-1 reliability score measuring how consistently a biomarker repeats when measured twice in the same person.
- **CV (Coefficient of Variation):** A percentage measuring how much readings scatter across different hospital sites or headsets.
- **21 CFR Part 11:** U.S. FDA rules governing electronic records, audit trails, and electronic signatures in regulated clinical trials.
- **SHA-256 Fingerprint:** A 64-character checksum bundled in the ZIP export that changes if any file in the report is modified.
- **BCI:** Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
