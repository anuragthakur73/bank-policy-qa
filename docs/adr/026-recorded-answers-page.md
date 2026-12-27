# ADR-026: A public page of recorded answers

Date: 27 Dec 2026 · Status: accepted (Anurag, 27 Dec 2026)

## Decision
Publish one static page (`gallery/index.html`, GitHub Pages) with twelve recorded answers: four from the policy, five
where the assistant asks, refuses, masks or rewrites, and three that went wrong. No model call, key or cost.

- The answers are complete and unedited. `gallery/recorded.json` was copied once from the app's log, because the
  stored reports keep only the first 400 characters. A test compares each answer with its report. One, the wrong
  LTV of 25 Nov, has no report; `eval/reports/failures.md` describes it.
- Rule texts are as they stood when the answers were recorded. Answers about the LAP credit score are left out, because
  that rule has changed since.
- RBI paragraphs are named, not linked. RBI's website terms ask for permission before deep links (ADR-003) and none
  has been sought. The app itself keeps its links.

## Found while choosing the answers
p01 in the last run (28 Nov, 15:50) states a plot price of Rs 20 lakh that the question never gives. It comes from the
worked example inside DB-HL-032. The checker only warned about the figures, and `answer_ok` passed on "80%". Not
fixed. Fix ideas: keep worked examples out of the text sent to the model, and test on questions whose figures
differ from the rule's example.

## Alternatives considered
1. Host the Streamlit app: every visitor would cost money and need limits on use.
2. Publish all 77 answers: longer to read, and the scores are already in `docs/eval/index.html`.
