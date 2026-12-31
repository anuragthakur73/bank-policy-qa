# Offline checks on the DRAFT home-loan policy v1.3 (policy/drafts, 31 Dec 2026). Expected values are written here by hand from the draft document Anurag
# decided on ("Demo Bank home loan policy v1.3: draft for approval"), not read from the file. When the policy is approved it moves to policy/demo_bank.
import datetime, pathlib, yaml
from app import policy_versions as pv
from app.policy_diff import load, diff

OLD, NEW = "policy/demo_bank/home_loan_v1_2.yaml", "policy/drafts/home_loan_v1_3.yaml"
V12, V13 = (yaml.safe_load(pathlib.Path(p).read_text(encoding="utf-8")) for p in (OLD, NEW))
R = {r["rule_id"]: r for r in V13["rules"]}
ADDED = [f"DB-HL-0{n}" for n in range(42, 48)]
CHANGED = [f"DB-HL-0{n:02}" for n in (1, 5, 6, 9, 19, 23, 24, 29, 30, 36)]
text = lambda rid: " ".join(R[rid]["rule"].split())

def test_a_draft_that_nothing_serves():
    assert V13["status"] == "draft" and V13["policy_version"] == "1.3.0" and str(V13["effective_from"]) == "2027-05-01"
    assert [v["version"] for v in pv.registry()["home_loan"]] == ["1.0.0", "1.1.0", "1.2.0"]
    assert pv.in_force("home_loan", datetime.date(2027, 5, 2))["version"] == "1.2.0"

def test_exactly_the_v1_3_changes():
    got = {(c["rule_id"], c["change"]) for c in diff(load(OLD), load(NEW))}
    assert got == {(r, "added") for r in ADDED} | {(r, "changed") for r in CHANGED}
    old = {r["rule_id"]: r for r in V12["rules"]}
    assert len(R) == len(V13["rules"]) == 47 and set(R) - set(old) == set(ADDED)
    for rid, r in old.items():
        assert rid in CHANGED or R[rid] == r, rid

def test_no_loan_limit_moved():
    old = {r["rule_id"]: r for r in V12["rules"]}
    for rid in ("DB-HL-004", "DB-HL-007", "DB-HL-008", "DB-HL-010", "DB-HL-011", "DB-HL-012", "DB-HL-021", "DB-HL-037", "DB-HL-038", "DB-HL-041"):
        assert R[rid] == old[rid], rid
    assert R["DB-HL-009"]["params"]["ltv_bands"] == old["DB-HL-009"]["params"]["ltv_bands"]
    assert R["DB-HL-030"]["params"]["allowed"] == old["DB-HL-030"]["params"]["allowed"]
    assert R["DB-HL-030"]["params"]["prohibited_rule_ids"] == old["DB-HL-030"]["params"]["prohibited_rule_ids"]

def test_the_decisions_of_31_dec():
    a = R["DB-HL-045"]["params"]
    assert [(x["authority"], x["max_amount"]) for x in a["limits"]] == [
        ("branch_credit_manager", 3000000), ("regional_credit_head", 15000000), ("head_office_credit_committee", None)]
    assert a["deviation_minimum"] == "regional_credit_head" and a["declines_second_review"] is True and a["worked_on_file_may_decide"] is False
    assert R["DB-HL-024"]["params"]["third_itr_when_income_changes_by_more_than_pct"] == R["DB-HL-041"]["params"]["yoy_variation_pct"] == 30
    assert R["DB-HL-042"]["params"]["who"] == ["applicant", "co_applicant", "guarantor"] and "Form 60" in text("DB-HL-042")
    assert R["DB-HL-042"]["params"]["address_proof_if_not_current"]["utility_bill_max_age_months"] == 2
    assert R["DB-HL-043"]["params"]["statement_months"] == 12 and "from the first disbursement" in text("DB-HL-043")
    assert "pending with the bank" in text("DB-HL-044") and "cannot be recommended for sanction" in text("DB-HL-044")
    s = R["DB-HL-030"]["params"]["mitigating_strengths"]
    assert (s["ltv_points_below_limit"], s["months_without_late_payment"], s["savings_in_emis"]) == (10, 24, 6)
    assert "main reasons in writing" in text("DB-HL-046") and R["DB-HL-046"]["rbi_ref"] == {**R["DB-HL-046"]["rbi_ref"], "direction": "RBC", "para": "331"}
    r = R["DB-HL-047"]["params"]
    assert (r["emi"], r["highest_amount"], r["ratios_shown_decimals"], r["rate_rise_shown_pp"], r["rate_rise_changes_outcome"]) == \
        ("up_to_next_rupee", "down_to_1000", 2, [1, 2], False)

def test_what_is_still_open_is_marked():
    assert [rid for rid, r in R.items() if r["review"] == "needs_review"] == ["DB-HL-030", "DB-HL-036", "DB-HL-042", "DB-HL-046", "DB-HL-047"]
    for r in V13["rules"]:
        assert r["bank_discretion"] or r.get("rbi_ref") or r.get("scheme_ref"), r["rule_id"]
