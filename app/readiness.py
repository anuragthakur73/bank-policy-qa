# Is /v1/answer able to run? (8 Dec 2026, 1B Week 9 S4 carry-over; ADR-022 addendum)
# Before: with a key or the search index missing, /v1/answer failed with a bare 500 (a KeyError on the setting, or the
# provider's error), and the caller could not tell "1A is not set up" from "1A has a bug". Now it answers 503 with a
# reason, before any model call when a setting is missing. 1B treats any failure as "officer to confirm" (fails
# closed), so this changes no 1B result - it tells the person running 1A what to fix.
# The settings are checked by NAME only: their values are never read into a message, a log or a response.
import os

REQUIRED = {"ANTHROPIC_API_KEY": "answers (Claude)", "OPENAI_API_KEY": "question embeddings (OpenAI)",
            "QDRANT_URL": "search index (Qdrant)", "QDRANT_API_KEY": "search index (Qdrant)"}
FIX = "Set them in .env (see .env.example) and restart 1A."
INDEX_FIX = ("Build the index: python -m ingest.index credit_facilities responsible_business_conduct, then "
             "python -m ingest.index_policy (README).")

def missing_settings() -> list[str]:
    return [k for k in REQUIRED if not (os.environ.get(k) or "").strip()]

def not_ready() -> str | None:
    """The reason /v1/answer cannot run, from the settings alone (no network call); None if they are all set."""
    miss = missing_settings()
    if not miss:
        return None
    return (f"Answer generation is not set up: missing setting(s) {', '.join(miss)} "
            f"({', '.join(sorted({REQUIRED[k] for k in miss}))}). Nothing was sent to a model. {FIX}")

def unavailable_reason(e: BaseException) -> str | None:
    """A failure that means 1A is not set up (a setting, a rejected key, a missing index collection) -> the reason.
    Anything else -> None: a real error, left to surface as a 500."""
    if isinstance(e, KeyError) and e.args and e.args[0] in REQUIRED:
        return f"Answer generation is not set up: missing setting {e.args[0]}. {FIX}"
    name = type(e).__name__
    if name in ("AuthenticationError", "PermissionDeniedError"):
        who = (type(e).__module__ or "").split(".")[0] or "a provider"
        return f"Answer generation is not set up: the {who} API key was rejected. {FIX}"
    text = str(e).lower()
    if "collection" in text and ("not found" in text or "doesn't exist" in text or "does not exist" in text):
        return f"Answer generation is not set up: the search index is missing (a Qdrant collection was not found). {INDEX_FIX}"
    return None
