# ADR-027: Amounts nobody gave

Date: 27 Dec 2026 · Status: proposed (accept after a live run)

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

## Limits
- Rupee amounts only. An invented age or number of years is still a warning.
- A wrong amount that happens to follow from the question's figures passes.
- i02 loses its worked example.
