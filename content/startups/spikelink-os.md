# SpikeLink OS

> **Category:** Hardware Engineering Studio
> **Summary:** Coupled electrochemical, bioheat, and decoder-drift verification studio for an intracortical typing and speech implant with hard-stop thermal lockouts.
> **Primary API Endpoint:** `POST /api/physics/evaluate` (paired with `POST /api/signals/qc`, `POST /api/decoders/pccp`, `GET /api/regulatory/dhf`, and `GET /api/dataroom.zip`)
> **Live Path:** /apps/spikelink-os

## 1. Step-by-step questions behind hard-stop intracortical typing and speech implants

- **Why 1 — Why do people with severe paralysis or advanced ALS still lack fast, reliable communication tools?** Eye-tracking cameras and cheek switches tire out remaining muscles and break down in bright light or as paralysis progresses. Reading motor and speech intent directly from single neurons inside the motor cortex offers much higher communication speed than scalp sensors, which blur signals through the skull.
- **Why 2 — Why is placing active electronics and microelectrodes directly inside brain tissue physically hazardous?** Every electrical pulse injected into cortex risks driving irreversible chemical reactions at the metal-tissue boundary that corrode the electrode and injure nearby neurons. At the same time, the implanted amplifier chip and wireless link dissipate heat directly into enclosed brain tissue that has limited cooling capacity.
- **Why 3 — Why do small surface temperature increases matter so much inside the skull?** Brain cells suffer thermal injury and accelerated scarring when surrounding tissue warms more than 2.0 °C above normal 37.0 °C core temperature. Because an implanted housing sits flush against living cortex, even tens of milliwatts of excess chip power or wireless coil loss can push local temperature past safe regulatory bounds.
- **Why 4 — Why is a simple software warning insufficient when an implanted decoder or stimulation loop faults?** Home users with severe paralysis cannot unplug an implanted chip themselves, and a remote restart after a thermal or electrochemical fault could mask an ongoing hardware short or tissue inflammation. A latching stop that stays off until two qualified team members inspect the system in person prevents repeated injury.
- **Why 5 — Why does SpikeLink OS couple Shannon electrochemistry, Pennes bioheat, and decoder drift into one auditable gate?** In a real Class III implant, stimulation safety, chip heating, and adaptive decoding interact continuously. Evaluating all three deterministically behind a single policy gate ensures that no parameter combination exceeding water-window voltage, Shannon damage bounds, or cortical heating limits can ever pass into clinical test paperwork.

## 2. Exact physical and regulatory limits verified by SpikeLink OS

Every call to `POST /api/physics/evaluate` merges incoming values with the default intracortical baseline (`current_ua = 30.0`, `pulse_width_us = 200.0`, `electrode_area_um2 = 1200.0`, `material = "SIROF"`, `biphasic_balanced = True`, `asic_power_mw = 22.0`, `rf_wireless_loss_mw = 8.0`, `housing_surface_area_cm2 = 4.5`) and runs two coupled verifiers.

First, the electrochemical safety calculator computes charge per phase `Q = current_ua × pulse_width_us × 1e-6` (µC) and charge density `D = Q / (electrode_area_um2 × 1e-8)` (µC/cm²), then checks four hard boundaries:

- **Charge balance:** Monophasic or net direct-current pulses (`biphasic_balanced = False`) are blocked immediately to prevent tissue electrolysis.
- **Shannon tissue damage limit:** `k = log10(D) + log10(Q)` must stay at or below `1.85`.
- **Material charge injection capacity (CIC):** Charge density `D` must stay within the coating limit (`PtIr`: `150 µC/cm²`, `TiN`: `900 µC/cm²`, `SIROF`: `2000 µC/cm²`, `PEDOT:PSS`: `2500 µC/cm²`).
- **Water-window voltage ceiling:** Estimated polarization voltage (`current × typical_impedance`) must stay at or below the material water window (`0.6 V` for `PtIr`, `SIROF`, and `PEDOT:PSS`; `0.9 V` for `TiN`).

