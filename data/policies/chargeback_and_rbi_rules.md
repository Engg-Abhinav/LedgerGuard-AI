# Chargeback Filing Standards, Auto-Reversal TAT & RBI Escalation Rules

**Source Document:** `chargeback_and_rbi_rules.md`
**Regulatory Reference:** RBI Harmonisation of TAT & Customer Liability Directions (Updated 2026–27)

## Clause RBI-3.1 — Mandatory Dispute Filing Fields

- **Rule:** Every formal bank dispute email or portal submission must include all **6 mandatory fields** to prevent rejection or processing delays:
  1. **Transaction ID / 12-digit RRN** (unique reference from the statement).
  2. **Transaction Date** (`YYYY-MM-DD` posting or value date).
  3. **Exact Disputed Amount (₹)** (matching the statement debit to two decimal places).
  4. **Merchant / Fee Description** (raw narration from the bank statement).
  5. **Applicable Policy Clause ID** (e.g., `BFS-1.1`, `BFS-1.2`, `FX-2.1`, `FX-2.2`, or `RBI-3.2`).
  6. **Specific Remedy Requested** (full reversal, courtesy waiver, incremental hike refund, or mandate cancellation).

## Clause RBI-3.2 — Failed & Duplicate Transaction Auto-Reversal TAT

- **Regulatory Basis:** RBI Circular `DPSS.CO.PD No.629/02.01.014/2019-20`.
- **Auto-Reversal Timelines:**
  - **UPI P2P, IMPS & NACH failed/duplicate debits:** Must auto-reverse within **T+1 calendar day** (where `T` is the transaction date).
  - **PoS, Online Card-Not-Present (CNP), ATM & UPI Merchant (P2M) failed/duplicate debits:** Must auto-reverse within **T+5 calendar days**.
- **Delay Compensation:** If the bank fails to reverse the debit within the mandated TAT, the customer is entitled to **₹100 per calendar day** in *suo-moto* delay compensation until reversal is credited.
- **Note:** Auto-reversal compensation applies without requiring a formal complaint, though quoting this circular accelerates resolution.

## Clause RBI-3.3 — Unauthorised Transactions & Grievance Escalation SLAs

- **Zero Customer Liability:** Applies for unauthorized electronic transactions caused by bank deficiency or third-party breaches (where neither bank nor customer is at fault) when reported promptly — within **3 working days** under existing RBI guidelines, and **5 calendar days** under updated RBI commercial-bank directions effective **January 1, 2027**.
- **Shadow Credit SLA:** Banks must issue provisional/shadow credit for eligible disputed amounts within **10 working days** of notification.
- **Final Resolution SLA:** Formal written resolution must be provided within **90 days** of receipt of complaint (and initial acknowledgment immediately).
- **Escalation Path:** If a fee dispute or refund claim remains unresolved or receives no satisfactory response after **30 calendar days**, the customer may escalate to:
  1. The **Bank Principal Nodal Officer** (citing the original complaint ticket number).
  2. The **RBI Integrated Ombudsman** via the CMS portal (`https://cms.rbi.org.in`).
