# ADR-025: Draft business-loan rules, served to code but kept out of answers

Date: 25 Dec 2026 · Status: **proposed** (the limits are Claude's starting values; Anurag has not confirmed them) ·
Related: ADR-010 (versions by date), ADR-022 (`/v1/rules`), origination-precheck ADR-025 (the cases)

## Context
The combined plan (Claude Doc, 25 Dec 2026) adds business loans beside home loans, with separate rulebooks. Its step 2
puts the business rules here, where every other Demo Bank rule lives, before any calculator is built.

## Decision
1. `policy/demo_bank/business_loan_v0_1.yaml`: 16 rules, DB-BL-001 to 016, from the sample credit rulebook v0.1. Amounts are in
   rupees. `status: draft` and every rule `needs_review`; limits are edited in place (schema rule 4).
2. **Served by `/v1/rules`, never by an answer.** It is not in `PRODUCTS`, so no question resolves to it, and
   `ingest.index_policy` leaves it out of the search index. Staff should not read an unconfirmed limit as policy.
3. `effective_from` (1 Apr 2027) is a placeholder. From that date `/v1/rules` returns the rules marked
   `policy_status: draft`, and a caller must not decide a case on a draft.
4. Outcomes use the home-loan names. "Not enough evidence" becomes refer, with missing evidence as the cause.

## Open, for Anurag
- The limits in DB-BL-005 to 012 and the margins in DB-BL-013.
- Whether one ratio in its decline band declines the case (drafted) or only refers it.
- Loan types covered, the maximum amount, and whether to add a credit bureau score limit.
- Working capital: RBI's MSME FAQ gives 20% of turnover as a minimum for small units, up to Rs 5 crore. The draft
  suggests the lower of that and drawing power, which can fall below 20%.
- A proprietor's profit is before personal income tax, so DSCR counts that tax only if drawings include it.
