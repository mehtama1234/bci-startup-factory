# NeuroForge OS 90-Second Live Demonstration Script

> **Goal:** Show an engineer, clinician, or investor one live fail-closed safety block, one verifiable SHA-256 receipt, one automated startup scaffold with verification, and one clear 60-day pilot path in 90 seconds flat—running locally with zero internet dependency.

---

## Pre-Flight Check Before Stepping Up to the Podium (Run 5 Minutes Early)

Run two local services so every command responds in under 50 milliseconds even on unreliable conference Wi-Fi:

```bash
python apps/spikelink-os/server.py --port 8201
python products/neurodecoder-cloud/server.py --port 8307
```

Keep two terminal tabs visible (16 pt font) and one browser tab open to `http://127.0.0.1:8201` (SpikeLink OS) plus `docs/BCI_PRICING_PILOT.html` ready for offline handoff.

---

## 0:00–0:20 — State the Six Walls That Stall Human Brain Interfaces

**On screen:** Open `content/field/state-of-bci-2026.md` or the SpikeLink OS landing page (`http://127.0.0.1:8201`).

**Spoken script:**
"Brain-computer interfaces already let paralyzed people type and speak in human trials, yet almost no patient can receive one at a local hospital. Teams hit six specific walls too late: electronics warming brain tissue past 2 °C, scar drift degrading decoders after Day 90, missing FDA Section 524B cybersecurity evidence, hospital value-analysis rejections, caregiver setup burden, and unfunded explant continuity. Most teams still track these checks in disconnected spreadsheets until an animal study or FDA review fails."

---

## 0:20–0:45 — Trigger a Live Fail-Closed Block and Verify the SHA-256 Receipt

**On screen:** Terminal tab 1 targeting `spikelink-os` (`127.0.0.1:8201`) and `neurodecoder-cloud` (`127.0.0.1:8307`).

**Step 1 — Show nominal pass vs. unsafe thermal/charge block in SpikeLink OS:**
```bash
# Nominal intracortical profile (30 uA, 22 mW ASIC, 8 mW RF, 4.5 cm2 housing) → safe: true
curl -s -X POST http://127.0.0.1:8201/api/physics/evaluate -H "Content-Type: application/json" -d "{}"

# Unsafe overload (120 mW ASIC power) → safe: false, policy block, HITL review item created
curl -s -X POST http://127.0.0.1:8201/api/physics/evaluate -H "Content-Type: application/json" \
  -d "{\"asic_power_mw\": 120.0}"

# Malformed non-finite input → HTTP 400 fail-closed rejection
curl -i -s -X POST http://127.0.0.1:8201/api/physics/evaluate -H "Content-Type: application/json" \
  -d "{\"asic_power_mw\": \"NaN\"}"

# Download tamper-evident SHA-256 receipt archive
curl -s -o spikelink_receipt.zip http://127.0.0.1:8201/api/regulatory/receipt.zip
```

**Alternative (decoder track) in NeuroDecoder Cloud (`127.0.0.1:8307`):**
Post a trial CSV to `POST /api/decoder/benchmark`. The gate checks three prototype limits (`p95_latency_ms <= 40.0`, `target_hit_rate_pct >= 85.0`, `mean_wer_pct <= 20.0`), rejects negative or non-finite values with HTTP 400, and stamps every run with a 64-character SHA-256 fingerprint.

**Spoken script:**
"Every check in our 61 products fails closed. When we push ASIC power to 120 milliwatts, the Pennes bioheat gate blocks the protocol immediately, logs the event to the append-only audit ledger, and opens a human-review item. Send a bad or non-finite value and the server returns HTTP 400 instead of silently passing. Every run exports a SHA-256 receipt zip that an engineer, auditor, or hospital committee can verify offline."

---

## 0:45–1:10 — Scaffold and Verify a New White-Space Product with CLI and MCP

**On screen:** Terminal tab 2 showing the modular platform CLI (`cli/bci_factory.py`).

```bash
# Search the 183 reusable domain packages (308 verified functions)
python cli/bci_factory.py blocks --search "bioheat" --limit 5

# Scaffold startup #62, register fleet & MCP indexes, and run the 6-part QA suite
python cli/bci_factory.py new-startup \
  --slug neurothermal-guard \
  --name "NeuroThermal Guard" \
  --problem "Pre-IDE implant thermal and wireless power verification under 2 C" \
  --register --verify
```

**Spoken script:**
"All 61 products sit on 183 reusable domain packages—308 verified physics, clinical, regulatory, and hospital-economics functions—exposed through the same REST APIs and Model Context Protocol tools. One command scaffolds a new white-space product, registers its MCP tool and fleet manifest, and executes the full six-part automated proof: API contract and OWASP security tests, fuzzing, 100% safety-gate mutation testing, 60-request concurrent load with zero errors, and browser usability checks."

---

## 1:10–1:30 — Close with the 60-Day Fixed-Fee Pilot and Offline Conference Pack

**On screen:** Switch to `docs/BCI_PRICING_PILOT.html` and point to the offline conference pack (`docs/holdings_pack/HOLDINGS_EXECUTIVE_MEMO.md` and local receipt zip).

**Spoken script:**
"These tools are software-only verification prototypes—not FDA-cleared devices. Teams adopt them through a 60-day fixed-fee pilot run on their own device specs or trial CSVs, converting into an annual site license once the workflow proves faster than manual review. Everything you just saw runs offline from a single local directory, and we can hand you the full conference pack and a verified SHA-256 receipt on a USB drive or by email right now."

---

## Plain Definitions for Every Term Used in This Demo Script

- **ASIC (Application-Specific Integrated Circuit):** A custom silicon microchip built to amplify and digitize weak brain signals using very little electrical power.
- **Fail-closed:** A software safety rule where any missing, malformed, non-finite, or out-of-range input is rejected immediately instead of defaulting to a pass.
- **FDA Section 524B:** U.S. federal law requiring connected medical devices to provide cybersecurity threat models, update mechanisms, and a complete software bill of materials before FDA review.
- **HITL (Human-in-the-Loop):** A mandatory review queue where a qualified engineer or clinician must inspect and sign off on any blocked safety check.
- **HTTP 400:** A standard web server error code indicating that the submitted request data is invalid and was rejected before processing.
- **MCP (Model Context Protocol):** A structured interface that lets automated software agents call verified engineering and audit functions directly without scraping web pages.
- **OWASP:** Open Worldwide Application Security Project — a widely used set of web application security checks for injection, authentication, and input handling.
- **Pennes bioheat equation:** The standard thermal physics model that estimates how much heat an implanted electronic device adds to surrounding living brain tissue.
- **SHA-256:** A 64-character mathematical fingerprint computed from a file or record; changing a single character alters the entire fingerprint.
- **WER (Word Error Rate):** The percentage of words decoded incorrectly by a speech brain-computer interface compared to the intended sentence.
