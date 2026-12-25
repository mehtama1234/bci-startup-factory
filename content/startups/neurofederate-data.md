# NeuroFederate Data

> **Summary:** Simulates multi-hospital brain-decoder training that keeps raw patient recordings inside each hospital while checking clinical trial diversity and skin-tone sensor fairness.

## 1. Hospitals can train one shared brain decoder together without ever letting raw patient recordings leave the building

- **Why 1 — Why do brain decoders trained at a single hospital often perform poorly at other clinics or on new patients?** Early brain-interface studies usually enroll only 5 to 15 patients at one center. A decoder trained on such a small group memorizes that single hospital's hardware quirks, surgical placement, and narrow patient mix instead of learning patterns that work broadly.
- **Why 2 — Why cannot six hospitals simply upload all their brain recordings into one shared cloud folder?** Raw brain recordings and linked medical notes are strictly protected health information under HIPAA in the United States and GDPR in Europe. Hospital legal agreements routinely forbid exporting raw patient recordings outside the hospital's own network.
- **Why 3 — Why is sharing exact model updates across hospitals still a privacy risk?** Even when raw brain waves stay inside the hospital, exact numerical weight updates from a small group of 6 to 16 patients can accidentally memorize individual patterns. Without capping each hospital's update size and adding calibrated random privacy noise, an outsider can reconstruct clues about specific patients.
- **Why 4 — Why can a privacy-safe multi-hospital study still fail FDA review if it ignores who is enrolled and how sensors read darker skin?** Federal trial rules require sponsors of major clinical studies to file a Diversity Action Plan showing balanced enrollment across sex and racial or ethnic groups. On top of that, scalp and light-based sensors—such as EEG caps, near-infrared light caps, and focused ultrasound—lose signal strength through darker skin pigment and coarse hair if hardware is tuned only on lighter skin.
- **Why 5 — Why must privacy-preserving multi-site training and patient fairness be checked in the same readiness review?** A multi-hospital brain-data network is ready for real trials only when both conditions hold at the same time: zero bytes of raw patient brain data ever leave any hospital, and the study's enrollment plan and sensor hardware work fairly across every patient group.

## 2. Five privacy and fairness limits decide whether a multi-hospital brain study can pass federal review

- **Zero raw brain data exported:** Across 2 to 6 participating hospitals running 3 to 20 shared training rounds, each site must train locally, clip its update size, add calibrated privacy noise, and verify that exactly 0 bytes of raw patient recordings ever leave the hospital.
- **Filed Diversity Action Plan:** Before starting a pivotal clinical trial, the sponsor must submit a formal Diversity Action Plan to the FDA setting clear enrollment targets.
- **Balanced sex enrollment:** Planned female enrollment must fall between 35% and 65% so decoder accuracy and safety are not skewed toward one sex.
- **Underrepresented group enrollment and home-visit access:** At least 20% of planned participants must come from underrepresented racial and ethnic groups, and studies for severely paralyzed patients—such as people living with ALS or spinal cord injury—must offer home visits so mobility limits do not block participation.
- **Skin-tone sensor fairness cap:** For scalp and optical brain sensors, the signal-to-noise gap between very fair skin and deeply pigmented skin (Fitzpatrick skin types I through VI) must stay at 3.0 decibels or less.

## 3. Simulated privacy rounds work on paper, yet real hospitals still need legal agreements and skin-tone hardware testing

Multi-center brain studies often spend 12 to 18 months negotiating hospital-by-hospital data contracts, only to discover during FDA pre-submission review that their optical caps underperform on darker skin or that clinic-only visits shut out homebound patients. NeuroFederate Data lets teams rehearse how privacy noise and diversity rules interact, but it is a simulation prototype with no real hospital servers, no real patient recordings, and no regulator review. Its accuracy curves come from built-in math formulas rather than trained brain decoders, and its browser screen uses preset trial plans rather than live hospital protocols. Real multi-hospital deployment requires signed hospital data agreements, Institutional Review Board (IRB) ethics approvals at every site, security testing against patient-reconstruction attacks, physical sensor tests across all skin tones, and formal FDA review of the Diversity Action Plan.

## Plain Definitions for Every Term Used in This Writeup

- **ALS (Amyotrophic Lateral Sclerosis):** A progressive nerve disease that causes severe paralysis, making patients primary candidates for assistive brain-computer interfaces.
- **EEG (Electroencephalography):** A non-invasive method that records electrical brain activity using sensors resting on the scalp.
- **FDA:** The United States Food and Drug Administration, the federal agency that reviews safety and patient evidence before medical devices can be sold.
- **GDPR:** The European Union General Data Protection Regulation, the strict law governing how personal and medical data may be stored and shared in Europe.
- **HIPAA:** The United States Health Insurance Portability and Accountability Act, the federal law protecting the privacy and security of patient medical records.
- **IRB (Institutional Review Board):** An independent ethics committee that reviews and approves human clinical research before patients can be enrolled.
