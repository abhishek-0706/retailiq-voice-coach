"""Per-session unit cost and associate readiness records (LMS/CRM-ready export)."""
import csv
import io
import json
from datetime import datetime

from . import facts_store
from .economics import live_cost, text_cost, text_rates, planning_scenario, PRICING_SOURCE, VERIFIED_ON, LIVE_RATES, TEXT_RATES


def _sessions() -> list[dict]:
    out = []
    for p in sorted(facts_store.SESSIONS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    # Feedback writes change file mtime; attempts follow when practice occurred.
    def practice_time(session):
        try:
            return datetime.fromisoformat(session.get("created_at", "")).timestamp()
        except (ValueError, TypeError, OverflowError):
            return 0
    return sorted(out, key=practice_time)


def cost_report() -> dict:
    plan = planning_scenario()
    rows = []
    for s in _sessions():
        live = s.get("live_usage", {}) or {}
        fb = s.get("feedback_usage", {}) or {}
        c_live, c_fb = live_cost(s), text_cost(fb)
        total = c_live+c_fb if c_live is not None and c_fb is not None else None
        rows.append({
            "session_id": s.get("session_id"),
            "product_id": s.get("product_id"),
            "language": s.get("language"),
            "duration_s": s.get("duration_s"),
            "live_tokens": live.get("total_tokens", 0),
            "feedback_tokens": (fb.get("prompt_tokens", 0) + fb.get("output_tokens", 0)),
            "cost_live_usd": round(c_live, 6) if c_live is not None else None,
            "cost_feedback_usd": round(c_fb, 6) if c_fb is not None else None,
            "cost_total_usd": round(total, 6) if total is not None else None,
            "completed_with_feedback": "feedback" in s,
        })
    done = [r for r in rows if r["completed_with_feedback"]]
    return {
        "rates_configured": plan["rates_configured"],
        "planning_scenario": plan,
        "pricing_source": PRICING_SOURCE, "rates_verified_on": VERIFIED_ON,
        "estimate_basis": "Measured streamed-audio duration plus model-reported feedback tokens. Live text/context, hosting and ingestion excluded from session estimates.",
        "published_rates": {"live": LIVE_RATES, "text_per_million": {**TEXT_RATES, "gemini-3.8-flash": text_rates("gemini-3.8-flash")}},
        "note": "Estimates use published paid-tier rates, not a billing invoice. Unknown models show no estimate. Planning assumptions are separate from measured session usage.",
        "sessions": rows,
        "avg_cost_per_completed_practice_usd": round(sum(r["cost_total_usd"] for r in done if r["cost_total_usd"] is not None) / len([r for r in done if r["cost_total_usd"] is not None]), 6) if any(r["cost_total_usd"] is not None for r in done) else None,
        "completed_practices": len(done),
    }


def readiness_records() -> list[dict]:
    recs = []
    for s in _sessions():
        fb = s.get("feedback")
        if not fb:
            continue
        claims = fb.get("claims", [])
        supported = sum(1 for c in claims if c["status"] == "supported")
        recs.append({
            "session_id": s["session_id"],
            "learner_id": s.get("learner_id", "demo-associate"),
            "created_at": s.get("created_at", ""),
            "environment": s.get("environment", "unknown"),
            "push_to_talk": s.get("push_to_talk", False),
            "fact_pack_revision": s.get("fact_pack_revision", ""),
            "status": "trainer_review_required",
            "retry_focus": fb.get("retry_focus", ""),
            "product_id": s["product_id"],
            "language": s["language"],
            "fact_accuracy_pct": round(100 * supported / len(claims)) if claims else None,
            "claims_checked": len(claims),
            "unsupported_claims": sum(1 for c in claims if c["status"] != "supported"),
            "objections_handled": fb.get("objections_handled"),
            "benefit_explanation_score": fb.get("benefit_explanation_score"),
            "duration_s": s.get("duration_s"),
        })
    # attempt number per product+language, so trend is visible
    seen: dict = {}
    for r in recs:
        k = (r["learner_id"], r["product_id"], r["language"])
        seen[k] = seen.get(k, 0) + 1
        r["attempt"] = seen[k]
    return recs


def readiness_csv() -> str:
    recs = readiness_records()
    buf = io.StringIO()
    cols = ["session_id", "learner_id", "created_at", "environment", "push_to_talk", "fact_pack_revision", "status", "retry_focus", "product_id", "language", "attempt", "fact_accuracy_pct", "claims_checked",
            "unsupported_claims", "objections_handled", "benefit_explanation_score", "duration_s"]
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    # Defend spreadsheet imports from formula injection in model-generated feedback.
    safe = [{k: ("'"+v if isinstance(v, str) and
                 (v.startswith(("\t", "\r", "\n")) or v.lstrip().startswith(("=", "+", "-", "@"))) else v)
             for k, v in row.items()} for row in recs]
    w.writerows(safe)
    return buf.getvalue()
