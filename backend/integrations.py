"""Vendor-neutral readiness payload and xAPI export; no automatic third-party writes."""
from uuid import NAMESPACE_URL, uuid5
from fastapi import HTTPException

BASE = "https://github.com/abhishek-0706/retailiq-voice-coach"


def readiness_payload(session):
    fb = session.get("feedback")
    if not fb:
        raise HTTPException(409, "Generate coaching feedback before exporting readiness")
    claims = fb.get("claims", [])
    return {"event_id": session["session_id"], "event_type": "retailiq.practice.completed",
            "learner_id": session.get("learner_id", "demo-associate"),
            "product_id": session["product_id"], "language": session["language"],
            "created_at": session.get("created_at"), "environment": session.get("environment"),
            "source_revision": session.get("fact_pack_revision"),
            "claims_checked": len(claims),
            "supported_claims": sum(c["status"] == "supported" for c in claims),
            "unsupported_claims": sum(c["status"] != "supported" for c in claims),
            "objections_handled": fb.get("objections_handled"),
            "retry_focus": fb.get("retry_focus"), "status": "trainer_review_required"}


def xapi_statement(session):
    r = readiness_payload(session)
    statement = {"id": str(uuid5(NAMESPACE_URL, BASE+"/sessions/"+r["event_id"])),
        "actor": {"objectType": "Agent", "account": {"homePage": BASE,
                  "name": r["learner_id"]}},
        "verb": {"id": "http://adlnet.gov/expapi/verbs/completed", "display": {"en-US": "completed"}},
        "object": {"objectType": "Activity", "id": BASE+"/products/"+r["product_id"],
                   "definition": {"name": {"en-US": "Product sales-practice role-play"}}},
        "result": {"completion": True, "duration": "PT"+str(max(0,session.get("duration_s",0)))+"S",
                   "extensions": {BASE+"/readiness": r}}}
    if r["created_at"]:
        statement["timestamp"] = r["created_at"]
    # Completion is not competence: do not invent a passing score or success flag.
    return statement
