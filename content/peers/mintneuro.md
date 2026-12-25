# MintNeuro — Peer Company Profile

> **Category:** Infrastructure (Implantable and Wearable Neural Silicon)
> **Modality:** Fabless Neural Interface CMOS Application-Specific Integrated Circuits (ASICs)
> **Regulatory Pathway:** Active Implantable & Wearable Semiconductor Subsystem Vendor (B2B Foundry Supplier)
> **Current Stage:** Commercial UK fabless semiconductor spinout from Imperial College London (founded 2022) building custom ultra-low-power neural recording, stimulation, and power-management ASICs through commercial foundries.
> **Peer Briefing Deck:** `docs/decks/mintneuro.html`

## 1. Step-by-step questions breakdown of why MintNeuro builds fabless neural silicon for medical device teams

- **Why 1 — What main blocker do brain-implant and neuromodulation startups hit early in hardware development?** Off-the-shelf commercial microchips are built for phones, industrial sensors, or consumer audio—not for sitting sealed inside the human skull or neck for ten years. Implant startups need custom microchips that amplify microvolt-level brain signals right next to millivolt-level stimulation pulses while burning only microwatts of battery power so surrounding tissue does not heat up.
- **Why 2 — Why can most medical device startups not design these custom chips in-house?** Designing an implantable medical complementary metal-oxide-semiconductor (CMOS) analog front-end (AFE) chip requires rare mixed-signal bioelectronics engineers, expensive electronic design automation (EDA) tool licenses, multi-hundred-thousand-dollar semiconductor foundry tape-outs, and years of iterative bench testing. Hiring that team from scratch forces an early clinical startup to spend millions of dollars and 18 to 36 months before it can even test its first animal prototype.
- **Why 3 — Why did MintNeuro spin out of Imperial College London as a modular fabless semiconductor supplier?** Founded in 2022 by Dr. Dorian Haci, Prof. Tim Constandinou, Prof. Andrew Jackson, and Prof. Tim Denison, MintNeuro draws on deep academic bioelectronics work in implantable neural acquisition and closed-loop stimulation. Operating as a fabless vendor—designing reusable silicon building blocks and fabricating wafers at established commercial foundries—lets MintNeuro amortize chip architecture costs across multiple epilepsy, Parkinson's, and BCI hardware customers rather than owning a multi-billion-dollar fabrication plant.
- **Why 4 — Why does the B2B picks-and-shovels silicon model lower clinical-trial binary risk compared with a single-device startup?** A standalone BCI implant company bets its entire existence on one surgical approach, one clinical indication, and one multi-year FDA Premarket Approval (PMA) trial. A neural ASIC supplier earns non-recurring engineering (NRE) design fees, intellectual property (IP) licensing revenue, and per-chip supply orders across multiple Active Implantable Medical Device (AIMD) and wearable customers simultaneously, generating B2B revenue years before any single client completes pivotal human trials.
- **Why 5 — Why do fabless medical ASIC vendors still face long sales cycles and strict quality barriers?** Implant customers cannot swap out a core silicon chip lightly because every silicon revision triggers fresh system-level verification under ISO 14708-3, biocompatibility testing, hermetic packaging qualification, and regulatory review. MintNeuro must therefore prove long-term foundry supply continuity (medical implants stay on the market for a decade or more after commercial chips go obsolete), maintain strict lot-to-lot electrical traceability, and protect each customer's proprietary design blocks.

## 2. Clinical evidence, regulatory track, and open engineering questions for MintNeuro

