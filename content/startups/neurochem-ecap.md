# NeuroChem ECAP

> **Category:** Clinical & Operations Software
> **Summary:** Combined safety screener for closed-loop neurochemical and optogenetic brain probes that checks dopamine sensor drift and detection limits alongside viral gene off-target spread and tissue light irradiance.
> **Primary API Endpoint:** `POST /api/neurochem/verify`
> **Live Path:** `/p/neurochem-ecap/`

## 1. Step-by-step questions on why closed-loop dopamine-sensing and optogenetic brain probes require unified chemical, genetic, and thermal safety gates

- **Why 1 — Why are researchers building combined neurochemical sensors and optogenetic light probes for Parkinson's disease and severe psychiatric disorders?** Standard electrical deep brain stimulation delivers fixed pulses that cannot measure local brain chemistry, whereas pairing fast-scan cyclic voltammetry (FSCV) dopamine sensing with light-activated gene therapy (optogenetics) lets a probe read real-time neurotransmitter swings and switch specific genetically targeted neurons on or off.
- **Why 2 — Why do implanted carbon-fiber dopamine sensors lose reliability over months inside living brain tissue?** Brain immune cells and proteins coat the microscopic carbon tip (biofouling), which progressively weakens the electrical current produced by dopamine and raises the smallest concentration the probe can detect (limit of detection), blinding a closed-loop controller to real chemical changes.
- **Why 3 — Why does adding an adeno-associated virus (AAV) gene vector introduce biological hazards that hardware engineers alone rarely track?** Making target neurons sensitive to light requires injecting an engineered viral vector into brain tissue; if too much of the genetic payload spreads outside the target nucleus (off-target biodistribution), or if the viral dose is excessive, light pulses can activate unintended brain circuits or provoke severe immune inflammation.
- **Why 4 — Why can the light source required to trigger optogenetic proteins damage brain tissue even when the gene therapy stays on target?** Delivering high optical power per square millimeter (`mW/mm²`) through an implanted fiber or micro-LED heats surrounding brain tissue; sustained temperature rises above safe physiological ceilings alter nearby neuron firing and kill cells near the probe tip.
- **Why 5 — Why does NeuroChem ECAP run both FSCV sensor checks and AAV optogenetic checks under one pass/hold verdict?** Coupling `verify_neurochemical_fscv` and `audit_opto_sono_gene_safety` inside `POST /api/neurochem/verify` ensures a translational program cannot pass if either chronic dopamine sensing degrades too far or viral spread and optical irradiance cross starting safety ceilings.

## 2. Exact limits and pass/hold rules verified by NeuroChem ECAP

Every request to `POST /api/neurochem/verify` validates `program_name` (`1` to `60` non-empty characters, default `"DopaOpto-v2"`) and four finite numeric inputs via `_read_inputs`, runs both verifier modules, and records a `neurochem_optogene_suite` run with a `receipt_sha256` in `SQLiteProjectStore`. Booleans, non-numeric strings, `NaN`, `Infinity`, and out-of-range values return HTTP `400`.

- **Accepted input bounds and defaults:**
  - `sensitivity_retention_90d_pct`: allowed `0.0` to `100.0%` (default `78.5%`).
  - `limit_of_detection_nm`: allowed `0.1` to `1,000.0 nM` (default `12.0 nM`).
  - `off_target_biodistribution_pct`: allowed `0.0` to `100.0%` (default `0.35%`).
  - `optical_irradiance_mw_mm2`: allowed `0.0` to `100.0 mW/mm²` (default `4.2 mW/mm²`).
- **Four user-controlled pass/hold thresholds:**
  - **90-day sensor sensitivity retention floor:** Must be `>= 65.0%`; falling below `65.0%` fails with `BIOFOULING_DRIFT_HIGH`.
  - **Dopamine limit of detection ceiling:** Must be `<= 25.0 nM`; exceeding `25.0 nM` fails with `LOD_INSUFFICIENT`.
  - **Off-target viral biodistribution ceiling:** Must be `<= 1.0%`; exceeding `1.0%` fails with `OFF_TARGET_BIODIST_HIGH`.
  - **Optical irradiance ceiling:** Must be `<= 10.0 mW/mm²`; exceeding `10.0 mW/mm²` fails with optical safety hold.
