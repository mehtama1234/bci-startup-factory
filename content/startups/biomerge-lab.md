# BioMerge Lab

> **Category:** Hardware Engineering Studio
> **Summary:** Sonogenetic and biohybrid neural interface studio pairing fail-closed DNA biosecurity, protein stability, and gas-vesicle ultrasound gates with clean-room batch release records.
> **Primary API Endpoint:** `POST /api/physics/evaluate`
> **Live Path:** `/apps/biomerge-lab`

## 1. Deep five-whys on why living neural patches need biosecurity and batch-release gates before hardware trials

- **Why 1 — Why do teams explore living biohybrid patches and sonogenetic interfaces instead of penetrating metal electrodes?** Rigid metal shanks inserted into brain tissue trigger chronic immune encapsulation (gliosis), where scar tissue wraps around the metal contacts over months and steadily weakens recorded neural signals.
- **Why 2 — Why use engineered cells and acoustic reporter genes (gas vesicles) rather than optical genetics (optogenetics)?** Visible light scatters heavily inside brain tissue and cannot pass through the human skull, forcing surgeons to implant optical fibers; low-pressure ultrasound penetrates deeper and can interact with nanoscale protein gas vesicles expressed by specific cell types.
- **Why 3 — Why does a living neural interface face far stricter regulatory scrutiny than a passive silicon implant?** Because the product combines engineered living cells or genetic constructs with an external ultrasound device, the FDA regulates it as a Combination Product across both the medical device center (CDRH) and the biologics center (CBER), requiring both an Investigational New Drug (IND) and an Investigational Device Exemption (IDE) pathway.
- **Why 4 — Why can a single screening error in DNA synthesis, protein folding, or acoustic pressure ruin an entire preclinical program?** Ambiguous nucleotide codes can evade biosecurity screening before DNA synthesis, destabilizing amino acid mutations cause gas-vesicle proteins to misfold and lose acoustic contrast, and excessive ultrasound pressure collapses the gas vesicles irreversibly instead of modulating them.
- **Why 5 — Why does BioMerge Lab ship batch-release and biosecurity record software before building the living patch?** Tissue-repair labs and biopharma teams already need deterministic software that holds every living cell batch in the lab until gene sequence screening, protein stability checks, clean-room documentation, and independent second-person sign-off are all sealed in an immutable audit trail.

## 2. Exact physical and regulatory limits verified by BioMerge Lab

Requests to `POST /api/physics/evaluate` validate every parameter strictly (rejecting non-finite numbers, booleans, and empty strings with HTTP `400`) and run `evaluate_biohybrid_construct`. Default parameters are `dna_sequence = "ATGGCTAGCAAAGGTGAAGAACTGTTCACC"`, `mutation_ddg_kcal_mol = -0.6`, `target_ultrasound_pressure_kpa = 320.0`, and `gv_collapse_threshold_kpa = 550.0`.

- **Canonical DNA biosecurity screen:** Only canonical bases (`A`, `C`, `G`, `T`) are accepted. Any ambiguous IUPAC degeneracy code (`R, Y, S, W, K, M, B, D, H, V, N`) or non-nucleotide character fails closed before synthesis screening.
- **GC-content synthesis stability window:** Guanine-cytosine percentage must fall between `30.0%` and `75.0%`. Sequences outside this band are blocked because extreme GC ratios cause DNA synthesis errors and unstable secondary structures.
- **Protein folding stability (`ddG`) ceiling:** Predicted folding free-energy change must be `<= 2.0 kcal/mol` (input domain `-100.0` to `100.0 kcal/mol`). Values above `2.0 kcal/mol` flag a destabilizing mutation that risks protein misfolding.
- **Gas-vesicle acoustic operating margin:** `target_ultrasound_pressure_kpa` (domain `0.0` to `100,000.0 kPa`) must remain strictly below `gv_collapse_threshold_kpa` (domain `> 0.0` to `100,000.0 kPa`). Driving at or above the collapse threshold (`320.0 kPa` vs `550.0 kPa` default) fails closed.
- **Regulatory and audit controls:** Failed evaluations trigger the `bci-physics-fail-closed` policy gate, enqueue a high-severity item in `HitlQueue` for human review, and write a SHA-256 entry to `AuditLedger`. Design History File readiness tracks `FDA 21 CFR 812` (IDE), `ISO 10993-1` (biocompatibility), and `IEC 62304 Class C` software lifecycle artifacts.

## 3. Where current research stands and what still blocks clinical adoption

Academic groups have demonstrated acoustic reporter genes and ultrasound-responsive gas vesicles in rodents, and early biohybrid neural grafts have survived in small animal studies. However, no living sonogenetic neural patch has been tested in humans. Major unresolved clinical barriers include long-term immune rejection or infection from engineered cells, proving whether a living graft truly scars less than thin-film electrodes in large animals, verifying whether ultrasound can read faint acoustic signals cleanly through thick human skull bone, and establishing GMP clean-room manufacturing consistency for living cell batches.

## Plain Definitions for Every Term Used in This Writeup

- **Acoustic reporter gene:** A DNA instruction set that tells a living cell to build tiny protein gas structures visible or responsive to ultrasound.
- **Biohybrid neural interface:** A brain interface built by combining living engineered cells with synthetic scaffolds or external electronic sensors.
- **CBER and CDRH:** Two centers inside the US FDA; CBER regulates biological products such as cell and gene therapies, while CDRH regulates medical devices.
- **Combination Product:** A medical therapy that combines a drug or biological product with a medical device, requiring coordinated FDA review.
- **ddG (change in Gibbs free energy):** A thermodynamic measurement in kilocalories per mole (`kcal/mol`) showing whether a genetic mutation makes a protein more stable (negative or low) or less stable (high positive).
- **Gas vesicle (GV):** A hollow, gas-filled protein shell naturally produced by some microbes that vibrates or collapses at specific ultrasound pressures.
- **GC content:** The percentage of guanine (`G`) and cytosine (`C`) bases in a DNA strand, which affects how strongly the DNA binds and how reliably it can be manufactured.
- **Gliosis:** The brain's immune scarring response, in which support cells wrap around a foreign object and insulate it from nearby neurons.
- **GMP (Good Manufacturing Practice):** Strict federal quality and cleanliness rules for making medical products intended for human use.
- **IUPAC degeneracy codes:** Single-letter symbols such as `R`, `Y`, or `N` that stand for multiple possible DNA bases at once and can hide hazardous sequences from screening software.
- **Sonogenetics:** Using focused ultrasound waves to control or read genetically modified cells non-invasively.
- **FDA:** U.S. Food and Drug Administration — the government agency that reviews safety and patient evidence before a medical device can be sold in the United States.
- **IDE:** Investigational Device Exemption — formal FDA permission required before a new high-risk medical device can be tested in people.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or check result; changing even one digit produces a completely different fingerprint.
