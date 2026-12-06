"""Real Gemini relay action test with a labelled synthetic microphone recording."""
import asyncio,json,wave,time
from pathlib import Path
import httpx,websockets
ROOT=Path(__file__).resolve().parent.parent

async def main():
    pid="PureFuel_Whey_Matcha"
    async with httpx.AsyncClient(timeout=40) as c:
        pack=(await c.get("http://127.0.0.1:8080/api/facts/"+pid)).json()["pack"]
        (await c.put("http://127.0.0.1:8080/api/facts/"+pid,json={"pack":pack,"approved":True})).raise_for_status()
    with wave.open(str(ROOT/"artifacts/audio/associate.wav"),"rb") as w:audio=w.readframes(w.getnframes())
    report={"synthetic_microphone_input":True,"language":"hi","events":[],"actions":[],"audio_bytes":0,"interruptions":0}
    async with websockets.connect("ws://127.0.0.1:8080/ws/practice") as ws:
        await ws.send(json.dumps({"product_id":pid,"language":"hi","mode":"assist","learner_id":"handoff-check"}))
        async def send_audio():
            await asyncio.sleep(2)
            for pos in range(0,len(audio),3200):
                await ws.send(audio[pos:pos+3200]);await asyncio.sleep(.1)
            await ws.send(json.dumps({"type":"audio_stream_end"}))
        sender=None
        async with asyncio.timeout(65):
            while True:
                event=await ws.recv()
                if isinstance(event,bytes):report["audio_bytes"]+=len(event);continue
                m=json.loads(event)
                if m["type"]=="ready":sender=asyncio.create_task(send_audio())
                if m["type"]=="error":raise RuntimeError(m["message"])
                if m["type"]=="transcript":report["events"].append({"role":m["role"],"text":m["text"]})
                if m["type"]=="interrupted":report["interruptions"]+=1
                if m["type"]=="action":
                    report["actions"].append({"name":m["name"],"result":m["result"]})
                    if m["name"]=="raise_clarification_ticket" and m["result"].get("ticket_id"):
                        await ws.send(json.dumps({"type":"end"}))
                if m["type"]=="ended":report["session_id"]=m["session_id"];break
        if sender:sender.cancel()
    assert any(x["name"]=="retrieve_product_evidence" for x in report["actions"]),"No evidence retrieval"
    ticket=next((x["result"] for x in report["actions"] if x["name"]=="raise_clarification_ticket"),None)
    assert ticket and ticket["status"]=="awaiting_confirmation","No voice-triggered clarification draft"
    async with httpx.AsyncClient(timeout=20) as c:
        res=await c.patch("http://127.0.0.1:8080/api/tickets/"+ticket["ticket_id"],json={"action":"confirm"})
        report["confirmed_status"]=res.json()["status"];assert report["confirmed_status"]=="pending_manager"
    out=ROOT/"docs/validation";out.mkdir(parents=True,exist_ok=True)
    (out/"live-handoff-results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=True))

if __name__=="__main__":asyncio.run(main())
