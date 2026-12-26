# Offline checks on the DRAFT business-loan policy v0.1 (ADR-025): format, text and params agree, and the draft cannot
# reach an answer. Anurag agreed some rules on 26 Dec 2026 (AGREED); the others are not confirmed.
import datetime, pathlib, re
import yaml
from fastapi.testclient import TestClient
import app.api as api
from app import policy_versions as pv
from app.product import PRODUCTS, resolve

BL = yaml.safe_load(pathlib.Path("policy/demo_bank/business_loan_v0_1.yaml").read_text(encoding="utf-8"))
R = {r["rule_id"]: r for r in BL["rules"]}
txt = lambda rid: " ".join(R[rid]["rule"].split())
RATIOS = [f"DB-BL-{n:03d}" for n in range(5, 13)]
AGREED = {"DB-BL-001", *RATIOS, "DB-BL-015", "DB-BL-017"}

def test_header_and_ids():
    assert BL["product"] == "business_loan" and BL["status"] == "draft" and BL["synthetic"] is True
    assert list(R) == [f"DB-BL-{n:03d}" for n in range(1, 18)]

def test_no_limit_claims_a_review_it_has_not_had():
    if BL["status"] == "draft":
        for k, r in R.items():
            want = ("ok", "Confirmed by Anurag, 26 Dec 2026") if k in AGREED else ("needs_review", "not confirmed by Anurag")
            assert r["review"] == want[0] and want[1] in r["review_note"], k

def test_the_limits_agreed_on_26_december():
    got = {k: (R[k]["params"]["meets"], R[k]["params"]["refer"], R[k]["params"]["on_fail"]) for k in (*RATIOS, "DB-BL-017")}
    assert list(got.values()) == [(1.25, 1.0, "decline"), (1.5, 1.2, "decline"), (1.7, 1.25, "decline"), (3.0, 4.0, "decline"), (2.0, 3.0, "decline"),
                                  (4.0, None, "refer"), (90, None, "refer"), (-5, None, "refer"), (700, 680, "decline")]
    assert R["DB-BL-006"]["params"]["leave_out_one_off_income"] is True and "One-off income" in txt("DB-BL-006")
    p = R["DB-BL-001"]["params"]
    assert (p["borrowers"], p["loan_types"], p["max_amount_inr"]) == (["sole_proprietor"], ["term_loan", "cash_credit"], 5 * 10**7)
    assert "Rs 5 crore in total" in txt("DB-BL-001") and all(x in txt("DB-BL-017") for x in ("700 or more", "680 to 699", "below 680"))

def test_ratio_text_states_the_limits_in_params():
    for rid in RATIOS:
        p, t = R[rid]["params"], txt(rid)
        for v in (p["meets"], p["refer"]):
            if v is not None:                                # a fall of 5% is written without its sign
                assert re.search(rf"(?<![\d.]){v:.2f}(?!\d)" if isinstance(v, float) else rf"\b{abs(v)}\b", t), (rid, v)
        assert (p["refer"] is None) == (p["on_fail"] == "refer") == ("never decline" in t), rid
        if p["refer"] is not None:                           # the refer band sits on the failing side of `meets`
            assert p["refer"] < p["meets"] if p["op"] == ">=" else p["refer"] > p["meets"], rid

def test_working_capital_text_matches_params():
    p, t = R["DB-BL-013"]["params"], txt("DB-BL-013")
    assert f'{p["turnover_pct"]}% of accepted' in t and f'{100 - p["paid_stock_margin_pct"]}% of paid stock' in t
    assert f'{100 - p["debtors_margin_pct"]}% of debtors' in t and f'{p["max_debtor_age_days"]} days' in t
    assert p["turnover_method_max_limit_inr"] == 5 * 10**7 and "Rs 5 crore" in t

def test_only_the_rbi_collateral_rule_is_rbi_bound():
    assert [k for k, r in R.items() if not r["bank_discretion"]] == ["DB-BL-014"]
    assert R["DB-BL-014"]["rbi_ref"]["para"] == "4.1" and "Rs 20 lakh" in txt("DB-BL-014")
    assert R["DB-BL-014"]["params"]["collateral_free_up_to_inr"] == 20 * 10**5

def test_served_by_v1_rules_and_marked_draft(monkeypatch):
    monkeypatch.setattr(api, "_audit", lambda rec: None)
    c = TestClient(api.app)
    b = c.get("/v1/rules", params={"product": "business_loan", "as_on": "2027-04-01"}).json()
    assert len(b["rules"]) == 17 and {r["policy_status"] for r in b["rules"]} == {"draft"}
    one = c.get("/v1/rules/DB-BL-006", params={"as_on": "2027-04-01"}).json()["rule"]
    assert one["params"]["meets"] == 1.5 and one["review"] == "ok" and one["policy_status"] == "draft"
    b = c.get("/v1/rules", params={"product": "business_loan", "as_on": "2026-12-25"}).json()
    assert b["rules"] == [] and "draft" in b["notices"][0]

def test_no_answer_can_come_from_the_draft():
    assert "business_loan" not in PRODUCTS
    assert "business_loan" not in resolve("What DSCR does a business loan need?")[0]
    src = pathlib.Path("ingest/index_policy.py").read_text(encoding="utf-8")
    assert "if p in PRODUCTS" in src                         # the search index leaves it out too
    assert pv.in_force("business_loan", datetime.date(2026, 12, 25)) is None
