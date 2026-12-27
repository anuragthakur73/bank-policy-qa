# The recorded answers page (gallery/): up to date, true to the stored test reports, and free of RBI deep links.
import json, pathlib
import pytest
from eval import answers_page as P

REC = json.loads(pathlib.Path("gallery/recorded.json").read_text(encoding="utf-8"))

def test_page_is_built_from_the_recordings():
    assert pathlib.Path("gallery/index.html").read_text(encoding="utf-8") == P.build()

@pytest.mark.parametrize("r", [r for r in REC["answers"] if r["report"]], ids=lambda r: r["id"])
def test_answer_matches_the_stored_report(r):
    rows = json.loads(pathlib.Path("eval/reports", r["report"]).read_text(encoding="utf-8"))["rows"]
    row = next(x for x in rows if x["id"] == r["id"].removesuffix("-first").removesuffix("-after"))
    assert r["answer"].startswith(row["answer"]) and len(row["answer"]) >= min(400, len(r["answer"]))
    assert (r["latency_ms"], r["cost_usd"], r["cited_rules"]) == (row["latency_ms"], row["cost_usd"], row["cited_rules"])

def test_only_one_answer_has_no_stored_report():      # a date check of 25 Nov: failures.md quotes it, no report file was kept
    assert [r["id"] for r in REC["answers"] if not r["report"]] == ["v04-first"]

def test_no_rbi_links():                              # RBI's terms ask for permission before deep links (ADR-003)
    assert "rbi.org.in" not in P.build()
