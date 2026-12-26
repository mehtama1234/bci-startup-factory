# Hospital, Medtech & Investor Pilot Kit — Try Four Safety and Billing Checks in 60 Seconds

> **Summary:** Any hospital committee, medtech engineering team, or healthcare investor can test NeuroForge's four Cluster-8 safety and billing verifiers on a laptop in under one minute—with zero cloud signup—or create a private organization workspace with hashed API keys and downloadable CSV diligence sheets.

## 1. Run any of the four safety and hospital-billing checks locally on your laptop in sixty seconds

Every verifier runs offline with standard Python 3.10+ and zero external packages:

```bash
# List all four Cluster-8 verifiers
python -m neuroforge_sdk.cli list

# 1. Check whether a 5-year-old brain lead stays cool inside a hospital MRI
python -m neuroforge_sdk.cli check aged-lead-mri-guard

# 2. Check whether a brain-AI update stays inside locked FDA safety limits
python -m neuroforge_sdk.cli check pccp-drift-verifier

# 3. Check hospital procedure margin and CPT billing-code bridge coverage
python -m neuroforge_sdk.cli check cpt-bridge-simulator

# 4. Check whether an implant trial has funded orphan-patient escrow protection
python -m neuroforge_sdk.cli check orphan-escrow-vault
```

Pass `--json path/to/your_case.json` to test your own device specs, MRI measurements, or hospital reimbursement numbers.

## 2. Create a private team workspace, issue an API key, and export a clean diligence spreadsheet

When a hospital value-analysis committee, venture fund, or device maker is ready to share saved runs privately across teammates:

1. Open `docs/BCI_WORKSPACE_PORTAL.html` (or `/docs/BCI_WORKSPACE_PORTAL.html` on your hosted gateway).
2. Click **One-Click Demo Workspace** or register your own organization with email and password.
3. Click **Issue New API Key** to generate a SHA-256 hashed `nf_live_...` key for automated CI or laptop checks.
4. Query your organization's 30-day usage meter from the terminal:
   ```bash
   python -m neuroforge_sdk.cli usage --url http://127.0.0.1:8200 --api-key nf_live_YOUR_KEY
   ```
5. Click **Download Diligence CSV** to export every organization-scoped safety verdict and hospital margin model directly into Excel or Google Sheets.

## 3. Security, privacy, and honest scope checklist for hospital and investor procurement teams

- **Strict organization isolation:** Private saved runs, API keys, usage counts, and audit logs are isolated by organization name; a user in Organization A receives HTTP `403` when requesting a private run from Organization B.
- **No raw secrets stored on disk:** Passwords use salted PBKDF2-HMAC-SHA256 hashing and API keys store only one-way SHA-256 digests plus a short display prefix.
- **Zero patient health data required:** All four verifiers accept numeric bench, simulation, and hospital-cost parameters—no patient names, medical record numbers, or protected health information are needed.
- **Honest regulatory status:** NeuroForge verifiers are engineering, regulatory-prep, and hospital-finance decision tools; they are not FDA-cleared clinical medical devices and do not replace accredited wet-lab or clinical testing.

## Plain Definitions for Every Term Used in This Pilot Kit

- **API Key:** A secret text string a software tool sends so the server knows which team is making a request and can track usage safely.
- **CPT Code:** A standard billing code hospitals send to Medicare and private insurers so they get paid for a medical procedure.
- **CSV (Comma-Separated Values):** A plain table file format that opens directly in Excel, Google Sheets, or Apple Numbers.
- **FDA PCCP (Predetermined Change Control Plan):** An FDA pathway letting medical AI teams pre-approve safety limits so software updates can ship faster without waiting months for a brand-new federal review.
- **SHA-256 Hash:** A one-way mathematical fingerprint of a secret key so the server can verify the key without ever storing the raw secret in its database.