- **Six fixed baseline checks evaluated alongside user inputs:** The paired verifier modules also check six fixed reference values not yet editable in this prototype: interferent selectivity ratio (`16.5x`, floor `>= 10x`, code `SELECTIVITY_LOW`), peak anodic switching potential (`1.25 V`, ceiling `<= 1.30 V`, code `ELECTRODE_ETCH_RISK`), AAV vector dose per hemisphere (`2.5 trillion` viral genomes, ceiling `<= 10 trillion`, code `AAV_DOSE_EXCESSIVE`), patient neutralizing antibody exclusion titer (`1:5`, limit `1:5` or stricter, code `NAB_EXCLUSION_LAX`), tissue heating from light (`0.75 °C`, ceiling `<= 1.5 °C`), and a written immunosuppression taper plan.
- **Combined pass/hold rule (`translational_safe`):** The API returns `translational_safe = true` only when both `fscv_sensor["passed"]` and `opto_gene_safety["passed"]` are true; values sitting exactly on a limit pass, while any crossed limit triggers a Hold.

## 3. Where current practice fails and what evidence reviewers require

Translational optogenetics and chronic neurochemical sensing sit across two separate FDA centers—the Center for Devices and Radiological Health (CDRH) for the probe and light emitter, and the Center for Biologics Evaluation and Research (CBER) for the AAV gene vector. Academic and startup teams routinely optimize sensor coatings, viral serotypes, and light power in separate lab notebooks, discovering incompatibilities only during formal pre-IND or pre-IDE meetings. NeuroChem ECAP is an untested software prototype built around starting thresholds chosen by the authors rather than official regulatory limits, and six of its ten checks currently use fixed passing values. Before human testing, regulators require Good Laboratory Practice (GLP) animal toxicology and biodistribution studies, chronic 90-day in-vivo biofouling drift curves, thermal tissue modeling verified in living brain tissue, and patient neutralizing-antibody screening assays.

## Plain Definitions for Every Term Used in This Writeup

- **Adeno-associated virus (AAV):** A non-disease-causing engineered virus emptied of its natural genes and used to deliver therapeutic or light-sensitive genes into target cells.
- **Anodic switching potential (V):** The peak positive voltage reached during each electrochemical scan; excessive voltage slowly corrodes carbon-fiber electrodes.
- **Biofouling:** Buildup of proteins and immune cells on an implanted sensor surface that dulls its signal over time.
- **Fast-scan cyclic voltammetry (FSCV):** An electrochemical measurement technique that sweeps voltage rapidly across a tiny carbon electrode to measure fast changes in brain chemicals such as dopamine.
- **Good Laboratory Practice (GLP):** A strict federal quality framework governing how non-clinical animal safety studies must be conducted, audited, and documented for FDA review.
- **Interferent selectivity ratio:** How many times more strongly a chemical sensor responds to dopamine compared to look-alike molecules present in brain fluid.
- **Limit of detection (nM):** The smallest concentration of a chemical a sensor can reliably detect above background noise, measured in nanomolar (billionths of a mole per liter).
- **Neutralizing antibody (NAb) titer:** A blood test dilution ratio (such as `1:5`) showing whether a patient already carries antibodies that could block or react against an AAV gene vector.
- **Off-target biodistribution:** The percentage of delivered viral gene copies that end up in unintended brain regions or organs outside the therapeutic target.
- **Optical irradiance (mW/mm²):** The concentration of light power hitting a tissue surface, measured in milliwatts per square millimeter.
- **Optogenetics:** A technique that inserts light-sensitive proteins into chosen nerve cells so pulses of light can switch those cells on or off.
- **SHA-256:** A tamper-proof hash function that produces a 64-character fingerprint of a saved verification run.
- **Viral genomes (vg):** The unit used to count total copies of a therapeutic gene packaged inside viral vector particles.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **ECAP:** Evoked compound action potential — the measured electrical wave produced by a bundle of nerve fibers immediately after a stimulation pulse.
