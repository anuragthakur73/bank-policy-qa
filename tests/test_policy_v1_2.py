# Offline checks on home-loan policy v1.2 (Project 2C session 1, 22 Dec 2026): v1.1 plus the appraisal rules
# DB-HL-035 to DB-HL-041 and the DB-HL-030 change, as Anurag decided them. Expected values are written here by hand
# from his answers (the draft doc "Project 2C sanction module: rules and design"), not read from the file.
import pathlib, yaml
from app.policy_diff import load, diff

V11 = yaml.safe_load(pathlib.Path("policy/demo_bank/home_loan_v1_1.yaml").read_text(encoding="utf-8"))
V12 = yaml.safe_load(pathlib.Path("policy/demo_bank/home_loan_v1_2.yaml").read_text(encoding="utf-8"))
R = {r["rule_id"]: r for r in V12["rules"]}
NEW = [f"DB-HL-0{n}" for n in range(35, 42)]

def test_header():
    assert V12["policy_version"] == "1.2.0" and V12["status"] == "approved" and V12["synthetic"] is True
    assert str(V12["effective_from"]) == "2027-04-01" > str(V11["effective_from"])

def test_ids_kept_unique_and_only_the_new_ones_added():
    ids = [r["rule_id"] for r in V12["rules"]]
    assert len(ids) == len(set(ids)) == 41
    assert set(ids) - {r["rule_id"] for r in V11["rules"]} == set(NEW)

def test_exactly_the_v1_2_changes():
    got = {(c["rule_id"], c["change"]) for c in diff(load("policy/demo_bank/home_loan_v1_1.yaml"),
                                                     load("policy/demo_bank/home_loan_v1_2.yaml"))}
    assert got == {(r, "added") for r in NEW} | {("DB-HL-030", "changed")}

def test_new_rules_are_bank_rules_in_their_own_section():
    for rid in NEW:
        r = R[rid]
        assert r["section"] == "appraisal" and r["bank_discretion"] is True and r["vs_rbi"] == "not_applicable", rid
        assert r["review"] == "ok" and "22 Dec 2026" in r["review_note"], rid

def test_anurags_decisions():
    t = lambda rid: " ".join(R[rid]["rule"].split())
    assert "clear, marketable and free from encumbrance" in t("DB-HL-035")
    assert R["DB-HL-035"]["params"]["min_title_search_years"] == 15
    # Anurag 24 Dec 2026: "clear and marketable, subject to" conditions met before disbursement is accepted
    assert R["DB-HL-035"]["params"]["conditional_opinion"] == "clear_and_marketable_subject_to_conditions"
    assert R["DB-HL-035"]["params"]["conditions_before_disbursement"] is True
    assert "before disbursement" in t("DB-HL-035")
    assert R["DB-HL-036"]["params"] == {"max_age_months": 6, "deviation_max_age_months": 12}
    assert R["DB-HL-037"]["params"]["max_dpd"] == 29 and R["DB-HL-037"]["params"]["lookback_months"] == 12
    assert "30 or more days" in t("DB-HL-037")
    assert R["DB-HL-038"]["params"]["lookback_months"] == 36
    assert R["DB-HL-039"]["params"]["bank_statement_only_emis_counted"] is False and "is not counted" in t("DB-HL-039")
    assert R["DB-HL-040"]["params"]["tolerance_inr"] == 0 and "no exceptions" in t("DB-HL-040")
    # Anurag 25 Dec 2026: latest return; the 3-year average when income varies by more than 30% year on year
    assert R["DB-HL-041"]["params"] == {"itr_years": 2, "basis": "latest_year", "yoy_variation_pct": 30,
                                        "variation_basis": "average_total_income", "variation_itr_years": 3, "months": 12,
                                        "one_year_deviation_basis": "single_year"}
    assert "latest income tax return" in t("DB-HL-041") and "more than 30% above or below" in t("DB-HL-041")
    for rid in ("DB-HL-035", "DB-HL-037", "DB-HL-038"):
        assert R[rid]["params"]["deviable"] is False and "No deviation is permitted" in t(rid), rid

def test_deviations_rule():
    p, old = R["DB-HL-030"]["params"], {r["rule_id"]: r for r in V11["rules"]}["DB-HL-030"]["params"]
    assert p["allowed"] == {**old["allowed"], "valuation_age_months": 12}
    assert p["prohibited_rule_ids"] == old["prohibited_rule_ids"] + ["DB-HL-035", "DB-HL-037", "DB-HL-038"]
    assert p["max_deviations_per_loan"] == 2
    text = " ".join(R["DB-HL-030"]["rule"].split())
    assert "valuation report up to 1 year old" in text
    for rid in ("DB-HL-035", "DB-HL-037", "DB-HL-038"):
        assert rid in text

def test_v1_1_rules_otherwise_unchanged():
    old = {r["rule_id"]: r for r in V11["rules"]}
    for rid, r in old.items():
        if rid != "DB-HL-030":
            assert R[rid] == r, rid
