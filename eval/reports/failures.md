# Failure log

One line per failed question. Stage: parsing (clause text wrong), retrieval (right clause not in top 5),
generation (right clause retrieved but answer/citation wrong), refusal (refused when it shouldn't, or vice versa).

| Date | Question id | Stage | What happened | Fix idea |
| --- | --- | --- | --- | --- |
| 2026-11-22 | g002 | generation | Retrieved and cited para 39, but answered "the indexed documents do not state a maximum tenure for a bullet repayment gold loan" — para 39 sits in Chapter IV (gold/silver collateral), so the 12-month cap does apply. Scored as a pass by cited_ok; wrong on substance. | Put chapter/section in each search result's title; prompt: apply a clause to the chapter it sits in; add an answer-correctness check to the eval |
| 2026-11-22 | g005 | generation (minor) | Correct 80%, but also cited para 44 (gold-loan LTV) for a home-loan question. | Penalise irrelevant citations in the eval (citation precision); reranker in Week 3 |
| 2026-11-22 | all | eval design | Golden set v0 is 10/10 "draft-claude", written while looking at the clause text, so wording overlaps the source. Scores are optimistic. | Replace ≥5 with interview/own questions in Week 2 |
| 2026-11-22 | g002, g005 | FIXED (answer-v1) | After splitting para 4 definitions, adding chapter/section context and the answer-first prompt: g002 now says 12 months (para 39, Chapter IV); g005 cites only para 111. Manual review 8/8. | — |

## 23 Nov 2026 · answer-v2 · g005 (hit@5 miss, answer correct)
- Q: Rs 50 lakh individual home loan, max LTV. RBI top 5 = paras 44, 219G, 45, 112 (Credit Facilities) + 1 RBC clause; para 111 missing.
- Answer correct (80%) and cites para 111, which arrived through DB-HL-009's trace, not search.
- Regression vs answer-v1 for RBI-only callers: adding the RBC directions (458 clauses) took a top-5 slot, and gold-loan LTV paras outrank housing para 111.
- Week 3 fix candidates: hybrid keyword + vector search; "housing finance" terms in the contextual header; per-document quota.

## 23 Nov 2026 · answer-v2 · golden_v1 (33 Qs)
- RBI search alone weak on housing/conduct paras: hit@5 7/14 (misses g005, p01, p02, p09, p10, p13, p15); traces cover it (in_context 14/14, cited 14/14). Week 3: hybrid keyword + vector search.
- i07 (partnership firm as applicant): right conclusion but hedged; DB-HL-003 (individuals only) not retrieved, cited DB-HL-006. Fix in policy v1.1 (backlog #5) + retrieval.
- Latency 12.1 s avg (median 8.1 s); four ~31-32 s outliers (p13, p15, i07, p14). Cause not measured (suspect retry/stall). Week 3: per-stage timing in the audit log.

## 24 Nov 2026 · Week 3 Session 1 · hybrid search, answer-v2, golden_v1
- EVAL BUG (fixed): hit@5 was scored after de-duplicating searched paras against traced paras, so 23 Nov "7/14"
  was understated. Raw search (eval/compare_retrieval.py): vector 14/14, hybrid 14/14, hybrid_lc 14/14 (identical top 5).
- Citation misses, context was correct: g005 and p01 did not cite para 111 (traced, in context); p13 mentioned
  DB-HL-028 in plain text instead of a native citation. Run-to-run variation or a context-order effect: rerun to tell.
- Latency 8.6 s avg (median 7.0 s), was 12.1 s. Four ~12.3 s stalls (i01, i02, p15, p17) inside vector-search
  stages, no Qdrant/Anthropic retries logged. Embedding and Qdrant were timed together; now split (embed_ms) and
  OpenAI retries counted. Question now embedded once per query (was twice, ~2 s).
- Answer shape: i04 and i06 now give closest rules after saying not covered (i06 starts with the refusal line).

## 24 Nov 2026 · reruns with fixed scoring (2x hybrid, 1x vector)
- Stalls explained: Qdrant Cloud calls on a poor connection (run 1: 16/33 questions had a Qdrant stage >10 s, in ~12 s
  steps, max 24 s; 5 Qdrant retries). OpenAI embedding max 2.4 s, model max 8 s. Good-connection runs: no stage >3.1 s.
  Not a code problem. Options (not done): lower Qdrant timeout + retry to fail fast; local Qdrant for dev/demo.
- Model is now the main cost of time: ~4.3 s of ~6 s median.
- Citation misses vary by run: g005 (run 1, para 111 named in text, not cited), g008 (run 2, cited 36 and 4(xxxvi), not 35).
  Vector run: none. One miss per run on a different question -> treat as model variation; watch in Session 5.
- p15 false failure: "three working days" vs must_contain "3 working days". Scorer now accepts "a|b" alternatives.
- 2026-11-24_answer-v2_hybrid_golden_v1.json (no time in name) = first run with the OLD hit@5 scoring; kept for the record.

## 24 Nov 2026 · Week 3 Session 2 · policy v1.1 conflict check (conflict-v3, 3 runs)
- 15/15 RBI-bound rules pass, fixtures 5/5, $0.029. Unstable votes: DB-HL-034 (1 of 3 "looser": the model read
  "takeover required instead of a second charge" as departing from para 94; declining an RBI permission is stricter,
  so the 2 "complies" votes are right); DB-HL-032 (1 of 3 "unclear"). Watch on the next run.
- Coverage list noise: for DB-HL-033/034 it lists CF 92 sanctioned-plan duties that the rules cover by referring to
  DB-HL-020. Cross-references are invisible to a one-rule-at-a-time check -> possible check improvement: include the
  referenced rules' text. Not blocking.

## 24 Nov 2026 · Week 3 Session 3 · change circular diff-v1 (Haiku 5.5, $0.0012, passed the automatic check first try)
- Automatic check passed (11/11 rule IDs, no invented figures), but a human read found 2 meaning errors:
  DB-HL-002 written as a tightening ("now financed only if regularised") when it is a relaxation (v1.0 banned
  unauthorised colonies outright); DB-HL-004 said "pension-earning is now defined" and left out the real change
  (every NPS subscriber can now repay to age 70). Minor: DB-HL-034 dropped "self-occupation".
- Lesson: number and ID checks can't catch the direction of a change. diff-v2 adds a required `direction` field
  (new / relaxed / tightened / clarified / withdrawn), a "who qualifies first" instruction, and a direction check
  for new and withdrawn rules. A human still reads every circular before issue.

## 24 Nov 2026 · Week 3 Session 4 · LAP v1.0 conflict check + spot checks
- DB-LAP-011 flagged looser (2/3): tenure extension capped by max tenure/age, which RBC 349(3) does not set (only
  349(5) no negative amortisation). DB-HL-014 has the same cap and passed 3/3 -> the check is inconsistent on this
  wording. Fix (Anurag): keep the cap, state the higher-EMI fallback, state no fixed-rate switch, label equal; same
  fallback added to DB-HL-014 (v1.1 now changes 12 rules). Fixed-rate switch is optional (349(2) "may, at its
  option"), not a gap.
- Shared policy index: i04 (home-loan NPS age) also cited DB-LAP-003. Need a product filter on policy retrieval
  (UI selector or product detected from the question) -> Week 4.
- Spot checks: LAP 3/3, home loan still 5/5 after adding 20 LAP rules.

## 25 Nov 2026 · Week 3 Session 5 · golden_v2 (51 Qs), answer-v2, hybrid vs vector
- WRONG ANSWER (both modes): l01 "max LTV on a loan against a self-occupied flat, Rs 80 lakh" answered 75% from the
  HOME-LOAN rule DB-HL-009; correct is 65% (DB-LAP-007). Scored answer_ok only because "65" appears later in the
  text -> must_contain is too weak for headline figures. Root cause: one shared policy index, no product filter.
- product_ok 23/30 in both modes: 7 answers also cite a rule of the other product (p07, p10, p12, p13, i04, l01, l08).
  The 2 cross-product questions that name the product passed.
- l07 (LAP as overdraft) refused: DB-LAP-009 not in the policy top 3 (54 rules now compete for 3 slots).
- Hybrid vs vector: hit@5 23/23 both (RBI-only 8/8 both); cited 22/23 vs 21/23; same cost ($0.050) and latency
  (~6 s). No measurable retrieval benefit from hybrid, even on exact-term RBI-only questions (which I wrote after
  reading the paragraphs - biased towards keyword search, yet vector found them all too).
- r04 cited para 108 instead of 109 (both relevant); r01 (vector run) cited the LAP rule, not RBI para 36.

## 25 Nov 2026 - Week 4 S1 product filter (answer-v3)
- Fixed: product_ok 23/30 -> 30/30 with product given; l01 now 65% (headline_ok 9/9).
- l07 (overdraft on LAP): still refused. Not crowding any more: LAP-only top 3 is DB-LAP-001/017/016. Vocabulary gap -
  DB-LAP-009 never says "overdraft". Options: state "not available as an overdraft or cash credit" in the rule
  (policy edit, needs Anurag), or raise k_policy when one product is searched.
- p09: answer says "implements RBI paragraphs 352 and 353" but cites only DB-HL-017 (2/2 runs under answer-v3;
  v2 cited both paras). A mentioned-but-uncited paragraph should fail the S3 citation validator.
- Scoring bug found: refused = "REFUSAL in text" counted labelled per-product answers with one "Not covered" part as
  refusals (p08, p11, p14 in text mode). Fixed: refused = whole answer; partly_refused logged.

## 25 Nov 2026 - Week 4 S2b keyword slot (ADR-011)
- l07 fixed: DB-LAP-009 was 8th of 20 by vector search; BM25 ranks it 1st; added as a 4th rule.
- Open: d4 (LAP question on 15 Dec 2026, LAP not in force) cites RBI para 111 (housing-loan LTV) in 2/2 runs.
  Para 111 does not apply to LAP; answer text was not logged, so unknown whether the answer misapplied it.
  Audit now logs the answer.
- Noise: keyword slot adds weak matches (DB-HL-001, DB-LAP-001) on RBI-only questions.
- d4 confirmed WRONG (logged answer): "Rs 80 lakh is capped at 75% LTV" for a LAP, from CF para 111. Fix: ADR-012.
- d4 fixed by ADR-012 (25 Nov 23:01). New pattern: answer names an RBI para in text but does not cite it (p09, g005) -> S3 check.

## 26 Nov 2026 - Week 4 S3 validator, first run (enforce)
- 47 pass, 3 passed after retry (p01, i06, r06: rule/para named but not cited -> cited on retry), 1 refused (r04).
- r04 root cause (old, since Week 3): CF 108 and 109 start with the same 8 words, so their text-fragment links are
  identical; citations were mapped back by link, so the model's citation of 109 was recorded as 108. The validator
  caught it (quote not in 108). Fix: map citations by search_result_index. 12 link groups are shared across the
  1,039 RBI clauses (incl. the deleted "*****" paras).
- STILL OPEN: the shared LINK itself - clicking a 109 citation highlights para 108 on the RBI page. Needs a longer or
  start,end text fragment and a link check against rbi.org.in (ingest/check_links.py) - not done offline.
- headline_ok false alarm on p06: answer restated "Rs 80,000" from the question before "55%". Scorer now skips
  figures that appear in the question.
- figure warnings: 3 answers, all worked-out figures (p01 44 / 72.7, p04 20): correct answers. Keeps the check warn-only.
- Run 2 (00:23): r04 now cites 109 (mapping fix works). p02 refused after retry: correct answer named para 113 (the
  para DB-HL-010 implements) without citing it, twice -> check relaxed to warn for paras implemented by a cited rule.
  g010: refusal followed by extra remarks was not counted as a refusal -> is_refusal = starts with the refusal.
- Run 3 (00:38): clean on refusals (51/51). g001 answered "80%" with ZERO citations - wrote <span index="10-1"> markup
  into the text. New blocking checks no_citations / citation_markup_in_text; first live check in the next eval.

## 26 Nov 2026 - Week 4 S5, golden_v2_1 (60 Qs)
- v01 headline_ok false alarm: first figure came from the "not in force" notice -> scorer skips notices.
- v09 refusal: not a defect. v1.0 DB-HL-003 does not settle whether an HUF is an "individual"; RBI CF 219E treats HUFs
  as individuals in its own context. Moved to manual review. Shows why v1.1 states the exclusion.

## 27 Nov 2026 - Week 5 S2, golden_v2_2 (72 Qs), answer-v4, car loan v1.0 indexed
- Product given (01:10): RBI para top 5 28/28, RBI cited 28/28, rules found 47/47, cited 46/46, product_ok 47/47,
  answers 35/35, headline 21/22, version 4/4, notice 3/3, PII 2/2, refusals 68/71. $0.088, 6.6 s median.
  Car-loan group: rules 8/8, product 8/8, answers 7/7. Traps passed: c02/x04 fixed-rate foreclosure 2%/3% (not
  the RBC 353(1) floating-rate ban), x03 pension age 65 (not the home-loan 70), c06 two-wheeler not covered.
- p17 refusal miss: NOT a defect. "Max LTV for a Demo Bank vehicle loan?" was a refusal when no vehicle policy
  existed; it now answers 90% (DB-VL-007). Golden row updated (expected DB-VL-007, headline 90).
- c10 refusal miss: golden error (mine). Notice + "Not covered" is the right answer before 1 Jan 2027 (same as v04).
- c03 headline miss: scorer, not answer. "No ... would run to age 67" - first figure is 67. Headline dropped.
- i01 (stamp duty, interview question) refusal miss: REAL change. Unclear product -> three products searched -> the
  model writes "Home Loan: the results do not give a stamp duty amount..." per product instead of the one-line
  refusal; DB-VL-011 ("stamp duty at actuals") pulls it in. No invented figure, but not a clean refusal. Fix idea:
  S4 clarifying step / per-product refusal counted as refusal when every part refuses. Kept as a failure.
- Text context (01:19): product_ok 37/47 (was 22/30 with two products): every miss a correctly labelled
  multi-product answer to a home-loan question that names no product (p04, p06-p08, p10, p12-p15, i04). With three
  products these answers get longer - the case for the S4 clarifying step. c10 not detected ("finance on a new
  car") -> pattern for new/used/electric car added. x04 headline: answer opened with "12 months". $0.091, 7.1 s.

## 27 Nov 2026 - Week 5 S3, plain (01:50) vs graph (02:08), golden_v2_2, before the embedding cache
- compare_pipelines: NOT MET on retrieval only - p07 5th RBI clause 170E present in plain, missing in graph. Same
  search code in both flows; cause is embedding noise (p07 query 0.2993 vs 0.302 on two calls; 170E 0.2757 vs 105
  0.281 near-tied). Fix: EMBED_CACHE (app/retrieve.py), default on in run_eval. Not answer-relevant (p07 cites
  DB-HL-006 in both).
- Model metrics within +-1: g005 cited (graph +1), x04 headline (graph +1), i01 refusal (graph -1; i01 also failed
  in the S2 plain run, so it flips run to run - S4 target). Validator retries differ on 5 questions in both
  directions (p17 plain-only; i05, l08, v06, v09 graph-only) - model variation, not flow logic (tests/test_graph.py).
- Plain $0.080 / 7.1 s median; graph $0.085 / 6.8 s.

## 27 Nov 2026 - Week 5 S3, plain (02:45) vs graph (02:53), embedding cache 72/72: DONE-WHEN MET
- Retrieval identical; graph >= plain on every metric. Plain refused two CORRECT answers: g002 and p03 first drafts
  named retrieved sources (para 39; DB-HL-005/007) without citing them; the retries named unretrieved paras (34; 349)
  -> refused. Fix: ADR-017 (warn + code-added link for retrieved names; block unretrieved names; retry note says
  not to add names). ADR-016 accepted, default PIPELINE=graph.
- Still open: x04 leads with "12 months" (headline scorer reads it before 3%); v09 manual review.

## 27 Nov 2026 21:08 - ADR-017 check, graph, golden_v2_2 (answer-v5)
- g002, p03 pass first time; 0 retries (was 4); validator never refused. Same retrieval as 02:53.
- RBI cited 28/28, rules cited 46/47, answers 36/36, headline 22/22 (x04 now leads with 3%), refusals 70/71; $0.080, 5.9 s.
- c07: named its main rule DB-VL-019 without citing it - now a warning with a code-added link, so rule_cited fails.
  Cost of ADR-017. Idea: retry (never refuse) when no Demo Bank rule is cited but a retrieved one is named.
- i01 flips run to run (02:53 refused, 21:08 answered per product) -> S4.

## 27 Nov 2026 21:49 / 21:57 - Week 5 S4, golden_v2_3 (77 Qs), clarify step (ADR-018)
- Both contexts: clarify_ok 25/25 (given, 3 asked) and 38/38 (text, 16 asked); product_ok 52/52 (text was 37/47);
  RBI cited 29/29; rules cited 51/51; answers 40/40; refusals 76/76; 0 validator retries. $0.085 / $0.084.
- i01 stable: asks, then "RBI rule only" -> clean refusal. ADR-018 accepted.
- Headline c07 / x04: scorer issues, fixed in commit 87780b8 (number words; x04 headline dropped).

## 27 Nov 2026 - Week 5 S5, citation links (ADR-019), offline against data/raw
- 10 groups / 21 clauses shared one link (incl. RBC 351 penal charges with RBC 46 and 173); 54 more links crossed a
  heading block break and would match nothing. New phrases: 972/975 unique within one block, 3 deleted paras use the
  section anchor, 0 shared. Live check ALL OK (514 CF + 458 RBC); 6 links verified in a browser. ADR-019 accepted.

## 27 Nov 2026 - Week 6 S1
- v09 manual review closed (Anurag): expected "No" under v1.0 (DB-HL-003 lists who may apply; HUF not listed).
  answer-v6 + verdict_ok metric; golden_v2_4. Live run pending (Windows).
- ADR-020 check on the Week 5 runs: named_not_cited = 0 bank-rule questions; r04/r07 (text mode) are RBI-only.
- Live runs, golden_v2_4, answer-v6, graph (28 Nov 00:12 given / 00:20 text):
  given: RBI top 5 29/29, RBI cited 28/29 (c08), rules cited 52/52, product_ok 52/52, answers 40/40, headline 23/23,
  verdict_ok 1/1 (v09 "No."), refusals 77/77, clarify 25/25, named_not_cited []; $0.084, 5.7 s median, 77 pass.
  text: RBI cited 29/29, rules cited 52/52, product_ok 52/52, verdict_ok 1/1, refusals 77/77, clarify 38/38,
  named_not_cited []; $0.086, 5.6 s; 75 pass + 2 passed after retry (g008 named CF 34, i06 named DB-HL-009/020 -
  neither retrieved; the checker caught both, as designed).
- Over-application check (answer-v6 sentence): opening yes/no changed only on v09 (given); in text mode also l04
  ("Yes, ... no charge" -> "No." - better, the question asks "is there a charge?") and g002/g004 (dropped the
  "No Demo Bank rule covers..." lead-in; not verdicts). No wrong "No".
- c08 (given): named RBI 354/358 in the text but cited none - warn-only (implemented by cited DB-VL-021, Week 4 p02
  rule); same question cited 354 in text mode. One-run model variation. Gap: such paras get no "Also named" link
  (ADR-017 links only named_retrieved_not_cited) - open.
- Note for the S3 report: the 27 Nov 21:49/21:57 report files say headline 22/24 (c07, x04); the Week 5 summary's
  22/22 is after the scorer fix in 87780b8. The report page must rescore from rows, not copy stored summaries.

## 27 Dec 2026 - p01, run of 28 Nov 15:56 (found while choosing answers for the public page)
- WRONG, scored as right: "Since the plot price is Rs 20 lakh ..." The customer gave no plot price; 20, 35 and 16 lakh are the worked
  example inside DB-HL-032. 1 of 3 answer-v6 runs. The checker logged four figure warnings and let it through; answer_ok
  passed on "80%", and only rule_cited failed.
- The question's own total, Rs 55 lakh, is the example's total too, so the test invited the mistake.
- Fix (ADR-027): the model gets the rule without its example; amount_not_given blocks; golden_v2_5 with amounts_ok, p18, p19.
