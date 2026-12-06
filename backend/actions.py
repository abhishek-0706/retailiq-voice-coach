"""A local CRM adapter: real persistent tickets, without external customer systems."""
import json
from datetime import datetime, timezone
from uuid import uuid4
from . import config, facts_store

TICKETS_DIR=config.DATA_DIR/"tickets"
TICKETS_DIR.mkdir(parents=True,exist_ok=True)

TOOL_DECLARATIONS=[
    {"name":"retrieve_product_evidence","description":"Retrieve approved product facts with exact flyer quotes and pages. Use before answering factual product questions.",
     "parameters":{"type":"OBJECT","properties":{"query":{"type":"STRING","description":"Short English keywords matching the flyer, for example return, protein, price or warranty"}},"required":["query"]}},
    {"name":"raise_clarification_ticket","description":"After the associate explicitly confirms, create a persistent product-clarification ticket for a human manager. Never claim a ticket exists until this tool returns success.",
     "parameters":{"type":"OBJECT","properties":{"question":{"type":"STRING"},"reason":{"type":"STRING"}},"required":["question","reason"]}}
]


def execute_tool(name,args,context):
    if name=="retrieve_product_evidence":
        query=str(args.get("query",""))[:500].casefold()
        facts=context["pack"]["facts"]
        stop={"the","is","a","an","what","how","of","for","this","product","policy","does","it","have","can","you","tell","me","about"}
        terms=[word.strip("?.,") for word in query.split() if word not in stop]
        ranked=sorted(facts,key=lambda f:sum(w in (f.get("category","")+" "+f["statement"]+" "+f["source_quote"]).casefold() for w in terms),reverse=True)
        return {"product_id":context["product_id"],"source_revision":context["revision"],
                "facts":ranked[:80],"not_stated":context["pack"].get("missing_info",[])}
    if name=="raise_clarification_ticket":
        if context.get("mode")!="assist":
            return {"error":"Ticket creation is available in frontline-assist mode only"}
        question=str(args.get("question","")).strip()[:1000]
        reason=str(args.get("reason","")).strip()[:1000]
        if not question or not reason:return {"error":"Question and reason are required"}
        ticket={"ticket_id":"RQ-"+uuid4().hex[:10].upper(),"product_id":context["product_id"],
                "learner_id":context["learner_id"],"language":context["language"],
                "question":question,"reason":reason,"status":"awaiting_confirmation",
                "source_revision":context["revision"],"created_at":datetime.now(timezone.utc).isoformat()}
        # A visible UI confirmation is required before committing the handoff.
        facts_store._write(TICKETS_DIR/(ticket["ticket_id"]+".json"),ticket)
        return {"ticket_id":ticket["ticket_id"],"status":ticket["status"],
                "message":"Draft created. The associate must confirm the handoff in the interface before it reaches the manager queue."}
    return {"error":"Unknown tool"}


def list_tickets():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(TICKETS_DIR.glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)]
