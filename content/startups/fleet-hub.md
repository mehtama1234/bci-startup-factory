# Fleet Hub

> **Category:** Clinical & Operations Software
> **Summary:** Multi-product command center that tracks production readiness, portfolio annual recurring revenue, gross profit, and burn coverage across a 45-service neurotechnology software fleet.
> **Primary API Endpoint:** `POST /api/fleet/simulate-arr`
> **Live Path:** `/p/fleet-hub/`

## 1. Deep five-whys on why neurotechnology software portfolios lose visibility across clinical, regulatory, and financial operations

- **Why 1 — Why do multi-product neurotechnology software studios struggle to measure whether their entire portfolio is financially self-sustaining?** Most medical software teams track each tool in an isolated billing account with separate pricing sheets and cloud infrastructure invoices, so leadership cannot see how combined gross profit compares against shared engineering and regulatory compliance overhead.
- **Why 2 — Why can a neurotechnology holding company not rely on standard generic software-as-a-service (SaaS) revenue dashboards?** Clinical and hardware verification software carries mandatory regulatory overhead—including tenant isolation, cryptographic run receipts, and deployment readiness audits across every standalone service—that must stay synchronized with financial projections.
- **Why 3 — Why does a small change in paying accounts per product or gross margin swing holding-company solvency so sharply?** When a studio operates 40 or more specialized neurotechnology tools on a shared platform burn, each tool serves a narrow niche of device engineers, clinical trial sites, or venture funds; dropping from 6 active accounts per product to 1 immediately flips a shared platform from a net monthly surplus into a deep burn deficit.
- **Why 4 — Why do informal spreadsheet forecasts fail during board reviews and enterprise procurement audits?** Manual financial models routinely accept non-finite inputs, negative account counts, or unverified service lists, and they leave no cryptographic record linking the assumed customer counts and valuation multiples to a specific audit timestamp.
- **Why 5 — Why does Fleet Hub combine a fail-closed portfolio simulator with a live production-readiness audit endpoint?** Running strict input validation on `POST /api/fleet/simulate-arr`, checking live deployment readiness on `GET /api/fleet/ops-audit`, and stamping every simulation with a `SHA-256` receipt gives operators one deterministic record of both technical fleet health and financial break-even status.

## 2. Exact limits and pass/hold rules verified by Fleet Hub

Every call to `POST /api/fleet/simulate-arr` executes `simulate_fleet_arr` inside a hardened request handler (`_HardenedFleetHandler`) before storing a `fleet_arr_simulation` run in `SQLiteProjectStore` and returning a `receipt_sha256`. Companion endpoints `GET /api/fleet/catalog` and `GET /api/fleet/ops-audit` return the active service list and deployment readiness verdict.

- **Request body and JSON strictness:** Payloads larger than `1,048,576 bytes` (`1 MB`) fail immediately with HTTP `413` (`payload_too_large`). Non-object JSON payloads, negative content lengths, and non-finite JSON tokens (`NaN`, `Infinity`, `-Infinity`) fail closed with HTTP `400` (`non_finite_json_number`, `invalid_json`, or `json_body_must_be_object`).
- **Paying account bounds:** `pro_customers_per_product` (default `8`) and `ent_customers_per_product` (default `2`) must be finite non-negative integers between `0` and `100,000` (`MAX_ACCOUNTS_PER_PRODUCT`). Booleans, blanks, decimals, and negative values are rejected with HTTP `400`.
- **Gross margin and valuation multiple bounds:** `gross_margin_pct` (default `84.0`) must be a finite number between `0.0` and `100.0`. `arr_multiple` (default `10.0`) must be a finite number between `0.1` and `100.0`.
- **Deterministic revenue equations:** For each service in `FLEET_CATALOG`, monthly recurring revenue is `mrr = pro_customers_per_product × pro_usd + ent_customers_per_product × ent_usd`. Portfolio totals compute `arr_total_usd = round(mrr_total × 12.0, 2)`, `gross_profit_arr_usd = round(arr_total_usd × (gross_margin_pct / 100.0), 2)`, and `implied_valuation_usd = round(arr_total_usd × arr_multiple, 2)`.
- **Portfolio readiness pass/hold gate (`fleet_ready`):** The simulation returns `fleet_ready = true` only when all three conditions hold simultaneously: active catalog count `len(items) >= 40` (`MIN_FLEET_READY_COUNT`), `arr_total_usd > 0.0`, and `gross_profit_arr_usd > 0.0`.
- **Burn-coverage floor in the command interface:** The interactive burn-coverage simulator models blended gross profit across 45 services against shared monthly burn and flags any coverage ratio below `1.0x` as a `BURN DEFICIT` rather than `SELF-SUSTAINING`.

## 3. Where current practice fails and what evidence reviewers require

Holding-company operators and venture studios commonly present unverified top-down revenue spreadsheets alongside separate engineering status slides, masking unshipped services and overstated margins. Enterprise procurement teams, institutional investors, and quality auditors require proof that every listed software service is actually deployed, isolated per tenant, and backed by immutable audit logs. Fleet Hub's simulator produces deterministic financial sensitivity projections only—not signed customer revenue or audited financial statements. Before commercial reliance, operators must connect live billing credentials, verify multi-tenant database isolation, and obtain independent financial and regulatory sign-off.

## Plain Definitions for Every Term Used in This Writeup

- **Annual Recurring Revenue (ARR):** The annualized value of predictable subscription revenue, calculated by multiplying monthly recurring revenue by 12.
- **ARR multiple:** A valuation ratio that multiplies a company's annual recurring revenue by a fixed factor to estimate implied company value.
- **Burn coverage:** The ratio of monthly gross profit to monthly operating cash spend; a ratio of `1.0x` or higher means the portfolio covers its own monthly burn.
- **Fail-closed validation:** A software rule that rejects any missing, malformed, or out-of-range input with an error rather than guessing or continuing.
- **Gross margin:** The percentage of revenue remaining after subtracting direct delivery and hosting costs.
- **Gross profit ARR:** Total annual recurring revenue multiplied by the gross margin percentage.
- **HTTP 400 / 413:** Standard web server error codes indicating a malformed client request (`400`) or a request body that exceeds the allowed size limit (`413`).
- **JSON (JavaScript Object Notation):** A structured text format used by web applications and APIs to send key-value data.
- **Monthly Recurring Revenue (MRR):** The total predictable subscription revenue earned in one calendar month across all paying accounts.
- **Non-finite number:** A special mathematical placeholder (`NaN` for not-a-number, or `Infinity`) that breaks financial calculations if not rejected.
- **SHA-256:** A cryptographic hash function that converts a data record into a fixed 64-character fingerprint so any later alteration can be detected.
- **Software-as-a-Service (SaaS):** Software hosted on remote servers and licensed to organizations on a recurring subscription basis.
- **SQLiteProjectStore:** The embedded database layer that records each simulation run, tenant identifier, and cryptographic receipt.
- **Tenant isolation:** Security separation ensuring that one customer organization's data and runs cannot be read or altered by another organization.
