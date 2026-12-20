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

# NeuroForge timed light brain-oxygen sensing ICC(2,1) Reliability (OKF Institutional Policy)

Pins NeuroForge OS timed light brain-oxygen sensing DTOF optical physics QC and ICC(2,1) reliability thresholds so investor deal-room claims cannot drift from NeuroFlow-FM evaluation code.
