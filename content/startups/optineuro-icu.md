# OptiNeuro ICU

> **Category:** Hardware Engineering Studio
> **Summary:** Bedside time-domain functional near-infrared spectroscopy (TD-fNIRS) cap and monitor designed to separate deep cortical blood-oxygen trends from scalp blood flow in neuro-ICU adults without surgery.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/optineuro-icu`

## 1. Step-by-step questions on why neuro-ICU brain oxygen monitors fail without photon time-of-flight separation

- **Why 1 — Why do neuro-intensive care teams need continuous bedside monitoring of brain oxygenation after severe stroke or traumatic brain injury?** Secondary brain injury from delayed cerebral ischemia, swelling, or drops in perfusion often develops silently in sedated or comatose patients hours before a clinical exam or scheduled CT scan reveals permanent tissue loss.
- **Why 2 — Why do clinicians avoid placing direct brain-oxygen probes in most ICU patients?** Direct brain tissue oxygen (`PbtO2`) bolts require drilling a burr hole through the skull and inserting a probe into brain parenchyma, which carries bleeding and infection risks and only samples a few cubic millimeters around one probe tip.
- **Why 3 — Why do existing non-invasive forehead oximeters often mislead neuro-ICU clinicians?** Standard continuous-wave cerebral oximeters shine steady near-infrared light into the head and measure total returning brightness, which is dominated by photons that only traveled through the vascular scalp and skull rather than the deeper cerebral cortex.
- **Why 4 — Why does timing individual light pulses separate brain oxygen from scalp contamination?** In time-domain functional near-infrared spectroscopy (TD-fNIRS), picosecond laser pulses enter the scalp and scatter through tissue; early-arriving photons have traveled short paths confined to superficial skin and bone, whereas late-arriving photons have penetrated deeper into cortical tissue before returning to the detector.
- **Why 5 — Why does OptiNeuro ICU couple optical diffusion timing, skin laser exposure, and dual-wavelength hemoglobin inversion in one hard-stop gate?** A bedside optical monitor is clinically usable only if laser power stays safely below skin burn limits, optode spacing yields a mean photon time of flight long enough to reach the cortex, and dual-wavelength optical density changes invert cleanly into finite oxygenated and deoxygenated hemoglobin concentrations.

## 2. Exact physical and regulatory limits verified by OptiNeuro ICU

`POST /api/physics/evaluate` strictly parses finite numeric inputs (returning HTTP `400` on booleans, `NaN`, `Infinity`, or out-of-range values: `0 < rho_mm <= 200.0`, `0 < mu_a_mm_inv <= 10.0`, `0 < mu_sp_mm_inv <= 50.0`, `-10.0 <= delta_od_690, delta_od_850 <= 10.0`, and `0 <= laser_power_mw_cm2 <= 10000.0`) and runs `evaluate_td_fnirs_dtof`. Studio defaults are `rho_mm = 30.0`, `mu_a_mm_inv = 0.015`, `mu_sp_mm_inv = 1.0`, `delta_od_690 = 0.04`, `delta_od_850 = 0.06`, and `laser_power_mw_cm2 = 120.0`.

- **Semi-infinite optical diffusion time-of-flight model:** Using tissue light speed `c = 299.792458 / 1.4 mm/ns` (refractive index `n = 1.4`), diffusion coefficient `D = 1 / (3 * (mu_a + mu_sp))`, isotropic source depth `z0 = 1 / mu_sp`, and extrapolated boundary `zb = 2 * 2.95 * D`, the solver samples the distribution of time of flight (DTOF) reflectance from `0.05 ns` to `4.0 ns` in `0.02 ns` steps to compute total intensity (`m0`), mean time of flight (`m1`), variance (`m2`), and mean optical pathlength (`L = c * m1`).
- **Cortical depth sensitivity floor:** Mean photon time of flight `m1_mean_tof_ns` must remain at or above `0.3 ns`; shorter arrival times indicate paths too shallow to sample the cerebral cortex and fail the safety gate.
- **Skin laser irradiance ceiling:** `laser_power_mw_cm2` must remain at or below `200.0 mW/cm^2`, enforcing the conservative `ANSI Z136.1` skin maximum permissible exposure (MPE) for continuous `690–850 nm` near-infrared light.
- **Dual-wavelength hemoglobin inversion and finiteness check:** Optical density changes at `690 nm` and `850 nm` are inverted via a 2×2 Modified Beer-Lambert matrix using molar extinction coefficients (`HbO = 276.0`, `HbR = 2051.0` at `690 nm`; `HbO = 1058.0`, `HbR = 691.0 cm^-1 M^-1` at `850 nm`) against a `70 uM HbO / 30 uM HbR` baseline to output `delta_hbo_um`, `delta_hbr_um`, and `tissue_oxygen_sat_pct` (`StO2%`). Any non-finite numeric output trips the hard-stop block.
- **Hard-stop governance and Class II regulatory standards:** Any blocked protocol trips `bci-physics-fail-closed`, enqueues a high-severity item in `HitlQueue`, and writes a SHA-256 entry to `AuditLedger`. Regulatory planning targets `Class II (FDA 510(k) / De Novo Neuromonitoring)` under `IEC 62304 Class C` and `ISO 10993-1`, paired with `NeuroFlow-FM` as the planned trend-analysis model.

## 3. Where current research stands and what still blocks clinical adoption

Time-domain fNIRS systems have demonstrated improved depth sensitivity and reduced scalp artifact over continuous-wave near-infrared oximeters in laboratory phantoms and early clinical neuromonitoring studies, and commercial pulsed systems (such as Kernel Flow in research settings) have shown that miniaturized picosecond lasers and single-photon detectors can fit into wearable headgear. OptiNeuro ICU has no physical cap, laser module, or bedside console built, and no human data has been collected. Major technical hurdles before clinical adoption include achieving sufficient late-photon signal-to-noise ratio through dense adult hair and thick skulls, maintaining stable optode coupling when ICU nurses turn or reposition patients, and validating bilateral `StO2%` trend alerts against invasive `PbtO2` monitors in prospective ICU trials.

## Plain Definitions for Every Term Used in This Writeup

- **ANSI Z136.1:** The American National Standards Institute laser safety standard that sets maximum permissible exposure (MPE) limits to prevent thermal injury to skin and eyes.
- **De Novo / 510(k):** FDA pathways for Class II medical devices; 510(k) proves equivalence to an existing cleared device, whereas De Novo creates a new regulatory classification for a novel low-to-moderate-risk device.
- **Distribution of time of flight (DTOF):** A histogram recording how many photons arrive at a light detector at each picosecond or nanosecond after a short laser pulse enters tissue.
- **Extrapolated boundary condition (EBC):** A mathematical boundary method used in tissue optics to account for light reflecting back into the head at the skin-air interface.
- **Hemoglobin (HbO and HbR):** The oxygen-carrying protein in red blood cells; `HbO` is oxygenated hemoglobin and `HbR` is deoxygenated hemoglobin, each absorbing 690 nm and 850 nm light differently.
- **IEC 62304 Class C:** The highest software safety tier for medical devices where a software error could contribute to serious patient harm.
- **ISO 10993-1:** The international biocompatibility standard used to verify that materials contacting intact skin (such as a bedside cap) do not cause irritation or toxicity.
- **Modified Beer-Lambert law:** The optical equation that converts changes in measured light absorption at two wavelengths into changes in tissue hemoglobin concentration using the mean photon pathlength.
- **Molar extinction coefficient:** A physical constant describing how strongly a specific molecule (such as `HbO` or `HbR`) absorbs light at a given wavelength.
- **Optode:** An optical sensor element (either a light emitter or a photon detector) placed on the scalp.
- **PbtO2:** Partial pressure of brain tissue oxygen, measured directly by an invasive probe placed through the skull into brain tissue.
- **Time-domain functional near-infrared spectroscopy (TD-fNIRS):** An optical brain monitoring method that sends ultra-short near-infrared light pulses into the head and times returning photons to distinguish shallow scalp signals from deeper brain signals.
- **Tissue oxygen saturation (`StO2%`):** The percentage of total hemoglobin in the sampled tissue volume that is currently carrying oxygen.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
