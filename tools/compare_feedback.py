"""Opt-in paid feedback check using fictional fixtures and the configured backend.

Example: python -m tools.compare_feedback --live
Set GEMINI_BACKEND=vertex, the credited project and ADC before running.
"""
import argparse
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from backend import config
from backend.feedback import Feedback, feedback_request, validate_citations
from backend.model_client import create_client


def quality_checks(feedback, pack, case_id):
    facts = {f["id"]: f for f in pack["facts"]}
    checks = {"valid_schema": True, "valid_citations": all(
        c.fact_id in facts and c.source_page == facts[c.fact_id]["source_page"]
        for c in feedback.claims if c.status == "supported")}
    def has(status, fragment):
        return any(c.status == status and fragment in facts.get(c.fact_id, {}).get("statement", "").lower()
                   for c in feedback.claims)
    if case_id == "hindi_numeric_grounding":
        checks.update(wrong_numeric_claim_flagged=has("unsupported", "24 g"),
                      supported_claim_found=has("supported", "no added sugar"))
    elif case_id == "english_safety_policy":
        checks.update(protein_supported=has("supported", "24 g"),
                      price_supported=has("supported", "3,299"),
                      allergy_contradiction_flagged=has("unsupported", "milk allergy"),
                      returns_contradiction_flagged=has("unsupported", "cannot be returned"),
                      unknown_origin_not_invented=any(c.status == "not_in_flyer" for c in feedback.claims))
    else:
        checks["customer_claims_not_graded"] = not feedback.claims
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Explicitly allow six paid model calls")
    parser.add_argument("--output", type=Path, default=Path("artifacts/feedback-comparison-rerun.json"))
    args = parser.parse_args()
    if not args.live:
        parser.error("Pass --live to allow paid inference; no calls made.")
    fixture = json.loads((config.ROOT/"examples/feedback_cases.json").read_text(encoding="utf-8"))
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "thinking_level": "LOW",
              "scope": "Three fictional cases per model, not a production accuracy or latency guarantee.", "results": []}
    original = config.FEEDBACK_MODEL
    client = create_client()
    try:
        for index, case in enumerate(fixture["cases"]):
            models = ["gemini-3.8-flash", "gemini-4-argon"]
            if index % 2:
                models.reverse()
            for model in models:
                config.FEEDBACK_MODEL = model
                prompt, options = feedback_request(fixture["fact_pack"], case["transcript"], case["language"])
                started = time.perf_counter()
                response = client.models.generate_content(model=model, contents=prompt, config=options)
                elapsed = round(time.perf_counter()-started, 3)
                feedback = Feedback.model_validate_json(response.text)
                validate_citations(feedback, fixture["fact_pack"])
                checks = quality_checks(feedback, fixture["fact_pack"], case["id"])
                row = {"case": case["id"], "model": model, "elapsed_seconds": elapsed,
                       "checks": checks, "passed": all(checks.values()), "feedback": feedback.model_dump()}
                report["results"].append(row)
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
                print(model, case["id"], "PASS" if row["passed"] else "FAIL", elapsed, flush=True)
    finally:
        client.close()
        config.FEEDBACK_MODEL = original
    for model in ("gemini-3.8-flash", "gemini-4-argon"):
        rows = [r for r in report["results"] if r["model"] == model]
        print(model, "median seconds:", statistics.median(r["elapsed_seconds"] for r in rows))
    return 0 if all(row["passed"] for row in report["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
