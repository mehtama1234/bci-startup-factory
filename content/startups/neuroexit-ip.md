# NeuroExit IP

> **Category:** Clinical & Operations Software
> **Summary:** Patent-window, trade-secret split, European medical-device readiness, and US health-data safeguard checker for brain-computer interface startups preparing for patent filing or acquisition review.
> **Primary API Endpoint:** `POST /api/exit/audit`
> **Live Path:** `/p/neuroexit-ip/`

## 1. Deep five-whys on why brain-device startups lose patent rights and stall during acquisition review

- **Why 1 — Why do promising brain-computer interface startups lose acquisition deals or get valued far below their engineering spend?** Strategic medical-device buyers price a startup on enforceable exclusivity and market-entry readiness; if a founder's own conference talk or journal paper already destroyed patent rights, or if European and US patient-data compliance files are missing, the buyer cannot safely sell the device or stop competitors from copying it.
- **Why 2 — Why do academic and early-stage neural engineering teams accidentally forfeit patent eligibility before they even hire a patent lawyer?** University labs and grant-funded teams publish posters, preprints, and live demos early to win funding and clinical collaborators, triggering statutory disclosure clocks that start running on the exact day the invention is shown in public.
- **Why 3 — Why does a single public showing create two very different legal deadlines in the United States and Europe?** Under US patent law (`35 U.S.C. 102`), an inventor has a 12-month (`365`-day) grace period after their own first public disclosure to file a patent application, whereas Europe and most other major jurisdictions enforce absolute novelty with no general grace period, meaning any public showing before filing can immediately block foreign patent coverage.
- **Why 4 — Why does filing everything as a patent actually weaken a hardware and software brain-implant company?** Published patent applications disclose manufacturing details after 18 months; exposing cleanroom lithography recipes, parylene-C annealing steps, or neural foundation-model training schedules hands competitors hard-to-detect process knowledge that is far better protected as internal trade secrets, while physical electrode geometries and fail-closed safety interlocks must be patented because buyers and competitors can reverse-engineer them.
- **Why 5 — Why does NeuroExit IP combine patent timing, European medical-device rules, and US health-data security into one fail-closed audit?** Acquirers examine intellectual property, European CE-mark readiness under EU MDR 2017/745, and US health-data safeguards under HIPAA `45 CFR 164.312` together in the same due-diligence data room; checking all three in one deterministic run exposes any single blocker before attorneys or buyers discover it.

## 2. Exact limits and pass/hold rules verified by NeuroExit IP

`NeuroExit IP` exposes `POST /api/exit/audit` and rejects malformed payloads fail-closed (validating `startup_name` up to `80` characters, `modality` in `intracortical`, `ecog`, `endovascular`, `eeg`, `ultrasound`, or `optogenetic`, `eu_mdr_class` in `Class I` through `Class III`, `public_disclosure_days_ago` from `0` to `36,500`, and `hipaa_auto_logoff_minutes` from `1` to `1,440`). The combined gate `exit_ready` returns `True` only when both the patent filing check and the European/US compliance check pass with zero violations.

- **US 35 U.S.C. 102 grace-period rule:** `filing_eligible` passes only when `public_disclosure_days_ago <= 365`. Any disclosure beyond `365` days triggers `USC_35_102_BAR_EXPIRED` and blocks `exit_ready`. Any disclosure with `public_disclosure_days_ago > 0` sets `foreign_absolute_novelty_risk = True` to warn that European and other absolute-novelty jurisdictions may already be blocked.
- **Modality-tailored claim outline and trade-secret split:** `generate_provisional_patent_outline` builds three structured claim templates (independent system claim, independent safety-interlock method claim referencing `ISO 14708-3` thermal and Shannon charge limits, and dependent adaptive PCCP decoder claim) alongside a patent-versus-trade-secret split and a SHA-256 fingerprint (`patent_sha256`).
- **EU MDR 2017/745 Annex I GSPR gates:** `audit_eu_mdr_gspr_and_hipaa` requires all three European regulatory controls to be active: an assigned Basic `UDI-DI` in `EUDAMED` (`EU_MDR_ART27_MISSING_UDI` if false), a completed Clinical Evaluation Report (`EU_MDR_ANNEX14_MISSING_CER` if false), and an active `ISO 13485` Quality Management System (`EU_MDR_ART10_QMS_MISSING` if false).
- **HIPAA 45 CFR 164.312 technical safeguard gates:** The server enforces encryption at rest and in transit (`AES-256` and `TLS 1.3`), unique user identification with tamper-evident audit logs, and automatic clinical workstation logoff at `<= 30` minutes (`HIPAA_AUTO_LOGOFF_CAP_MINUTES = 30`). Exceeding `30` minutes triggers `HIPAA_AUTO_LOGOFF_LONG` and sets `exit_ready = False`.
- **Tamper-evident audit receipt:** Every valid run persists the inputs and verdict in SQLite and returns a cryptographic `receipt_sha256`.

