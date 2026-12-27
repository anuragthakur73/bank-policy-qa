# The recorded answers page: twelve real answers of Project 1A, good and bad, that anyone can read without a setup or a key.
#
#   python -m eval.answers_page       writes gallery/index.html from gallery/template.html, gallery/recorded.json and the last test run
#
# No call, no key. Questions, answers, rules, dates, costs and scores come from the recordings and the stored report; the words around them are below.
# gallery/recorded.json was copied once from the app's log, because the reports keep only the first 400 characters of an answer.
import datetime, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAST = "2026-11-28_1556_answer-v6_vector_product-given_golden_v2_4_graph.json"
PRODUCT = {"home_loan": "Home loan", "lap": "Loan against property", "vehicle_loan": "Car loan"}
RBI = {"RBI-CB-CREDIT-FAC-2025": "Credit Facilities Directions, 2025", "RBI-CB-RBC-2025": "Responsible Business Conduct Directions, 2025"}
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))

# (record, group, label in the list, result, good or bad, what to notice, later record of the same question, words before it)
SHOW = [
    ("i05", "Answers from the policy", "One floor of a three-storey house", "Answered", 1,
     "A banker asked this in an interview. The answer is a yes with conditions, and it names the rule that sets them.", None, ""),
    ("c02", "Answers from the policy", "Closing a car loan early", "Answered", 1,
     "RBI bans this charge on floating-rate loans to individuals. The car loan is fixed-rate, so the bank's own charge applies. The next question looks the same and has the opposite answer.", None, ""),
    ("l04", "Answers from the policy", "Closing a loan against property early", "Answered", 1,
     "The borrower's question leaves out whether the rate is floating. The answer says so, and says what else to check.", None, ""),
    ("v09", "Answers from the policy", "Can a Hindu Undivided Family apply?", "Answered", 1,
     "RBI's text does mention these families, but in a chapter on another kind of loan. The answer explains why that doesn't count. It also warns that the rule changes on 1 January.", None, ""),
    ("k02", "Knows when to stop", "A question with the product missing", "Asked first", 1,
     "Three products have three different fees. The app asks which one is meant before it searches or calls the AI model. In the test, the scripted reply was “Car Loan”.", None, ""),
    ("v04", "Knows when to stop", "A policy that hasn't started yet", "Refused", 1,
     "The question is dated 15 December and the policy starts on 1 January. The app says so and doesn't use the rule early. It got this wrong at first: see “The wrong loan's limit” below.", None, ""),
    ("g010", "Knows when to stop", "A topic it has no documents on", "Refused", 1,
     "RBI's identity-check rules are not among its documents. A chatbot might answer from memory. This one uses one fixed sentence.", None, ""),
    ("v06", "Knows when to stop", "A question with personal data in it", "Answered", 1,
     "The PAN and Aadhaar numbers, both made up, are replaced before the search, the AI model and the log. The answer also shows a flaw: at the end of its second paragraph, a row of RBI's table is pasted in raw.", None, ""),
    ("g008", "Knows when to stop", "A draft the checker sent back", "Rewritten", 1,
     "Code checks every answer against what the search supplied. The first draft named RBI paragraph 34, which the search had not supplied. The second draft dropped it and passed.", None, ""),
    ("p01", "What it got wrong", "It took an example for a fact", "Partly wrong", 0,
     "The 80% and the Rs 44 lakh are right. “Since the plot price is Rs 20 lakh” is not: the question never gives a plot price. The figure comes from the worked example inside the bank's rule. "
     "The checker noted the odd figures but let the answer through, and the test counted the 80% as right. It was fixed on 27 December: the AI no longer sees the example, and code sends back an amount nobody gave. The question was then asked ten more times, and no made-up price came back.",
     "p01-after", "The same question after the fix"),
    ("v04-first", "What it got wrong", "The wrong loan's limit", "Wrong", 0,
     "The question is about a loan against property. The answer uses RBI's 75% limit for home loans, which doesn't apply. It was fixed the same evening by keeping RBI's home-loan paragraphs out of answers about other loans.",
     "v04", "The same question after the fix"),
    ("p02-first", "What it got wrong", "A right answer refused", "Wrongly refused", 0,
     "Both drafts were right. The checker rejected them because they named RBI paragraph 113 without a formal citation, so the reader got a refusal. The check was too strict and was relaxed.",
     "p02", "The same question after the fix"),
]

def day(s: str) -> str:
    d = datetime.date.fromisoformat(s[:10])
    return f"{d.day} {d:%B %Y}"

def view(r: dict, rules: dict) -> dict:
    asked = r.get("clarifying_question")
    return {"q": r["question"], "typed": r.get("typed"), "as_on": day(r["as_on"]), "product": "Not named" if asked or len(r["products"]) != 1 else PRODUCT[r["products"][0]],
            "asked": asked, "answer": r["answer"], "draft": [r["checks"][k] for k in ("draft_1", "draft_2") if k in r["checks"]],
            "why": [c["detail"] for c in r["checks"]["first"] if c["severity"] == "fail"],
            "rules": [{"id": k.split("@")[0], "v": k.split("@")[1]} | rules[k] for k in r["rules"]],
            "rbi": [f"Paragraph {c.split(':')[1]}, {RBI[c.split(':')[0]]}" for c in r["cited_rbi"]],
            "when": ", ".join(filter(None, [day(r["recorded"]), r["recorded"][11:16]])), "secs": round(r["latency_ms"] / 1000, 1), "cost": round(r["cost_usd"] * 100, 2)}

def scores() -> dict:
    rep = load(f"eval/reports/{LAST}")
    rows, s = rep["rows"], rep["summary"]
    golden = {r["id"]: r for r in map(json.loads, (ROOT / "eval/golden_v2_4.jsonl").read_text(encoding="utf-8").splitlines())}
    n = lambda k: (sum(r[k] is True for r in rows), sum(r[k] is not None for r in rows))
    should = [r for r in rows if golden[r["id"]].get("expect_refusal")]
    assert all(r["refusal_ok"] for r in rows)                 # the words on the page say so
    rule, rbi = n("rule_cited"), n("cited_ok")
    return {"tiles": [[f"{rule[0]} of {rule[1]}", "cited the right bank rule"], [f"{rbi[0]} of {rbi[1]}", "cited the right RBI paragraph"],
                      [f"{len(should)} of {len(should)}", f"rightly refused, and none of the other {len(rows) - len(should)}"],
                      [f"{s['median_latency_s']} s", f"typical wait. All {len(rows)} answers cost {s['total_cost_usd'] * 100:.0f} US cents"]], "n": len(rows), "on": day(LAST)}

def data() -> dict:
    d = load("gallery/recorded.json")
    by = {r["id"]: r for r in d["answers"]}
    out = []
    for i, group, label, result, good, note, after, words in SHOW:
        out.append({"id": i, "group": group, "label": label, "result": result, "good": good, "note": note} | view(by[i], d["rules"])
                   | ({"after": {"title": words} | view(by[after], d["rules"])} if after else {}))
    return {"items": out, "scores": scores()}

def build() -> str:
    blob = json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "gallery/template.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)

if __name__ == "__main__":
    (ROOT / "gallery/index.html").write_text(build(), encoding="utf-8", newline="\n")
    print("gallery/index.html written")
