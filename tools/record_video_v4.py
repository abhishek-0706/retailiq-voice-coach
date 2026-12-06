"""Capture the genuine app flows for the narrated Hindi/Bengali demo."""
import base64,json,time,wave,subprocess,os
from pathlib import Path
from array import array
from playwright.sync_api import sync_playwright
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"artifacts/video_v4";OUT.mkdir(parents=True,exist_ok=True)
AUDIO=ROOT/"artifacts/video_v3/audio"
BASE=os.environ.get("RETAILIQ_RECORD_URL","http://127.0.0.1:8080")


def duration(path):
 with wave.open(str(path),"rb") as w:return w.getnframes()/w.getframerate()


def padded_fixture(mode):
 src=AUDIO/(mode+"-mic.wav");dest=AUDIO/(mode+"-padded.wav")
 with wave.open(str(src),"rb") as w:params=w.getparams();data=w.readframes(w.getnframes())
 with wave.open(str(dest),"wb") as w:w.setparams(params);w.writeframes(b"\x00"*16000*2*4+data+b"\x00"*16000*2*60)
 return dest,duration(src)+4


CAPTURE_JS="""() => {
 window.demoAudio=[];window.demoEvents=[];window.micAt=null;window.micStopAt=null;
 window.injectedAudio=[];
 navigator.mediaDevices.getUserMedia=async()=>{
   window.injectCtx=new AudioContext({sampleRate:16000});await window.injectCtx.resume();
   window.injectDest=window.injectCtx.createMediaStreamDestination();
   const stream=window.injectDest.stream;window.micAt=Date.now();
   stream.getTracks().forEach(t=>{const stop=t.stop.bind(t);t.stop=()=>{window.micStopAt=Date.now();stop();};});
   return stream;
 };
 window.injectPrompt=async({name,b64})=>{
   const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
   const buffer=await window.injectCtx.decodeAudioData(bytes.buffer);
   const source=window.injectCtx.createBufferSource();source.buffer=buffer;source.connect(window.injectDest);
   const entry={name,start:Date.now()+120,seconds:buffer.duration};window.injectedAudio.push(entry);
   pttDown=true;document.querySelector('#btnTalk').classList.add('talking');
   source.start(window.injectCtx.currentTime+.12);
   return await new Promise(resolve=>{source.onended=()=>{entry.audioEndedAt=Date.now();setTimeout(()=>{releaseTalk();entry.releasedAt=Date.now();resolve(entry);},200);};});
 };
 const NativeWS=window.WebSocket;
 window.WebSocket=class extends NativeWS {constructor(...a){super(...a);this.addEventListener('message',e=>{if(typeof e.data==='string'){try{window.demoEvents.push({at:Date.now(),...JSON.parse(e.data)});}catch(_){}}});}};
 const play=playPcm24k;
 playPcm24k=buf=>{play(buf);const samples=Array.from(new Int16Array(buf));window.demoAudio.push({arrivedAt:Date.now(),start:Date.now()+(playHead-playCtx.currentTime-samples.length/24000)*1000,end:null,samples});};
 const stop=stopPlayback;
 stopPlayback=()=>{const now=Date.now();window.demoAudio.forEach(s=>{if(s.end===null)s.end=now;});stop();};
 const style=document.createElement('style');style.textContent=`html{scroll-behavior:auto!important}body{padding-top:36px;padding-bottom:30px}.hero{padding-top:22px}body.demo-live .session-meta,body.demo-live .controls>div:has(#langs),body.demo-live .controls>div:has(#scenario),body.demo-live .switch,body.demo-live #micStatus{display:none!important}body.demo-live .chat{height:470px}body.demo-live .orbwrap{min-height:185px}body.demo-live .orbcol{padding:14px}body.demo-live .stage{grid-template-columns:minmax(0,.7fr) minmax(0,1.3fr)}.app-rail{top:36px;bottom:30px}#productionTop{position:fixed;top:0;left:0;right:0;height:36px;z-index:99999;background:#0a1730;color:#d9e9ff;display:flex;justify-content:space-between;align-items:center;padding:0 28px;font:600 13px Arial;letter-spacing:.04em;border-bottom:1px solid #28496e}#productionBottom{position:fixed;bottom:0;left:0;right:0;height:30px;z-index:99999;background:#0a1730ed;color:#b7c8df;text-align:center;padding:7px;font:11px Arial}#demoCursor{position:fixed;width:19px;height:19px;border:2px solid #38dfba;border-radius:50%;pointer-events:none;z-index:100000;transform:translate(-50%,-50%);box-shadow:0 0 0 4px #38dfba30}`;document.head.append(style);
 const top=document.createElement('div');top.id='productionTop';top.innerHTML='<span>TEAM EVOLVEX | RETAILIQ VOICE COACH</span><span id="productionStage"></span>';document.body.append(top);
 const bottom=document.createElement('div');bottom.id='productionBottom';bottom.textContent='AI narration and demo-user voices | Actual Gemini responses | Live response waits shown at original speed';document.body.append(bottom);
 const cursor=document.createElement('div');cursor.id='demoCursor';document.body.append(cursor);document.addEventListener('pointermove',e=>{cursor.style.left=e.clientX+'px';cursor.style.top=e.clientY+'px';});
}"""


