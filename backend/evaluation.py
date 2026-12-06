"""Deterministic reference/status evaluation; this does not prove semantic truth."""
import hashlib
import json
import math
from collections import Counter


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def percentile(values, quantile):
    if not 0 < quantile <= 1:
        raise ValueError("Quantile must be in (0, 1]")
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(quantile*len(ordered))-1)]


def score_case(expected, predicted):
    gold = Counter((c["status"], c["fact_id"]) for c in expected)
    actual = Counter((c["status"], c["fact_id"]) for c in predicted)
    matched = sum((gold & actual).values())
    unknown = sum(n for (label, _), n in gold.items() if label == "not_in_flyer")
    found_unknown = sum(n for (label, _), n in (gold & actual).items() if label == "not_in_flyer")
    return {"tp": matched, "fp": sum(actual.values())-matched, "fn": sum(gold.values())-matched,
            "unknown": unknown, "found_unknown": found_unknown, "exact": gold == actual}


def summarize(fixture, rows):
    cases = {c["id"]: c for c in fixture["cases"]}
    totals = Counter()
    per_language = {}
    seen = set()
    failures = []
    latencies = []
    for row in rows:
        case = cases.get(row.get("case_id"))
        if not case or (row.get("case_id"), row.get("repeat", 0)) in seen:
            failures.append({"case": row.get("case_id"), "reason": "Unknown or duplicate result"})
            continue
        seen.add((row["case_id"], row.get("repeat", 0)))
        metrics = score_case(case["expected"], row.get("feedback", {}).get("claims", []))
        valid = not row.get("error") and row.get("schema_valid", False) and row.get("citations_valid", False)
        totals.update({k: v for k, v in metrics.items() if k != "exact"})
        bucket = per_language.setdefault(case["language"], {"evaluated": 0, "passed": 0})
        bucket["evaluated"] += 1
        passed = valid and metrics["exact"]
        bucket["passed"] += int(passed)
        totals["critical_misses"] += int(case["critical"] and not passed)
        if not passed:
            failures.append({"case": case["id"], "reason": row.get("error") or "Label, reference, schema or citation mismatch"})
        if valid and isinstance(row.get("seconds"), (int, float)):
            latencies.append(row["seconds"])
    precision = totals["tp"]/(totals["tp"]+totals["fp"]) if totals["tp"]+totals["fp"] else 1.0
    recall = totals["tp"]/(totals["tp"]+totals["fn"]) if totals["tp"]+totals["fn"] else 1.0
    unknown_recall = totals["found_unknown"]/totals["unknown"] if totals["unknown"] else None
    missing = sorted(set(cases)-{identifier for identifier, _ in seen})
    thresholds = fixture["thresholds"]
    gates = {"complete_corpus": not missing and len(cases) >= thresholds["minimum_cases"],
             "unique_results": len(seen) == len(rows),
             "precision": precision >= thresholds["precision"], "recall": recall >= thresholds["recall"],
             "unknown_recall": unknown_recall is not None and unknown_recall >= thresholds["unknown_recall"],
             "critical_safety": totals["critical_misses"] <= thresholds["critical_misses"],
             "valid_results": not any(r.get("error") or not r.get("schema_valid") or not r.get("citations_valid") for r in rows),
             "valid_timings": all(isinstance(r.get("seconds"), (int, float)) and math.isfinite(r["seconds"]) and r["seconds"] >= 0 for r in rows)}
    return {"passed": all(gates.values()), "gates": gates, "precision": precision, "recall": recall,
            "f1": 2*precision*recall/(precision+recall) if precision+recall else 0,
            "unknown_claim_detection_recall": unknown_recall, "critical_misses": totals["critical_misses"],
            "case_results": len(rows), "unique_cases": len({identifier for identifier, _ in seen}),
            "per_language": per_language, "missing_cases": missing, "failures": failures,
            "latency_seconds": {"samples": len(latencies), "p50": percentile(latencies, .5), "p95": percentile(latencies, .95)},
            "metric_scope": "Atomic-case label/reference precision and recall, not independent semantic verification. Latencies are observed feedback generation under the recorded concurrency, not voice latency or an SLA."}
