# NeuroForge OS — Standalone Production Neurotech SaaS Portfolio (`products/`)

Twenty zero-PyPI-dependency, multi-tenant, Stripe-ready neurotech SaaS products plus the **NeuroForge Holdings 20-Startup Fleet Hub (`8300`)**, all built on `products/_shared_saas.py` (HS256 JWT auth, RBAC, tenant-isolated SQLite WAL, usage metering, HMAC-SHA256 Stripe webhook verification, hardened security headers, non-root `Dockerfile`, and one-click `render.yaml`).

| # | Product | Port | Primary API | Pricing Tiers | Core Market |
| :-: | :--- | :-: | :--- | :--- | :--- |
| Hub | **NeuroForge Holdings Fleet Hub** | `8300` | `GET /api/fleet/catalog` · `POST /api/fleet/simulate-arr` | `$7,999` / `$24,999` mo | 20-Startup Holding-Co Command Center & ARR Simulator |
| 1 | **NeuroReg Copilot** | `8301` | `POST /api/audit/bundle` | `$499` / `$1,999` mo | US medical cybersecurity law Cyber automatic government rejection, ISO 10993 & eSTAR RegOps |
| 2 | **SignalQC Cloud** | `8302` | `POST /api/qc/analyze` | `$399` / `$1,499` mo | Clinical EEG/EDF QC, BIDS/NWB Drift & CNS Pharma CDx |
| 3 | **NeuroVAC & Diligence Desk** | `8303` | `POST /api/diligence/evaluate` | `$599` / `$2,499` mo | Medtech VC FIH Risk, Hospital fixed Medicare surgery payment/extra Medicare hospital payment ROI & Runway |
| 4 | **VenoLink Clinical Suite** | `8304` | `POST /api/venolink/verify` | `$999` / `$3,999` mo | Flagship Blood-vein Stent-16 Portal & Pre-human safety trial Kit |
| 5 | **NeuroTrial Ops** | `8305` | `POST /api/trial/orchestrate` | `$799` / `$2,999` mo | Multi-Center Enrollment, CT.gov PRS & FDA 522 RWE |
| 6 | **NeuroSafety Bench** | `8306` | `POST /api/safety/verify` | `$699` / `$2,499` mo | MRI RF Heating, 10-Yr Lead Fatigue & Wireless Thermal |
| 7 | **NeuroDecoder Cloud** | `8307` | `POST /api/decoder/benchmark` (+ `/history`, `/export-card`) | `$899` / `$3,499` mo | Real-Time Decoder, Continual pre-approved software update rules, Speech WER & NFM Zero-Shot |
| 8 | **NeuroFab Yield & Supply Ops** | `8308` | `POST /api/fab/release` | `$999` / `$3,499` mo | Cleanroom Wafer Yield, Neuromorphic ASIC & BOM Resilience |
| 9 | **NeuroReimburse & Payer OS** | `8309` | `POST /api/reimburse/model` | `$799` / `$2,999` mo | CMS existing hospital billing code/extra Medicare hospital payment/TCET Coding & Global 4-Region Access |
| 10 | **NeuroEthics & Neurorights Shield** | `8310` | `POST /api/ethics/audit` | `$599` / `$2,199` mo | EU AI Act Annex III, Neurorights Privacy & Explant Escrow |
| 11 | **NeuroSurgical Robotics & Cadaver Sim** | `8311` | `POST /api/surgical/rehearse` | `$1,199` / `$3,999` mo | Stereotactic Insertion, Vessel Avoidance & Pre-human safety trial Cadaver Sim |
| 12 | **NeuroStim Closed-Loop Therapy OS** | `8312` | `POST /api/stim/audit` | `$899` / `$3,299` mo | Adaptive Psychiatric DBS, Chronic Pain & Pediatric RNS |
| 13 | **NeuroVision & Sensory Restoration** | `8313` | `POST /api/sensory/verify` | `$899` / `$2,999` mo | V1 Cortical Vision, S1 Tactile ICMS & Auditory/Tinnitus BCI |
| 14 | **NeuroRehab & Mobility OS** | `8314` | `POST /api/rehab/evaluate` | `$799` / `$2,799` mo | Stroke BCI-FES, Brain-Spine EES Gait & Wheelchair Safety |
| 15 | **NeuroSonic & Non-Invasive Frontier** | `8315` | `POST /api/noninvasive/verify` | `$799` / `$2,699` mo | Phased-Array focused sound waves through skull bone, Quantum OPM MEG & SWS Memory |
| 16 | **NeuroWear sEMG, Optrode & Wetware** | `8316` | `POST /api/frontier/verify` | `$699` / `$2,499` mo | Wrist sEMG Wearables, SiN Optrode Photonics & Organoid MEA |
| 17 | **NeuroBio Autonomic OS** | `8317` | `POST /api/autonomic/verify` | `$799` / `$2,899` mo | Bioelectronic Medicine, VNS Cuff & IEC 60601 EMC |
| 18 | **NeuroICU & Home Care Desk** | `8318` | `POST /api/care/audit` | `$699` / `$2,599` mo | Rapid Bedside ICU EEG, Cognitive Load & Home Tele-BCI |
| 19 | **NeuroForensics & Post-Market CAPA** | `8319` | `POST /api/forensics/audit` | `$799` / `$2,899` mo | Explant SEM/EIS Forensics & FDA Part 7 Recall CAPA |
| 20 | **NeuroOS Universal Interop Hub** | `8320` | `POST /api/interop/certify` | `$599` / `$2,299` mo | IEEE P2731 Metadata, OS HID Bridge & Zero-Trust Sandbox |
| 21 | **NeuroDrug BBB & CNS Delivery OS** | `8321` | `POST /api/bbb/verify` | `$1,099` / `$3,799` mo | Focused Ultrasound BBB Opening & CNS Pharma CDx |
| 22 | **NeuroSleep, Apnea & REM Cloud** | `8322` | `POST /api/sleep/verify` | `$699` / `$2,499` mo | Hypoglossal Apnea Neurostim & REM Sleep BCI |
| 23 | **NeuroSterile & Battery Verification** | `8323` | `POST /api/sterile/verify` | `$899` / `$2,999` mo | ISO 11135 Sterilization, ASTM F1980 & 10-Yr Battery |
| 24 | **NeuroChem FSCV & Opto-Gene Safety** | `8324` | `POST /api/neurochem/verify` | `$999` / `$3,499` mo | Chronic FSCV Dopamine & AAV Opto/Sonogenetic Safety |
| 25 | **NeuroTMS & SAINT Clinic OS** | `8325` | `POST /api/tms/verify` | `$799` / `$2,799` mo | Accelerated fMRI-TMS & Home tDCS Clinic QA |
| 26 | **NeuroXR Spatial AAC & VR Rehab** | `8326` | `POST /api/xr/verify` | `$699` / `$2,399` mo | IEEE 1789 AR-BCI, DMEPOS AAC & VR/FES Clinic Fleet |
| 27 | **NeuroECAP Spinal & Sacral OS** | `8327` | `POST /api/ecap/verify` | `$899` / `$3,199` mo | Closed-Loop ECAP SCS & Sacral S3 Neuromodulation |
| 28 | **NeuroMicro Microrobots & DBS OS** | `8328` | `POST /api/micro/verify` | `$1,199` / `$3,999` mo | CNS Magnetic Microrobots & Directional DBS Steering |
| 29 | **NeuroScale certified lab safety & Co-Design Studio** | `8329` | `POST /api/scale/codesign` | `$899` / `$2,999` mo | Large-Animal-to-Human Scaling & 5-Domain Co-Design |
| 30 | **NeuroExit, Patent & EU MDR Desk** | `8330` | `POST /api/exit/audit` | `$999` / `$3,499` mo | USPTO Provisional Claims, EU MDR GSPR & M&A Readiness |
| 31 | **NeuroBaro & Cardio-Autonomic OS** | `8331` | `POST /api/baro/verify` | `$899` / `$3,199` mo | Carotid Baroreflex & Vagus Cardio-Autonomic Pacing |
| 32 | **NeuroCochlear & Cranial REN** | `8332` | `POST /api/cochlear/verify` | `$799` / `$2,799` mo | Cochlear Insertion Force & Cranial eTNS/REN |
| 33 | **NeuroSeizure & Paired Plasticity** | `8333` | `POST /api/seizure/verify` | `$899` / `$3,199` mo | Responsive Seizure RNS & Paired-VNS Plasticity |
| 34 | **NeuroWellness Claims & sEMG** | `8334` | `POST /api/wellness/audit` | `$499` / `$1,799` mo | FDA General Wellness Boundary & Consumer sEMG Scale |
| 35 | **NeuroHD-tDCS FEM & OR Cloud** | `8335` | `POST /api/hdtcs/verify` | `$799` / `$2,699` mo | HD-tCS E-Field Targeting & OR Human Factors |
| 36 | **NeuroTwin Digital Twin & Arena** | `8336` | `POST /api/twin/simulate` | `$799` / `$2,799` mo | Longitudinal Virtual-Patient Cohort & Modality Arena |
| 37 | **NeuroSpike Sorting & Edge AI** | `8337` | `POST /api/edge/compile` | `$899` / `$2,999` mo | HD-Probe Spike Sorting & 22nm FDSOI NFM Compiler |
| 38 | **NeuroRedTeam Security Desk** | `8338` | `POST /api/redteam/run` | `$999` / `$3,499` mo | 8-Attack Adversarial BCI Gauntlet & US medical cybersecurity law Threat Desk |
| 39 | **NeuroFederate Privacy & Equity** | `8339` | `POST /api/federate/run` | `$799` / `$2,899` mo | Zero-Raw-Data DP-FedAvg & FDA DEPICT Equity Cloud |
| 40 | **NeuroBoardroom Pitch & Runway** | `8340` | `POST /api/boardroom/memo` | `$699` / `$2,499` mo | Series A/B Runway, Non-Dilutive Grants & IC Memos |

## Quick Launch

Run the Holding-Company Fleet Hub or any single startup locally:
```powershell
python products/fleet-hub/server.py
```

Or launch all 20 standalone SaaS startups + Fleet Hub together with Docker Compose:
```powershell
docker compose -f products/docker-compose.products.yml up --build
```

Verify all 21 standalone services end-to-end:
```powershell
python tests/test_standalone_products.py
```

> **Truth-in-Evidence Charter**: All regulatory, clinical, physics, signal-QC, and financial outputs are deterministic *in-silico* engineering and operational models—not FDA clearance or clinical efficacy claims. Connect live `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, and `JWT_SECRET` environment variables before accepting real payments.
