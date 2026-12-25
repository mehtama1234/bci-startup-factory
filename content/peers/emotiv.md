# Emotiv (`emotiv`) — Ground-Up Peer Profile & Benchmark

> **Category:** Non-Invasive
> **Modality:** Wireless Research and Enterprise Scalp and Ear EEG
> **Regulatory Pathway:** Consumer and Research EEG Electronics (Non-Medical)
> **Current Stage:** Established commercial wireless EEG vendor shipping MN8 earbuds (2-channel), Insight (5-channel), EPOC X (14-channel), and Flex 2.0 (32-channel) headsets paired with EmotivPRO, Emotiv One, and Cortex API software subscriptions.
> **Peer Briefing Deck:** `docs/decks/emotiv.html`

## 1. Step-by-step questions analysis of Emotiv's tiered wireless EEG lineup and non-clinical software model

- **Why 1 — What exact user problem is Emotiv solving?** Academic psychology labs, consumer-insights agencies, and enterprise user-experience (UX) researchers cannot run real-world mobile brain studies using conventional hospital EEG carts. Traditional wired caps take 30 to 45 minutes of conductive paste application, restrict subjects to a single laboratory chair, and cost tens of thousands of dollars per station. Emotiv provides portable, battery-powered wireless EEG headsets that set up in minutes outside clinical rooms.
- **Why 2 — Why does Emotiv sell four distinct form factors from 2-channel earbuds to 32-channel caps instead of one headset?** No single non-invasive electrode geometry satisfies every research tradeoff between comfort and spatial brain coverage. Discreet 2-channel MN8 earbuds allow long mobile workplace wear with minimal social friction, 5-channel Insight headsets use dry polymer sensors for fast setup, 14-channel EPOC X units use saline-hydrated felt pads to reach through hair, and 32-channel Flex 2.0 caps offer customizable saline or gel placement for denser academic brain mapping.
- **Why 3 — Why is reliable mobile scalp EEG mechanically and electrically difficult across everyday users?** Cortical electrical signals measured at the scalp are only tens of microvolts strong, while eye blinks (EOG), jaw clenching (EMG), and walking motion generate signals orders of magnitude larger. Simultaneously, dense or curly hair blocks dry sensors from touching the scalp, and saline-soaked felt pads gradually dry out over multi-hour recordings, causing skin-electrode impedance to climb and signal quality to drop unless mechanical spring pressure and hydration are carefully maintained.
- **Why 4 — Why did Emotiv pair upfront hardware sales with recurring EmotivPRO and Cortex API software subscriptions?** Non-clinical EEG hardware faces steady price competition from open-source boards (such as OpenBCI) and consumer dry-EEG headphones (such as Neurable), with no hospital insurance billing to subsidize device margins. By routing raw EEG streaming, cloud experiment management, and developer integration through paid EmotivPRO, Emotiv Studio, Emotiv One, and Cortex API subscriptions, Emotiv builds recurring software revenue on top of one-time headset purchases.
- **Why 5 — What strategic boundary separates Emotiv's non-medical EEG business from regulated clinical EEG?** Operating outside FDA 510(k) medical clearance avoids clinical trial costs and hospital Value Analysis Committee sales cycles, enabling global direct-to-researcher e-commerce. However, non-medical status also legally prevents Emotiv from marketing diagnostic seizure detection, ICU monitoring, or reimbursed clinical therapies, keeping its revenue tied to academic grant budgets, neuromarketing, and enterprise research spending.

## 2. Clinical evidence, regulatory track, and open engineering questions for Emotiv

- **Evidence base and research footprint:** Emotiv headsets (particularly EPOC X and Flex) are widely used in academic psychology, cognitive neuroscience, human-computer interaction, and neuromarketing publications worldwide. Because Emotiv operates as a non-medical research and enterprise electronics vendor, it does not sponsor FDA pivotal clinical trials or hold clinical seizure-detection clearances on ClinicalTrials.gov.
- **Regulatory and commercial boundary:** Consumer and research EEG electronics only (standard consumer RF and electrical safety compliance, not FDA-cleared or FDA-approved for medical diagnosis or treatment). Commercial monetization combines direct online B2B and researcher hardware sales (MN8, Insight, EPOC X, Flex 2.0) with recurring EmotivPRO, Emotiv Studio, and Cortex API software subscriptions.
- **Open engineering questions:** Key ongoing technical challenges include maintaining stable, low-impedance scalp contact across diverse hair types during long mobile sessions without gel mess, separating subtle cognitive metrics from facial muscle and motion artifacts in unconstrained environments, and sustaining academic trust around transparent raw-signal access and cross-session reproducibility.

## Plain Definitions for Every Term Used in This Peer Profile

- **API:** Application Programming Interface — a documented set of software commands (such as Emotiv's Cortex API) allowing outside applications to stream EEG data and mental-state metrics from a headset.
- **Artifact:** Unwanted non-brain electrical noise in an EEG signal caused by eye blinks, jaw movement, head motion, or nearby power lines.
- **B2B:** Business-to-business — commercial sales made directly to organizations such as universities, research agencies, and enterprises rather than individual consumers.
- **Dry polymer sensor:** A flexible conductive plastic electrode tip that makes direct electrical contact with the scalp without wet conductive gel or saline liquid.
- **EEG:** Electroencephalography — measuring electrical brain wave activity from sensors placed on the scalp or inside the ear canal.
- **EMG:** Electromyography — electrical signals produced by contracting jaw, forehead, or neck muscles that frequently contaminate scalp EEG recordings.
- **EOG:** Electrooculography — electrical voltage shifts produced by eye movements and blinks that appear strongly in frontal EEG channels.
- **FDA:** U.S. Food and Drug Administration — the U.S. federal agency that regulates medical devices; consumer and research EEG products sold without medical claims are not FDA-cleared medical devices.
- **FDA 510(k):** A premarket medical-device clearance pathway required before a company can legally market an EEG system for clinical diagnosis or hospital patient monitoring in the United States.
- **ICU:** Intensive Care Unit — a specialized hospital department for critically ill patients requiring FDA-cleared medical monitoring devices.
- **Impedance:** Electrical resistance at the contact point between an electrode and the skin; high impedance weakens recorded brain waves and increases background noise.
- **Microvolt:** One millionth of a volt — the tiny electrical voltage scale of human brain waves measured at the surface of the scalp.
- **RF:** Radio frequency — the wireless electromagnetic spectrum (such as Bluetooth) used by battery-powered headsets to transmit EEG data to a computer or phone.
- **Saline-hydrated felt pad:** A small absorbent pad dampened with saltwater solution to bridge electrical contact cleanly through hair without sticky medical gel.
- **UX:** User experience — the field of testing how people interact with software, websites, or physical products, often using mobile EEG to measure attention or frustration.
- **Value Analysis Committee:** A hospital purchasing board that reviews clinical evidence and hospital cost savings before approving regulated medical devices.
