# Rupee amounts in an answer: does each one come from the question or the sources, or follow from them? (ADR-027)
# p01, 28 Nov 2026: "Since the plot price is Rs 20 lakh ..." - the customer never gave a plot price. The figure came from
# the worked example inside rule DB-HL-032.
# Pure functions, no model or network.
import re

EXAMPLE = re.compile(r"\s*\bExample: .*\Z", re.S)     # a worked example always closes a rule (policy/schema.md)
_N = r"\d[\d,]*(?:\.\d+)?"
_UNIT = r"(?:lakhs?|lacs?|crores?)\b"
AMOUNT = re.compile(rf"(?P<rs>(?:\brs\.?|₹|\binr)\s*)?(?P<a>{_N})(?:\s*(?P<ua>{_UNIT}))?"
                    rf"(?:\s*(?:-|–|to)\s*(?:rs\.?\s*|₹\s*)?(?P<b>{_N}))?(?:\s*(?P<u>{_UNIT}))?", re.I)
PERCENT = re.compile(rf"({_N})\s*(?:%|per\s*cent\b|percent\b)", re.I)
TOLERANCE = 0.01                                      # "about Rs 1.23 crore"

def without_example(rule_text: str) -> str:
    """The rule as the model sees it. Its own figures stay; the worked example's do not."""
    return EXAMPLE.sub("", rule_text)

def _num(s: str) -> float:
    return float(s.replace(",", "").rstrip("."))

def _scale(unit: str | None) -> int:
    return 1 if not unit else 10_000_000 if unit.lower().startswith("crore") else 100_000

def amounts(text: str) -> dict[float, str]:
    """{rupees: as written}. Only numbers with a rupee sign or a lakh/crore unit: not years, percentages or rule IDs."""
    out = {}
    for m in AMOUNT.finditer(text.replace("**", "")):
        unit = m["u"] or m["ua"]
        if m["rs"] or unit:
            out.setdefault(_num(m["a"]) * _scale(m["ua"] or unit), m[0].strip())
            if m["b"] and unit:
                out.setdefault(_num(m["b"]) * _scale(unit), m[0].strip())
    return out

def _near(x: float, pool) -> bool:
    return any(abs(x - y) <= TOLERANCE * max(x, 1) for y in pool)

def unexplained(answer: str, question: str, sources: str) -> list[str]:
    """Amounts in the answer that are not in the question or the sources and don't follow from them.
    Follows = a percentage the answer states, of or into a question amount (80% of 55 = 44; 80 at 65% needs 123); the sum of
    two question amounts and a percentage of it (plot 30 + building 60 = 90, 80% = 72: p19); a difference (44 - 40 = 4)."""
    asked = set(amounts(question))
    known = asked | set(amounts(sources))
    shares = {_num(p) / 100 for p in PERCENT.findall(answer)} - {0.0}
    base = asked | {a * s for a in asked for s in shares} | {a / s for a in asked for s in shares}
    sums = {a + b for a in asked for b in asked if a != b}
    ok = known | base | sums | {t * s for t in sums for s in shares} | {abs(a - b) for a in base for b in base}
    # "between ₹30 and ₹75 lakh": the first amount leaves its unit out
    fits = lambda v: _near(v, ok) or (v < 1000 and (_near(v * 100_000, ok) or _near(v * 10_000_000, ok)))
    return [w for v, w in sorted(amounts(answer).items()) if not fits(v)]
