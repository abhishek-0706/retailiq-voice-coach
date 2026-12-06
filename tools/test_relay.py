"""Headless end-to-end test: ingest -> approve -> websocket practice session (no mic). Usage: python -m tools.test_relay [lang]"""
import os
if os.environ.get("RETAILIQ_RUN_LIVE_TESTS") != "1":
    raise SystemExit("Explicit live test only: set RETAILIQ_RUN_LIVE_TESTS=1 to call Gemini.")

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient

from backend.main import app

lang = sys.argv[1] if len(sys.argv) > 1 else "ta"
pid = "PureFuel_Whey_Matcha"
c = TestClient(app)

rec = c.get(f"/api/facts/{pid}")
if rec.status_code == 404:
    rec = c.post(f"/api/ingest/{pid}")
rec = rec.json()
rec = c.put(f"/api/facts/{pid}", json={"pack": rec["pack"], "approved": True}).json()
print("approved:", rec["approved"], "facts:", len(rec["pack"]["facts"]))

audio = 0
text = []
with c.websocket_connect("/ws/practice") as ws:
    ws.send_text(json.dumps({"product_id": pid, "language": lang, "scenario": "price"}))
    t0 = time.time()
    while time.time() - t0 < 25:
        m = ws.receive()
        if m.get("bytes"):
            audio += len(m["bytes"])
            continue
        d = json.loads(m["text"])
        if d["type"] in ("ready", "error"):
            print(d)
        if d["type"] == "transcript":
            text.append(d["text"])
        if d["type"] == "ended":
            break
        if audio > 150000 and time.time() - t0 > 12:
            ws.send_text(json.dumps({"type": "end"}))
print("audio bytes:", audio)
print("customer said:", "".join(text))
sessions = sorted((Path(__file__).resolve().parent.parent / "data" / "sessions").glob("*.json"))
print("saved session:", sessions[-1].name if sessions else None)
