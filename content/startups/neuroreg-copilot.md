# NeuroReg Copilot

> **Category:** Clinical & Operations Software
> **Summary:** Parses CycloneDX and SPDX firmware software bills of materials, checks FDA Section 524B cybersecurity and ISO 10993 biocompatibility thresholds, and exports a fingerprinted PDF summary and ZIP dossier.
> **Primary API Endpoint:** `POST /api/audit/upload-sbom`
> **Live Path:** /p/neuroreg-copilot/

## 1. Step-by-step questions behind automated SBOM, cybersecurity, and biocompatibility pre-checks

- **Why 1 — Why do implantable brain-device submissions stall during the FDA Refuse-to-Accept intake screen?** Within the first 15 days of receiving a premarket or Investigational Device Exemption filing, FDA reviewers verify whether mandatory cybersecurity and biological-safety artifacts are present. A missing machine-readable Software Bill of Materials or an unaddressed critical firmware flaw triggers an immediate administrative hold before technical review even starts.
- **Why 2 — Why do implant firmware teams overlook vulnerable third-party libraries?** Embedded medical firmware combines real-time operating systems, encryption stacks, and lightweight networking libraries pulled from open-source repositories years before clinical freeze. Engineers track their own application code closely while leaving older tamper-proof or kernel dependencies unpatched inside the compiled binary.
- **Why 3 — Why does a missing or outdated Software Bill of Materials block post-market patient safety?** When a new vulnerability is disclosed in a widely used embedded library such as mbedTLS or FreeRTOS, hospitals and regulators must know within days which implanted devices contain the affected version. Without a standardized CycloneDX or SPDX inventory, manufacturers cannot scope patient risk or meet a 30-day critical patch turnaround.
- **Why 4 — Why must cybersecurity readiness be tracked alongside ISO 10993 biological safety?** An implantable brain interface faces dual rejection gates at submission: digital exposure under FDA Section 524B and physical tissue toxicity under ISO 10993. If a team passes firmware scanning while failing cerebrospinal-fluid endotoxin or cell-viability limits, the clinical trial still cannot open.
- **Why 5 — Why does combining automated SBOM parsing, rule-based threshold checks, and fingerprinted dossier exports cut pre-submission rework?** Running a repeatable first-pass check over the parts list, cipher selection, patch turnaround, and biological safety endpoints surfaces missing libraries and out-of-bounds values before expensive regulatory consultants and accredited laboratories compile the final eSTAR package.

## 2. Exact limits and pass/hold rules verified by NeuroReg Copilot

NeuroReg Copilot exposes two JSON verification routes (`POST /api/audit/upload-sbom` and `POST /api/audit/bundle`) plus binary export endpoints (`GET /api/audit/export.pdf` and `GET /api/audit/export.zip`), all logging a `receipt_sha256` digest in SQLite:

- **SBOM parsing and firmware scan (`POST /api/audit/upload-sbom`):** Requires a valid JSON object declaring `bomFormat` (CycloneDX) or `spdxVersion` (SPDX) with `component_count > 0`. Holds the run if `vulnerabilities[]` contains any unresolved `critical` or `high` entry, or if any listed component version falls below the prototype's six-entry firmware advisory floor (`mbedtls < 3.0.0`, `openssl < 3.0.0`, `freertos < 10.4.3`, `zephyr < 3.4.0`, `lwip < 2.2.0`, `wolfssl < 5.6.0`).
- **FDA Section 524B cybersecurity rules (`POST /api/audit/bundle`):** Requires `critical_unpatched_cves == 0`, an approved authenticated cipher (`AES-256-GCM`, `CHACHA20-POLY1305`, or `AES-128-GCM`), anti-replay nonce protection, hardware secure boot with signed over-the-air updates, hardware lockout against unauthenticated wireless stimulation, a critical patch turnaround `<= 30` days, and STRIDE threat-model coverage `>= 90.0%`.
- **ISO 10993 biocompatibility rules (`POST /api/audit/bundle`):** For permanent central-nervous-system implants, requires L929 cell viability `>= 70.0%` (ISO 10993-5), cerebrospinal-fluid endotoxin `<= 0.06 EU/mL` and `<= 2.15 EU/device` (USP `<85>`), chronic GFAP glial scar rim `<= 100.0 um` and NeuN neuronal survival `>= 80.0%` (ISO 10993-6), and extractables toxicological Margin of Safety `>= 1.0` (ISO 10993-18).
- **Dossier exports:** `GET /api/audit/export.pdf` renders a summary PDF and `GET /api/audit/export.zip` packages the PDF, raw JSON payload, and SHA-256 fingerprint for the tenant's latest run.

