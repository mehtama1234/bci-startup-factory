# NeuroWear Lab Cloud

> **Category:** Clinical & Operations Software
> **Summary:** Runs a unified desk check across three emerging neural-interface hardware tracks: wrist muscle-signal bands, silicon-nitride light probes, and living brain organoid chips.
> **Primary API Endpoint:** `POST /api/frontier/verify`
> **Live Path:** `/p/neurowear-wetware/`

## 1. Step-by-step questions behind cross-modality bench verification for frontier neural labs

- **Why 1 — Why do teams building wristbands, light probes, and brain organoid chips stall before animal or human studies?** Because early bench numbers often look promising on one metric while quietly breaking a hard physical or biological limit on another, such as a wrist band that hits high accuracy in a dry lab but lags past human perception, or a light probe that illuminates neurons while heating brain tissue past safe bounds.
- **Why 2 — Why do these cross-domain failures stay hidden until late prototypes?** Because electrical engineers, photonics specialists, and stem-cell biologists track their numbers in separate notebooks and review each subsystem in isolation rather than testing whether every operating limit passes at the same time.
- **Why 3 — Why does a single missed boundary derail an entire research program?** Because each platform sits on a tight physical cliff: muscle-signal latency above 30 milliseconds breaks hand-eye control, waveguide light loss forces higher drive power that cooks surrounding cortex, and low oxygen in an organoid feed kills the inner core before a 30-day plasticity experiment can finish.
- **Why 4 — Why can teams not rely on informal estimates before ordering custom chips or starting cell cultures?** Because custom silicon-nitride fabrication runs cost tens of thousands of dollars and human stem-cell organoids take months to mature, so discovering a thermal, optical, or perfusion flaw after fabrication wastes an entire grant cycle.
- **Why 5 — Why does NeuroWear Lab Cloud combine all three checks into one strict pass/hold gate?** Because holding six core bench numbers against explicit pass lines in one server call—and recording a tamper-evident SHA-256 receipt for every run—forces teams to spot weak margins on day one before committing capital or applying for ethics approval.

## 2. Exact limits and pass/hold rules verified by NeuroWear Lab Cloud

`POST /api/frontier/verify` validates a JSON object (maximum 1 MB, rejecting non-finite numbers) and sets `frontier_ready = true` only when all three hardware evaluators pass with zero violations:

- **Wristband (sEMG) via `verify_semg_wrist_bci`:**
  - Micro-gesture decoding accuracy `>= 94.0%` (valid input `0.0–100.0%`, default `96.4%`).
  - Wrist-to-operating-system actuation latency `<= 30.0 ms` (valid input `0.0–1000.0 ms`, default `18.0 ms`).
  - Fixed baseline rules checked on every run: accuracy drop under sweat impedance shift `<= 4.0%` (default `2.1%`), continuous battery runtime `>= 16.0 hours` (default `20.0 h`), and dry-electrode skin safety pass under ISO 10993-10 and ISO 10993-23.
- **Light probe (SiN optrode) via `verify_optrode_photonics`:**
  - Silicon-nitride waveguide propagation loss `<= 3.5 dB/cm` (valid input `0.0–50.0 dB/cm`, default `1.8 dB/cm`).
  - Peak cortical tissue temperature rise `<= 1.5 °C` (valid input `0.0–10.0 °C`, default `0.82 °C`).
  - Fixed baseline rules checked on every run: micro-LED wall-plug efficiency `>= 12.0%` (default `18.5%`) and adjacent-shank optical crosstalk `<= -20.0 dB` (default `-26.5 dB`).
- **Organoid chip (MEA) via `audit_organoid_wetware_mea`:**
  - Microfluidic perfusion oxygenation `pO2 >= 40.0 mmHg` (valid input `0.0–200.0 mmHg`, default `54.0 mmHg`).
  - Continuous viable firing duration `>= 30 days` (whole integer `0–3650 days`, default `60 days`).
  - Fixed baseline rules checked on every run: necrotic core fraction `<= 10.0%` (default `4.2%`), closed-loop stimulus-feedback latency `<= 50.0 ms` (default `22.0 ms`), and documented ISSCR ethics oversight with donor iPSC informed consent.

## 3. Where current practice fails and what evidence reviewers require

Today, early hardware teams either test one metric at a time or present best-case lab snapshots that omit sweat drift, optical crosstalk, or necrotic core growth. Even when all six editable numbers pass in NeuroWear Lab Cloud, the server's fixed rules are stand-in defaults rather than live lab measurements. Before moving beyond bench design, reviewers require multi-user wear trials and ISO 10993 dermal sensitization testing for wristbands, optical bench loss measurements and in-vivo thermal probes for optrodes, and wet-lab bioreactor oxygen assays plus institutional ESCRO and IRB approval for brain organoids.

## Plain Definitions for Every Term Used in This Writeup

- **sEMG (Surface Electromyography):** Reading tiny electrical signals produced by skeletal muscles through sensors resting on the skin.
- **Latency:** The time delay between an action (such as a wrist movement or neural spike) and the system's response, measured in milliseconds (ms).
- **Impedance:** The electrical resistance at the contact point between a sensor and skin, which shifts when a person sweats.
- **ISO 10993-10 / 10993-23:** International medical-device standards that test whether materials touching skin cause irritation or allergic reactions.
- **Optrode:** An implanted thin probe that delivers light into brain tissue and records neural activity.
- **Silicon Nitride (SiN) Waveguide:** A microscopic transparent ceramic channel etched onto a chip that guides light along a probe with minimal loss.
- **Decibels per Centimeter (dB/cm):** A unit measuring how much light intensity fades for every centimeter it travels down a waveguide.
- **Micro-LED Wall-Plug Efficiency:** The share of electrical input power converted into usable light rather than waste heat.
- **Optical Crosstalk:** Unwanted light leaking from one probe shank into a neighboring channel, measured in negative decibels (lower is better isolation).
- **Organoid:** A millimeter-scale cluster of human brain cells grown in a lab from stem cells.
- **MEA (Microelectrode Array):** A flat grid of tiny electrical contacts that records and stimulates living cells sitting on top of it.
- **Microfluidic Perfusion (pO2 in mmHg):** Pumping oxygen-rich nutrient fluid through tiny channels to keep living cells alive, with oxygen pressure measured in millimeters of mercury.
- **Necrotic Core:** Dead cells at the center of an organoid that starve when oxygen cannot diffuse deep enough.
- **ISSCR / ESCRO / IRB:** Oversight frameworks and review boards that govern stem-cell research, donor consent, and human-tissue ethics.
- **iPSC (Induced Pluripotent Stem Cell):** An adult human cell reprogrammed in a lab so it can grow into brain cells.
- **SHA-256 Receipt:** A unique 64-character digital fingerprint computed from a run's inputs and results that changes if any value is altered.
