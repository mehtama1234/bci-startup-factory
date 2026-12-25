# NeuroHD-tDCS FEM

> **Category:** Clinical & Operations Software
> **Summary:** High-definition transcranial electrical stimulation field-strength, focality, current-cap, and operating-room daily steps time and cost gate.
> **Primary API Endpoint:** `POST /api/hdtcs/verify`
> **Live Path:** `/p/neurohdtcs-fem/`

## 1. Step-by-step questions on why non-invasive brain stimulation protocols fail on field targeting, skin safety, and operating-room time

- **Why 1 — Why do many clinical trials of transcranial direct current stimulation produce inconsistent or null therapeutic results across patients?** The human skull has high electrical resistance and variable thickness, and cerebrospinal fluid shunts electrical current away from the cortex; if the electric field reaching the intended brain target falls below `0.25 V/m`, neurons are not reliably modulated, whereas fields above `2.0 V/m` cross safety ceilings.
- **Why 2 — Why is hitting the target electric field strength alone not enough for high-definition multi-electrode stimulation?** Even when the target region reaches `0.25` to `2.0 V/m`, broad current spread can stimulate neighboring motor, language, or visual areas at nearly the same intensity; high-definition montages must keep the target-to-off-target focality ratio at least `2.0x` so stimulation stays concentrated on the intended cortical region.
- **Why 3 — Why do scalp current limits constrain how hard a clinician can drive a multi-electrode cap?** Pushing excessive direct current through a small scalp contact causes electrochemical pH shifts, pain, and skin burns under the electrode gel; clinical high-definition protocols enforce strict caps on both single-electrode current (`<= 2.0 mA`) and total injected current across the array (`<= 4.0 mA`).
- **Why 4 — Why do hospital surgical committees reject neurostimulation or neuro-interface setups that add too much setup time in the operating room?** Operating rooms cost roughly `$125` per minute in staff, anesthesia, and facility overhead, and every extra minute under anesthesia increases patient infection and complication risk; procedures that add more than `45` minutes, require slow intraoperative electrode checks (`> 5` minutes), breach the sterile field, or demand steep surgeon learning curves (`> 6` cases) fail hospital adoption.
- **Why 5 — Why does NeuroHD-tDCS FEM check electric-field targeting, current caps, and operating-room daily steps constraints in one hard-stop gate?** A clinical neuromodulation protocol only succeeds when both physical dosing and hospital daily steps stay inside bounds simultaneously; pairing both checks in one repeatable gate blocks under-dosed, unfocused, unsafe, or economically unviable plans before clinical deployment.

## 2. Exact limits and pass/hold rules verified by NeuroHD-tDCS FEM

`NeuroHD-tDCS FEM` exposes `POST /api/hdtcs/verify` with hardened JSON parsing (rejecting payloads over `1` MiB, non-finite constants, negative values, `system_name` longer than `80` characters, `target_efield_v_m > 100.0`, or `added_or_minutes > 10,000.0`). The combined gate `modeling_ready` returns `True` only when all numeric outputs are finite and both `hdtcs_fem["passed"]` and `or_workflow["passed"]` are `True`.