- **Verified company origin and commercial model:** Spun out of Imperial College London in 2022, MintNeuro operates commercially out of the UK, supplying B2B semiconductor design services, reusable silicon IP licensing, and custom fabless ASIC manufacturing through commercial foundry partners to European, UK, and US neurotech device makers.
- **Subsystem architecture scope:** MintNeuro's modular CMOS platform spans low-noise neural signal acquisition (analog front-ends), charge-balanced closed-loop stimulation safety circuits, implantable power management, and on-chip digital signal processing.
- **Evidence and regulatory boundary:** MintNeuro is a B2B semiconductor subsystem vendor, not a standalone medical device manufacturer. Its chips are integrated inside customer-owned medical implants or wearables; each customer remains legally responsible for obtaining FDA IDE/PMA approval, FDA 510(k) clearance, or EU Medical Device Regulation (MDR) certification for its finished clinical system.
- **2x2 modality position:** In our atlas, MintNeuro sits at subsystem-level invasiveness (38 out of 100) and high signal bandwidth (84 out of 100), reflecting silicon engineered to support dense implantable and wearable neural interfaces without performing surgery itself.
- **Open engineering questions:** Key long-term execution questions include guaranteeing 10-to-15-year semiconductor process-node availability at commercial foundries, shrinking per-channel power consumption further as BCI channel counts climb past 1,024 channels, and hardening on-chip charge-balance and live readings security circuits to meet evolving FDA cybersecurity and IEC 60601 / ISO 14708-3 audit standards.
- **Benchmarking against internal studio concepts:** MintNeuro is the closest real-world peer to NeuroASIC Forge and highlights an open complementary wedge for IDE-Pilot QMS: while MintNeuro supplies UK fabless neural silicon, almost no real-world peer bundles implantable CMOS subsystem verification directly into automated FDA 21 CFR 812/820 design-history packaging.

## Plain Definitions for Every Term Used in This Peer Profile

- **21 CFR 812 / 820:** U.S. federal regulations governing Investigational Device Exemptions (812) and Quality System / design-history records (820) for medical devices.
- **510(k):** A U.S. FDA clearance pathway for moderate-risk medical devices shown to be substantially equivalent to an already cleared device.
- **AFE:** Analog front-end — the sensitive input circuit on a chip that captures and amplifies tiny microvolt electrical signals from neurons before converting them into digital numbers.
- **AIMD:** Active Implantable Medical Device — a powered medical device surgically placed inside the body, such as a deep brain stimulator or cortical BCI.
- **ASIC:** Application-specific integrated circuit — a custom silicon microchip designed for one specialized task rather than general-purpose computing.
- **B2B:** Business-to-business — selling components, software, or engineering services to other companies rather than to patients or consumers.
- **BCI:** Brain-computer interface — hardware and software that reads signals from the nervous system or sends electrical signals back to it.
- **Charge-balanced stimulation:** Delivering an equal and opposite electrical recovery pulse after every stimulation pulse so net electrical charge does not build up and corrode electrodes or damage brain tissue.
- **CMOS:** Complementary metal-oxide-semiconductor — the standard silicon manufacturing technology used to build ultra-low-power microchips.
- **EDA:** Electronic design automation — specialized software tools engineers use to lay out and simulate microscopic chip circuits before manufacturing.
- **EU MDR:** European Union Medical Device Regulation — the legal framework governing safety, clinical evidence, and approval of medical devices sold in Europe.
- **Fabless:** A semiconductor business model in which a company designs custom microchips but contracts outside specialist factories (foundries) to manufacture the physical silicon wafers.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews and approves medical devices in the United States.
- **Foundry tape-out:** Sending the finalized digital blueprint of a microchip to a semiconductor factory so physical silicon masks and wafers can be manufactured.
- **IDE:** Investigational Device Exemption — FDA permission required before testing an unapproved high-risk medical implant in humans.
- **IEC 60601 / ISO 14708-3:** International engineering safety standards governing electrical leakage, tissue heating, electromagnetic immunity, and mechanical durability for medical electrical equipment and implantable neurostimulators.
- **IP:** Intellectual property — reusable, legally protected circuit designs and engineering blueprints licensed to hardware customers.
- **NRE:** Non-recurring engineering — one-time upfront fees paid to design, simulate, and fabricate a custom chip before per-unit manufacturing begins.
- **PMA:** Premarket Approval — the strictest U.S. FDA approval pathway required for high-risk Class III medical implants.
- **QMS:** Quality management system — the documented rules a medical company follows to design, test, manufacture, and track every unit safely.
