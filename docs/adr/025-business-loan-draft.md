# ADR-025: Draft business-loan rules, served to code but kept out of answers

Date: 25 Dec 2026 · Status: **accepted** by Anurag, 28 Dec 2026 (below) ·
Related: ADR-010 (versions by date), ADR-022 (`/v1/rules`), origination-precheck ADR-025 (the cases)

## Context
The combined plan (Claude Doc, 25 Dec 2026) adds business loans beside home loans, with separate rulebooks. Its step 2
puts the business rules here, where every other Demo Bank rule lives, before any calculator is built.

## Decision
1. `policy/demo_bank/business_loan_v0_1.yaml`: 16 rules, DB-BL-001 to 016 (017 added on 26 Dec 2026), from the sample credit rulebook v0.1. Amounts are in
   rupees. `status: draft` and every rule `needs_review` until Anurag confirms it; limits are edited in place (schema rule 4).
2. **Served by `/v1/rules`, never by an answer.** It is not in `PRODUCTS`, so no question resolves to it, and
   `ingest.index_policy` leaves it out of the search index. Staff should not read an unconfirmed limit as policy.
3. `effective_from` (1 Apr 2027) is a placeholder. From that date `/v1/rules` returns the rules marked
   `policy_status: draft`, and a caller must not decide a case on a draft.
4. Outcomes use the home-loan names. "Not enough evidence" becomes refer, with missing evidence as the cause.

## Agreed by Anurag, 26 Dec 2026 ("agree with all- r1 to r8 the 3 suggestions are confirmed")
- DB-BL-005 to 012 as they now stand. Two moved from the draft: term debt to net worth declines above 3, not 4 (at 4, DB-BL-008 had always
  declined already), and a fall in sales of up to 5% meets policy (the draft referred any fall).
- DSCR leaves out one-off income, as EBITDA already did (a second answer the same day).
- One ratio in its decline band recommends a decline; a person decides and can override with a written reason (DB-BL-015).
- Sole proprietors only for now; term loans and cash credit, up to Rs 5 crore in total (DB-BL-001).
- The owner's credit score, at the home-loan limits, with no history referred (DB-BL-017, new).

- From three labelled cases, the same day: an NPA borrower or guarantor is declined (DB-BL-004); a decline-band ratio declines even when a document is
  missing (DB-BL-015); a difference an officer has explained no longer refers the case (DB-BL-003).
- These are project decisions. Anurag's experience is in retail lending, not MSME: an MSME credit officer should check them before any use.

## Confirmed by Anurag, 28 Dec 2026 ("remaining business loan rules are confirmed")
- DB-BL-002, 013, 014 and 016 and the rest of 003 and 004, as written. With them v0.1.0 is `approved` and frozen: a change is a new version.
- It stays out of answers and the index (decision 2). Adding it would need a new index and an eval run, which nobody has asked for.
- The rules from the sanction to the payout are not part of this. They are a draft, v0.2.0 ([ADR-028](028-business-loan-closing-rules.md)).

## Known when it was confirmed
- The start date, 1 Apr 2027, came with the draft. The synthetic cases of origination-precheck are dated before it.
- The extra flag on a fall in sales of more than 10% (DB-BL-012) was not put to Anurag separately.
- Working capital: RBI's MSME FAQ gives 20% of turnover as a minimum for small units, up to Rs 5 crore. The policy
  suggests the lower of that and drawing power, which can fall below 20%.
- A proprietor's profit is before personal income tax, so DSCR counts that tax only if drawings include it.