## 3. Where current practice fails and what evidence reviewers require

Small medical-device teams routinely assemble software inventories manually in word processors and copy biocompatibility values across disconnected spreadsheets, introducing version drift between the firmware binary and the regulatory dossier. NeuroReg Copilot is an early prototype, not regulatory advice: its built-in six-ID firmware advisory list is a short unverified sample (including a known placeholder mismatch where `CVE-2023-5152` on the Zephyr row points to D-Link products in the National Vulnerability Database), and the SBOM upload route fills ISO 10993 fields with unmeasured example numbers. Formal FDA submission still requires live vulnerability scanning against the National Vulnerability Database and CISA Known Exploited Vulnerabilities catalog, accredited penetration testing under UL 2900 or AAMI TIR57, and Good Laboratory Practice ISO 10993 test reports from an ISO 17025 accredited lab.

## Plain Definitions for Every Term Used in This Writeup

- **AAMI TIR57:** Technical guidance defining medical device cybersecurity risk management processes.
- **AEAD Cipher (Authenticated Encryption with Associated Data):** An encryption method such as AES-256-GCM that simultaneously hides data contents and detects any unauthorized modification.
- **CISA KEV (Known Exploited Vulnerabilities):** The United States Cybersecurity and Infrastructure Security Agency catalog of software flaws actively exploited in the wild.
- **CVE (Common Vulnerabilities and Exposures):** A standardized public identifier assigned to a specific known software security flaw.
- **CycloneDX / SPDX:** The two primary machine-readable standard file formats for listing software components inside a product.
- **Endotoxin (EU/mL):** Toxic bacterial cell-wall fragments measured in Endotoxin Units per milliliter; even trace amounts in cerebrospinal fluid trigger severe brain inflammation.
- **eSTAR (electronic Submission Template And Resource):** The interactive electronic template used by the FDA to receive and validate medical device regulatory submissions.
- **FDA Section 524B:** The United States federal statute mandating premarket cybersecurity controls, software bills of materials, and patch plans for connected medical devices.
- **GFAP (Glial Fibrillary Acidic Protein):** A biological marker used in tissue microscopy to measure the thickness of the scar-cell rim forming around an implanted electrode.
- **GLP (Good Laboratory Practice):** A federal quality system governing how non-clinical safety studies are planned, performed, and audited so regulators can trust the data.
- **IDE (Investigational Device Exemption):** Regulatory permission from the FDA allowing an unapproved medical device to be used in a human clinical study.
- **ISO 10993:** The international series of standards evaluating whether medical device materials harm living cells or tissue.
- **ISO 17025:** The international accreditation standard confirming that a testing laboratory produces valid, calibrated experimental measurements.
- **NeuN:** A protein marker specific to living nerve-cell nuclei used to count neuronal survival around a chronic brain implant.
- **NVD (National Vulnerability Database):** The United States government repository of publicly disclosed software vulnerabilities and severity scores.
- **OTA (Over-the-Air):** Wireless delivery of firmware or software updates to a deployed device.
- **SBOM (Software Bill of Materials):** A complete machine-readable inventory of every open-source and commercial software library compiled into a device.
- **SHA-256:** A tamper-proof hash function that generates a 64-character fingerprint of a file or dossier to expose later edits.
- **SQLite:** A single-file local database used by the server to store audit runs and receipts.
- **STRIDE:** A structured threat-modeling method covering Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, and Elevation of Privilege.
- **UL 2900:** A standard defining technical cybersecurity testing requirements for network-connected medical devices.
- **USP `<85>`:** The United States Pharmacopeia standard test method for quantifying bacterial endotoxins on medical products.
