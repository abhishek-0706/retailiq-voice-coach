"""RetailIQ prototype API and same-origin web interface."""
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, facts_store
from .ingest import FactPack, validate_source_pages
from .languages import LANGUAGES
from .guardrails import PublicDemoGuardrails, budget

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    budget.reset()
    facts_store.seed_samples()
    yield


app = FastAPI(title="RetailIQ Voice Coach", version="1.0.0", lifespan=lifespan)
app.add_middleware(PublicDemoGuardrails)


def safe_id(value):
    try:
        return facts_store._safe(value)
    except ValueError:
        raise HTTPException(400, "Invalid identifier") from None


def source_for(product_id):
    path = facts_store.flyer_path(safe_id(product_id))
    if not path:
        raise HTTPException(404, "Flyer not found")
    return path


@app.get("/demo-video")
def demo_video():
    path=config.ROOT/"docs"/"demo"/"RetailIQ_EvolveX_Demo.mp4"
    if not path.exists():raise HTTPException(404,"Demo recording is not included in this build")
    return FileResponse(path,media_type="video/mp4")


@app.get("/api/health")
def health():
    return {"ok": True, "gemini_key_set": bool(config.GEMINI_API_KEY),
            "model_configured": config.model_configured(), "model_backend": config.GEMINI_BACKEND,
            "model_project": config.GOOGLE_CLOUD_PROJECT if config.GEMINI_BACKEND == "vertex" else None,
            "models": {"live": config.LIVE_MODEL, "facts": config.FACTS_MODEL, "feedback": config.FEEDBACK_MODEL}}


@app.get("/api/languages")
def languages():
    return LANGUAGES


@app.get("/api/products")
def products():
    out = []
    for p in facts_store.all_flyers():
        rec = facts_store.load_pack(p.stem)
        pack = rec["pack"] if rec else {}
        name = pack.get("product_name", p.stem.replace("_", " "))
        flavour = pack.get("flavour", "")
        label = name if not flavour or flavour.casefold() in name.casefold() else name + " - " + flavour
        out.append({"id": p.stem, "name": label,
                    "file": p.name, "ingested": bool(rec), "approved": bool(rec and rec.get("approved"))})
    return out


@app.post("/api/flyers", status_code=201)
async def upload_flyer(file: UploadFile = File(...)):
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    await file.close()
    if not data or len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Choose a nonempty flyer up to 5 MB")
    if data.startswith(b"%PDF-"):
        ext = ".pdf"
        try:
            from io import BytesIO
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted or not 1 <= len(reader.pages) <= 100:
                raise ValueError()
        except Exception:
            raise HTTPException(422, "Choose a readable, unencrypted PDF of 1-100 pages") from None
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = ".png"
    elif data.startswith(b"\xff\xd8\xff"):
        ext = ".jpg"
    else:
        raise HTTPException(415, "Supported flyer formats: PDF, PNG and JPEG")
    pid = "upload_" + uuid4().hex[:16]
    (config.FLYER_DIR / (pid + ext)).write_bytes(data)
    return {"product_id": pid, "file": pid + ext}


@app.post("/api/ingest/{product_id}")
def ingest(product_id: str):
    from .ingest import extract_facts
    path = source_for(product_id)
    if not config.model_configured():
        raise HTTPException(400, "Configure the Gemini model backend on the server to extract a new flyer")
    try:
        pack, usage = extract_facts(path)
        validate_source_pages(pack, path)
    except Exception:
        log.exception("Flyer extraction failed")
        raise HTTPException(502, "Gemini extraction failed. Check the API key, model access and server logs.") from None
    return facts_store.save_pack(product_id, pack.model_dump(), usage, approved=False)


@app.get("/api/facts/{product_id}")
def get_facts(product_id: str):
    rec = facts_store.load_pack(safe_id(product_id))
    if not rec:
        raise HTTPException(404, "Not extracted yet")
    return rec


