# SteerDBS Neuro

> **Category:** Hardware Engineering Studio
> **Summary:** Directional current-steering verifier and hard-stop programming studio for segmented deep brain stimulation leads that block off-target capsular spillover.
> **Primary API Endpoint:** `POST /api/physics/evaluate` (paired with `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, and `GET /api/dataroom.zip`)
> **Live Path:** /apps/steerdbs-neuro

## 1. Step-by-step questions behind hard safety lines in directional deep brain stimulation

- **Why 1 — Why do many patients with Parkinson's disease or tremor still experience slurred speech or muscle pulling after deep brain stimulation?** Deep brain stimulation targets small nuclei such as the subthalamic nucleus (STN) or globus pallidus internus (GPi), which sit only one to two millimeters away from the internal capsule, a dense bundle of nerve fibers controlling speech and voluntary muscles. When electrical current spreads evenly in all directions around a cylindrical ring contact, raising amplitude enough to stop tremor often leaks into that neighboring fiber tract.
- **Why 2 — Why does a segmented directional lead alone not eliminate programming errors in the clinic?** Splitting a ring electrode into directional segments allows current to lean toward the target nucleus and away from the internal capsule, but it multiplies the number of possible contact combinations and fractional current splits. Clinicians under tight appointment schedules must search a large parameter space by trial and error, where small imbalances across independent current sources can shift the active electric field into side-effect zones.
- **Why 3 — Why are visual guidance maps on today's clinic tablets not sufficient as a hard safety barrier?** Visual overlays estimate the Volume of Tissue Activated (VTA), yet most clinical programmers still allow an operator to push current past the modeled anatomical boundary. If a clinic setting enters the internal capsule or narrows the margin between symptom relief and side effects, the patient discovers the error only when dysarthria or involuntary muscle contractions begin.
- **Why 4 — Why must a separate hardware cut-off back up the programming tablet?** Software running on a clinician tablet or an implanted controller can encounter memory faults, live readings corruption, or unintended current imbalance across contacts. An independent hardware cut-off that pauses pulses and alerts the patient's home remote ensures a software fault cannot hold an unsafe stimulation pattern active.
- **Why 5 — Why does SteerDBS Neuro enforce quantitative VTA overlap, spillover, window, and current-balance gates in software?** Making the anatomical and electrical thresholds explicit and hard-stop lets engineering and clinical teams test every proposed steering configuration against fixed numerical boundaries before a single pulse is delivered, while recording every blocked setting in a signed audit trail for regulatory review.

## 2. Exact physical and regulatory limits verified by SteerDBS Neuro

Every request to `POST /api/physics/evaluate` merges caller inputs with default parameters (`segmented_contacts = 8`, `target_vta_overlap_pct = 82.0`, `internal_capsule_spillover_pct = 4.5`, `therapeutic_window_ma = 2.4`, `micc_imbalance_pct = 0.3`). Before evaluating steering physics, the server enforces strict input ranges (`segmented_contacts` integer in `[3, 64]`, percentages in `[0.0, 100.0]`, and `therapeutic_window_ma` in `[0.0, 20.0]`), returning `DIRECTIONAL_DBS_INVALID_INPUT_BLOCK` if any field is invalid.

Valid configurations are checked against four repeatable pass/hold gates in `verify_directional_dbs_steering`:

- **Target sweet-spot coverage:** `target_vta_overlap_pct` must be at least `70.0%` of the intended STN or GPi motor target. Lower coverage triggers `LOW_TARGET_VTA`.
- **Internal capsule spillover cap:** `internal_capsule_spillover_pct` must stay at or below `10.0%`. Higher spillover triggers `CAPSULAR_SIDE_EFFECT_RISK` to block settings likely to cause dysarthria or muscle contractions.
- **Clinical therapeutic window floor:** `therapeutic_window_ma` (the current gap between symptom suppression and the first side effect) must be at least `1.5 mA`. Narrower margins trigger `NARROW_THERAPEUTIC_WINDOW`.
- **Independent current-source balance:** `micc_imbalance_pct` across segmented contacts must stay at or below `1.0%`. Larger charge-matching error triggers `MICC_IMBALANCE`.

Only configurations passing all four checks return `DIRECTIONAL_DBS_VTA_PASS`. Any failure returns `DIRECTIONAL_DBS_SPILLOVER_BLOCK`, triggers the `bci-physics-fail-closed` policy gate, logs a SHA-256 entry in the audit ledger, and queues a high-severity review item. Regulatory tracking targets Class III `FDA 21 CFR 812 (IDE / PMA)`, `ISO 14708-3`, `ASTM F2182` (3-Tesla MRI conditional safety), `IEC 62304 Class C`, and `CBraMod` under a Predetermined Change Control Plan.

## 3. Where current research stands and what still blocks clinical adoption

Commercial directional deep brain stimulation leads with multiple independent current control are already approved and widely implanted for Parkinson's disease and essential tremor. SteerDBS Neuro is an untested design concept and software verifier: no physical lead, chest pulse generator, hardware cut-off, or clinical tablet has been built, and no animal or human testing has taken place.

Three practical obstacles still constrain automated safety-bounded steering across the field: accurately registering post-operative brain scans to millimeter-scale subcortical anatomy despite brain shift during surgery; proving that computational VTA models match real individual tissue conductivity; and validating that automated programming constraints reduce clinic tuning time without locking clinicians out of effective custom settings.

## Plain Definitions for Every Term Used in This Writeup

- **ASTM F2182:** A standard test method for measuring how much an implanted medical device heats up inside a magnetic resonance imaging (MRI) scanner.
- **CBraMod:** A neural foundation software model referenced by the studio for decoding brain signal patterns.
- **Deep brain stimulation (DBS):** A surgical therapy in which thin electrode leads placed deep inside the brain deliver controlled electrical pulses from a chest battery unit.
- **Directional segmented lead:** A brain stimulation wire whose metal contacts are split into separate radial panels so electrical current can be pushed toward one side instead of evenly in a full circle.
- **Dysarthria:** Slurred, slowed, or difficult speech caused by unintended electrical stimulation of nearby motor nerve fibers.
- **Globus pallidus internus (GPi):** A deep brain structure involved in regulating voluntary movement, commonly targeted in deep brain stimulation.
- **Internal capsule:** A tightly packed white-matter pathway next to deep movement nuclei that carries nerve signals for speech and muscle control.
- **ISO 14708-3:** The international safety standard governing active implantable neurostimulators.
- **Multiple independent current control (MICC):** Hardware circuitry that gives each electrode contact its own dedicated current source so current can be divided precisely across segments.
- **Parkinson's disease:** A progressive movement disorder that causes tremor, muscle stiffness, and slowed motion.
- **Subthalamic nucleus (STN):** A small, lens-shaped structure deep in the brain that is the primary stimulation target for relieving Parkinson's motor symptoms.
- **Therapeutic window:** The electrical current range between the lowest setting that relieves symptoms and the lowest setting that causes an unwanted side effect.
- **Volume of Tissue Activated (VTA):** A three-dimensional mathematical estimate of the exact region of brain tissue excited by a given electrical stimulation setting.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