def record_part(mode,pid=None):
 fixture=None
 ranges=[]
 with sync_playwright() as p:
  browser=p.chromium.launch(channel="chrome",headless=True,args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--autoplay-policy=no-user-gesture-required"])
  ctx=browser.new_context(viewport={"width":1600,"height":900},color_scheme="dark",permissions=["microphone"],record_video_dir=str(OUT/(mode+"-raw")),record_video_size={"width":1600,"height":900})
  epoch=time.time()*1000;page=ctx.new_page();video=page.video
  page.goto(BASE,wait_until="domcontentloaded",timeout=60000)
  page.wait_for_function("document.querySelectorAll('.pcard').length>=3")
  page.evaluate(CAPTURE_JS)
  def now():return (time.time()*1000-epoch)/1000
  def stage(text):page.locator('#productionStage').evaluate('(e,t)=>e.textContent=t',text)
  def pause(seconds):page.wait_for_timeout(seconds*1000)
  if mode=="practice":
   stage("01 | UPLOAD AND REVIEW THE FLYER")
   page.locator('#uploadForm').scroll_into_view_if_needed()
   a=now();pause(1.0)
   page.locator('#flyerUpload').set_input_files(str(ROOT/'flyers/PureFuel_Whey_Matcha.pdf'))
   pause(1.0);page.locator('#btnUpload').click()
   page.wait_for_function("S.pid && S.pid.startsWith('upload_')")
   pid=page.evaluate('S.pid');pause(1.5)
   page.locator('#btnIngest').click();pause(1.8);b=now()
   page.wait_for_function("S.rec && S.rec.product_id===S.pid && !document.querySelector('#btnIngest').disabled",timeout=90000)
   assert len(page.locator('.fact').all())>5
   c=now();page.locator('#s1').scroll_into_view_if_needed();pause(4)
   page.locator('.chip.link').first.hover();pause(2)
   page.locator('.chip.link').first.click();pause(3)
   page.locator('#factEditor summary').click();page.locator('#factEditor').scroll_into_view_if_needed();pause(4)
   page.locator('#factEditor summary').click();page.locator('#btnApprove').scroll_into_view_if_needed();pause(2)
   page.locator('#btnApprove').click();page.wait_for_function('S.rec && S.rec.approved');pause(2)
   d=now();ranges.append({'name':'upload','parts':[[a,b],[c,d]],'narration':'narration_2'})
  else:
   page.locator('[data-id="'+pid+'"]').click()
   page.wait_for_function('S.rec && S.rec.approved')
  stage("02 | HINDI SALES PRACTICE" if mode=="practice" else "04 | BENGALI FRONTLINE ASSISTANCE")
  e=now()
  page.locator('#tab-s2').click()
  page.locator('#s2').scroll_into_view_if_needed()
  page.locator('#voiceMode').select_option(mode);page.locator('#voiceMode').dispatch_event('change')
  page.locator('#learnerId').fill('evolvex-hindi-bengali-demo')
  page.locator('[data-c="'+('hi' if mode=='practice' else 'bn')+'"]').click()
  if mode=='practice':page.locator('[data-v="price"]').click()
  intro_duration=duration(AUDIO/('narration_'+('3' if mode=='practice' else '5')+'.wav'))
  pause(max(1,intro_duration-(now()-e)))
  f=now();ranges.append({'name':mode+'_intro','parts':[[e,f]],'narration':'narration_'+('3' if mode=='practice' else '5')})
  page.locator('#ptt').check()
  page.locator('#btnStart').click();page.wait_for_function("!document.querySelector('#btnEnd').disabled",timeout=35000)
  page.evaluate("document.body.classList.add('demo-live')")
  page.locator('#voiceHeading').scroll_into_view_if_needed();pause(.4)
  def speak(name):
   print(mode,'speaking',name,flush=True)
   return page.evaluate('payload=>window.injectPrompt(payload)',{'name':name,'b64':base64.b64encode((AUDIO/(name+'.wav')).read_bytes()).decode()})
  def wait_reply(after):
   page.wait_for_function("""after=>{
     const audio=window.demoAudio.filter(a=>a.arrivedAt>after);
     const done=window.demoEvents.filter(e=>e.type==='customer_turn_complete'&&e.at>after).at(-1);
     return audio.length&&done&&done.at>=audio.at(-1).arrivedAt&&playCtx&&playHead<=playCtx.currentTime+.015;
   }""",arg=after,timeout=40000)
   pause(.45)
  if mode=='practice':
   page.wait_for_function('window.demoAudio.length>=3',timeout=20000);pause(.8)
   stage('02 | HINDI PRACTICE - ONE INTENTIONAL INTERRUPTION')
   spoken=speak('hindi_1');wait_reply(spoken['releasedAt'])
   stage('02 | HINDI PRACTICE - COMPLETE REPLIES')
   spoken=speak('hindi_2');wait_reply(spoken['releasedAt'])
  else:
   ready_at=page.evaluate("window.demoEvents.find(e=>e.type==='ready').at")
   wait_reply(ready_at)
   for name in ['bengali_1','bengali_2','bengali_3']:
    spoken=speak(name);wait_reply(spoken['releasedAt'])
   page.wait_for_function("window.demoEvents.some(e=>e.type==='action'&&e.name==='raise_clarification_ticket'&&e.result.ticket_id)",timeout=12000)
  # Never end while native model audio is queued or a sentence is still streaming.
  pause(.6)
  if page.locator('#btnEnd').is_enabled():page.locator('#btnEnd').click()
  page.wait_for_function("window.demoEvents.some(e=>e.type==='ended')",timeout=20000)
  page.evaluate("document.body.classList.remove('demo-live')")
  g=now();ranges.append({'name':mode+'_live','parts':[[f,g]],'narration':None})
  if mode=='practice':
   page.wait_for_function("document.querySelector('#fb .claim.unsupported') || document.querySelector('#fb .claim.not_in_flyer')",timeout=60000)
   stage("03 | SOURCE-LINKED FEEDBACK AND READINESS")
   h=now();page.locator('#s3').scroll_into_view_if_needed();pause(6)
   page.locator('#fb .claim.unsupported, #fb .claim.not_in_flyer').first.scroll_into_view_if_needed();pause(5)
   page.locator('#tab-insights').click();page.wait_for_function("document.querySelector('#planningCost').innerText.includes('Planning scenario')")
   page.locator('#insights').scroll_into_view_if_needed();pause(7)
   i=now();ranges.append({'name':'feedback','parts':[[h,i]],'narration':'narration_4'})
  else:
   ticket=page.evaluate("window.demoEvents.filter(e=>e.type==='action'&&e.name==='raise_clarification_ticket').at(-1).result.ticket_id")
   stage("05 | ASSOCIATE CONFIRMATION AND MANAGER REVIEW")
   h=now();page.locator('#tab-handoffs').click()
   page.locator('#handoffs').scroll_into_view_if_needed();pause(3)
   page.locator('[data-confirm="'+ticket+'"]').click();pause(2)
   page.locator('#note-'+ticket).fill('Country of origin is not stated in the approved flyer. Confirm with the product team before advising the customer.')
   pause(3);page.locator('[data-resolve="'+ticket+'"]').click();pause(3)
   i=now();ranges.append({'name':'handoff','parts':[[h,i]],'narration':'narration_6'})
   page.locator('#tab-insights').click();page.wait_for_function("document.querySelector('#planningCost').innerText.includes('Planning scenario')")
   page.locator('#insights').scroll_into_view_if_needed();j=now();pause(8);k=now()
   ranges.append({'name':'insights','parts':[[j,k]],'narration':None})
  capture=page.evaluate('({audio:window.demoAudio,micAt:window.micAt,micStopAt:window.micStopAt,events:window.demoEvents,clientLatencySamples,injectedAudio:window.injectedAudio})')
  wall_duration=now();ctx.close();raw=Path(video.path());browser.close()
 capture.update({'epoch':epoch,'raw_video':str(raw),'ranges':ranges,'wall_duration':wall_duration,'mode':mode,'product_id':pid,'fixture':str(fixture)})
 # Separate arrays from event metadata; keep raw capture private in artifacts.
 meta={k:v for k,v in capture.items() if k!='audio'}
 (OUT/(mode+'-capture.json')).write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf-8')
 length=int((wall_duration+1)*24000);mix=[0]*length
 for chunk in capture['audio']:
  start=int((chunk['start']-epoch)/1000*24000);samples=chunk['samples']
  if chunk['end'] is not None:samples=samples[:max(0,int((chunk['end']-chunk['start'])/1000*24000))]
  for index,value in enumerate(samples):
   j=start+index
   if 0<=j<length:mix[j]+=value
 for injection in capture['injectedAudio']:
  with wave.open(str(AUDIO/(injection['name']+'.wav')),'rb') as w:
   assert w.getframerate()==24000 and w.getnchannels()==1
   mic=array('h');mic.frombytes(w.readframes(w.getnframes()))
  mic_start=int((injection['start']-epoch)/1000*24000)
  for index,value in enumerate(mic):
   j=mic_start+index
   if 0<=j<length:mix[j]+=round(value*.82)
 path=OUT/(mode+'-live-mix.wav')
 with wave.open(str(path),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(array('h',[max(-32768,min(32767,v)) for v in mix]).tobytes())
 print(mode,'capture complete',round(wall_duration,1),'seconds; events',len(capture['events']),flush=True)
 return pid


def main():
 state=OUT/'recording_state.json'
 if (OUT/'practice-capture.json').exists():pid=json.loads((OUT/'practice-capture.json').read_text(encoding='utf-8'))['product_id']
 else:pid=record_part('practice')
 state.write_text(json.dumps({'product_id':pid}),encoding='utf-8')
 if not (OUT/'assist-capture.json').exists():record_part('assist',pid)
 print('Both language recordings ready',flush=True)

if __name__=='__main__':main()
