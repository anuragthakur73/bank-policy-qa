# ADR-030: No links to RBI's inner pages

Date: 31 Dec 2026 · Status: **proposed**, for Anurag to accept by merging · Supersedes ADR-003 and ADR-019

## Problem
RBI's website terms ask for permission before anyone links to a page other than its home page. ADR-003 kept such links in the answers and left
the question of permission open until a public launch. Anurag asked, and on 31 Dec 2026 told Claude that RBI said no.

## Decision
1. **An RBI citation is a reference, not a link.** The screen shows the directions, the paragraph number and the quoted words, and says
   how to find the paragraph on RBI's site.
2. **`link` in `/v1` stays,** because the contract only ever adds fields. For RBI it now holds `RBI-CB-CREDIT-FAC-2025#para-111`, the same shape as
   a Demo Bank rule's `policy/...yaml#DB-HL-009`. It is unique for each clause. The old links were not at first (r04).
3. **No web address of an RBI page is kept in this repo,** also not in source lists, studies or stored test reports.
   `tests/test_no_rbi_links.py` fails if one comes back. The titles, dates and version labels stay, so every source can still be found.
4. **Removed:** `ingest/link_fragments.py`, `ingest/check_links.py`, `eval/check_rbi_links.py` and their tests. They only built and checked links.

## What does not change
Quoting RBI with its name and paragraph. RBI's terms allow accurate reproduction with acknowledgement. RBI's full text is still not in this repo.

## Limits
- A reader now needs a few more steps to check a quote. That is a real loss for a tool whose point is being checkable.
- The model sees the reference in place of the address. The offline tests pass, but the answers have not been run live again.
- The search index still stores the old page address beside each clause. No screen or API reply shows it. It goes at the next re-index.
- Older versions in Git's history still hold the links. The change reaches the running app only when it is deployed.
