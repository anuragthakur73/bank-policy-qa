# Offline checks on the DRAFT business-loan policy v0.2 (ADR-028): v0.1 unchanged plus the rules from the sanction to the payout,
# each still marked as not confirmed, and the numbers in the text are the ones in params.
import pathlib
import yaml
from fastapi.testclient import TestClient
import app.api as api

load = lambda v: yaml.safe_load(pathlib.Path(f"policy/demo_bank/business_loan_v{v}.yaml").read_text(encoding="utf-8"))
OLD, NEW = load("0_1"), load("0_2")
R = {r["rule_id"]: r for r in NEW["rules"]}
ADDED = [f"DB-BL-{n:03d}" for n in range(18, 29)]
P = lambda n: R[f"DB-BL-{n:03d}"]["params"]
txt = lambda n: " ".join(R[f"DB-BL-{n:03d}"]["rule"].split())

def test_it_is_the_approved_version_plus_eleven_rules():
    assert (OLD["status"], NEW["status"], NEW["policy_version"]) == ("approved", "draft", "0.2.0")
    assert NEW["rules"][:17] == OLD["rules"] and list(R)[17:] == ADDED

def test_the_new_rules_do_not_claim_a_review_they_have_not_had():
    if NEW["status"] == "draft":
        assert all(R[k]["review"] == "needs_review" and "not confirmed by Anurag" in R[k]["review_note"] for k in ADDED)

def test_every_source_named_is_listed():
    ids = {b["id"] for b in NEW["design_basis"]} | {"synthetic"}
    assert all(set(R[k]["design_basis"]) <= ids for k in ADDED)

def test_what_rbi_fixes_says_where():
    bound = {k: R[k]["rbi_ref"]["para"] for k in ADDED if not R[k]["bank_discretion"]}
    assert bound == {"DB-BL-018": "25, 33", "DB-BL-019": "38", "DB-BL-021": "353(2)", "DB-BL-022": "351", "DB-BL-027": "348"}
    assert all(R[k]["vs_rbi"] in ("equal", "stricter") for k in bound)

def test_the_text_states_the_numbers_in_params():
    assert all(f"{v:.2f}%" in txt(18) for v in P(18)["spread_by_score"].values())
    p, t = P(20), txt(20)
    assert t.count(f'{p["processing_pct"]:.2f}%') == 2 and f'{p["renewal_pct"]:.2f}%' in t
    assert all(f"Rs {p[k]:,}" in t for k in ("processing_min", "processing_max", "renewal_min", "renewal_max", "dishonour"))
    assert P(21)["prepayment_charge"] == 0 and "no charge" in txt(21)
    assert f'{P(22)["penal_rate_pa_on_overdue"] * 100:g}% per annum' in txt(22)
    assert f'{P(23)["max_pct_of_cost"]}%' in txt(23) and f'{P(23)["max_tenure_months"]} months' in txt(23)
    assert f'{P(24)["validity_months"]} months' in txt(24) and f'{P(24)["stock_statement_day"]}th' in txt(24) and f'{P(24)["stop_drawing_after_days_late"]} days late' in txt(24)
    assert f'{P(25)["cersai_days"]} days' in txt(25) and "Rs 20 lakh" in txt(25) and P(25)["no_other_security_up_to_inr"] == P(14)["collateral_free_up_to_inr"] == 2000000
    assert f'{P(27)["kfs_validity_working_days"]} working days' in txt(27)
    assert all(x in txt(28) for x in (f'{P(28)["letter_valid_days"]} days', f'{P(28)["disbursement_tat_working_days"]} working days', f'{P(28)["visit_within_days"]} days'))

def test_a_home_borrower_is_never_charged_more_for_paying_late():
    home = yaml.safe_load(pathlib.Path("policy/demo_bank/home_loan_v1_2.yaml").read_text(encoding="utf-8"))
    assert next(r for r in home["rules"] if r["rule_id"] == "DB-HL-018")["params"] == P(22)

def test_v1_rules_serves_it_as_a_draft(monkeypatch):
    monkeypatch.setattr(api, "_audit", lambda rec: None)
    b = TestClient(api.app).get("/v1/rules", params={"product": "business_loan", "as_on": "2027-07-01"}).json()
    assert len(b["rules"]) == 28 and {r["policy_status"] for r in b["rules"]} == {"draft"}