Second, the spherical Pennes bioheat model calculates steady-state cortical temperature rise `delta_T = P / (4 × pi × k × r0 × (1 + beta × r0))` using gray-matter thermal conductivity `0.51 W/(m·K)`, blood density `1050 kg/m³`, blood specific heat `3617 J/(kg·K)`, cortical blood perfusion `0.0085 /s`, and `37.0 °C` ambient brain temperature:

- **ISO 14708-3 outer-surface heating limit:** `delta_T` must stay at or below `2.0 °C` (the studio interface also rehearses an early lockout at `1.8 °C` above body heat).
- **Surface heat flux ceiling:** Total power divided by housing surface area must stay at or below `40.0 mW/cm²`.

Any violation fails closed through `bci-physics-fail-closed`, writes a SHA-256 entry to the SQLite audit ledger, and queues a high-severity human review item. Regulatory tracking covers Class III `FDA 21 CFR 812 IDE / PMA`, `ISO 14708-3`, `ISO 10993-1`, `IEC 62304 Class C`, and `NDT3` adaptive decoder updates.

## 3. Where current research stands and what still blocks clinical adoption

Academic clinical trials using implanted microelectrode arrays have enabled people with severe paralysis to control computer cursors and decode attempted speech at conversational rates. SpikeLink OS itself is an untested design and software model: no electrode array, implanted chip, or hermetic package has been built or tested in animals or humans, and nothing has been filed with the FDA.

Long-term adoption of intracortical implants still faces three unsolved engineering barriers: chronic glial scarring and micro-motion that degrade single-neuron signal quality over years, hermetic feedthrough packaging that must keep body fluids out of thousands of channels for a decade, and daily neural signal drift that forces decoders to recalibrate safely without producing unintended actions.

## Plain Definitions for Every Term Used in This Writeup

- **ALS (Amyotrophic lateral sclerosis):** A progressive neurological disease that destroys motor neurons and gradually removes the ability to move or speak.
- **ASIC (Application-specific integrated circuit):** A custom-built microchip designed to amplify and digitize tiny electrical signals from brain electrodes.
- **Biphasic charge-balanced pulse:** An electrical pulse that delivers equal positive and negative charge so no net electric charge builds up in brain tissue.
- **Charge injection capacity (CIC):** The maximum amount of electric charge per unit area an electrode coating can deliver safely without triggering harmful chemical reactions.
- **Class III (IDE / PMA):** The highest-risk FDA medical device category, requiring an Investigational Device Exemption for human trials and Premarket Approval before commercial sale.
- **Electrolysis:** An unwanted chemical breakdown of water and salts in body tissue caused by excessive electrical voltage or unbalanced current.
- **Glial scarring:** The immune response in which support cells wrap around an implanted wire over time, pushing neurons farther away and weakening recorded signals.
- **Hermetic feedthrough:** An airtight, waterproof electrical seal that passes wires from inside a metal implant case out to electrodes in the body.
- **Intracortical implant:** A brain-computer interface whose microscopic probes sit directly inside the outer layer of brain tissue.
- **ISO 10993-1:** The international standard framework for evaluating whether medical device materials are biologically safe inside the human body.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, including limits on outer-surface heating.
- **NDT3:** A neural decoding software architecture tracked by the studio for translating spike patterns into cursor or speech outputs.
- **PEDOT:PSS / PtIr / SIROF / TiN:** Four specialized electrode coating materials (conductive polymer, platinum-iridium, sputtered iridium oxide film, and titanium nitride) used to lower impedance and safely deliver charge.
- **Pennes bioheat equation:** A standard physics equation that calculates how heat from an implant spreads through tissue while flowing blood carries heat away.
- **Shannon limit (`k = 1.85`):** An empirical safety boundary relating total charge per pulse and charge density to predict whether electrical stimulation will damage neural tissue.
- **Tetraplegia:** Paralysis affecting both arms and both legs, typically caused by a high spinal cord injury or motor neuron disease.
- **Water window:** The safe voltage range within which an electrode can operate in body fluid without splitting water molecules into gas bubbles.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
