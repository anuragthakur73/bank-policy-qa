# ADR-029: Two packages with known faults and no fix yet

Date: 31 Dec 2026 · Status: **proposed**, for Anurag to accept by merging

## Problem
`filelock` 4.2.12 had 30 published faults, all fixed in 4.3.0. It is now 4.7.0. Most needed another account on the same machine.

`orjson` 3.13.0 and `pillow` 13.0.0 have published security faults. Both are the newest versions, and PyPI lists no fixed version
(checked 31 Dec 2026).

| Package | Fault | What it takes |
|---|---|---|
| `orjson` | CVE-2026-120506, CVE-2026-111186: writing JSON can overrun memory | someone else's nested or long lists passed to `dumps()` |
| `orjson` | CVE-2026-111182: two keys with the same hash are mixed up when reading JSON | someone else's JSON keys passed to `loads()` |
| `orjson` | CVE-2026-111189: reading a buffer that was already released | a released `memoryview` passed to `loads()` |
| `pillow` | CVE-2026-137940: a crafted image can crash `ImageMath` divide or modulo by -1 | a call to `ImageMath` |

## Where they are used
- **`orjson`:** this project's own code never uses it. Three installed packages do.
  - `qdrant_client` reads Qdrant's replies with `loads()`. The keys in those replies are ours, written when the index was built. A user's
    question is never a key, and the replies are plain bytes.
  - `langsmith` uses it only when tracing is on. It is off, and nothing here turns it on.
  - `langgraph_sdk` uses it to talk to a LangGraph server. There is none.
- **`pillow`:** only Streamlit needs it. Nothing installed calls `ImageMath`.

A recording of every `orjson` call during the full test run (311 passed, 5 skipped) found none. Those tests do not reach Qdrant, so the point about
Qdrant's replies comes from reading its client's code.

## Decision
1. **Keep both packages.** The faults cannot be reached by a user's text, and removing `orjson` is not possible: `langgraph-sdk` and `langsmith` require it.
2. **`tests/test_packages.py` guards the reasons.** It fails if our code starts to use either one, if another installed package starts to
   use `orjson` or `ImageMath`, or if tracing is switched on in the Dockerfile or `fly.toml`.
3. **Look for fixed versions at the start of each build stage** and before the live month, and update when they exist.

## Limits
- Whoever controls the Qdrant cluster or its key could send crafted replies. They could also change the rules themselves, which is worse.
- Tracing could still be switched on by a setting on the host. That would also send questions to an outside service, so it must stay off.
