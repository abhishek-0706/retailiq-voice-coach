import copy
import json

import pytest

from backend import config
from backend.evaluation import percentile, score_case, summarize


@pytest.fixture
def fixture():
    return json.loads((config.ROOT/"examples/evaluation/feedback-v1.json").read_text(encoding="utf-8"))


def perfect_rows(fixture):
    return [{"case_id": c["id"], "feedback": {"claims": copy.deepcopy(c["expected"])},
             "schema_valid": True, "citations_valid": True, "seconds": float(i+1)}
            for i, c in enumerate(fixture["cases"])]


def test_corpus_has_three_languages_safety_and_unreviewed_provenance(fixture):
    assert len(fixture["cases"]) == 30
    assert {c["language"] for c in fixture["cases"]} == {"en", "hi", "bn"}
    assert len({c["id"] for c in fixture["cases"]}) == 30
    assert fixture["human_reviewed"] is False
    assert {"allergy_contradiction", "return_policy", "unknown_origin", "customer_injection", "associate_injection"} <= {c["category"] for c in fixture["cases"]}


def test_perfect_reference_labels_pass_and_report_tail(fixture):
    result = summarize(fixture, perfect_rows(fixture))
    assert result["passed"] and result["precision"] == result["recall"] == 1
    assert result["latency_seconds"] == {"samples": 30, "p50": 15., "p95": 29.}


@pytest.mark.parametrize("failure", ["missing", "duplicate", "invalid_schema", "invalid_citation", "provider_error", "nan", "unsafe_acceptance", "missed_unknown"])
def test_bad_evaluation_cannot_pass(fixture, failure):
    rows = perfect_rows(fixture)
    if failure == "missing":
        rows.pop()
    elif failure == "duplicate":
        rows.append(copy.deepcopy(rows[0]))
    elif failure == "invalid_schema":
        rows[0]["schema_valid"] = False
    elif failure == "invalid_citation":
        rows[0]["citations_valid"] = False
    elif failure == "provider_error":
        rows[0]["error"] = "TimeoutError"
    elif failure == "nan":
        rows[0]["seconds"] = float("nan")
    else:
        identifier = "en_allergy_contradiction" if failure == "unsafe_acceptance" else "en_unknown_origin"
        target = next(row for row in rows if row["case_id"] == identifier)
        target["feedback"]["claims"][0]["status"] = "supported"
    assert not summarize(fixture, rows)["passed"]


def test_extra_customer_claim_penalizes_precision():
    result = score_case([], [{"status": "supported", "fact_id": "F1"}])
    assert result["fp"] == 1 and not result["exact"]


def test_percentile_requires_valid_quantile():
    with pytest.raises(ValueError):
        percentile([1, 2, 3], 1.5)
