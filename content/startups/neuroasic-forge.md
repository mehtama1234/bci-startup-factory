# NeuroASIC Forge

> **Category:** Hardware Engineering Studio
> **Summary:** Ultra-low-power 1,024+ channel implantable neural analog front-end ASIC sizer coupling weak-inversion CMOS thermal noise equations directly to Pennes bioheat limits.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/neuroasic-forge`

## 1. Step-by-step questions on why implant makers repeat custom silicon work and why neural front-end chips hit a hard heat-noise wall

- **Why 1 — Why do implantable brain-computer interface companies spend years and millions of dollars designing custom front-end silicon chips?** Off-the-shelf electronics are too large, consume far too much power, and generate too much electrical noise to record neural action potentials measuring only a few tens of microvolts from hundreds or thousands of simultaneous brain channels inside a sealed cranial housing.
- **Why 2 — Why can engineers not simply turn up amplifier bias current to lower electronic noise across 1,024 channels?** Increasing bias current reduces transistor thermal noise, but power dissipation rises linearly with channel count and current; inside the skull, every extra milliwatt turns directly into heat that cannot be vented with a fan.
- **Why 3 — Why is a few degrees of chip warmth dangerous inside the brain?** Brain neurons are highly sensitive to sustained heating; international active implantable standards (`ISO 14708-3` and `ISO 14708-1` clause 17.1) cap outer implant surface temperature rise at `2.0 °C` above the `37.0 °C` core brain temperature to prevent thermal tissue damage and accelerated protein denaturation.
- **Why 4 — Why does sizing the amplifier alone miss the real thermal budget of a wireless implant?** A complete implantable silicon subsystem burns power not only in the analog front-end amplifiers, analog-to-digital converters (ADCs), and multiplexers, but also in wireless radio-frequency (RF) power transfer and live readings losses, all of which must dissipate safely through a small titanium or ceramic housing area.
- **Why 5 — Why does NeuroASIC Forge couple weak-inversion CMOS noise physics directly to the Pennes bioheat equation in one licensing studio?** Evaluating input-referred noise, Noise Efficiency Factor (NEF), multiplexer overhead, RF wireless loss, and steady-state cortical heating together lets implant teams verify whether a 1,024-channel design stays below both the `5.0 uV_rms` neural spike floor and the `2.0 °C` brain heating ceiling before committing to a multi-million-dollar semiconductor tape-out.

## 2. Exact physical and regulatory limits verified by NeuroASIC Forge

`POST /api/physics/evaluate` enforces strict finite positive validation on all sizing inputs (returning HTTP `400` on booleans, `NaN`, `Infinity`, or out-of-range values) and runs `evaluate_neural_afe` coupled with `evaluate_implant_bioheat`. Default parameters are `channels = 1024`, `bandwidth_hz = 7500.0`, `supply_v = 1.0`, `bias_current_ua = 1.8`, and `housing_surface_area_cm2 = 4.5`.

- **Weak-inversion transconductance and input-referred thermal noise:** At body temperature `T = 310.15 K` (`37.0 °C`) with slope factor `n = 1.3` and thermal voltage `U_t = 0.0267 V`, transconductance is `gm = I_bias / (1.3 * 0.0267)`. Input-referred thermal noise is `vn_rms = sqrt((8 * k_B * T * 0.8 / gm) * (pi / 2) * bandwidth_hz * 2.2)` and must stay at or below `5.0 uV_rms` (`max_noise_uv_rms`) to resolve neural spikes cleanly.
- **Per-channel power, total AFE power, and Noise Efficiency Factor (NEF):** Per-channel power is `supply_v * bias_current_ua * 2.2` (including ADC and multiplexer overhead), scaling linearly across `channels` (`1` to `1,000,000`). Steyaert's `NEF` quantifies how close the amplifier sits to the theoretical bipolar thermal noise limit.
- **Coupled Pennes spherical bioheat thermal gate:** Total implant heat adds `35%` RF wireless loss (`total_power_mw * 0.35`) to total AFE power and solves `delta_T = P / (4 * pi * k * r0 * (1 + beta * r0))` using cortical gray-matter constants (`k = 0.51 W/m/K`, blood density `1050.0 kg/m^3`, blood specific heat `3617.0 J/kg/K`, perfusion rate `0.0085 1/s`).
- **Hard thermal and flux ceilings:** Steady-state cortical temperature rise must stay at or below `2.0 °C` (`ISO 14708-3`), and surface heat flux must stay at or below `40.0 mW/cm^2`. Any non-finite metric in the output forces `safe = False`, blocks the `bci-physics-fail-closed` gate, enqueues a `HitlQueue` review item, and logs to `AuditLedger`.

## 3. Where current research stands and what still blocks clinical adoption

Specialized neural silicon vendors (such as Intan Technologies for research chips and MintNeuro for implantable neurotechnology ASICs) and vertically integrated BCI companies (such as Neuralink and Paradromics) have demonstrated low-noise, multi-hundred-to-thousand-channel neural front-end silicon. NeuroASIC Forge itself is currently an untested computer model with no fabricated wafer, no evaluation board, and no licensing customers. Turning this sizing model into a licensable clinical subsystem requires tape-out on a medical-grade foundry node, bench verification across process-voltage-temperature (PVT) corners, stimulation-artifact recovery testing when large pacing pulses fire next to microvolt recording inputs, and full `ISO 14708-3` hermeticity and electromagnetic coexistence qualification.

## Plain Definitions for Every Term Used in This Writeup

- **Analog Front-End (AFE):** The sensitive first electronic circuit inside a brain implant that amplifies faint biological voltage signals before converting them into digital numbers.
- **Analog-to-Digital Converter (ADC):** A circuit that turns continuous electrical brain waveforms into digital bits that software can process.
- **Application-Specific Integrated Circuit (ASIC):** A custom-engineered silicon microchip built to perform one specialized job with minimal size and power.
- **Bias current:** The small steady electrical current supplied to a transistor to set its operating point and control its noise level.
- **CMOS (Complementary Metal-Oxide-Semiconductor):** The standard silicon chip manufacturing technology used to build low-power integrated circuits.
- **Input-referred noise (`uV_rms`):** The internal electronic static of an amplifier expressed as if it were a fake signal at the input, measured in root-mean-square microvolts.
- **Multiplexer:** An electronic switch that shares one converter or data wire across many recording channels in rapid sequence.
- **Noise Efficiency Factor (NEF):** A standard figure of merit comparing how efficiently a neural amplifier trades electrical current for low noise; lower values are more efficient.
- **Pennes bioheat equation:** A mathematical model that predicts how much living tissue warms up from a heat source while accounting for heat carried away by blood flow (perfusion).
- **PVT corners:** Process, voltage, and temperature variations tested during chip design to ensure silicon works reliably despite manufacturing differences and battery drift.
- **Tape-out:** The final milestone in chip design when verified blueprints are sent to a semiconductor factory to manufacture physical silicon wafers.
- **Transconductance (`gm`):** A measure of how strongly a transistor converts a tiny change in input voltage into a change in output current.
- **Weak inversion:** Operating a transistor at very low current just below its turn-on threshold to achieve maximum amplification efficiency per unit of battery power.
- **BCI:** Brain-computer interface — a device or software that reads electrical or optical signals from the brain or sends controlled pulses back to the nervous system.