## 3. Where current practice fails and what evidence reviewers require

Early-stage brain-device founders routinely track conference dates in ad-hoc calendars, defer European regulatory planning until after US clinical trials, and leave HIPAA session timeouts unverified on clinical laptops until a hospital IT team or acquirer blocks onboarding. NeuroExit IP provides a fast pre-check, but it is currently an untested software prototype and not legal advice. Its interactive web screen focuses on the 365-day US patent ruler and does not yet search prior art, draft custom legal claims from invention disclosures, or let users edit the full EU MDR and HIPAA checklist interactively. Before filing a real patent or opening a buyer data room, a registered USPTO patent attorney must perform a freedom-to-operate and prior-art search, an accredited European Notified Body must review the Clinical Evaluation Report and technical documentation, and an independent security auditor must verify live HIPAA controls.

## Plain Definitions for Every Term Used in This Writeup

- **35 U.S.C. 102:** The section of US patent law that defines when prior public disclosures block an inventor from receiving a patent, including the 12-month grace period for an inventor's own disclosures.
- **Absolute novelty:** A patent rule used in Europe and many other countries requiring that an invention must never have been publicly disclosed anywhere before a patent application is filed.
- **AES-256 and TLS 1.3:** Standard cryptographic methods used to protect stored health files (at rest) and data traveling over networks (in transit) from unauthorized reading.
- **Basic UDI-DI and EUDAMED:** The Unique Device Identification code assigned to a medical device model and the European Database on Medical Devices where manufacturers must register it before selling in Europe.
- **CE mark:** The official conformity marking required before a medical device can be legally marketed in the European Economic Area.
- **Clinical Evaluation Report (CER):** A formal document proving from clinical and scientific data that a medical device is safe and performs as intended under European rules.
- **ECoG (electrocorticography):** A brain-recording method that places a thin grid of electrodes directly on the outer surface of the brain beneath the skull.
- **EEG (electroencephalography):** A non-invasive method that records electrical brain activity using sensors placed on the scalp.
- **EU MDR 2017/745 and GSPR:** The European Union Medical Device Regulation and its Annex I General Safety and Performance Requirements, which every medical device sold in Europe must satisfy.
- **Fail-closed:** A design rule where any missing input, invalid value, or failed check automatically stops approval rather than letting a questionable case pass.
- **Freedom-to-operate (FTO) opinion:** A legal review by a patent attorney checking whether making or selling a product would infringe someone else's existing active patents.
- **HIPAA 45 CFR 164.312:** The US federal health-privacy regulation requiring technical safeguards—such as encryption, unique user logins, audit logs, and automatic session timeouts—for electronic patient health data.
- **ISO 13485:** The international standard specifying requirements for a medical device manufacturer's Quality Management System.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, covering electrical, thermal, and mechanical safety limits.
- **Notified Body:** An independent organization officially designated by a European country to audit medical device manufacturers and certify higher-risk devices for CE marking.
- **Parylene-C:** A thin, biocompatible polymer coating used to insulate implantable neural electronics from body fluids.
- **PCCP (Predetermined Change Control Plan):** An FDA regulatory framework specifying pre-approved boundaries within which an adaptive software algorithm may update after clinical deployment.
- **SHA-256:** A cryptographic fingerprint function that produces a unique 64-character code for a data record; any edit to the record changes the code completely.
- **USPTO:** The United States Patent and Trademark Office, the federal agency that examines and grants US patents.
