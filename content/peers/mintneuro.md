# MintNeuro

> **Summary:** MintNeuro designs custom ultra-low-power microchips for brain implants and wearables, letting medical device companies skip years of chip design while relying on outside semiconductor factories to build the silicon.

## 1. Brain implants cannot use phone microchips because listening to microvolts next to stimulation pulses without heating tissue takes custom silicon

- **Why 1 — What early hardware wall do brain-implant and nerve-stimulation startups hit?** Off-the-shelf chips are built for phones, cars, or consumer audio—not for sitting sealed inside a human skull or neck for ten years. Implant makers need custom silicon that amplifies millionth-of-a-volt brain signals right next to thousandth-of-a-volt stimulation pulses while burning only millionths of a watt of battery power so surrounding tissue never warms up.
- **Why 2 — Why can most medical device startups not design those custom chips themselves?** Designing a medical CMOS brain-interface microchip requires rare mixed-signal bioelectronics engineers, expensive chip-layout software, multi-hundred-thousand-dollar semiconductor factory runs, and years of bench testing. Building that team from scratch forces an early clinical startup to spend millions of dollars and 18 to 36 months before it can even test its first animal prototype.
- **Why 3 — Why did MintNeuro spin out of Imperial College London as a fabless neural silicon supplier?** Founded in 2022 by Dr. Dorian Haci, Prof. Tim Constandinou, Prof. Andrew Jackson, and Prof. Tim Denison, MintNeuro builds on years of academic work in implantable brain recording and closed-loop stimulation. Operating as a fabless chip designer—creating reusable silicon building blocks and hiring established commercial factories to print the wafers—lets MintNeuro spread design costs across many epilepsy, Parkinson's, and BCI hardware customers without owning a multi-billion-dollar chip factory.
- **Why 4 — Why does selling neural chips B2B carry lower all-or-nothing risk than building one brain implant?** A single-implant startup bets its entire survival on one surgical approach, one disease, and one multi-year FDA PMA clinical trial. A neural ASIC vendor earns upfront NRE design fees, IP licensing income, and per-chip supply orders across multiple implantable and wearable customers at once, bringing in revenue years before any single client finishes pivotal human trials.
- **Why 5 — Why do medical chip suppliers still face slow sales cycles and strict quality barriers?** Implant makers cannot swap out a core chip casually because every silicon change forces fresh system-level safety testing under ISO 14708-3, tissue-safety checks, airtight packaging qualification, and regulatory review. MintNeuro must therefore guarantee long-term factory supply (medical implants stay on the market for a decade or more after phone chips retire), maintain strict batch-to-batch electrical tracking, and protect each customer's private circuit blocks.

## 2. Selling reusable neural silicon across Europe, the UK, and the US builds early revenue, while 15-year factory supply remains a strict test

- **Company background and commercial model:** Spun out of Imperial College London in 2022, MintNeuro operates commercially from the UK, selling B2B custom ASIC design services, reusable silicon IP blocks, and factory-made microchips to neurotech device makers across Europe, the UK, and the US.
- **Chip capabilities:** MintNeuro's modular CMOS silicon covers low-noise brain-signal capture, safe balanced-charge electrical stimulation (preventing metal corrosion and tissue harm), ultra-low-power battery management, and on-chip signal processing.
- **Regulatory boundary:** MintNeuro is a B2B component supplier, not a finished medical-device seller. Its microchips go inside customer-owned implants or wearables; each customer remains legally responsible for winning FDA IDE/PMA approval, FDA 510(k) clearance, or EU MDR certification for its finished clinical product.
- **Open engineering questions:** Major long-term hurdles include locking in 10-to-15-year manufacturing continuity at commercial chip factories, cutting power use per channel even further as brain implants push past 1,024 channels, and hardening on-chip safety and wireless security circuits to pass strict FDA cybersecurity and IEC 60601 / ISO 14708-3 audits.

## Plain Definitions for Every Term Used in This Peer Profile

- **ASIC:** Application-specific integrated circuit — a custom silicon microchip built for one specialized job rather than general computing.
- **B2B:** Business-to-business — selling microchips, circuit blueprints, and engineering services to other companies rather than to patients or consumers.
- **BCI:** Brain-computer interface — hardware and software that reads signals from the brain or sends controlled electrical pulses back to it.
- **Closed-loop:** A system that listens to brain activity and automatically adjusts electrical stimulation pulses in real time.
- **CMOS:** Complementary metal-oxide-semiconductor — the standard silicon manufacturing process used to build ultra-low-power microchips.
- **EU MDR:** European Union Medical Device Regulation — the European law governing safety, testing, and approval of medical devices sold in Europe.
- **Fabless:** A chip business model where a company designs custom microchips but pays outside specialist factories to manufacture the physical silicon wafers.
- **FDA:** U.S. Food and Drug Administration — the federal agency that reviews safety and clinical evidence before medical devices can be sold in the United States.
- **FDA 510(k):** A U.S. clearance process showing that a moderate-risk medical device is just as safe and effective as an already cleared device.
- **IDE:** Investigational Device Exemption — FDA permission required before testing an unapproved high-risk medical implant in human patients.
- **IEC 60601 / ISO 14708-3:** International medical engineering safety standards covering electrical leakage, tissue heating, wireless interference, and durability for implantable stimulators.
- **IP:** Intellectual property — reusable, legally protected microchip circuit designs licensed to hardware customers.
- **NRE:** Non-recurring engineering — upfront one-time fees paid to design, simulate, and fabricate a custom microchip before per-chip production starts.
- **PMA:** Premarket Approval — the strictest U.S. FDA approval pathway required for permanent high-risk medical implants.
- **UK / US:** United Kingdom and United States — key commercial markets where MintNeuro supplies neurotech hardware makers.
