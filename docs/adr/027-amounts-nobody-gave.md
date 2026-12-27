# ADR-027: Amounts nobody gave

Date: 27 Dec 2026 · Status: accepted

## Problem
On 28 Nov 2026 p01 answered "Since the plot price is Rs 20 lakh ...". The customer never gave a plot price. The figure is
from the worked example inside rule DB-HL-032. The checker only warned about it, and the test counted the answer as right.

## Decision
1. **The model gets the rule without its worked example** (`app/amounts.py`, `without_example`). The policy file, the index and
   `/v1` keep the full text, so nothing is re-approved or re-indexed. An example must close its rule; a test guards that.
2. **New blocking check, `amount_not_given`.** Every rupee amount in an answer must be in the question or the retrieved text, or
   follow from them: a percentage the answer states, of or into a question amount, or a sum or difference. Otherwise the
   answer is rewritten once, then refused (ADR-014).
3. **New score, `amounts_ok`**, and `golden_v2_5`: p01 must not state the example's figures, p18 has the plot price missing and
   figures unlike the example's, p19 gives the plot price. Reports now keep whole answers, not the first 400 characters.

## Evidence (offline)
- Run over the 1,619 logged answers that weren't refusals, with the bank rules as sources. It flags p01's three invented
  amounts, not its right Rs 44 lakh. It also flags i02, which quoted the example openly in 19 answers.
- Everything else it flags looks like an amount quoted from RBI. RBI's text is not in the repo, so that is unproven: a false
  alarm would show as an extra rewrite or refusal in the live run.

## Evidence (live, 27 Dec 2026, USD 0.10, `golden_v2_5` once and p01 ten times)
- p01: no invented amount in 10 of 10. p18: says the plot price is missing.
- p19 was **wrongly refused**: the check did not accept 80% of 30 + 60. Corrected the same night. Both logged p19 drafts pass
  the corrected check, so the first would now be shown. p19 itself has not been run live again.
- l06, v07 and k01 failed because the test set still expected a LAP score of 720; the rule is 700 since 4 Dec. Rows updated.
- The stored report keeps the scores as they came out that night: rules cited 53/54, refusals 78/79, key figures 38/42.
- The corrected check, replayed offline over 1,261 logged answers with RBI's text, flags only p01's mistake of 28 Nov and the 19
  old i02 answers that quoted the example.

## Limits
- A retry can run into the token limit: p19's second draft was cut off mid-sentence.
- Rupee amounts only. An invented age or number of years is still a warning.
- A wrong amount that happens to follow from the question's figures passes.
- i02 loses its worked example.
