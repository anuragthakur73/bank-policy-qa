# bank-policy-qa

[![CI](https://github.com/anuragthakur73/bank-policy-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/anuragthakur73/bank-policy-qa/actions/workflows/ci.yml) [![1B snapshots](https://github.com/anuragthakur73/bank-policy-qa/actions/workflows/1b-snapshots.yml/badge.svg)](https://github.com/anuragthakur73/bank-policy-qa/actions/workflows/1b-snapshots.yml)

**Cited answers to lending-policy questions for Indian bank staff: the bank's own rule first, the RBI clause it
implements next, and a refusal when the documents don't support an answer.**

> "Can an HUF apply for a home loan?"
> **No.** Under Demo Bank rule DB-HL-003 (Home Loan, eligible applicants), an HUF is not eligible. The rule is a
> bank-discretion rule with no RBI requirement. It limits applicants to resident Indian individuals who are
> salaried, self-employed professionals or self-employed non-professionals, and because that list is complete, an
> HUF falls outside it.
>
> *(first paragraph of the system's answer, golden question v09, as on 15 Dec 2026, eval run of 28 Nov 2026)*

It answers for three retail products of **Demo Bank**, a fictional bank whose policy is written from the published
terms of large Indian banks, and for two RBI Master Directions. It is built as the retrieval layer of a loan
origination system: the same `/v1` API will serve an agentic loan-file checker (Project 1B) and the full system
(Project 2).

**See it without a setup:** [twelve recorded answers](https://anuragthakur73.github.io/bank-policy-qa/), three of them wrong, each beside
the bank rule it used.

## Who did what

**Anurag Thakur**, a banker with about 14 years' experience, chose the problem, held the seven discovery interviews and made the product
decisions. The banker named in this project is him, so his checks are the author's own, not independent. Claude drafted the fictional
bank's lending rules; he changed some of them and approved them all.

**Claude** wrote all the code and ran the automated tests. Anurag approved changes on their results and did not review the code line by line.

## Why this exists

Seven discovery interviews with branch and retail-credit staff (Nov 2026) changed the design:

| Finding | What it changed |
|---|---|
| The main source of answers is the **bank's own policy** (4/7 mostly policy, 3/7 mixed, 0/7 mostly public RBI text) | A bank-policy layer that traces every rule to the RBI clause it implements ([ADR-004](docs/adr/004-pivot-option-c.md), [ADR-005](docs/adr/005-policy-collection.md)) |
| The pain is **"what changed, and did everyone hear?"**, not looking up an old date | A "what changed" circular between policy versions, and answers from the version in force on a date ([ADR-008](docs/adr/008-policy-change-circular.md), [ADR-010](docs/adr/010-policy-version-by-date.md)) |
| 3/7 had a costly incident (wrong stamp duty, LTV change not followed, audit point after a change) | Citations on every statement and a checker that refuses unsupported answers ([ADR-014](docs/adr/014-answer-validator.md)) |
| **7/7 may not use ChatGPT or other outside tools**: data leaving the bank is the concern | PAN, Aadhaar, account numbers, names and addresses are masked before anything leaves the machine ([ADR-015](docs/adr/015-pii-masking.md), [ADR-021](docs/adr/021-name-and-address-masking.md)) |

## What it does

- **Bank rule first, then RBI.** 106 Demo Bank rules (home loan v1.0 and v1.1, loan against property v1.0, new-car
  loan v1.0), each tagged with the RBI paragraph it implements or marked as bank discretion; 1,039 parsed
  paragraphs and sub-clauses of the RBI Credit Facilities and Responsible Business Conduct Directions, 2025 (as on 1 Oct 2026).
- **Right product, right version.** A product filter keeps a LAP question away from the home-loan LTV
  ([ADR-009](docs/adr/009-product-filter.md), [ADR-012](docs/adr/012-rbi-clause-product-scope.md)); an "as on" date
  picks the policy version in force ([ADR-010](docs/adr/010-policy-version-by-date.md)).
- **Asks instead of guessing.** If neither the caller nor the question names a product and more than one is in force,
  it asks which one: no search, no model call, no cost ([ADR-018](docs/adr/018-clarify-product.md)).
- **Every answer checked.** Cited sources must have been retrieved, quotes must appear in the source, the rule
  version must be in force and belong to the product. One retry, then the exact refusal
  "Not covered by the indexed documents." ([ADR-014](docs/adr/014-answer-validator.md),
  [ADR-017](docs/adr/017-named-retrieved-not-cited.md)).
- **Cites the clause, without a link.** Each RBI citation gives the directions, the paragraph number, the version date and the
  quoted words. RBI does not permit links to its inner pages, so there are none ([ADR-030](docs/adr/030-no-links-to-rbi-pages.md)).
- **Personal data masked first.** The question is masked before the embedding call, the search, the model and the
  audit log ([ADR-015](docs/adr/015-pii-masking.md), [ADR-021](docs/adr/021-name-and-address-masking.md)).
- **Operable.** `/v1` API with OpenAPI docs, kill switch to search-only mode, audit log of every request with
  cost, latency per stage and retries ([ADR-013](docs/adr/013-retrieval-api-v1.md)). For the loan-file checker:
  rules in force on a date with their machine-readable values, read from the policy files rather than searched,
  and a masking endpoint ([ADR-022](docs/adr/022-v1-rules-and-mask.md)).

## Screens

A question with a made-up customer name and address: both are masked before anything leaves the machine, and the
answer gives the bank rule and the RBI paragraph it implements. (The picture is older: the links it shows were removed.)

<img src="docs/img/answer-masked-cited.png" alt="Answer with masking notice, Demo Bank rule DB-HL-009 and RBI para 111" width="640">

No product named, three products in force: it asks instead of answering three times (no search, no model call).

<img src="docs/img/clarify-product.png" alt="Clarifying question: which product?" width="640">

Outside the indexed documents: the exact refusal, no guess.

<img src="docs/img/refusal.png" alt="Refusal: Not covered by the indexed documents" width="640">

## Results (golden_v2_4, 77 questions, 28 Nov 2026)

| Metric | Product given by the screen | Product read from the question |
|---|---|---|
| Expected RBI paragraph in the top 5 | 29/29 | 29/29 |
| Expected RBI paragraph cited | 28/29 | 29/29 |
| Expected Demo Bank rule found / cited | 52/52 / 52/52 | 52/52 / 52/52 |
| Only rules of the right product cited | 52/52 | 52/52 |
| Refused exactly when it should | 77/77 | 77/77 |
| Asked "which product?" exactly when it should | 25/25 | 38/38 |
| Cost for 77 questions / median latency | $0.084 / 5.7 s | $0.086 / 5.6 s |

Name and address masking (ADR-021), on questions not used to build the rules: names 20/21 (95.2%), address parts
25/27; on 7 questions written by the author, a banker, names 7/7. Run notes and every miss: [eval/reports/failures.md](eval/reports/failures.md).
Week-by-week report, every question, test-set changes: [docs/eval/index.html](docs/eval/index.html)
(rebuild with `python -m eval.report`).

## Architecture

```mermaid
flowchart LR
  subgraph ingest["Offline ingest"]
    RBI["RBI Master Directions<br/>(saved HTML)"] --> PARSE["parse_html<br/>versioned clauses"]
    POL["Demo Bank policy YAML<br/>4 versions, 106 rules"] --> CONF["conflict check<br/>bank rule vs RBI text"]
  end
  subgraph qdrant["Qdrant Cloud"]
    C1[("clauses_v1<br/>RBI clauses")]
    C2[("policy_v1<br/>bank rules + RBI trace")]
  end
  PARSE -- "OpenAI embeddings" --> C1
  POL -- "index_policy" --> C2

  subgraph flow["Answer flow - LangGraph StateGraph (ADR-016)"]
    M["mask<br/>PAN, Aadhaar, names,<br/>addresses"] -->|kill switch on| SO["search only"]
    M --> R["route<br/>product, as-on date"]
    R -->|"product unclear"| CL["clarify<br/>(no model call)"]
    R --> RT["retrieve<br/>policy top 3 + keyword,<br/>RBI vector, rule trace"]
    RT --> G["generate<br/>Claude Haiku, cited"]
    G --> V["validate<br/>citations, quotes,<br/>version, product"]
    V -->|"blocking issue, 1st try"| G
    V -->|"still failing"| RF["refuse"]
    V --> F["finish<br/>references, notices"]
    RF --> F
  end
  C1 & C2 --> RT

  UI["Streamlit screen<br/>product, as-on date,<br/>feedback"] --> M
  B1["Project 1B / 2<br/>loan-file agent"] --> API["FastAPI /v1<br/>health, retrieve, answer,<br/>rules, mask"]
  API --> M
  EVAL["eval/run_eval<br/>golden set, 77 Qs"] --> M
  F --> LOG[("audit.jsonl<br/>masked question, answer,<br/>cost, stage timings")]
```

The screen, the API and the eval all call the same answer flow, so the eval measures what staff and 1B get.
LangChain is used only where it saves code (embeddings, Qdrant store, structured output for the circular); the
prompt, citations and checks are plain Python so every step can be tested offline
([ADR-001](docs/adr/001-langchain-boundary.md)).

## Run it (Windows, PowerShell)

Needs Python 3.12, an Anthropic API key, an OpenAI API key (embeddings) and a Qdrant Cloud cluster.

```powershell
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt            # includes the ~425 MB spaCy model used for name masking
copy .env.example .env                     # add ANTHROPIC_API_KEY, OPENAI_API_KEY, QDRANT_URL, QDRANT_API_KEY
```

First time only — build the indexes. RBI text is not redistributed: save the two Master Direction pages from
rbi.org.in to `data/raw/` first (titles and dates in `data/sources.yaml`; on the site: Notifications, then Master Directions).

```powershell
python -m ingest.parse_html credit_facilities
python -m ingest.parse_html responsible_business_conduct
python -m ingest.index credit_facilities responsible_business_conduct
python -m ingest.index_policy
```

Use it:

```powershell
streamlit run ui/streamlit_app.py           # the staff screen
uvicorn app.api:app --port 8000             # the /v1 API; OpenAPI docs at http://127.0.0.1:8000/docs
python -m pytest -q                         # offline tests, no API keys needed (CI adds --disable-socket)
python -m eval.check_1b_snapshots --precheck ../origination-precheck   # 1B's saved rules == this repo's /v1/rules? (CI: 1B snapshots)
python -m eval.answers_page                 # rebuilds the recorded answers page, gallery/index.html (offline)
python -m eval.run_eval                     # golden set, product given (about 8 min, about $0.09)
$env:PRODUCT_CONTEXT = "text"; python -m eval.run_eval; Remove-Item Env:PRODUCT_CONTEXT
```

## Design decisions

| ADR | Decision | Status |
|---|---|---|
| [001](docs/adr/001-langchain-boundary.md) | LangChain only for embeddings, vector store and structured output; prompt, citations and checks in plain Python | accepted |
| [002](docs/adr/002-clause-schema.md) | Every clause carries document, version and date fields from day one | accepted |
| [003](docs/adr/003-citation-links.md) | Citations link to the clause on rbi.org.in (text-fragment link, section-anchor fallback) | superseded by 030 |
| [004](docs/adr/004-pivot-option-c.md) | After discovery: add a bank-policy layer now, test a head-office user in parallel | accepted |
| [005](docs/adr/005-policy-collection.md) | Bank policy in its own collection, searched with RBI, each rule traced to its RBI clause | accepted |
| [006](docs/adr/006-conflict-check.md) | Bank-vs-RBI conflict check: traced RBI text + model verdict, proven on planted fixtures, human sign-off for unstable verdicts | accepted |
| [007](docs/adr/007-hybrid-search.md) | Hybrid keyword + vector search for RBI clauses | superseded: no measured gain, back to vector |
| [008](docs/adr/008-policy-change-circular.md) | "What changed" circular between policy versions: code diff, model wording, automatic checks, reviewer corrections | accepted |
| [009](docs/adr/009-product-filter.md) | Filter bank rules by product | accepted |
| [010](docs/adr/010-policy-version-by-date.md) | Answer from the policy version in force on the "as on" date | accepted |
| [011](docs/adr/011-policy-keyword-slot.md) | One keyword (BM25) slot in the policy search, after vector top 3 | accepted |
| [012](docs/adr/012-rbi-clause-product-scope.md) | RBI clauses that apply to one product are not used for another | accepted |
| [013](docs/adr/013-retrieval-api-v1.md) | Versioned `/v1` API (health, retrieve, answer) and kill switch | accepted |
| [014](docs/adr/014-answer-validator.md) | Check every answer against what was retrieved; retry once, then refuse | accepted |
| [015](docs/adr/015-pii-masking.md) | Mask PAN, Aadhaar, phone, account and card numbers before search, model and log | accepted |
| [016](docs/adr/016-langgraph-answer-flow.md) | Run the answer flow as a LangGraph graph; old flow kept for rollback | accepted |
| [017](docs/adr/017-named-retrieved-not-cited.md) | A retrieved source named but not cited: warning plus code-added link, not a refusal | accepted |
| [018](docs/adr/018-clarify-product.md) | Ask which product when neither the caller nor the question says | accepted |
| [019](docs/adr/019-citation-link-phrases.md) | Citation links use a phrase unique on RBI's page and inside one block | superseded by 030 |
| [020](docs/adr/020-retry-when-bank-rule-named-not-cited.md) | Retry when a bank-rule answer names a rule but cites none | deferred: measured, 0 cases so far |
| [021](docs/adr/021-name-and-address-masking.md) | Mask person names and addresses (spaCy + rules), fail closed | accepted |
| [022](docs/adr/022-v1-rules-and-mask.md) | `/v1` for 1B: rules by ID and date from the policy files (never search), params on chunks, `/v1/mask` | accepted |
| [023](docs/adr/023-ci-offline-tests.md) | CI on every push: complete lock file, Python 3.12, tests blocked from the network | accepted |
| [024](docs/adr/024-1b-snapshot-drift-ci.md) | CI job: fail when Project 1B's saved rules no longer match this repo's `/v1/rules` | accepted |
| [025](docs/adr/025-business-loan-draft.md) | Business-loan rules up to the decision: served by `/v1/rules`, kept out of answers and the index | accepted |
| [026](docs/adr/026-recorded-answers-page.md) | Public page of recorded answers, misses included; RBI paragraphs named, not linked | accepted |
| [027](docs/adr/027-amounts-nobody-gave.md) | Rule examples kept from the model; an answer with an amount nobody gave is sent back | accepted |
| [028](docs/adr/028-business-loan-closing-rules.md) | Business-loan rules from the sanction to the payout: set against published bank terms, each number with its source | accepted |
| [029](docs/adr/029-packages-with-known-faults.md) | Two packages with known faults and no fix yet: why they stay, and the test that guards the reasons |
| [030](docs/adr/030-no-links-to-rbi-pages.md) | No links to RBI's inner pages: RBI refused permission; citations give the paragraph and its words |

## What went wrong, and what it taught

- **An eval bug invented a problem.** "RBI search finds the right clause 7/14" was a scoring bug; a second script
  scoring the same thing exposed it. Evaluate the evaluator.
- **One shared index gave a wrong answer.** A LAP question got the home-loan LTV (75% instead of 65%). Fixed by the
  product filter and product-scoped RBI clauses.
- **A strict check made answers worse.** "Cite every source you name" made retries name sources that were never
  retrieved, and two correct answers were refused. Block only what is actually wrong.
- **The metric can't see the user's screen.** About 75 of 975 citation links highlighted the wrong paragraph,
  invisible to every eval score; found by checking against RBI's page and clicking. (The links are gone since ADR-030; the lesson stays.)
- **The builder's test set shares the builder's blind spots.** Name masking scored 100% on the set its rules were
  built on and 95% on held-out questions; 7 questions by the author, a banker, found a case neither set had (a locality with
  no house number).
- **A cache hid a network call.** Masking an email quietly downloaded a list from publicsuffix.org the first time
  it ran on a machine; the developer PC had it cached, so no test saw it. CI with sockets blocked on a fresh machine
  found it. Test on a clean machine, and block the network rather than assume it is unused.

## Limits

- Demo Bank is fictional; its rules come from the published terms of large Indian banks, never from any bank's
  internal circulars. Not legal or credit advice.
- Two RBI Master Directions only (Credit Facilities, Responsible Business Conduct); no KYC, priority-sector or NBFC
  directions yet.
- Masking can miss an unusual name, a name in Hindi or Marathi script, or a workplace locality.
- Most of the golden set (77 questions) was drafted by Claude, with interview questions mixed in; results on real
  branch traffic are unknown.
- Runs on cloud APIs (OpenAI embeddings, Anthropic, Qdrant Cloud): a bank deployment would need hosting inside the
  bank's network.

## Project status

Progress log: [PROGRESS.md](PROGRESS.md). Next: eval report page, CI, and the design of Project 1B, an agent that
checks a loan file against these rules through `/v1`.

## Licence

[MIT](LICENSE): free to use, change and share, with the copyright notice kept. It covers this project's own code, documents and made-up data.
RBI's text and passages quoted from bank websites are not covered and stay under their owners' terms. Installed packages keep their own licences.