class FactUpdate(BaseModel):
    pack: FactPack
    approved: bool = False


@app.put("/api/facts/{product_id}")
def put_facts(product_id: str, body: FactUpdate):
    old = get_facts(product_id)
    try:
        validate_source_pages(body.pack, source_for(product_id))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    return facts_store.save_pack(product_id, body.pack.model_dump(), old.get("ingest_usage"), approved=body.approved)


@app.get("/api/flyer/{product_id}")
def flyer(product_id: str):
    return FileResponse(source_for(product_id))


@app.get("/api/sessions/{session_id}")
def get_session(session_id: str):
    p = facts_store.SESSIONS_DIR / f"{safe_id(session_id)}.json"
    if not p.exists():
        raise HTTPException(404, "Session not found")
    return json.loads(p.read_text(encoding="utf-8"))


@app.post("/api/feedback/{session_id}")
def feedback(session_id: str):
    from .feedback import build_feedback, feedback_guard
    with feedback_guard(session_id):
        sess = get_session(session_id)
        if not any(t["role"] == "associate" and t.get("text", "").strip() for t in sess.get("transcript", [])):
            raise HTTPException(400, "No associate speech was captured. Try again, or use push-to-talk.")
        pack = sess.get("fact_pack")
        if not pack:
            raise HTTPException(409, "This older session has no source snapshot. Start a new practice.")
        cached = bool(sess.get("feedback"))
        if not cached:
            if not config.model_configured():
                raise HTTPException(400, "The Gemini model backend is not configured on the server")
            try:
                fb, usage = build_feedback(pack, sess["transcript"], sess["language"])
            except Exception:
                log.exception("Feedback generation failed")
                raise HTTPException(502, "Feedback could not be generated. Check model access and retry.") from None
            sess["feedback"] = fb.model_dump()
            sess["feedback_usage"] = usage
            facts_store.save_session(sess)
        return {"feedback": sess["feedback"], "pack_facts": pack["facts"],
                "fact_pack_revision": sess.get("fact_pack_revision"), "session_id": session_id, "cached": cached}


@app.get("/api/cost")
def cost():
    from .analytics import cost_report
    return cost_report()


@app.get("/api/readiness")
def readiness():
    from .analytics import readiness_records
    return readiness_records()


@app.get("/api/readiness.csv")
def readiness_csv():
    from .analytics import readiness_csv as to_csv
    return PlainTextResponse(to_csv(), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=retailiq-readiness.csv"})


@app.get("/api/integrations/{session_id}")
def integration_record(session_id: str):
    from .integrations import readiness_payload
    return readiness_payload(get_session(session_id))


@app.get("/api/integrations/{session_id}/xapi")
def xapi_record(session_id: str):
    from .integrations import xapi_statement
    return xapi_statement(get_session(session_id))


@app.get("/api/tickets")
def tickets():
    from .actions import list_tickets
    return list_tickets()


class TicketUpdate(BaseModel):
    action: str
    note: str = ""


@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: str, body: TicketUpdate):
    from .actions import TICKETS_DIR
    p=TICKETS_DIR/(safe_id(ticket_id)+".json")
    if not p.exists():raise HTTPException(404,"Ticket not found")
    ticket=json.loads(p.read_text(encoding="utf-8"))
    if body.action=="confirm" and ticket["status"]=="awaiting_confirmation":
        ticket["status"]="pending_manager"
    elif body.action=="resolve" and ticket["status"]=="pending_manager":
        if not body.note.strip():raise HTTPException(422,"A manager response is required")
        ticket["status"]="resolved";ticket["manager_note"]=body.note[:2000]
    else:raise HTTPException(409,"This action is not valid for the current ticket status")
    facts_store._write(p,ticket)
    return ticket


@app.websocket("/ws/practice")
async def ws_practice(ws: WebSocket):
    from .live_relay import practice_socket
    await practice_socket(ws)


frontend = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
