# VenoLink Stent-16

> **Category:** Hardware Engineering Studio
> **Summary:** Endovascular stent-electrode hemodynamic, thrombosis-window, radial-force, and fluoroscopy safety gate for brain-computer interfaces placed through a neck vein.
> **Primary API Endpoint:** `POST /api/physics/evaluate` (paired with `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, and `GET /api/dataroom.zip`)
> **Live Path:** /apps/venolink-stent

## 1. Deep five-whys behind blood-vessel brain implants that avoid open skull surgery

- **Why 1 — Why do most people with severe paralysis or ALS decline open-skull brain implants?** Traditional intracortical implants require a neurosurgeon to cut open the skull and peel back the protective brain membrane to insert probes directly into cortex. That craniotomy carries surgical risks of bleeding, infection, and hospital recovery that only a small number of specialized neurosurgical centers can perform at scale.
- **Why 2 — Why can a stent-electrode reach motor cortex without opening the skull?** The superior sagittal sinus is a large drainage vein running directly along the midline above the motor cortex. Interventional neuroradiologists already guide catheters from a neck vein into cerebral blood vessels every day during stroke procedures, allowing a mesh stent carrying recording contacts to be deployed against the vein wall under live X-ray guidance.
- **Why 3 — Why does placing metal struts inside a major brain drainage vein create life-threatening vascular hazards?** If the stent struts block too much of the vein cross-section, blood backs up and raises pressure inside the skull. Before endothelial cells grow over the metal mesh to wall it off from circulating blood, platelets can clump on the struts and trigger a venous sinus thrombosis, which can cause a severe stroke.
- **Why 4 — Why do catheter deployment mechanics and X-ray guidance require strict quantitative caps alongside blood thinners?** A stent that pushes outward too weakly can migrate downstream, while one with an inadequate radial-force safety margin can tear the thin venous wall. Meanwhile, prolonged catheter positioning under live fluoroscopy can expose the patient's scalp to deterministic radiation skin injury if cumulative dose is not tracked.
- **Why 5 — Why does VenoLink Stent-16 gate vessel size, lumen stenosis, blood-thinner duration, radial force, and radiation dose before any prototype is tested?** Endovascular brain-computer interfaces trade open-brain surgical risk for vascular and interventional risk. Encoding all five hemodynamic and catheter-lab bounds into a fail-closed verifier forces every design iteration to prove venous patency and procedural safety before entering bench flow-loop or large-animal testing.

## 2. Exact physical and regulatory limits verified by VenoLink Stent-16

Every call to `POST /api/physics/evaluate` merges caller inputs with the default superior sagittal sinus baseline (`vessel_diameter_mm = 4.2`, `stent_strut_obstruction_pct = 11.5`, `dapt_protocol_days = 180`, `radial_force_safety_factor = 2.8`, `fluoroscopy_skin_dose_gy = 0.85`). Non-finite inputs return HTTP `400`, and negative obstruction or negative radiation doses fail closed immediately.

`verify_endovascular_bci` evaluates five mandatory pass/hold thresholds:

- **Minimum cortical vein diameter:** `vessel_diameter_mm` must be at least `2.2 mm` (`VESSEL_DIAMETER_TOO_SMALL` below 2.2 mm) to ensure safe stent expansion without collapsing the lumen.
- **Venous lumen obstruction cap:** `stent_strut_obstruction_pct` must stay at or below `25.0%` (`VENOUS_STENOSIS_RISK` above 25.0%) to preserve unobstructed cerebral venous outflow.
- **Dual antiplatelet therapy (DAPT) window:** `dapt_protocol_days` must be at least `90 days` (`DAPT_THROMBOSIS_WINDOW_SHORT` below 90 days; the default studio protocol plans `180 days`) so endothelial cells can cover the stent struts safely.
- **Venous wall-rupture safety factor:** `radial_force_safety_factor` must be at least `2.0x` (`VENOUS_WALL_PERFORATION_RISK` below 2.0x).
- **Cath-lab fluoroscopy radiation cap:** `fluoroscopy_skin_dose_gy` must stay at or below `2.0 Gy` (`FLUOROSCOPY_DOSE_EXCEEDED` above 2.0 Gy deterministic skin injury threshold).

Passing all five checks returns `PASS_ENDOVASCULAR_SAFE` with a deterministic `endovascular_sha256` hash. Any failure returns `BLOCKED_VASCULAR_HAZARD`, fires `bci-physics-fail-closed`, appends a SHA-256 ledger entry, and queues a high-severity human review item. Regulatory tracking targets Class III `FDA 21 CFR 812 (IDE / PMA)`, `ISO 14708-3`, `ISO 10993-4` (hemocompatibility), `IEC 62304 Class C`, and `CBraMod` under a Predetermined Change Control Plan.

## 3. Where current research stands and what still blocks clinical adoption

Clinical feasibility studies of commercial endovascular stent-electrodes have demonstrated multi-year safety and basic digital click control in people with severe paralysis without open-brain surgery. VenoLink Stent-16 is an untested design concept and software verifier: no stent mesh, electrode array, chest transmitter, or catheter delivery system has been built, and no bench flow-loop, animal, or human tests have occurred.

Three fundamental limits still constrain endovascular brain-computer interfaces across the field: lower signal bandwidth than intracortical probes because the vein wall filters high-frequency single-neuron spikes, anatomical variation in human cortical veins that excludes some patients from safe catheter navigation, and the permanent nature of an endothelialized stent, which cannot be removed once tissue grows over the metal frame.

## Plain Definitions for Every Term Used in This Writeup

- **ALS (Amyotrophic lateral sclerosis):** A progressive neurological disease that destroys motor neurons and removes voluntary muscle movement.
- **Catheter lab (Cath lab):** A hospital procedure room equipped with live X-ray imaging where specialists thread thin tubes through blood vessels.
- **Craniotomy:** Open brain surgery in which a section of skull bone is cut and temporarily removed to access the brain directly.
- **Dual antiplatelet therapy (DAPT):** A combination of two blood-thinning medications taken together to keep platelets from forming clots on newly implanted vascular stents.
- **Endothelialization:** The biological healing process in which smooth inner blood-vessel lining cells grow over metal stent struts, sealing them off from blood flow.
- **Endovascular:** Delivered and positioned from inside the body's blood vessels using thin flexible catheters rather than open surgery.
- **Fluoroscopy:** Continuous low-dose X-ray video used by doctors to watch catheters and stents move inside blood vessels in real time.
- **Gray (Gy):** The standard unit measuring absorbed ionizing radiation dose in tissue.
- **Hemocompatibility (ISO 10993-4):** The international standard for testing whether a blood-contacting medical device triggers clots, red blood cell damage, or immune reactions.
- **Interventional neuroradiologist:** A medical specialist trained to treat brain blood-vessel conditions through catheters rather than open skull surgery.
- **Lumen:** The hollow interior channel of a blood vessel through which blood flows.
- **Radial force safety factor:** The ratio between the pressure a vein wall can withstand before tearing and the outward force applied by the expanding stent.
- **Stenosis:** Narrowing or partial blockage of a blood vessel lumen that restricts normal blood flow.
- **Superior sagittal sinus:** The large venous channel running along the top midline of the brain that drains blood back toward the neck veins.
- **Venous sinus thrombosis:** A dangerous blood clot inside a brain drainage vein that blocks blood outflow and can trigger swelling or stroke.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
