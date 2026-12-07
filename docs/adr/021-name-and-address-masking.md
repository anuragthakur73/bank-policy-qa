# ADR-021: Mask person names and postal addresses before search, model and audit log

Date: 28 Nov 2026 · Status: accepted (Week 6 S4) - done-when met offline; live check pending (Windows)

## Context
ADR-015 masked identifiers with fixed patterns (PAN, Aadhaar, phone, account, ...) but not names or addresses, the
two details staff are most likely to type ("Customer Ramesh Sharma of Flat 302, Baner Road, Pune 411045 ...").
Listed as "before any pilot"; Anurag moved it into Week 6. Targets (Anurag, 27 Nov): name recall >= 95%; mask
addresses too; a model download is acceptable. Data must not leave the machine, so no hosted NER service.

## Options compared (eval/pii_ner_compare.py; tuning set eval/pii_names_v1.jsonl, 65 rows; held-out set
eval/pii_names_v1_holdout.jsonl, 45 rows, written after the first round of rules)
| Option | Tuning: names / address parts / traps masked | Held-out (before 2nd-round fixes) | Golden Qs changed | Size |
|---|---|---|---|---|
| ADR-015 patterns only | 1/34 / 1/41 / 0 | - | 0 | - |
| spaCy en_core_web_sm alone | 24/34 / - / 3 | - | 1 | 15 MB |
| spaCy en_core_web_md alone | 30/34 / - / 5 | - | 2 | 55 MB |
| spaCy en_core_web_lg alone | 32/34 / - / 4 | 18/21 / 1/27 / 3 | 1 ("max") | 425 MB |
| md + rules | 31/33 / 39/40 / 1 | 20/21 / 25/27 / 2 | 0 | 55 MB |
| **lg + rules (chosen)** | 33/33 / 39/40 / 0 | **20/21 (95.2%) / 25/27 (92.6%) / 3** | 0 | 425 MB |
| lg + rules after 2nd-round fixes | 33/33 / 40/40 / 0 | 21/21 / 27/27 / 0 (no longer independent) | 0 | 425 MB |
Transformer NER (Hugging Face) and PyTorch could not be downloaded from the Cowork shell, so they were not tested.
"Address parts" are the pieces that must vanish (house number, building, street, locality, PIN).

## Decision
1. `app/pii_ner.py`, called from `app/pii.find()`, so every path that masked before (answer, /v1 API, audit log,
   feedback comments) now also masks names (`<PERSON>`) and addresses (`<ADDRESS>`).
2. Names: spaCy en_core_web_lg PERSON entities, plus rules: honorific (Mr/Smt/Dr/Fr...), role word
   (customer/borrower/applicant/guarantor, "name:"), initials ("R. K. Sharma"), question subject ("Can Baljit Singh
   Dhillon get ..."). Filter: a span with a lending term, occasion or vehicle make (EMI, tenure, branch, Chaturthi,
   Kia, Seltos ...) or only short acronyms is dropped.
3. Addresses: rules only (no NER label fits an Indian postal address): comma / " - " separated runs with at least
   one strong part (Flat/House/Plot/Door/Shop/Villa/Gat/Survey + number, number + street word, PIN after a place
   name). A bare city or state is not masked: it identifies no one and can matter to the answer. A PIN-like number
   after money words ("salary of 450000") is not a PIN.
3b. Localities (S4b, Anurag's option A, 28 Nov): place words after a residence cue ("resident of", "r/o",
   "lives in", any case) or, when the question mentions a person, after "from" / "flat|property|plot in"
   (capitalised words) are masked up to the first city or state, which is kept. Banks, acronyms, money words end
   the run. "a flat in Lavasa" with no person in the question is left alone. Workplace ("works in Hinjewadi") is
   not masked.
4. Fails closed: if the spaCy model is missing, masking raises instead of passing a name through.
5. Switches: PII_NER=0 (names off), PII_ADDRESS=0 (addresses off), PII_NER_MODEL (default en_core_web_lg).
6. Answers are still not masked (ADR-015 point 3).

## Checked (offline, 28 Nov)
0 of 77 golden_v2_4 questions get a name or address mask. ~5 ms per question after a one-time ~2 s model load.
Offline tests: 178 passed (UI tests skipped in the Linux shell).

## Independent check (Anurag's own 7 questions, eval/pii_names_v1_anurag.jsonl, 28 Nov 01:06)
Scored before any change: names 7/7 (incl. lower case "bimal", surname-only "Chatterjee"), 0 words wrongly masked,
localities 0/6 - not a detection miss but a spec gap: the address rule needed a house number or PIN, and Anurag
decided (option A) that a locality tied to the customer must be masked too. After the locality rule: 6/6, 0 traps;
tuning and held-out sets unchanged (all pass, 0 traps), 0 golden questions changed. His 7 are now tuning data:
a fresh set of ~10 is the next independent check.

## Limits
- Both test sets were written by Claude; the 95.2% held-out figure is the honest one. Next: a set written by
  Anurag in his own branch style, never used for tuning.
- Rules are tuned to English-script Indian names; Hindi/Marathi script and unusual single names will be missed.
- spaCy model is ~425 MB on disk; CI (Week 7) must download it.

## Consequences
+ Names and addresses no longer reach OpenAI embeddings, Claude or the audit log in the tested forms.
- A missed name still leaks; the screen keeps telling staff not to enter customer details.

## 7 Dec 2026: a bare first name in officer's notes (found by 1B banker file B09, live)
1B's banker file B09 (written by Anurag) opened its notes with a bare first name: "<first name> has applied for a lap
against his residential house ...". (The name is not kept here or in the tests; "Pintu", a stand-in that spaCy also
misses, takes its place.) The live run sent the notes to the model unmasked (recorded entities: none): spaCy did not
tag the name, and
every name rule needed a cue before the name (honorific, role word, initials, a question). None of the 117 name-set
rows or 1B's 47 golden files has a bare first name opening a sentence. **Rule added (`NOTES_SUBJECT`):** one to three
capitalised words directly before a verb only a person does (applied, approached, wants, earns, owns, is
self-employed ...), with up to two helper words between ("has", "also"); leading common words are dropped ("Today Pintu"
-> "Pintu"); a span with a brand or company word is dropped whole ("Tata Motors runs ..."); pronouns, role words,
lending terms and common nouns are never names ("He", "Customer", "Business", "Property"). Evidence: the B09 sentence
and four more masked; ten look-alikes left alone; the name set (tuning, held-out, Anurag's) and the golden questions
unchanged; of 1B's notes files only B09's masking changes (1B's recordings stay valid; B09 is re-recorded). Planted
fault: without the rule the B09 sentence comes back unmasked. Still not covered: a lowercase name ("pintu has applied")
and a name with no person verb after it ("Pintu, 42, self-employed").
