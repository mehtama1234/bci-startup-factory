# CortexFilm Studio

> **Category:** Hardware Engineering Studio
> **Summary:** Thin-film polyimide subdural micro-ECoG array design that conforms to cortical folds for intraoperative speech and motor mapping without penetrating brain tissue.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/cortexfilm-studio`

## 1. Step-by-step questions on why rigid surgical grids miss speech boundaries and why thin-film ECoG needs strict mechanical checks

- **Why 1 — Why do neurosurgeons struggle to map speech and movement boundaries accurately during epilepsy and tumor operations?** Standard clinical electrocorticography (ECoG) grids use thick silicone sheets with wide, coarsely spaced metal discs that bridge across the curved folds (gyri and sulci) of the brain rather than resting flush against the tissue.
- **Why 2 — Why does bridging across cortical folds degrade surgical mapping quality?** When an electrode contact floats over a fold filled with cerebrospinal fluid instead of touching the cortex, electrical signals smear across neighboring regions and lose high-frequency detail needed to pinpoint exact speech and motor edges.
- **Why 3 — Why not simply push a thicker grid harder onto the brain or insert penetrating needles?** Pressing a stiff sheet against the brain compresses surface blood vessels and risks tissue bruising, while inserting penetrating needle arrays causes bleeding and local neural damage that is unacceptable during a temporary mapping procedure.
- **Why 4 — Why is making the film thinner not enough by itself?** Reducing film thickness improves conformability dramatically because bending stiffness scales with the cube of thickness, but shrinking electrode contacts too far drives electrical impedance up above the amplifier noise floor, and spacing contacts too far apart misses millimeter-scale cortical columns.
- **Why 5 — Why does CortexFilm Studio couple Kirchhoff plate mechanics, electrode impedance, and spatial Nyquist sampling in one hard-stop gate?** A surgical thin-film array only works if three physical constraints hold simultaneously: the polyimide sheet must bend gently onto cortical folds without compressing tissue, each platinum-iridium or PEDOT contact must maintain low impedance, and contact spacing must sample high-gamma brain signals without spatial aliasing.

## 2. Exact physical and regulatory limits verified by CortexFilm Studio

`POST /api/physics/evaluate` validates positive finite geometry inputs (returning HTTP `400` on invalid values) and invokes `evaluate_ecog_surface_array`. Default studio parameters are `film_thickness_um = 12.0`, `electrode_diameter_um = 50.0`, `site_pitch_um = 400.0`, and polyimide `youngs_modulus_gpa = 2.8` (Poisson's ratio `0.34`).

- **Kirchhoff plate bending stiffness and thickness ceiling:** Bending stiffness per unit width is calculated as `D = E * h^3 / (12 * (1 - nu^2))`. Film thickness must remain at or below `25.0 um`; thicker films fail the non-compressive subdural conformability gate.
- **Electrode site impedance limit:** Approximate 1 kHz thin-film site impedance is computed inversely to contact area as `Z_kOhm = 45000.0 / (pi * (d / 2)^2)`. Impedance must remain at or below `150.0 kOhm` to stay under the micro-ECoG recording noise floor (at the `50.0 um` default diameter, estimated impedance is `22.92 kOhm`).
- **High-gamma spatial Nyquist sampling:** Because cortical high-gamma (`70-150 Hz`) activity has a spatial correlation length of `1-2 mm`, center-to-center `site_pitch_um` must remain at or below `1000.0 um` (`1.0 mm`) to pass `high_gamma_nyquist_ok`.
- **Hard-stop governance and regulatory pathway:** Any parameter violation trips `bci-physics-fail-closed`, enqueues a high-severity item in `HitlQueue`, and logs a SHA-256 record to `AuditLedger`. Regulatory planning targets a phased `Class II 510(k)` intraoperative clearance (single-operation use, removed before closing) followed by a `Class III 21 CFR 812 IDE` for chronic implants, tracked against `ISO 10993-1` and `IEC 62304 Class C`.

## 3. Where current research stands and what still blocks clinical adoption

Published human studies and FDA 510(k) clearances for temporary high-density thin-film surface arrays (such as Precision Neuroscience's Layer 7 Cortical Interface) demonstrate that ultra-thin polyimide grids can record high-resolution speech and motor signals from the cortical surface without penetrating parenchyma. For CortexFilm Studio, no physical film, sterile pack, or bedside cart has been manufactured yet. Key hurdles ahead include proving mechanical durability during surgical handling so a 12-micron sheet does not tear or fold on itself, verifying real-world impedance stability in blood and cerebrospinal fluid, and demonstrating in clinical studies that passive recording maps functional boundaries as reliably as direct electrical stimulation.

## Plain Definitions for Every Term Used in This Writeup

- **510(k) clearance:** An FDA regulatory pathway for Class II medical devices showing that a new device is substantially equivalent in safety and effectiveness to a legally marketed predicate device.
- **Cerebrospinal fluid (CSF):** The clear liquid surrounding the brain and spinal cord that cushions tissue and carries electrical currents away if electrodes do not sit flush.
- **Electrocorticography (ECoG):** Recording electrical brain activity directly from the surface of the cerebral cortex using a sheet of metal contacts.
- **Gyri and sulci:** The raised ridges (gyri) and recessed grooves (sulci) that form the folded surface of the human brain.
- **High-gamma activity (70-150 Hz):** Fast electrical brain waves tightly linked to local neuron firing during speech, movement, and sensory processing.
- **Impedance:** The opposition an electrode contact presents to alternating electrical current, measured in kilo-ohms (`kOhm`); higher impedance introduces more thermal noise.
- **Kirchhoff plate bending stiffness:** A mechanical measure of how hard it is to bend a thin sheet, which grows with the cube of thickness.
- **Nyquist sampling:** Measuring a signal at spacing fine enough (at least twice per cycle) to capture its true detail without distortion or aliasing.
- **Parenchyma:** The functional neural tissue of the brain itself, as opposed to its outer protective membranes.
- **PEDOT and Platinum-Iridium (PtIr):** Conductive electrode coatings used on thin-film brain interfaces to keep electrical impedance low while remaining safe in tissue.
- **Polyimide:** A flexible, heat-resistant, biocompatible polymer used to manufacture ultra-thin microelectronic films.
- **Subdural:** Positioned directly on the brain surface beneath the dura mater, the tough outer membrane covering the brain.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
