# NeuroVBC Outcomes

> **Summary:** Audits batches of brain-rehabilitation milestone records against an 85.0% value-based care payment line, halting approval whenever any row is blank, unclear, or missing from the total.

## 1. Insurers refuse to pay full price for high-cost brain implants when blank or vague clinic records hide whether patients actually recovered

- **Why 1 — Why do health insurers tie brain-implant payments to documented recovery milestones?** Implantable brain devices and the surgeries to place them often cost $60,000 to $120,000 per patient upfront. To avoid paying full price for devices that sit unused, insurers increasingly tie full payment—or partial refunds—to proof that patients hit functional recovery goals at 60, 90, and 365 days.
- **Why 2 — Why do manual clinic spreadsheets trigger payment disputes and months of delay?** Rehabilitation clinics routinely export logs containing blank cells, missing rows, or vague labels such as "pending." When a spreadsheet quietly skips blanks or counts pending visits as completed, the reported success rate looks artificially high and fails insurer audits.
- **Why 3 — Why can tiny rounding differences near a contract cutoff cost tens of thousands of dollars?** Under an 85.0% payment threshold, 16 passing milestones out of 19 equals 84.21%, which falls short of the contract line. Rounding shortcuts or inconsistent totals can push a borderline patient group across the refund cliff and trigger expensive legal disputes.
- **Why 4 — Why must every single milestone row be accounted for before clearing a payment batch?** If a clinic reports 20 total milestone checks but accounts for only 17 passes and 2 failures, that single missing row could hide a patient who dropped out or stopped using the implant. Accepting an incomplete count breaks trust in the entire audit.
- **Why 5 — Why does enforcing exact whole-number math and zero unclear rows prevent billing reversals?** Checking that passed, failed, and unclear rows add up to the exact batch total—and blocking any pass verdict until every vague entry is resolved—catches reporting mistakes inside the clinic before the file ever reaches an insurer.

## 2. Three strict accounting rules decide whether a rehabilitation cohort clears an 85.0% payment contract

NeuroVBC Outcomes checks batches of up to 1,000,000 milestone records against three unforgiving payment-audit rules:

- **Every row accounted for with zero gaps:** Passed rows, failed rows, and unclear rows must add up to the exact total row count. Any missing rows, counts that exceed the total, fractional numbers, or empty batches stop the audit immediately.
- **Zero unclear or blank entries allowed:** In uploaded milestone spreadsheets, only clear pass words (`pass`, `passed`, `done`, `ok`) count as passing, and only clear fail words (`fail`, `error`, `rejected`, `denied`) count as blocked. Any blank cell or vague status word is marked unclear and blocks a passing verdict until a human reviewer resolves it.
- **Exact 85.0% attainment math:** Rather than relying on rounded percentages that can drift near a boundary, the check tests exact whole-number cross-multiplication (passing rows multiplied by 100 must be at least 85 times total rows). A batch clears only when it has at least one row, zero unclear rows, zero missing rows, and meets the exact 85.0% mark.

## 3. Counting raw spreadsheet rows still misses whether individual patients kept using their implant at home

In real neuro-rehabilitation programs, a single patient often generates several milestone rows—typing speed, home setup time, daily use hours, and 90-day retention. Counting raw rows without checking patient-by-patient records can over-credit patients who breeze through early steps while hiding patients who stopped using their device months later.

NeuroVBC Outcomes is an operational tally checker built around a fixed 85.0% example line and an unlinked $120,000 example refund calculator; it does not prove clinical recovery or settle live insurance claims. Health systems and insurers still require signed doctor outcome confirmations, verification against official hospital medical charts, compliance with federal health-privacy laws, and executed value-based contracts specifying exact refund terms.

## Plain Definitions for Every Term Used in This Writeup

- **Clawback:** A contract rule requiring a device maker or hospital to refund part of an insurance payment when patient recovery falls below an agreed target.
- **VBC:** Value-based care, a healthcare payment model where full payment depends on patients reaching measurable recovery goals rather than simply performing a procedure.
