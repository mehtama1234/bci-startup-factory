"""BCI Patent Landscape, Freedom-to-Operate (FTO) & White-Space Analyzer (zero dependencies).

Maps BCI modalities against crowded 2026 patent clusters (flexible threads, stent-electrodes,
thin-film ECoG, tFUS phased arrays, gas-vesicle sonogenetics, subretinal PV, TD-fNIRS SPAD/TDC)
and produces design-around white-space vectors and provisional claim outlines.
"""
from __future__ import annotations

from typing import Any, Dict

MODALITY_IP_LANDSCAPE: Dict[str, Dict[str, Any]] = {
    "intracortical": {
        "crowded_clusters": [
            "Robotic needle-driven polymer thread insertion (Neuralink family)",
            "High-density rigid microwire bundles & hermetic titanium feedthroughs (Paradromics / Blackrock)",
        ],
        "fto_risk_level": "high (requires careful mechanical & surgical design-around)",
        "whitespace_vectors": [
            "PCCP-governed cross-day neural drift abstention & cryptographic clinical audit trails",
            "Ultra-low-power on-chip spike-compression ASIC co-designed with Pennes bioheat throttling",
        ],
        "provisional_claim_focus": "Method and apparatus for fail-closed adaptive neural decoding with bounded PCCP recalibration and hardware-enforced Shannon charge limits.",
    },
    "ecog": {
        "crowded_clusters": [
            "Slit-insertion thin-film polyimide subdural arrays (Precision Neuroscience)",
            "Endovascular stent-mounted cortical electrodes (Synchron)",
        ],
        "fto_risk_level": "moderate-high",
        "whitespace_vectors": [
            "Self-calibrating high-gamma cortical column Nyquist mapping with intraoperative-to-chronic transfer",
            "Conformable bioresorbable carrier substrates with real-time impedance drift self-diagnostics",
        ],
        "provisional_claim_focus": "System for montage-invariant high-gamma ECoG decoding using criss-cross spatial-temporal transformers with real-time cortical conformability telemetry.",
    },
    "tfus": {
        "crowded_clusters": [
            "Multi-element transcranial phased-array skull aberration correction (Insightec / Nudge)",
            "MRI-guided high-intensity thermal ablation (HIFU)",
        ],
        "fto_risk_level": "moderate",
        "whitespace_vectors": [
            "Closed-loop EEG/fNIRS-triggered low-intensity pulsed ultrasound (LIFU) with real-time MI/TI hard-block",
            "CT-free optical/acoustic hybrid skull thickness estimation for wearable outpatient tFUS",
        ],
        "provisional_claim_focus": "Closed-loop non-invasive transcranial ultrasound neuromodulation controller enforcing real-time cranial thermal index and mechanical index safety interlocks.",
    },
    "biohybrid": {
        "crowded_clusters": [
            "Gas vesicle acoustic reporter genes & ultrasound imaging (Caltech / Shapiro / Merge Labs)",
            "Living neuron-on-silicon graft arrays (Science Corp Biohybrid)",
        ],
        "fto_risk_level": "high (emerging foundational IP — licensing or novel actuator engineering advised)",
        "whitespace_vectors": [
            "Automated pre-synthesis IUPAC biosecurity + protein stability (ddG) + acoustic-threshold co-optimization",
            "Multi-frequency orthogonal gas-vesicle multiplexing for bidirectional cell-type read/write",
        ],
        "provisional_claim_focus": "Computational and wet-lab pipeline for screening and optimizing acoustic-responsive protein constructs with fail-closed biosecurity and collapse-pressure margins.",
    },
    "td-fnirs": {
        "crowded_clusters": [
            "Time-domain picosecond laser + SPAD/TDC wearable headgear (Kernel Flow)",
            "Non-invasive optical intracranial pressure & cerebral blood flow sensing (CoMind)",
        ],
        "fto_risk_level": "moderate",
        "whitespace_vectors": [
            "Trait/State disentangled multimodal TD-fNIRS + EEG foundation models (ICC > 0.99)",
            "Automated bedside cardiac-SNR coupling QC with zero-leakage longitudinal biomarker calibration",
        ],
        "provisional_claim_focus": "Bedside optical neuromonitoring method combining time-domain photon moment inversion with cardiac-SNR gating and disentangled longitudinal state decoding.",
    },
    "retinal": {
        "crowded_clusters": [
            "Wireless NIR-powered subretinal photovoltaic pixel arrays (Pixium / Science PRIMA)",
            "Epiretinal electrode prostheses (Second Sight / Argus)",
        ],
        "fto_risk_level": "high",
        "whitespace_vectors": [
            "Adaptive perceptual phosphene mapping via closed-loop eye-tracking + neural foundation models",
            "Automated ocular MPE + charge-balanced biphasic retinal stimulation verifier for clinical trials",
        ],
        "provisional_claim_focus": "Closed-loop sensory prosthesis controller enforcing ANSI ocular irradiance limits and adaptive phosphene encoding with tamper-evident clinical trial provenance.",
    },
    "cmos_afe": {
        "crowded_clusters": [
            "Chopper-stabilized neural amplifiers & multiplexed SAR ADCs",
        ],
        "fto_risk_level": "low-moderate (rich circuit topology design-around space)",
        "whitespace_vectors": [
            "Bioheat-aware dynamic channel bias scaling keeping cortical delta_T < 2.0 C across PVT corners",
            "On-die impedance & rail-saturation self-test integrated with IEC 62304 traceability",
        ],
        "provisional_claim_focus": "Implantable multi-channel neural front-end integrated circuit with closed-loop thermal power throttling coupled to real-time Pennes bioheat estimation.",
    },
}


def analyze_bci_ip_fto(device_name: str, modality: str, custom_moat: str = "") -> Dict[str, Any]:
    """Produce a structured FTO landscape summary, white-space vectors, and provisional claim focus."""
    mod = modality.strip().lower()
    info = MODALITY_IP_LANDSCAPE.get(mod, MODALITY_IP_LANDSCAPE["intracortical"])
    return {
        "device_name": device_name,
        "modality": mod,
        "disclaimer": "Engineering IP landscape & white-space research draft — not legal advice or a formal patent attorney FTO opinion.",
        "fto_risk_level": info["fto_risk_level"],
        "crowded_patent_clusters": info["crowded_clusters"],
        "design_around_whitespace": info["whitespace_vectors"],
        "provisional_claim_focus": info["provisional_claim_focus"],
        "custom_moat_evaluated": custom_moat or "Standard modality differentiation",
    }
