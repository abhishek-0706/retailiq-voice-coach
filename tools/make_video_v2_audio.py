"""Produce exact-script Indian English/Hindi/Bengali speech with Cloud TTS HD voices."""
import asyncio,base64,json,os,subprocess,sys,wave,io
from pathlib import Path
from array import array
import httpx
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"artifacts/video_v2/audio";OUT.mkdir(parents=True,exist_ok=True)
PROJECT=os.environ.get("RETAILIQ_TTS_PROJECT","evolvex-retailiq-20261206")

async def main():
 sdk=ROOT/".tools/google-cloud-sdk/bin/gcloud.cmd"
 executable=str(sdk.resolve()) if sdk.exists() else "gcloud"
 env=os.environ.copy();env.setdefault("CLOUDSDK_PYTHON",sys.executable)
 result=subprocess.run([executable,"auth","print-access-token","--quiet"],capture_output=True,text=True,check=True,env=env)
 headers={"Authorization":"Bearer "+result.stdout.strip(),"x-goog-user-project":PROJECT}
 sections=json.loads((ROOT/"docs/submission/RetailIQ_EvolveX_Recording_Script.json").read_text(encoding="utf-8"))
 jobs=[]
 for i,s in enumerate(sections):
  text=s.get("narration","")
  if i==0:text="Hi, we are Team EvolveX: Abhishek Agarwal and Faizan Hussain Khan.\n\n"+"\n\n".join(text.split("\n\n")[1:])
  if text:jobs.append(("narration_"+str(i+1),text,"en-IN","Charon"))
 for i,text in enumerate(sections[2]["prompts"],1):jobs.append(("hindi_"+str(i),text,"hi-IN","Puck"))
 for i,text in enumerate(sections[4]["prompts"],1):jobs.append(("bengali_"+str(i),text,"bn-IN","Puck"))
 sem=asyncio.Semaphore(3)
 async with httpx.AsyncClient(timeout=100) as client:
  async def make(job):
   name,text,language,speaker=job
   voice=language+"-Chirp3-HD-"+speaker
   async with sem:
    response=await client.post("https://texttospeech.googleapis.com/v1/text:synthesize",headers=headers,json={"input":{"text":text},"voice":{"languageCode":language,"name":voice},"audioConfig":{"audioEncoding":"LINEAR16","sampleRateHertz":24000,"speakingRate":1.0}})
    if response.status_code!=200:
     error=response.json().get("error",{})
     raise RuntimeError("TTS "+name+": "+str(response.status_code)+" "+str(error.get("message",""))[:300])
    data=base64.b64decode(response.json()["audioContent"])
    path=OUT/(name+".wav");path.write_bytes(data)
    with wave.open(io.BytesIO(data),"rb") as w:seconds=w.getnframes()/w.getframerate()
    print(name,round(seconds,1),"seconds",voice,flush=True)
    return {"name":name,"text":text,"language":language,"voice":voice,"seconds":seconds,"path":str(path),"synthetic":True,"provider":"Google Cloud Text-to-Speech Chirp3 HD"}
  results=await asyncio.gather(*(make(job) for job in jobs))
 (OUT/"manifest.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
 def pcm16(name):
  with wave.open(str(OUT/(name+".wav")),"rb") as w:
   assert w.getframerate()==24000 and w.getnchannels()==1
   samples=array("h");samples.frombytes(w.readframes(w.getnframes()))
  out=[]
  for i in range(int(len(samples)*2/3)):
   pos=i*1.5;j=int(pos);f=pos-j
   out.append(round(samples[j]*(1-f)+samples[min(j+1,len(samples)-1)]*f))
  return out
 for mode,parts in [("practice",[("hindi_1",2.3),("hindi_2",7)]),("assist",[("bengali_1",9),("bengali_2",8),("bengali_3",6)])]:
  pcm=[0]*16000*4;timeline=[]
  for name,gap in parts:
   samples=pcm16(name);timeline.append({"name":name,"start":len(pcm)/16000,"seconds":len(samples)/16000});pcm+=samples;pcm += [0]*int(16000*gap)
  with wave.open(str(OUT/(mode+"-mic.wav")),"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(array("h",pcm).tobytes())
  (OUT/(mode+"-timeline.json")).write_text(json.dumps(timeline,indent=2),encoding="utf-8")
  print(mode,"fixture",round(len(pcm)/16000,1),"seconds",flush=True)
 print("Exact-script HD voice assets ready",flush=True)

if __name__=="__main__":asyncio.run(main())
