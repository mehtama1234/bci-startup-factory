# Fast-Pulse Light Helmets and Fixing Thick, Dark, Curly Hair Bias

> **Summary:** Near-infrared light headsets watch oxygen shift inside the working brain like a portable MRI at a fraction of the cost. Yet older light caps mix shallow scalp pulse noise with brain signals and lose 50% to 90% of their light on dark skin and thick, curly hair—driving a shift toward picosecond time-of-flight lasers and spring-loaded hair-parting optics.

## 1. The Real Human and Clinical Problem

Psychiatrists today prescribe depression drugs largely by trial and error. Only about one-third of patients reach remission on their first antidepressant, and each failed 6-to-8-week trial prolongs suffering. After an ischemic stroke, physical therapists similarly need to see whether injured motor circuits are waking back up during bedside rehab—something a $3 million MRI tunnel cannot check every afternoon.

Functional Near-Infrared Spectroscopy (fNIRS) offers a portable bedside window. Near-infrared light (650 to 900 nanometers) crosses skin, water, and skull bone fairly cleanly, while oxygen-rich hemoglobin (HbO) and oxygen-poor hemoglobin (HbR) absorb two wavelengths differently. Measuring light returning to a detector 3 centimeters away tracks cortical blood flow 1.5 to 2.5 centimeters deep.

Two major flaws kept fNIRS stuck in university labs. First, continuous-wave (CW) fNIRS shines a steady beam heavily polluted by shallow scalp heartbeat and blood-pressure swings. Second, equity audits—including Webb, Etter, and Kwasa (*Nature Neuroscience* 2022), Kwasa et al. (*Nature Neuroscience* 2023), and Louis et al. (*Neurophotonics* 2022)—documented 50% to 90% photon loss in Black and darker-skinned participants with coarse, tightly coiled hair (Types 3C–4C). Many studies quietly excluded these volunteers, producing biased biomarkers that fail diverse hospital populations.

## 2. Why This Problem Is Physically, Biologically, or Commercially Hard

Measuring faint cortical light across every human head hits four hard optical limits.

**Shallow scalp light overwhelms deep brain light.** Photons scatter wildly inside tissue like pinballs. Over 95% of returning photons travel only a few millimeters through scalp and skull. Jaw clenching, blushing, or anxiety expands scalp vessels and drowns out the tiny 1% to 2% light shift from the cortex underneath.

**Melanin acts like an optical sponge.** Eumelanin in darker skin and black hair absorbs near-infrared light roughly 5 to 10 times more strongly than lighter epidermis. Because photons cross the skin twice (entering and exiting), melanin compounds light loss exponentially.

**Thick, curly hair physically blocks light.** Flat optical fibers sit atop dense coiled hair shafts instead of touching skin, trapping light in an air-and-pigment gap. Technicians often spend 20 to 40 minutes parting hair with wooden sticks and clamping caps tightly until volunteers get headaches—still losing half the channels.

**Picosecond timing size and cost.** Time-Domain fNIRS (TD-fNIRS) solves depth contamination by firing ultra-short 50-to-150-picosecond laser pulses and timing single returning photons. Early photons (< 1 nanosecond) stayed in shallow scalp; late photons (1.5–3.5 nanoseconds) traveled deep into the cortex. Until recently, picosecond lasers and single-photon detectors filled a $200,000 laboratory rack.

## 3. Today's Leading Approaches and Published Results

Four hardware leaders are tackling depth separation, wearability, and hair-and-skin equity.

**Miniaturized Time-Domain fNIRS (Kernel Flow 2).** Culver City startup Kernel shrank picosecond lasers and Single-Photon Avalanche Diode (SPAD) detectors into 40 compact modules inside a ~2-kilogram helmet. Each module records a Distribution of Time of Flight (DTOF) histogram to separate shallow scalp pulse from cortical blood flow cleanly. Kernel added tapered, spring-loaded light-pipes that slip between hair strands plus per-channel auto-gain. In clinical trials with psychiatric drug developers (ketamine and psychedelic therapies), Kernel Flow has tracked prefrontal hemodynamic biomarkers tied to depression response.

**High-density continuous-wave caps (NIRx NIRSport2 and Artinis Brite).** NIRx (Berlin/Orlando) and Artinis (Netherlands) lead research and stroke-rehab fNIRS with lightweight wireless CW caps. Both add 8-millimeter "short-separation" channels next to emitters to measure and subtract scalp pulse, alongside spring-loaded dual-tip optodes, though heavy melanin absorption still narrows dynamic range.

