# NeuroHD-tDCS FEM

> **Summary:** Checks brain electric-field strength, focus ratio, scalp current caps, and operating-room time and cost limits for high-definition non-invasive brain stimulation plans.

## 1. Skull thickness and brain fluid deflect scalp currents, so weak caps miss the target while strong ones burn skin

- **Why 1 — Why do many clinical trials of scalp electrical stimulation show weak or inconsistent results across patients?** The human skull resists electrical current and varies widely in thickness from person to person, while clear brain fluid beneath the skull diverts current sideways. If the electric field reaching the intended brain area falls below 0.25 volts per meter, nerve cells do not reliably respond, whereas fields above 2.0 volts per meter cross safety ceilings.
- **Why 2 — Why is reaching the right target strength alone not enough for a multi-electrode brain cap?** Even when the target region hits 0.25 to 2.0 volts per meter, wide current spread can stimulate neighboring movement, speech, or vision areas almost just as strongly. High-definition caps must keep the electric field at the target at least 2.0 times stronger than in nearby off-target areas so stimulation stays focused.
- **Why 3 — Why do scalp skin limits restrict how hard a clinician can drive a stimulation cap?** Pushing too much direct current through a small scalp contact shifts local skin acidity and causes stinging pain or chemical skin burns under the electrode gel. Clinical protocols cap both single-electrode current at 2.0 milliamperes or less and total current across the cap at 4.0 milliamperes or less.
- **Why 4 — Why do hospital surgical committees reject brain-interface setups that add too much preparation time?** Operating rooms cost roughly $125 per minute in staff, anesthesia, and room overhead, and every extra minute under anesthesia raises infection and complication risks. Setups that add more than 45 minutes to minimally invasive procedures, take longer than 5 minutes to verify electrode contacts, cross the sterile zone, or require more than 6 cases for a surgeon to learn fail hospital adoption.
- **Why 5 — Why must electric-field dosing, skin current caps, and operating-room time be checked together?** A brain-stimulation plan only works in real clinics when physical safety and hospital economics hold at the same time. Checking both together blocks under-dosed, unfocused, painful, or overly slow plans before clinical use.

## 2. Six electric-field, skin-current, and operating-room limits decide whether a stimulation plan is safe and practical

- **Brain electric-field window:** The induced electric field at the intended brain target must stay between 0.25 and 2.0 volts per meter.
- **Target focus ratio:** The electric field at the intended brain target must be at least 2.0 times stronger than the stray field in neighboring off-target tissue (requiring at least 0.28 volts per meter at a typical 0.14 volts per meter off-target level).
- **Scalp current safety caps:** Electrical current must stay at 2.0 milliamperes or less on any single scalp contact and 4.0 milliamperes or less combined across an 8-electrode cap.
- **Added operating-room time and cost:** At $125 per minute of operating-room overhead, added setup time must stay at 45 minutes or less for minimally invasive procedures and 90 minutes or less for open surgical procedures.
- **In-surgery electrode check speed:** Confirming clean electrical contact across electrodes during a procedure must take 5.0 minutes or less.
- **Sterile zone and surgeon learning curve:** The setup must require zero crossings into the germ-free surgical zone and allow a surgeon to reach proficiency within 6 cases or fewer.

## 3. Rule checks flag bad current plans fast, yet real patient targeting still requires an MRI head simulation

Academic stimulation labs often copy generic scalp electrode positions from published papers without accounting for an individual patient's skull shape or measuring how much extra time a setup adds in a busy hospital. NeuroHD-tDCS FEM illustrates how physical dosing and operating-room limits interact, but it is an early prototype that checks typed numbers against fixed rules and is not cleared by the FDA. Its MRI-based 3D head simulation is not built yet—users enter a target electric-field number manually instead of calculating current flow from an MRI scan—and several background checks such as scalp current and sterile-zone crossings currently rely on fixed example values. Real clinical deployment requires a validated 3D head model built from each patient's MRI scan across scalp, skull, fluid, and brain layers, live gel-contact monitoring on real stimulator hardware, and formal FDA clearance or trial authorization.

## Plain Definitions for Every Term Used in This Writeup

- **FDA:** The United States Food and Drug Administration, the federal agency that clears or approves medical devices before clinical sale or human trials.
- **FEM (Finite-Element Method):** A computer physics method that divides a 3D MRI scan of a person's head into millions of tiny cells to calculate where electrical currents actually flow.
- **HD-tDCS (High-Definition Transcranial Direct Current Stimulation):** A non-invasive method that uses several small scalp electrodes to focus weak electrical current onto one targeted brain region.
- **MRI (Magnetic Resonance Imaging):** A hospital scanner that uses strong magnets and radio waves to create detailed 3D anatomical pictures of the skull and brain.
