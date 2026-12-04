# Offline checks on the Demo Bank LAP policy v1.0 (format + text/params agree). No API calls.
import pathlib, re, yaml

LAP = yaml.safe_load(pathlib.Path("policy/demo_bank/lap_v1.yaml").read_text(encoding="utf-8"))
R = {r["rule_id"]: r for r in LAP["rules"]}
txt = lambda rid: " ".join(R[rid]["rule"].split())

def test_header_and_ids():
    assert LAP["product"] == "lap" and LAP["synthetic"] is True
    ids = [r["rule_id"] for r in LAP["rules"]]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"DB-LAP-\d{3}", i) for i in ids)

def test_rbi_bound_rules_have_ref_and_label():
    for r in LAP["rules"]:
        if not r["bank_discretion"]:
            assert r.get("rbi_ref") and r["vs_rbi"] in ("equal", "stricter"), r["rule_id"]

def test_ltv_text_matches_params():
    p = R["DB-LAP-007"]["params"]
    assert [b["max_ltv"] for b in p["residential"]] == [0.65, 0.60] and p["commercial"][0]["max_ltv"] == 0.55
    assert all(x in txt("DB-LAP-007") for x in ("65%", "60%", "55%", "Rs 1 crore"))

def test_cross_references_exist():
    for r in LAP["rules"]:
        for ref in re.findall(r"DB-LAP-\d{3}", r["rule"]):
            assert ref in R, f'{r["rule_id"]} refers to missing {ref}'

def test_prepayment_covers_business_purpose():
    assert "business" in txt("DB-LAP-013") and "353" in R["DB-LAP-013"]["rbi_ref"]["para"]

def test_score_700_no_deviation_consistent():             # Anurag, 4 Dec 2026 (1B F42 review)
    assert R["DB-LAP-005"]["params"]["min_score"] == 700 and "deviation_floor" not in R["DB-LAP-005"]["params"]
    assert "700" in txt("DB-LAP-005") and "no deviation" in txt("DB-LAP-005")
    g = R["DB-LAP-019"]
    assert "score_floor" not in g["params"]["allowed"] and "DB-LAP-005" in g["params"]["prohibited_rule_ids"]
    assert "700 to 719" not in txt("DB-LAP-019") and "credit score (DB-LAP-005)" in txt("DB-LAP-019")
    s = R["DB-LAP-010"]["params"]["spread_by_score"]                  # every eligible score has a spread
    assert min(b["min"] for b in s) == 700 and {"min": 700, "spread": 0.0415} in s and "700 to 719, 4.15%" in txt("DB-LAP-010")

def test_documents_rule_names_what_other_rules_need():      # DB-LAP-021 (4 Dec 2026, 1B Week 9 S2)
    d = txt("DB-LAP-021")
    for item in ("end-use undertaking", "registered lease", "6 months", "ITR", "occupancy or completion certificate",
                 "encumbrance certificate", "KYC", "salary slips", "property tax receipt", "pension proof",
                 "list of the property documents it holds"):
        assert item in d, item
    assert "end-use undertaking" in txt("DB-LAP-001") and "registered lease" in txt("DB-LAP-008")
    assert R["DB-LAP-021"]["review"] == "ok" and "Reviewed by Anurag 4 Dec 2026" in R["DB-LAP-021"]["review_note"]
