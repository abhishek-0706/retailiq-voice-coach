"""Versioned live evaluation and paid-call-free CI replay. A failed gate exits 1."""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from backend import config
from backend.evaluation import digest, summarize
from backend.feedback import Feedback, build_feedback, feedback_request

ROOT = Path(__file__).resolve().parents[1]


def contract(fixture, model):
    original = config.FEEDBACK_MODEL
    try:
        config.FEEDBACK_MODEL = model
        requests = []
        for case in fixture["cases"]:
            prompt, options = feedback_request(fixture["fact_pack"], case["transcript"], case["language"])
            requests.append({"id": case["id"], "prompt": prompt, "options": options.model_dump(mode="json", exclude_none=True)})
        return digest({"model": model, "requests": requests})
    finally:
        config.FEEDBACK_MODEL = original


def run_case(fixture, case, repeat):
    started = time.perf_counter()
    row = {"case_id": case["id"], "repeat": repeat}
    try:
        feedback, usage = build_feedback(fixture["fact_pack"], case["transcript"], case["language"])
        facts = {f["id"]: f for f in fixture["fact_pack"]["facts"]}
        row.update(feedback=feedback.model_dump(), usage=usage, schema_valid=True,
                   citations_valid=all(c.fact_id in facts and c.source_page == facts[c.fact_id]["source_page"] for c in feedback.claims if c.status in {"supported", "unsupported"}))
    except Exception as exc:
        row.update(error=type(exc).__name__, schema_valid=False, citations_valid=False)
    row["seconds"] = round(time.perf_counter()-started, 3)
    return row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT/"examples/evaluation/feedback-v1.json")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"artifacts/feedback-evaluation-results.json")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--concurrency", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--max-calls", type=int, default=30)
    parser.add_argument("--require-human-review", action="store_true")
    parser.add_argument("--expected-model", help="Replay model; defaults to the documented hosted feedback model")
    args = parser.parse_args(argv)
    fixture = json.loads(args.dataset.read_text(encoding="utf-8"))
    if args.require_human_review and not fixture.get("human_reviewed"):
        parser.error("Dataset has no independent human-review signoff; release blocked.")
    if args.replay:
        report = json.loads(args.replay.read_text(encoding="utf-8"))
        deployment = json.loads((ROOT/"docs/deployment.json").read_text(encoding="utf-8"))
        if report["model"] != (args.expected_model or deployment["feedback_model"]):
            parser.error("Recorded model differs from the hosted model. Run fresh live evaluations.")
        if report.get("dataset_sha256") != digest(fixture) or report.get("contract_sha256") != contract(fixture, report["model"]):
            parser.error("Dataset, prompt, model or generation settings changed. Run fresh live evaluations.")
        for row in report["results"]:
            if not row.get("error"):
                feedback = Feedback.model_validate(row["feedback"])
                facts = {f["id"]: f for f in fixture["fact_pack"]["facts"]}
                row["schema_valid"] = True
                row["citations_valid"] = all(c.fact_id in facts and c.source_page == facts[c.fact_id]["source_page"] if c.status in {"supported", "unsupported"} else not c.fact_id and c.source_page == 0 for c in feedback.claims)
        report["summary"] = summarize(fixture, report["results"])
    else:
        count = len(fixture["cases"])*args.repeat
        if args.repeat < 1 or count > min(args.max_calls, 90):
            parser.error("Paid-call limit exceeded; explicitly set --max-calls, up to 90.")
        report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "origin": "live",
                  "model": config.FEEDBACK_MODEL, "dataset_version": fixture["version"],
                  "dataset_sha256": digest(fixture), "contract_sha256": contract(fixture, config.FEEDBACK_MODEL),
                  "human_reviewed": fixture["human_reviewed"], "concurrency": args.concurrency,
                  "provenance": fixture["provenance"], "results": []}
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            jobs = [pool.submit(run_case, fixture, case, repeat) for repeat in range(args.repeat) for case in fixture["cases"]]
            for job in as_completed(jobs):
                row = job.result()
                report["results"].append(row)
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
                print(row["case_id"], "ERROR" if row.get("error") else "recorded", row["seconds"], flush=True)
        report["summary"] = summarize(fixture, report["results"])
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0 if report["summary"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
