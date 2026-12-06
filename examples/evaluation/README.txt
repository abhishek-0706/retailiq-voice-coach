RETAILIQ EVALUATION V1

Corpus: 30 synthetic author-labelled cases, one fictional product, English/Hindi/Bengali. Independent human review and real-store validation are pending. Expected labels are never included in model prompts.

Paid live run (configure Vertex project + ADC first):
python -m tools.evaluate_feedback --live --concurrency 3 --max-calls 30

Repeated runs, paid opt-in, up to 90 calls:
python -m tools.evaluate_feedback --live --repeat 3 --max-calls 90

CI replay, no inference calls:
python -m tools.evaluate_feedback --replay docs/validation/feedback-evaluation-results.json

Strict signoff, currently expected to block:
python -m tools.evaluate_feedback --replay docs/validation/feedback-evaluation-results.json --require-human-review

A failed gate returns nonzero. Thresholds: precision/recall >= 0.95, unknown detection recall 1.0, no critical misses, complete corpus, no duplicate or invalid results. The report model must match docs/deployment.json; the corpus and rendered generation contract must match their recorded hashes. Re-run live evaluations after changing the model, prompts, settings or corpus.

Precision/recall match atomic reference/status labels; they do not independently prove semantic truth or validate a human training score. A valid source reference alone is not proof that a paraphrase is correct. A fluent reviewer must check all three languages and source evidence before setting human_reviewed=true.

Recorded p50/p95 summarize successful feedback-generation requests at the report concurrency. They are exploratory samples, not a voice latency benchmark, a field result or a service guarantee. Schema/provider errors are recorded as failures. CI replay checks saved live observations; it does not continuously query the changing hosted model.
