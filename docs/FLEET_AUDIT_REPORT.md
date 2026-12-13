# NeuroForge OS — Automated End-to-End BCI Fleet Audit Report

> Generated automatically by `scripts/run_full_fleet_audit.py` on `2026-12-13T05:39:46.957828+00:00`.
> **Truth-in-Evidence Notice:** All metrics below are deterministic *in-silico* verifications executed against the live codebase — not physical lab data or FDA clearances.

| Startup | Modality | Physics Gate | Wolpaw ITR | ICC(2,1) | DHF % | FDA 524B | Gross Margin | FIH Saved | EFS Pivotal Go | Signed Data Room |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BioMerge Lab** | `biohybrid` | PASS | 73.04 b/m | 0.9781 | 21.4% | READY | 84.6% | 12 mos | GO | `14/14` verified |
| **CortexFilm Studio** | `ecog` | PASS | 154.75 b/m | 0.9785 | 35.7% | READY | 84.1% | 9 mos | GO | `14/14` verified |
| **IDE-Pilot QMS** | `cmos_afe` | PASS | 459.65 b/m | 0.9804 | 72.2% | READY | 89.8% | 6 mos | GO | `14/14` verified |
| **NeuroASIC Forge** | `cmos_afe` | PASS | 459.65 b/m | 0.9804 | 33.3% | READY | 89.8% | 6 mos | GO | `14/14` verified |
| **NeuroShield RNS** | `closed_loop_rns` | PASS | 459.65 b/m | 0.9804 | 0.0% | READY | 81.4% | 11 mos | GO | `14/14` verified |
| **OptiNeuro ICU** | `td-fnirs` | PASS | 20.47 b/m | 0.9898 | 55.6% | READY | 78.3% | 7 mos | GO | `14/14` verified |
| **PulseDot Neuro** | `wireless_me` | PASS | 459.65 b/m | 0.9804 | 0.0% | READY | 81.4% | 11 mos | GO | `14/14` verified |
| **RetinaPulse Clinical** | `retinal` | PASS | 90.63 b/m | 0.9897 | 27.8% | READY | 83.1% | 10 mos | GO | `14/14` verified |
| **SonoFocus OS** | `tfus` | PASS | 30.73 b/m | 0.9873 | 40.0% | READY | 71.5% | 8 mos | GO | `14/14` verified |
| **SpikeLink OS** | `intracortical` | PASS | 459.65 b/m | 0.9804 | 27.8% | READY | 81.4% | 11 mos | GO | `14/14` verified |
| **VagusPulse Bio** | `bioelectronic_vns` | PASS | 459.65 b/m | 0.9804 | 0.0% | READY | 81.4% | 11 mos | GO | `14/14` verified |
| **VenoLink Stent-16** | `endovascular` | PASS | 459.65 b/m | 0.9804 | 0.0% | READY | 81.4% | 11 mos | GO | `14/14` verified |

> **Reading notes (corrected):** Wolpaw ITR is computed from typed-in baseline parameters in `packages/bci_benchmarks/metrics.py`, not from recordings. Modalities without their own baseline (`cmos_afe`, `endovascular`) fall back to the intracortical one, so four rows share 459.65 b/m. Gross margin and FIH months saved are typed-in model inputs, not measured. VenoLink Stent-16 shows 0.0% DHF because the readiness report has no standards checklist for it yet (0 of 0 required), even though its manifest lists four completed artifacts; read it as not yet assessed, not as 0% done. "Verified" in the last column means the 14 data-room files passed hash/signature checks, which proves file integrity only.
