"""Bounded integration test against the actual Gemini APIs; uses a labelled synthetic transcript."""
import asyncio,json,time
from pathlib import Path
import httpx
import websockets

BASE="http://127.0.0.1:8080"
ROOT=Path(__file__).resolve().parent.parent

async def main():
    report={"voice":{},"extraction":{},"feedback":{}}
    async with httpx.AsyncClient(timeout=90) as c:
        products=(await c.get(BASE+"/api/products")).json()
        pid="PureFuel_Whey_Matcha"
        rec=(await c.get(BASE+"/api/facts/"+pid)).json()
        approved=await c.put(BASE+"/api/facts/"+pid,json={"pack":rec["pack"],"approved":True});approved.raise_for_status()
        async with websockets.connect("ws://127.0.0.1:8080/ws/practice") as ws:
            await ws.send(json.dumps({"product_id":pid,"language":"ta","mode":"practice","learner_id":"integration-check"}))
            audio=0;transcript=[];sid=None
            async with asyncio.timeout(55):
                while True:
                    m=await ws.recv()
                    if isinstance(m,bytes):audio+=len(m);continue
                    event=json.loads(m)
                    if event["type"]=="error":raise RuntimeError(event["message"])
                    if event["type"]=="transcript":transcript.append(event["text"])
                    if event["type"]=="customer_turn_complete":await ws.send(json.dumps({"type":"end"}))
                    if event["type"]=="ended":sid=event["session_id"];break
            report["voice"]={"language":"ta","audio_bytes":audio,"transcript":"".join(transcript),"session_saved":bool(sid)}
            assert audio>1000 and transcript and sid
        # Actual extraction, not a seed fact-pack shortcut.
        extraction=await c.post(BASE+"/api/ingest/"+pid);extraction.raise_for_status()
        report["extraction"]={"facts":len(extraction.json()["pack"]["facts"]),"model":extraction.json()["ingest_usage"]["model"]}
    # Clearly labelled synthetic speech content tests correct/contradictory/unstated claims.
    from backend import facts_store
    from backend.feedback import build_feedback
    pack=rec["pack"]
    turns=[{"role":"customer","text":"What are the price and protein content?"},
           {"role":"associate","text":"PureFuel Whey Protein Matcha has 24 g protein per scoop. It costs Rs 3,299 per 1 kg. It has 99 g protein per scoop and stays fresh for 12 months after opening."}]
    fb,usage=await asyncio.to_thread(build_feedback,pack,turns,"en")
    statuses={x.status for x in fb.claims}
    assert "supported" in statuses and ("unsupported" in statuses or "not_in_flyer" in statuses)
    report["feedback"]={"model":usage["model"],"claims":[x.model_dump() for x in fb.claims],"usage":usage,"synthetic_transcript":True}
    out=ROOT/"docs/validation";out.mkdir(parents=True,exist_ok=True)
    (out/"live-flow-results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=True))

if __name__=="__main__":asyncio.run(main())
