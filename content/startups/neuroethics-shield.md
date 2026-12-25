# NeuroEthics Shield

> **Category:** Clinical & Operations Software
> **Summary:** Policy verification tool that checks a brain-implant company's neural-data non-sale promise, explicit opt-in consent, human kill-switch stop time, deletion deadline, and surgical explant escrow reserve.
> **Primary API Endpoint:** `POST /api/ethics/upload-policy` (and `POST /api/ethics/audit`)
> **Live Path:** `/p/neuroethics-shield/`

## 1. Step-by-step questions behind neurorights privacy, kill-switch speed, and explant escrow funding

- **Why 1 — Why do brain-implant patients face severe harm if a neurotechnology company goes bankrupt or sells raw neural recordings?**
  Unlike a wearable fitness tracker that a customer can simply take off, an implanted brain-computer interface (BCI) sits inside the skull or on neural tissue. If the manufacturer shuts down without dedicated funds for surgical removal (explantation) or ongoing maintenance, patients are left with unsupported hardware inside their bodies. At the same time, raw neural recordings can reveal medical conditions, cognitive states, or biometric identity that cannot be changed once sold or leaked.
- **Why 2 — Why do standard software privacy policies fail to protect implanted patients?**
  Generic consumer privacy templates rely on opt-out clauses, broad third-party data-sharing language, and 30-to-90-day deletion windows. Those terms conflict with emerging neural-data privacy statutes such as Colorado HB24-1058 and California SB 1223, which treat neural data as sensitive biometric information requiring explicit opt-in consent.
- **Why 3 — Why does a human-override kill switch require a millisecond stop ceiling?**
  Under European Union Artificial Intelligence Act (EU AI Act) Annex III and Article 14 human-oversight principles for high-risk medical AI systems, a clinician or patient must be able to halt unintended stimulation or decoding immediately. A software stop command delayed by several hundred milliseconds allows unwanted pulses or erroneous robotic commands to complete before shutdown.
- **Why 4 — Why must explant escrow funding scale directly with the number of implanted patients?**
  Surgical removal of an intracranial implant, operating room time, anesthesia, and post-operative follow-up carry a substantial per-patient cost. A flat reserve that looks large during a 10-patient pilot becomes severely underfunded once 50 or 100 patients are implanted, leaving hospitals and families to absorb surgical removal expenses if the sponsor becomes insolvent.
- **Why 5 — Why does NeuroEthics Shield enforce a strict five-point hard-stop policy gate and flag unchecked topics explicitly?**
  `POST /api/ethics/upload-policy` and `POST /api/ethics/audit` reject missing numbers, quoted booleans, or oversized payloads (`> 200,000` bytes), enforce hard caps on stop time, deletion deadline, and per-patient escrow funding, and generate a PDF report and SHA-256 fingerprinted ZIP pack that explicitly list the four governance areas not yet verified by the form.

## 2. Exact limits and pass/hold rules verified by NeuroEthics Shield

Both `POST /api/ethics/audit` and `POST /api/ethics/upload-policy` evaluate `evaluate_governance_gate` hard-stop. Every boolean must be a native JSON `true` or `false`, and every numeric field must be present, finite, and within range. The gate returns `governance_compliant = true` only when all five checks pass:

- **Prohibition on selling raw neural data (`neural_data_sale_prohibited`):** Must be `true`.
- **Explicit written opt-in biometric consent (`explicit_biometric_consent`):** Must be `true`.
- **Human-override kill-switch stop time (`human_override_kill_switch_ms`):** Allowed input `0.0` to `60,000.0 ms`; must be `<= 100.0 ms` to pass.
- **Patient data deletion deadline (`patient_data_deletion_sla_hours`):** Allowed whole-number input `0` to `8,760 hours`; must be `<= 72 hours` to pass.
- **Surgical explant escrow reserve (`escrow_reserve_usd`):** Must be `>= implanted_patients * $48,000` (with `implanted_patients` a whole number from `0` to `1,000,000`). If `implanted_patients == 0`, required escrow is `$0`.
- **Unchecked topics surfaced in every report:** On-device retention of raw brain signals, prohibition on unconsented mood or intention inference, EU AI Act technical documentation, and post-closure software key escrow and support duration are explicitly marked as not asked and not verified.
- **Exports:** `GET /api/ethics/export.pdf` and `GET /api/ethics/export.zip` generate a Data Protection Officer (DPO) report and a SHA-256 fingerprinted dossier bundle.

## 3. Where current practice fails and what evidence reviewers require

Early neurotechnology startups frequently defer explant funding, data-erasure daily steps, and kill-switch latency verification until hospital contracting or ethics review, causing months of delay when an Institutional Review Board (IRB) asks how patients will be protected if the company fails. NeuroEthics Shield is a fixed-rule policy checklist using prototype limits rather than legal counsel. Before enrolling patients or launching commercially, healthcare attorneys, a company's DPO, and hospital IRBs require signed legal review against applicable state neural-privacy statutes and the EU AI Act, funded third-party escrow agreements held outside company operating accounts, hardware-in-the-loop kill-switch verification, and audited data-deletion logs.

## Plain Definitions for Every Term Used in This Writeup

- **BCI (Brain-Computer Interface):** A medical system that reads electrical brain activity and translates it into digital commands or therapeutic responses.
- **Biometric consent (opt-in):** Clear, affirmative written permission given by a patient before biological or neural data is collected or processed.
- **California SB 1223 / Colorado HB24-1058:** United States state privacy laws enacted in 2024 that classify neural data as sensitive personal information.
- **DPO (Data Protection Officer):** A designated compliance leader responsible for overseeing an organization's data privacy practices and legal obligations.
- **EU AI Act (Annex III / Article 14):** European Union legislation classifying certain medical and biometric AI systems as high-risk and requiring effective human oversight mechanisms.
- **Explant escrow:** Dedicated money held in a separate protected account to pay for surgical removal and aftercare of implanted devices if the manufacturer ceases operations.
- **Explantation:** The surgical procedure to remove an implanted medical device from a patient's body.
- **IRB (Institutional Review Board):** An independent ethics board that reviews clinical trial protocols to protect patient rights, privacy, and welfare.
- **Kill switch (`human_override_kill_switch_ms`):** A manual hardware or software emergency stop that immediately halts device stimulation or actuation within a defined number of milliseconds.
- **Neurorights:** Ethical and legal principles aimed at protecting mental privacy, cognitive liberty, and personal ownership of neural data.
- **SHA-256 fingerprint:** A 64-character tamper-proof hash computed from a run's saved inputs and outputs so later edits to the file can be detected.
- **SLA (Service-Level Agreement):** A binding time commitment—here, the maximum number of hours allowed to delete a patient's neural data after a request.
