# ADR-027: amounts nobody gave. No model, no network.
import datetime as dt, glob, json
import pytest, yaml
import app.generate as gen
from app.amounts import amounts, unexplained, without_example
from app.validate import validate, blocking

REC = {r["id"]: r for r in json.load(open("gallery/recorded.json", encoding="utf-8"))["answers"]}
RULES = {(p["policy_version"], r["rule_id"]): " ".join(r["rule"].split())
         for f in glob.glob("policy/demo_bank/*_v*.yaml") for p in [yaml.safe_load(open(f, encoding="utf-8"))] for r in p.get("rules", [])}
R032, Q01 = RULES["1.1.0", "DB-HL-032"], REC["p01"]["question"]
RBI = "Up to ₹30 lakh ≤ 90 35; Above ₹30 lakh & up to ₹75 lakh ≤ 80 35; Above ₹75 lakh ≤ 75 50"

def test_reads_amounts():
    assert set(amounts("Rs 40 lakh, ₹2.5 lakh, Rs 80,000, Rs 1.23 crore, the Rs 30–75 lakh band; 20 years, 80%, DB-HL-032")) \
        == {4e6, 2.5e5, 8e4, 1.23e7, 3e6, 7.5e6}

def test_example_is_cut_and_the_rule_stays():
    cut = without_example(R032)
    assert "Example" not in cut and "20 lakh" not in cut and cut.endswith("not part of the cost (DB-HL-010).")
    assert R032.startswith(cut)                       # a quote from it is still a quote from the policy

def test_an_example_always_closes_its_rule():         # otherwise without_example would cut rule text with it
    for k, t in RULES.items():
        if "Example:" in t:
            assert k[1] == "DB-HL-032", f"{k}: new worked example, check that nothing after it is a rule"

def test_the_recorded_mistake_is_caught():
    bad = unexplained(REC["p01"]["answer"], Q01, without_example(R032) + RBI)
    assert bad == ["Rs 16 lakh", "Rs 20 lakh", "Rs 24 lakh"]          # and not the right Rs 44 lakh

@pytest.mark.parametrize("answer,question", [
    ("80% of Rs 55 lakh is Rs 44 lakh, which leaves Rs 4 lakh of headroom.", Q01),
    ("The maximum FOIR is 55%, so at most Rs 44,000 of obligations.", "Net monthly income is Rs 80,000. What is the maximum FOIR?"),
    ("The limit is 65%, so the flat must be worth about Rs 1.23 crore.", "Maximum LTV on a flat for a loan of Rs 80 lakh?"),
    ("The plot part is capped at 80% of Rs 30 lakh, Rs 24 lakh.", "The plot costs Rs 30 lakh. How much can go towards it?"),
    ("The combined cost is Rs 90 lakh and 80% of it is Rs 72 lakh. The plot part is at most Rs 24 lakh.",       # p19, wrongly refused live
     "A composite loan of Rs 60 lakh: the plot costs Rs 30 lakh and the construction estimate is Rs 60 lakh."),
    ("The band between ₹30 and ₹75 lakh is capped at 80%.", "Maximum LTV for Rs 50 lakh?"),
])
def test_arithmetic_and_sources_pass(answer, question):
    assert unexplained(answer, question, RBI) == []

@pytest.mark.parametrize("i", ["i05", "c02", "l04", "k02", "v06", "p02"])
def test_recorded_good_answers_pass(i):
    r = REC[i]
    src = " ".join(RULES[k.split("@")[1], k.split("@")[0]] for k in r["rules"]) + RBI + " cost up to ₹10 lakh"
    assert unexplained(r["answer"], r.get("typed") or r["question"], src) == []

def _hit(text):
    return {"layer": "policy", "doc_id": "DEMO-BANK", "clause_no": "DB-HL-032", "rule_id": "DB-HL-032", "product": "home_loan",
            "policy_version": "1.1.0", "source_url": "policy/demo_bank/home_loan_v1_1.yaml", "text": text}

def test_validator_blocks_it():
    h = _hit(without_example(R032))
    c = {"hit_index": 0, "source": gen.clause_link(h), "cited_text": "the plot price plus the construction cost", "layer": "policy"}
    say = lambda t: [i["check"] for i in blocking(validate(t, [c], [h], ("home_loan",), dt.date(2027, 1, 2), Q01))]
    assert say("80% of Rs 55 lakh is Rs 44 lakh (DB-HL-032).") == []
    assert say("Since the plot price is Rs 20 lakh, 80% allows Rs 16 lakh (DB-HL-032).") == ["amount_not_given"] * 2

def test_the_model_never_sees_the_example(monkeypatch):
    import app.search as s
    row = _hit(R032) | {"title": "t", "chapter": "c", "section": "s", "version_label": "v", "version_as_on": "2027-01-01", "score": 1.0,
                        "bank_discretion": True, "trace": []}
    monkeypatch.setattr(s, "retrieve", lambda *a, **k: [row])
    ctx = gen._prepare(Q01, 5, ("policy", "rbi"), "home_loan", "2027-01-02")
    assert "20 lakh" not in json.dumps(ctx["results"]) and "20 lakh" not in ctx["hits"][0]["text"]
    assert "Example" in row["text"]                   # /v1/retrieve still gives the whole rule

def test_golden_v2_5_changes():                       # p01: new must_not_contain; the LAP score rule went from 720 to 700 on 4 Dec
    load = lambda v: {r["id"]: r for r in map(json.loads, open(f"eval/golden_{v}.jsonl", encoding="utf-8"))}
    old, new = load("v2_4"), load("v2_5")
    assert set(new) - set(old) == {"p18", "p19"} and {i for i in old if old[i] != new[i]} == {"p01", "l06", "v07", "k01"}