- **Cortical electric-field window and focality ratio (`verify_hdtcs_efield_montage`):** The server enforces `0.25 V/m <= target_efield_v_m <= 2.0 V/m` (`SUBTHRESHOLD_EFIELD` below `0.25 V/m`, `EXCESSIVE_EFIELD` above `2.0 V/m`). It computes `focality_ratio = round(target_efield_v_m / max(off_target_efield_v_m, 0.01), 2)` against the default `off_target_efield_v_m = 0.14 V/m` and requires `focality_ratio >= 2.0x` (`POOR_FOCALITY` below `2.0x`, meaning `target_efield_v_m` must be at least `0.28 V/m` at the default off-target level).
- **Scalp current safety caps:** The montage gate enforces single-electrode current `max_single_electrode_ma <= 2.0 mA` (`SINGLE_ELECTRODE_CAP`; default `1.6 mA`) and total injected current `total_injected_current_ma <= 4.0 mA` (`TOTAL_CURRENT_CAP`; default `3.4 mA`) across `8` active channels.
- **Operating-room time, cost, and sterile-field gates (`verify_or_surgical_workflow`):** Added OR cost is computed as `added_or_minutes × $125.0/min`. The daily steps gate enforces `added_or_minutes <= 45.0` minutes for `endovascular`, `micro_slit`, or `epidural` approaches (`<= 90.0` minutes for open approaches; `OR_TIME_OVERRUN` if exceeded), intraoperative impedance check `<= 5.0` minutes (`INTRAOP_CHECK_SLOW`; default `2.5` min), `sterile_field_crossings == 0` (`STERILE_FIELD_BREACH`; default `0`), and `surgeon_cases_to_proficiency <= 6` (`STEEP_LEARNING_CURVE`; default `3`).
- **Tamper-proof audit receipt:** Every valid check persists the parameters and verdict in SQLite and returns a `receipt_sha256` fingerprint.

## 3. Where current practice fails and what evidence reviewers require

Academic brain-stimulation labs frequently copy generic scalp electrode positions from published papers without checking patient-specific head geometry or quantifying how much extra procedure time the setup adds in clinical daily steps. NeuroHD-tDCS FEM illustrates a dual physical-and-daily steps gate, but it is currently an untested prototype that compares typed numbers against fixed rules and is not cleared or approved by the FDA for clinical stimulation. Specifically, its MRI-based finite-element head model (`MRI-FEM`) is not built yet—the user types `target_efield_v_m` directly rather than computing it from an anatomical MRI scan—and five of the nine backend checks (`single-electrode current`, `total current`, `intraoperative impedance check`, `sterile-field crossings`, and `surgeon learning curve`) currently use fixed passing example values rather than user-editable inputs. Clinical use requires a validated MRI-derived finite-element solver (segmented across scalp, skull, cerebrospinal fluid, gray matter, and white matter), verified electrode-gel impedance monitoring on real stimulator hardware, and formal FDA `510(k)` or `IDE` review.

## Plain Definitions for Every Term Used in This Writeup

- **510(k) and IDE:** US FDA regulatory pathways—`510(k)` clears a new medical device by proving substantial equivalence to a legally marketed device, while an Investigational Device Exemption (`IDE`) authorizes clinical trials of an unapproved device.
- **Cerebrospinal fluid (CSF):** The clear conductive fluid surrounding the brain and spinal cord inside the skull that strongly influences how electrical currents flow during scalp stimulation.
- **Electric field strength (V/m):** The voltage gradient induced inside brain tissue, measured in volts per meter, which determines how strongly stimulation shifts neuronal membrane excitability.
- **FEM (Finite-Element Method):** A numerical physics technique that divides a 3D anatomical MRI scan of the head into millions of tiny volume elements to compute where electrical currents actually flow.
- **Focality ratio:** The ratio of electric field strength at the intended brain target divided by the electric field strength at nearby off-target brain regions.
- **HD-tDCS / HD-tCS (High-Definition Transcranial Direct / Electrical Current Stimulation):** A non-invasive brain stimulation method using multiple small scalp electrodes arranged to focus weak direct or alternating electrical current onto a targeted cortical region.
- **Intraoperative impedance check:** A rapid electrical test performed during surgery to confirm that every electrode contact is properly seated and conductive.
- **Milliampere (mA):** One thousandth of an ampere, the standard unit for measuring weak electrical currents applied in transcranial stimulation.
- **Montage:** The specific physical arrangement of scalp electrodes and the electrical current assigned to each electrode.
- **SHA-256:** A tamper-proof fingerprint function that generates a unique 64-character code for a saved record so any later alteration is immediately detectable.
- **Sterile field:** The germ-free zone surrounding a surgical patient that must not be crossed by unsterilized cables or equipment.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **MRI:** Magnetic resonance imaging — a hospital scanner using strong magnets and radio waves that can dangerously heat metal implants if they are not tested.
