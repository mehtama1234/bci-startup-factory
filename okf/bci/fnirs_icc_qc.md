---
id: concept.bci_fnirs_icc_reliability
title: NeuroForge timed light brain-oxygen sensing ICC(2,1) Reliability
domain: bci
owner: neuroforge-lead@bci.local
ossie_model: ossie/bci_fnirs_qc.yaml
ossie_metric: mean_icc_reliability
attestation_sha256: d54479d585e5fabd99172d7c9edcab856c2f5ba6b9f259c63dcf3e97dde200e4
allowed_roles:
  - bci_scientist
  - venture_partner
  - executive
forbidden_fields:
  - subject_raw_eeg_id
  - patient_name
max_staleness_hours: 24
epistemic_class: simulated
execution_boundary: read_only
action_boundary: read_only
---

# NeuroForge Timed-Light Brain-Oxygen Sensing ICC(2,1) Reliability Policy

This institutional knowledge card binds investor deal-room claims about timed-light brain-oxygen headsets to the exact SQL metric `mean_icc_reliability` in `ossie/bci_fnirs_qc.yaml`. It prevents pitch decks and summary memos from drifting away from the underlying optical quality-control evaluation code.

## Optical safety and repeatability limits bound every headset claim

- **Metric definition:** `ROUND(AVG(fact_fnirs_sessions.icc_2_1), 4)` computed across `fact_fnirs_sessions` rows grouped by `headset_rev` and row-level security key `org_id`.
- **Mandatory quality filter:** Only sessions passing the `snirf_qc_pass = 1` check enter the average; noisy or decoupled optical channels are excluded before reliability is calculated.
- **Laser skin exposure limit:** Timed-light emitters must stay at or below the ANSI Z136.1 skin Maximum Permissible Exposure of `200 mW/cm^2` so scalp tissue does not overheat.
- **Repeatability bar:** `ICC(2,1)` measures whether repeated trials on the same headset and person produce consistent brain-oxygen waveforms rather than random sensor drift.

## Access boundaries, forbidden fields, and 24-hour freshness rules

- **Permitted roles:** Only `bci_scientist`, `venture_partner`, and `executive` roles may query this metric under `read_only` execution and action boundaries.
- **Blocked identifiers:** `subject_raw_eeg_id` and `patient_name` are forbidden in every query output to prevent re-identification of study volunteers.
- **Freshness and evidence class:** Cached metric values expire after `24` hours (`updated_at`), and every current reading is tagged `epistemic_class: simulated` until measured human bench data replaces it.
- **Attestation pin:** Downstream readers verify the card hash `d54479d585e5fabd99172d7c9edcab856c2f5ba6b9f259c63dcf3e97dde200e4` before citing the metric.

## Plain definitions for every optical and policy term in this card

- **TD-fNIRS (Time-Domain Functional Near-Infrared Spectroscopy):** A wearable headset method that sends picosecond infrared light pulses into the scalp and times returning photons to measure blood-oxygen changes in the outer brain.
- **DTOF (Distribution of Time of Flight):** The histogram of how many picoseconds each detected light photon took to travel through tissue and return to the detector.
- **SNIRF (Shared Near Infrared Spectroscopy Format):** The open file format used to store optical brain recordings and channel quality flags.
- **ICC(2,1) (Intraclass Correlation Coefficient):** A statistical score from `0` to `1` measuring how closely repeated measurements on the same subject agree across sessions.
- **ANSI Z136.1 MPE:** The national laser safety standard capping infrared light power per square centimeter of skin.
- **RLS (Row-Level Security):** A database rule restricting each organization (`org_id`) to see only its own session records.
