# NeuroCaregiver Ops

> **Category:** Clinical & Operations Software
> **Summary:** Weekly home-use BCI caregiver task tracker that checks pasted CSV logs against an 85% completion threshold while holding unknown status words for manual review.
> **Primary API Endpoint:** `POST /api/neurocaregiver-ops/verify`
> **Live Path:** `/p/neurocaregiver-ops/`

## 1. Step-by-step questions on why home-use brain-computer interface trials lose participants when caregiver workload goes unmeasured

- **Why 1 — Why do paralyzed patients enrolled in home-use brain-computer interface (BCI) studies stop using the device months after surgery?** Even when the neural implant decodes speech or cursor movement accurately in the clinic, daily home operation depends on an unpaid family caregiver who must charge external transmitters, position headsets, and troubleshoot wireless drops every morning and evening.
- **Why 2 — Why do clinical study coordinators fail to notice caregiver burnout before a family withdraws from the trial?** Standard BCI trial dashboards log neural decoding accuracy and implant impedance, but they do not track the daily mechanical chores performed at the kitchen table or count how many mornings a week the caregiver had to fix a lost connection.
- **Why 3 — Why does a small increase in daily setup friction quickly push a family past sustainable limits?** Adding 15 minutes of troubleshooting per dropped connection on top of 20 minutes of daily headset fitting and charging rapidly crosses 90 to 200 minutes of extra unpaid labor each week, competing directly with feeding, turning, medication, and sleep schedules.
- **Why 4 — Why do informal paper logs and free-text spreadsheets hide slipping home adherence?** Caregivers and home nurses write inconsistent status notes—such as `pending`, blanks, or typos—that casual spreadsheet formulas either skip or accidentally count as completed tasks, masking missed sessions until the family abandons the system.
- **Why 5 — Why does NeuroCaregiver Ops enforce an 85% completion gate with zero tolerance for unclear rows?** Requiring every row to classify cleanly as done or not done, holding any unknown word in `unclear_rows`, and verifying the exact four-count totals server-side on `POST /api/neurocaregiver-ops/verify` prompts a study coordinator to check in early rather than discovering abandonment weeks later.

## 2. Exact limits and pass/hold rules verified by NeuroCaregiver Ops

Every call to `POST /api/neurocaregiver-ops/verify` executes `evaluate_caregiver_week` on the four integer counts parsed from a weekly comma-separated values (CSV) task log (`total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows`), saves a `neurocaregiver-ops_verify` run to `SQLiteProjectStore`, and returns a `receipt_sha256`. Task names and free text stay in the browser; only the four integer counts are sent to the server.

- **Row count and conservation bounds:** Each of `total_rows`, `passed_rows`, `blocked_rows`, and `unclear_rows` must be a finite non-negative integer between `0` and `100,000` (`MAX_ROWS`). Booleans, nulls, decimals, and negative numbers fail with HTTP `400`. The three subcategories must sum exactly to total rows (`passed_rows + blocked_rows + unclear_rows == total_rows`); any mismatch fails closed with `row_counts_must_sum_to_total`.
- **Status word classification rules in the browser parser:** Recognized done words are `done`, `pass`, `passed`, `ok`, `yes`, `complete`, and `completed`. Recognized not-done words are `fail`, `failed`, `error`, `rejected`, `denied`, `missed`, `skipped`, `no`, `not done`, and blank cells. Any other word (such as `pending` or a typo) is counted in `unclear_rows` and never treated as done.
- **Completion percentage and headroom equations:** Completion share is `pass_pct = round((passed_rows / total_rows) × 100.0, 1)` when `total_rows > 0`, else `0.0`. Required completed tasks to clear the line is `required_rows = ceil((85.0 / 100.0) × total_rows)`. Margin above or below the line is `headroom_rows = passed_rows - required_rows`.
- **Pass/hold gate (`passed`):** The weekly check passes (`passed = true`) only when all three conditions hold simultaneously: `total_rows > 0`, `unclear_rows == 0`, and `pass_pct >= 85.0` (`PASS_THRESHOLD_PCT`). Even a single unclear row holds the check regardless of how high `pass_pct` is.
- **Companion weekly workload calculator:** The teaching panel on screen computes weekly caregiver minutes as `daily_setup_minutes × 7 + weekly_lost_connections × 15` against an illustrative `90-minute` weekly line (`7 min/day` with `1` fix equals `64 min`; `22 min/day` with `6` fixes equals `244 min`).

## 3. Where current practice fails and what evidence reviewers require

Home-use neurotechnology trials rarely report standardized caregiver burden metrics alongside device uptime, leaving payers and regulators blind to why real-world adherence drops outside the lab. NeuroCaregiver Ops is an untested software prototype whose `85%` completion line and `90-minute` weekly workload line are illustrative starting thresholds chosen by the authors rather than validated clinical cutoffs. Counting completed tasks alone cannot measure emotional exhaustion, sleep loss, or physical strain—a caregiver can complete 100% of tasks while severely burned out. Before clinical deployment, study sponsors and Institutional Review Boards require validated caregiver strain instruments (such as the Zarit Burden Interview), real-world usability testing with families, and private tenant storage complying with patient privacy laws.

## Plain Definitions for Every Term Used in This Writeup

- **Brain-computer interface (BCI):** A device that reads brain signals to help people with paralysis communicate or control computers and assistive equipment.
- **Ceiling function (`ceil`):** A mathematical rounding rule that rounds any fractional number up to the next whole integer.
- **Comma-Separated Values (CSV):** A plain-text table format where each line is one row and commas separate columns.
- **Hard-stop validation:** A software rule that rejects incomplete, inconsistent, or unknown entries instead of silently counting them as passing.
- **Headroom rows:** The number of completed tasks above (positive) or below (negative) the minimum whole number of tasks needed to meet the 85% line.
- **Impedance:** Electrical resistance at the contact between a brain sensor and tissue, monitored to verify signal quality.
- **Institutional Review Board (IRB):** An ethics oversight committee that reviews human research studies to protect participants and families.
- **SHA-256:** A tamper-proof hash function that generates a 64-character fingerprint from the four saved counts so any later edit can be detected.
- **SQLiteProjectStore:** The embedded database that logs each verification run and stores its tamper-proof receipt.
- **Zarit Burden Interview:** A standardized clinical questionnaire used in medical studies to measure stress, fatigue, and strain experienced by family caregivers.
