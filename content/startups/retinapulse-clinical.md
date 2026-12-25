# RetinaPulse Clinical

> **Category:** Hardware Engineering Studio
> **Summary:** Wire-free subretinal silicon photovoltaic microchip powered by pulsed 880 nm near-infrared light from camera glasses to restore central form vision in geographic atrophy and Stargardt retinal degeneration.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/retinapulse-clinical`

## 1. Step-by-step questions on why central retinal blindness needs wire-free photovoltaic pixels gated by ocular thermal and charge limits

- **Why 1 — Why do patients with geographic atrophy from dry age-related macular degeneration (AMD) or Stargardt disease lose the ability to read and recognize faces?** Both diseases destroy the light-sensing photoreceptors (rods and cones) in the central macula, leaving a permanent central blind spot even though the inner retinal bipolar and ganglion neurons that relay signals to the optic nerve remain largely intact.
- **Why 2 — Why cannot earlier wired retinal implants restore usable reading vision across large patient populations?** Wired epiretinal and subretinal prostheses require routing a physical cable through the eye wall to an external inductive receiver, which complicates surgery, increases infection and retinal detachment risks, and limits electrode count to a few dozen coarse pixels.
- **Why 3 — Why does a wireless subretinal photovoltaic chip powered by near-infrared glasses eliminate intraocular cables?** Each microscopic silicon pixel on the chip acts as its own solar cell and stimulating electrode: camera glasses project the visual scene as pulsed `880 nm` near-infrared light through the natural pupil, and each pixel directly converts local light into biphasic electrical current to stimulate adjacent bipolar cells.
- **Why 4 — Why does increasing near-infrared brightness or shrinking pixel size quickly hit hard physical safety walls?** Raising projected light intensity to drive stronger neural responses increases average retinal irradiance and risks cooking delicate eye tissue past `ANSI Z136.1` ocular thermal limits, while shrinking pixel pitch concentrates stimulating current onto a smaller electrode disk and drives electrochemical charge density toward tissue-damaging levels.
- **Why 5 — Why does RetinaPulse Clinical enforce average ocular irradiance and the Shannon electrochemical damage ceiling together in one hard-stop gate?** A photovoltaic eye implant can only restore functional central vision safely if every combination of laser irradiance, duty cycle, pulse width, and pixel pitch stays simultaneously below the `2.0 mW/mm^2` ocular thermal ceiling and below the conservative `1.85` Shannon electrochemical stimulation limit.

## 2. Exact physical and regulatory limits verified by RetinaPulse Clinical

`POST /api/physics/evaluate` strictly validates positive finite numeric inputs (returning HTTP `400` on invalid values: `nir_irradiance_mw_mm2 > 0`, `0 < duty_cycle_pct <= 100.0`, `pulse_width_ms > 0`, and `pixel_pitch_um > 0`) and invokes `evaluate_retinal_pv_implant`. Studio defaults are `nir_irradiance_mw_mm2 = 3.5`, `duty_cycle_pct = 15.0`, `pulse_width_ms = 4.0`, and `pixel_pitch_um = 100.0`, using silicon photodiode responsivity `0.35 A/W`.

- **Ocular near-infrared thermal ceiling:** Average retinal irradiance is computed as `avg_irr = nir_irradiance_mw_mm2 * (duty_cycle_pct / 100.0)` (`0.525 mW/mm^2` at defaults) and must remain at or below `2.0 mW/mm^2` per the `ANSI Z136.1` ocular maximum permissible exposure (MPE) limit.
- **Photodiode current generation:** With total pixel area `pixel_area_mm2 = (pixel_pitch_um * 1e-3)^2` and active photodiode fill factor `60%`, incident optical power per pixel is `nir_irradiance_mw_mm2 * pixel_area_mm2 * 0.60`, yielding `photocurrent_ua = optical_power_mw * 0.35 * 1000.0` (`7.35 uA` at `100 um` pitch and `3.5 mW/mm^2`).
- **Electrode charge density and Shannon stimulation ceiling:** With the active stimulating electrode occupying `20%` of pixel area (`elec_area_cm2 = pixel_area_mm2 * 0.20 * 1e-2`), charge per pulse is `q_uc = photocurrent_ua * (pulse_width_ms * 1000.0) * 1e-6` (`0.0294 uC` at defaults) and charge density is `d_uc_cm2 = q_uc / elec_area_cm2` (`1470.0 uC/cm^2`). The electrochemical safety index `shannon_k = log10(d_uc_cm2) + log10(q_uc)` (`1.636` at defaults) must remain at or below `1.85`.
- **Hard-stop governance and Class III regulatory pathway:** Any limit breach or non-finite computed output trips `bci-physics-fail-closed`, enqueues a high-severity item in `HitlQueue`, and logs a SHA-256 record in `AuditLedger`. Regulatory planning targets `Class III (CE Mark / FDA HDE → PMA)` governed by `FDA 21 CFR 812 (IDE)`, `ISO 14708-3`, `ISO 10993-1`, and `IEC 62304 Class C`, paired with `POYO` as the planned neural decoding model.

## 3. Where current research stands and what still blocks clinical adoption

Pivotal human clinical data from a comparable wireless subretinal photovoltaic implant (Science Corp's PRIMA system) has demonstrated meaningful central letter-reading gains in patients with geographic atrophy from dry AMD: in the 12-month readout, 26 of 32 evaluated participants read clearly more letters on an acuity chart, though 19 of 38 enrolled subjects experienced serious adverse events related to subretinal surgery or device handling. RetinaPulse Clinical is an untested concept with no fabricated silicon chip, projection glasses, or animal data. The primary barriers before clinical adoption are minimizing surgical trauma during subretinal implantation, shrinking pixel pitch below `100 um` to raise reading acuity without crossing the `shannon_k = 1.85` electrochemical limit or losing electric field reach to bipolar cells, and securing durable hospital reimbursement for both the implant kit and months of post-operative low-vision rehabilitation.

## Plain Definitions for Every Term Used in This Writeup

- **ANSI Z136.1 ocular MPE:** The laser safety ceiling specifying the highest average near-infrared irradiance (`2.0 mW/mm^2` in this model) that can reach the retina without causing thermal tissue damage.
- **Bipolar and ganglion cells:** Inner layers of retinal neurons that relay visual signals from photoreceptors to the optic nerve and remain alive after photoreceptors degenerate in AMD.
- **Duty cycle:** The percentage of time a pulsed near-infrared projector is actively emitting light during each frame cycle.
- **Geographic atrophy (dry AMD):** An advanced stage of age-related macular degeneration in which patches of central retinal photoreceptors die, creating permanent central blindness.
- **HDE → PMA:** FDA Class III approval pathways; a Humanitarian Device Exemption (HDE) serves rare conditions affecting fewer than 8,000 US patients per year, whereas Premarket Approval (PMA) is required for broad commercial indications such as dry AMD.
- **Near-infrared (880 nm) light:** Invisible electromagnetic radiation just beyond red visible light that passes cleanly through the cornea and lens without blinding remaining peripheral vision.
- **Photodiode responsivity (`A/W`):** The electrical current in amperes generated by a silicon photodiode per watt of incident optical power (`0.35 A/W` in this model).
- **Pixel pitch:** The center-to-center distance between adjacent photovoltaic pixels on the retinal chip, measured in micrometers (`um`), which sets theoretical visual resolution.
- **Shannon `k` value:** An empirical electrochemical safety metric combining charge per pulse (`uC`) and charge density (`uC/cm^2`) on a logarithmic scale; staying at or below `1.85` avoids irreversible electrode corrosion and neural tissue damage.
- **Stargardt disease:** An inherited form of juvenile macular degeneration that progressively destroys central photoreceptors.
- **Subretinal:** Surgical placement directly beneath the neural retina, in the anatomical layer normally occupied by photoreceptors.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
