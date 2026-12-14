"""Canonical 31-Service Catalog for NeuroForge Holdings (Fleet Hub 8300 + 30 Standalone SaaS Startups 8301-8330)."""
from __future__ import annotations

from typing import Any, Dict, List

FLEET_SERVICES: List[Dict[str, Any]] = [
    {"id": 0, "slug": "fleet-hub", "name": "NeuroForge Holdings Fleet Hub", "port": 8300, "category": "Holdings Control Plane", "pro_usd": 7999, "ent_usd": 24999, "endpoint": "POST /api/fleet/simulate-arr"},
    {"id": 1, "slug": "neuroreg-copilot", "name": "NeuroReg Copilot", "port": 8301, "category": "Regulatory", "pro_usd": 499, "ent_usd": 1999, "endpoint": "POST /api/audit/bundle"},
    {"id": 2, "slug": "signalqc-cloud", "name": "SignalQC Cloud", "port": 8302, "category": "Signals & Data", "pro_usd": 399, "ent_usd": 1499, "endpoint": "POST /api/qc/analyze"},
    {"id": 3, "slug": "neurovac-diligence", "name": "NeuroVAC & Diligence Desk", "port": 8303, "category": "Finance & Market", "pro_usd": 599, "ent_usd": 2499, "endpoint": "POST /api/diligence/evaluate"},
    {"id": 4, "slug": "venolink-clinical-suite", "name": "VenoLink Clinical Suite", "port": 8304, "category": "Clinical Devices", "pro_usd": 999, "ent_usd": 3999, "endpoint": "POST /api/venolink/verify"},
    {"id": 5, "slug": "neurotrial-ops", "name": "NeuroTrial Ops", "port": 8305, "category": "Clinical Ops", "pro_usd": 799, "ent_usd": 2999, "endpoint": "POST /api/trial/orchestrate"},
    {"id": 6, "slug": "neurosafety-bench", "name": "NeuroSafety Bench", "port": 8306, "category": "Hardware Safety", "pro_usd": 699, "ent_usd": 2499, "endpoint": "POST /api/safety/verify"},
    {"id": 7, "slug": "neurodecoder-cloud", "name": "NeuroDecoder Cloud", "port": 8307, "category": "Neural AI", "pro_usd": 899, "ent_usd": 3499, "endpoint": "POST /api/decoder/benchmark"},
    {"id": 8, "slug": "neurofab-yield", "name": "NeuroFab Yield & Supply Ops", "port": 8308, "category": "Manufacturing", "pro_usd": 999, "ent_usd": 3499, "endpoint": "POST /api/fab/release"},
    {"id": 9, "slug": "neuroreimburse-pro", "name": "NeuroReimburse & Payer OS", "port": 8309, "category": "Finance & Market", "pro_usd": 799, "ent_usd": 2999, "endpoint": "POST /api/reimburse/model"},
    {"id": 10, "slug": "neuroethics-shield", "name": "NeuroEthics & Neurorights Shield", "port": 8310, "category": "Regulatory", "pro_usd": 599, "ent_usd": 2199, "endpoint": "POST /api/ethics/audit"},
    {"id": 11, "slug": "neurosurgical-sim", "name": "NeuroSurgical Robotics & Cadaver Sim", "port": 8311, "category": "Clinical Devices", "pro_usd": 1199, "ent_usd": 3999, "endpoint": "POST /api/surgical/rehearse"},
    {"id": 12, "slug": "neurostim-closedloop", "name": "NeuroStim Closed-Loop Therapy OS", "port": 8312, "category": "Clinical Devices", "pro_usd": 899, "ent_usd": 3299, "endpoint": "POST /api/stim/audit"},
    {"id": 13, "slug": "neurovision-sensory", "name": "NeuroVision & Sensory Restoration", "port": 8313, "category": "Clinical Devices", "pro_usd": 899, "ent_usd": 2999, "endpoint": "POST /api/sensory/verify"},
    {"id": 14, "slug": "neurorehab-mobility", "name": "NeuroRehab & Mobility OS", "port": 8314, "category": "Clinical Ops", "pro_usd": 799, "ent_usd": 2799, "endpoint": "POST /api/rehab/evaluate"},
    {"id": 15, "slug": "neurosonic-noninvasive", "name": "NeuroSonic & Non-Invasive Frontier", "port": 8315, "category": "Frontier Hardware", "pro_usd": 799, "ent_usd": 2699, "endpoint": "POST /api/noninvasive/verify"},
    {"id": 16, "slug": "neurowear-wetware", "name": "NeuroWear sEMG, Optrode & Wetware", "port": 8316, "category": "Frontier Hardware", "pro_usd": 699, "ent_usd": 2499, "endpoint": "POST /api/frontier/verify"},
    {"id": 17, "slug": "neurobio-autonomic", "name": "NeuroBio Autonomic OS", "port": 8317, "category": "Clinical Devices", "pro_usd": 799, "ent_usd": 2899, "endpoint": "POST /api/autonomic/verify"},
    {"id": 18, "slug": "neuroicu-critical", "name": "NeuroICU & Home Care Desk", "port": 8318, "category": "Clinical Ops", "pro_usd": 699, "ent_usd": 2599, "endpoint": "POST /api/care/audit"},
    {"id": 19, "slug": "neuroforensics-capa", "name": "NeuroForensics & Post-Market CAPA", "port": 8319, "category": "Regulatory", "pro_usd": 799, "ent_usd": 2899, "endpoint": "POST /api/forensics/audit"},
    {"id": 20, "slug": "neuroos-interop", "name": "NeuroOS Universal Interop Hub", "port": 8320, "category": "Neural AI", "pro_usd": 599, "ent_usd": 2299, "endpoint": "POST /api/interop/certify"},
    {"id": 21, "slug": "neurodrug-bbb", "name": "NeuroDrug BBB & CNS Delivery OS", "port": 8321, "category": "Pharma & Bio", "pro_usd": 1099, "ent_usd": 3799, "endpoint": "POST /api/bbb/verify"},
    {"id": 22, "slug": "neurosleep-dream", "name": "NeuroSleep, Apnea & REM Cloud", "port": 8322, "category": "Clinical Devices", "pro_usd": 699, "ent_usd": 2499, "endpoint": "POST /api/sleep/verify"},
    {"id": 23, "slug": "neurosterile-hil", "name": "NeuroSterile & Battery Verification Bench", "port": 8323, "category": "Hardware Safety", "pro_usd": 899, "ent_usd": 2999, "endpoint": "POST /api/sterile/verify"},
    {"id": 24, "slug": "neurochem-ecap", "name": "NeuroChem FSCV & Opto-Gene Safety OS", "port": 8324, "category": "Pharma & Bio", "pro_usd": 999, "ent_usd": 3499, "endpoint": "POST /api/neurochem/verify"},
    {"id": 25, "slug": "neurotms-clinic", "name": "NeuroTMS & SAINT Clinic OS", "port": 8325, "category": "Clinical Ops", "pro_usd": 799, "ent_usd": 2799, "endpoint": "POST /api/tms/verify"},
    {"id": 26, "slug": "neuroxr-rehab", "name": "NeuroXR Spatial AAC & VR Rehab Cloud", "port": 8326, "category": "Frontier Hardware", "pro_usd": 699, "ent_usd": 2399, "endpoint": "POST /api/xr/verify"},
    {"id": 27, "slug": "neuroecap-spine", "name": "NeuroECAP Spinal & Sacral Autonomic OS", "port": 8327, "category": "Clinical Devices", "pro_usd": 899, "ent_usd": 3199, "endpoint": "POST /api/ecap/verify"},
    {"id": 28, "slug": "neuromicro-robot", "name": "NeuroMicro CNS Microrobotics & Directional DBS OS", "port": 8328, "category": "Clinical Devices", "pro_usd": 1199, "ent_usd": 3999, "endpoint": "POST /api/micro/verify"},
    {"id": 29, "slug": "neuroscale-bench", "name": "NeuroScale Animal-to-Human & Co-Design Studio", "port": 8329, "category": "Hardware Safety", "pro_usd": 899, "ent_usd": 2999, "endpoint": "POST /api/scale/codesign"},
    {"id": 30, "slug": "neuroexit-ip", "name": "NeuroExit, Patent Pack & EU MDR Desk", "port": 8330, "category": "Finance & Market", "pro_usd": 999, "ent_usd": 3499, "endpoint": "POST /api/exit/audit"},
]