**High-density optical tomography (Gowerlabs LUMO).** Spun out of University College London, Gowerlabs builds hexagonal snap-in optical tiles packing dozens of overlapping source-detector paths. Combining those overlapping paths into 3D tomographic maps (HD-DOT) achieves ~5–10 millimeter cortical resolution approaching functional MRI in infants and stroke rehab patients.

**Hair-parting brush and comb optodes (Academic Equity Engineering).** Teams at Carnegie Mellon University and Boston University (published in *Neurophotonics* and *Journal of Biomedical Optics*) built flexible spring-loaded brush and comb fiber tips that glide gently through braided and 3C–4C coiled hair to touch the scalp directly, recovering 2× to 4× more usable photons without painful pressure.

## 4. Head-to-Head Comparison of Competing Approaches

| System & Leader | Optical Method | Scalp vs. Cortex Fix | Hair & Melanin Handling | Setup Time | Main Trade-Off |
|---|---|---|---|---|---|
| **Kernel Flow 2** | Time-Domain (picosecond + SPAD) | Direct photon arrival gating | Tapered spring pipes + auto-gain | 5–10 min | Higher cost & ~2 kg weight; 2 cm depth cap |
| **NIRx / Artinis** | Continuous-Wave (CW-fNIRS) | Extra 8 mm short channels | Spring dual-tip optodes | 15–25 min | Lighter & cheaper; higher scalp & melanin loss |
| **Gowerlabs LUMO** | High-Density Optical Tomography | Multi-distance 3D modeling | Modular hexagonal tiles | 10–15 min | Sharpest 3D cortical map; CW-limited on dense hair |
| **Brush / Comb Optodes** (CMU / BU) | Spring fiber-bundle tips | Pairs with CW or TD engine | Glides through 3C–4C hair to skin | 5–10 min | Cuts hair bias sharply; still scaling commercially |

## 5. What Still Breaks Today and Where Real Commercial Opportunity Sits

Three gaps separate lab prototypes from everyday hospital equipment. First, **optical depth stops at the outer cortex (1.5–2.5 cm)**, so fNIRS cannot image deep targets like the thalamus or amygdala; its real clinical home is prefrontal psychiatry, cognitive screening, and motor-cortex stroke rehab.

Second, **FDA-cleared equity validation across Fitzpatrick skin types I–VI and hair types 1A–4C**. Hospitals and pharmaceutical trial sponsors will not adopt a biomarker headset that drops 30% of diverse patients.

Third, **turning raw blood-flow curves into reimbursable decisions**. Clinics will pay for a $50,000 helmet only when paired with a validated clinical score—predicting within two weeks whether an antidepressant is engaging prefrontal circuits, or proving stroke motor recovery to justify extended physical therapy. Pairing 3-minute hair-parting time-domain optics with an FDA-cleared biomarker test is where lasting commercial value sits.

## Plain Definitions for Every Term Used in This Writeup

- **Functional Near-Infrared Spectroscopy (fNIRS):** A wearable scan shining safe near-infrared light through the scalp to track oxygen shifts in surface brain blood flow.
- **Hemoglobin (HbO and HbR):** Oxygen-carrying blood protein; oxygen-rich (HbO) and oxygen-poor (HbR) blood absorb near-infrared light differently.
- **Continuous-Wave (CW) fNIRS:** Shining a steady light beam to measure dimming—simpler, but easily polluted by scalp pulse.
- **Time-Domain (TD) fNIRS:** Firing trillionth-of-a-second (picosecond) laser pulses and timing single returning photons to separate shallow scalp light from deep brain light.
- **Picosecond:** One trillionth of a second (10⁻¹² s)—light travels just 0.3 millimeters in air during one picosecond.
- **Distribution of Time of Flight (DTOF):** A histogram of photon arrival times; late-arriving photons traveled deeper into the cortex.
- **SPAD (Single-Photon Avalanche Diode):** A chip detector sensitive enough to time individual arriving photons to picoseconds.
- **Optode:** The light emitter or detector tip touching the scalp—the optical twin of an EEG electrode.
- **Melanin:** The natural pigment in skin and dark hair that strongly absorbs near-infrared light.
- **Fitzpatrick Scale:** A medical scale (Types I to VI) classifying human skin pigmentation from very pale to deeply pigmented.
