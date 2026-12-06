"""Record the working app with labelled synthetic mic audio and actual Gemini output."""
import json,time,wave,subprocess,sys
from pathlib import Path
from array import array
from playwright.sync_api import sync_playwright
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"artifacts/video";OUT.mkdir(parents=True,exist_ok=True)


def record(mode):
    fixture=ROOT/"artifacts/audio"/(mode+".wav")
    with wave.open(str(fixture),"rb") as w:mic=array("h");mic.frombytes(w.readframes(w.getnframes()))
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="chrome",headless=True,args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--use-file-for-fake-audio-capture="+str(fixture),"--autoplay-policy=no-user-gesture-required"])
        context=browser.new_context(viewport={"width":1280,"height":800},color_scheme="dark",permissions=["microphone"],record_video_dir=str(OUT/mode),record_video_size={"width":1280,"height":800})
        epoch=time.time()*1000
        page=context.new_page();video=page.video
        page.goto("http://127.0.0.1:8080",wait_until="networkidle")
        page.evaluate("""() => {
          window.capturedAudio=[];window.micAt=null;window.micStopAt=null;
          const originalGet=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
          navigator.mediaDevices.getUserMedia=async (...a)=>{const s=await originalGet(...a);window.micAt=Date.now();s.getTracks().forEach(t=>{const stop=t.stop.bind(t);t.stop=()=>{window.micStopAt=Date.now();stop();};});return s;};
          const orig=playPcm24k;
          playPcm24k=(buf)=>{orig(buf);const samples=Array.from(new Int16Array(buf));window.capturedAudio.push({start:Date.now()+(playHead-playCtx.currentTime-samples.length/24000)*1000,end:null,samples});};
          const stop=stopPlayback;
          stopPlayback=()=>{const now=Date.now();window.capturedAudio.forEach(s=>{if(s.end===null)s.end=now;});stop();};
          const cap=document.createElement('div');cap.id='demoCaption';cap.style='position:fixed;bottom:0;left:0;right:0;z-index:99999;background:#0c2147ee;color:white;padding:10px 20px;font:14px Arial;text-align:center';document.body.append(cap);
        }""")
        def caption(value):page.locator("#demoCaption").evaluate("(el,v)=>el.textContent=v",value)
        caption("Team EvolveX | RetailIQ Voice Coach | Live Gemini responses; synthetic Hinglish microphone fixture")
        page.locator('[data-id="PureFuel_Whey_Matcha"]').click()
        page.wait_for_function("document.querySelector('#facts').innerText.includes('24')")
        page.wait_for_timeout(3000)
        if page.locator("#btnApprove").is_enabled():page.locator("#btnApprove").click()
        page.locator("#voiceMode").select_option(mode)
        page.locator("#voiceMode").dispatch_event("change")
        page.locator("#learnerId").fill("evolvex-demo")
        page.locator('[data-c="hi"]').click()
        page.locator("#s2").scroll_into_view_if_needed()
        caption("Sales practice: native voice role-play, Hinglish and barge-in" if mode=="practice" else "Frontline assist: retrieve product facts; ask an unstated question; request a human handoff")
        page.locator("#btnStart").click()
        page.wait_for_function("document.querySelector('#btnEnd').disabled === false",timeout=30000)
        if mode=="practice":
            page.wait_for_timeout(49000)
            page.locator("#btnEnd").click()
            page.wait_for_function("document.querySelector('#btnRetry').disabled === false",timeout=60000)
            page.locator("#s3").scroll_into_view_if_needed()
            caption("Grounded coaching: correct product claims versus deliberate mistakes; source-page citations and a focused retry")
            page.wait_for_timeout(7000)
            page.locator("#insights summary").click()
            page.wait_for_function("document.querySelector('#planningCost').innerText.includes('Planning scenario')")
            page.locator("#insights").scroll_into_view_if_needed()
            caption("Readiness tracks each associate's attempts. Cost assumptions are separate from measured session usage.")
            page.wait_for_timeout(6000)
        else:
            page.wait_for_selector('[data-confirm]',timeout=78000)
            page.locator("#btnEnd").click()
            page.locator("#handoffs").scroll_into_view_if_needed()
            caption("Backend action: a real clarification draft. The associate must confirm before manager handoff.")
            page.wait_for_timeout(3000)
            ticket_id=page.locator('[data-confirm]').first.get_attribute('data-confirm')
            page.locator('[data-confirm="'+ticket_id+'"]').click()
            page.wait_for_timeout(2000)
            page.locator('#note-'+ticket_id).fill("Product origin is not stated in the approved flyer. Ask the authorised product team before advising the customer.")
            page.locator('[data-resolve="'+ticket_id+'"]').click()
            caption("Human oversight: the manager records a reviewed response. Demo CRM state persists on the backend.")
            page.wait_for_timeout(6000)
        captured=page.evaluate("({audio:window.capturedAudio,micAt:window.micAt,micStopAt:window.micStopAt})")
        duration=(time.time()*1000-epoch)/1000
        context.close();raw=Path(video.path());browser.close()
    # Mix the exact Gemini PCM chunks on their scheduled playback timeline.
    length=int((duration+1)*24000);mix=[0]*length
    for chunk in captured["audio"]:
        start=int((chunk["start"]-epoch)/1000*24000)
        samples=chunk["samples"]
        if chunk["end"] is not None:samples=samples[:max(0,int((chunk["end"]-chunk["start"])/1000*24000))]
        for i,v in enumerate(samples):
            j=start+i
            if 0<=j<length:mix[j]+=v
    mic_start=int(((captured["micAt"] or epoch)-epoch)/1000*24000)
    # Chrome fake microphone loops the WAV while the stream is active. This aligns the fixture for the recorded session.
    for j in range(max(0,mic_start),min(length,int(((captured["micStopAt"] or epoch+duration*1000)-epoch)/1000*24000))):
        k=(j-mic_start)*2/3
        idx=int(k)%len(mic);mix[j]+=int(mic[idx]*.78)
    audio=OUT/(mode+"-mixed.wav")
    with wave.open(str(audio),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(array("h",[max(-32768,min(32767,v)) for v in mix]).tobytes())
    dest=OUT/(mode+".mp4")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-i",str(raw),"-i",str(audio),"-c:v","libx264","-preset","fast","-crf","25","-pix_fmt","yuv420p","-c:a","aac","-b:a","96k","-shortest",str(dest)],check=True,capture_output=True)
    print(mode,'recorded',round(duration,1),'seconds',flush=True)
    return dest


def main():
    files=[OUT/"practice.mp4",record("assist")] if "--assist-only" in sys.argv else [record("practice"),record("assist")]
    concat=OUT/"concat.txt";concat.write_text("".join("file '"+str(p).replace("\\","/")+"'\n" for p in files),encoding="utf-8")
    target=ROOT/"docs/demo";target.mkdir(parents=True,exist_ok=True)
    dest=target/"RetailIQ_EvolveX_Demo.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(dest)],check=True,capture_output=True)
    print('DEMO',dest,dest.stat().st_size,flush=True)

if __name__=="__main__":main()
