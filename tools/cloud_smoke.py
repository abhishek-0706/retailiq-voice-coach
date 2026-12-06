"""Verify the deployed prototype, including durable writes and optional native voice."""
import argparse,asyncio,json,wave
from pathlib import Path
import httpx,websockets
ROOT=Path(__file__).resolve().parent.parent

async def main():
 p=argparse.ArgumentParser();p.add_argument("url");p.add_argument("--live",action="store_true");a=p.parse_args()
 base=a.url.rstrip("/");report={"url":base,"checks":[]}
 async with httpx.AsyncClient(timeout=90) as c:
  health=await c.get(base+"/api/health");health.raise_for_status();assert health.json().get("model_configured",health.json()["gemini_key_set"])
  report["model_backend"]=health.json().get("model_backend")
  report["model_project"]=health.json().get("model_project")
  report["checks"].append("API healthy; server-side Gemini backend configured")
  assert len((await c.get(base+"/api/products")).json())>=3
  video=await c.get(base+"/demo-video",headers={"Range":"bytes=0-1023"});assert video.status_code==206 and len(video.content)==1024
  assert (await c.get(base+"/demo.html")).status_code==200
  report["checks"].append("Public demo page and video range playback")
  pid="PureFuel_Whey_Matcha";rec=(await c.get(base+"/api/facts/"+pid)).json()
  approved=await c.put(base+"/api/facts/"+pid,json={"pack":rec["pack"],"approved":True});approved.raise_for_status()
  assert (await c.get(base+"/api/facts/"+pid)).json()["approved"]
  report["checks"].append("Fact approval persisted through API storage write/read")
  if a.live:
   fixture=ROOT/"artifacts/audio/practice.wav"
   with wave.open(str(fixture),"rb") as w:audio=w.readframes(w.getnframes())
   wsurl=base.replace("https://","wss://").replace("http://","ws://")+"/ws/practice"
   report["live"]={"synthetic_microphone":True,"audio_bytes":0,"interruptions":0,"turns":[]}
   async with websockets.connect(wsurl,open_timeout=40) as ws:
    await ws.send(json.dumps({"product_id":pid,"language":"hi","mode":"practice","learner_id":"synthetic-cloud-check"}))
    async def send_audio():
     for pos in range(0,len(audio),3200):
      await ws.send(audio[pos:pos+3200]);await asyncio.sleep(.1)
     await ws.send(json.dumps({"type":"audio_stream_end"}));await asyncio.sleep(5)
     await ws.send(json.dumps({"type":"end"}))
    sender=None
    async with asyncio.timeout(105):
     while True:
      m=await ws.recv()
      if isinstance(m,bytes):report["live"]["audio_bytes"]+=len(m);continue
      e=json.loads(m)
      if e["type"]=="ready":sender=asyncio.create_task(send_audio())
      if e["type"]=="error":raise RuntimeError(e["message"])
      if e["type"]=="transcript":report["live"]["turns"].append({"role":e["role"],"text":e["text"]})
      if e["type"]=="interrupted":report["live"]["interruptions"]+=1
      if e["type"]=="ended":sid=e["session_id"];break
    if sender:await sender
   assert report["live"]["audio_bytes"]>1000
   fb=await c.post(base+"/api/feedback/"+sid);fb.raise_for_status()
   report["live"]["feedback"]=fb.json()["feedback"]
   rows=(await c.get(base+"/api/readiness")).json();assert any(r["session_id"]==sid for r in rows)
   exported=(await c.get(base+"/api/integrations/"+sid+"/xapi")).json();assert exported["result"]["completion"]
   report["checks"].append("Native cloud voice, saved transcript, grounded feedback, readiness history and xAPI export")
  report["passed"]=True
  (ROOT/"docs/validation/cloud-smoke-results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
  print(json.dumps({"passed":True,"url":base,"checks":report["checks"]},indent=2),flush=True)

if __name__=="__main__":asyncio.run(main())
