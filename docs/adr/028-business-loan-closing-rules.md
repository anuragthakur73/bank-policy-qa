# ADR-028: Draft rules for a business loan after its sanction

Date: 28 Dec 2026 · Status: **proposed** (Anurag asked for the work on 27 Dec 2026; the rules themselves are not confirmed) ·
Related: ADR-025 (the approved v0.1.0), origination-precheck ADR-041 (the code that uses these rules)

## Context
A business loan stopped at the sanction because the policy had no rate, fee, letter or security rule. Anurag has no MSME lending
experience, so each number below comes from a published bank term or an RBI rule, or says that it does not.

## Decision
1. **A new version, `business_loan_v0_2.yaml`, as a draft.** It repeats v0.1.0 word for word and adds DB-BL-018 to 028. The approved
   version is not touched. Each new rule is `needs_review` and its `review_note` says where the number comes from.
2. **What RBI fixes:** an outside benchmark (018), a reset at least every three months (019), no prepayment charge (021), a penal charge
   on the overdue amount only (022), a Key Facts Statement for a term loan (027).
3. **What the bank chooses, and why:**

| Rule | Choice | Published terms it was set against |
|---|---|---|
| 018 rate | repo + 4.50%, 5.00% or 5.50%, by the owner's score | Bank of Baroda, Dec 2026: repo + 5.10% to 5.25% for a micro unit, 2 to 25 lakh; CSB, Jul 2026: + 4.97% micro, + 4.50% small |
| 020 fee | 0.50% of each, Rs 1,000 to 25,000; renewal 0.25% | Canara, Jul 2026: 1.00% on a term loan of 2 to 10 lakh, 0.25% on working capital up to 10 lakh |
| 022 late payment | 3% a year | Bandhan: 2%; Demo Bank's own home loan: 3% |
| 023 borrower's share | 25% of the machine's cost | IOB: 20% above 5 lakh; Indian Bank: 30% |
| 023 longest term | 84 months | South Indian Bank: usually 5 to 7 years |
| 024 limit | 12 months; a stock statement by the 10th of each month | South Indian Bank: 12 months. The 10th is Claude's |
| 025 security | a charge on what the money buys; nothing else up to Rs 20 lakh | RBI bars collateral up to Rs 20 lakh for micro and small units |
| 028 letter, payout | 90 days; 3 working days | South Indian Bank: 3 months; Federal Bank: 2 working days |

4. **Not covered:** collateral, guarantee cover (CGTMSE), a start-up period without instalments, second-hand machines. Loans above Rs 20
   lakh in total are closed by hand.

## Limits
- Bank pages were read as published on the web, some of them older copies (SBI's is of 2019). They show the usual range, not one market rate.
- RBI paragraph numbers for the Responsible Business Conduct Directions were read from Project 1A's saved copy, updated as on 1 Oct 2026.
- RBI has published a draft of new interest rate directions, proposed from 1 Apr 2027. If they are issued, DB-BL-018 and 019 need another look.
- An MSME credit officer should check these rules before any use outside this project.
