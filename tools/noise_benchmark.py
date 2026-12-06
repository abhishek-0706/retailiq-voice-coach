"""Create repeatable store-noise test inputs; optionally test Gemini Live transcription.
Inputs must be 16kHz mono 16-bit PCM WAV. Store recordings stay outside Git.
"""
import argparse
import asyncio
import json
import math
import random
import re
import time
import wave
from array import array
from pathlib import Path


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 16000):
            raise ValueError("Use 16kHz mono 16-bit PCM WAV")
        if w.getnframes() > 16000*120:
            raise ValueError("Use a recording of 120 seconds or less")
        data = array("h"); data.frombytes(w.readframes(w.getnframes()))
    if not data:
        raise ValueError("Audio is empty")
    return list(data)


def write_wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(array("h", samples).tobytes())


def rms(samples):
    return math.sqrt(sum(v*v for v in samples)/max(1,len(samples)))


def mix_at_snr(speech, noise, snr_db):
    if not speech or not noise or rms(speech)==0 or rms(noise)==0:
        raise ValueError("Speech and noise must contain non-silent samples")
    noise = (noise * (len(speech)//len(noise)+1))[:len(speech)]
    gain = rms(speech)/(rms(noise)*10**(snr_db/20))
    mixed = [a+b*gain for a,b in zip(speech,noise)]
    scale = min(1, 32000/max(abs(v) for v in mixed))
    # Scale both signals equally: preserve SNR while avoiding sample clipping.
    return [round(v*scale) for v in mixed]


def word_error_rate(reference, hypothesis):
    words = lambda s: re.findall(r"[^\W_]+", s.casefold(), re.UNICODE)
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        raise ValueError("Provide a nonempty reference transcript")
    row = list(range(len(hyp)+1))
    for i,a in enumerate(ref,1):
        nxt=[i]
        for j,b in enumerate(hyp,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(a!=b)))
        row=nxt
    return row[-1]/len(ref)


async def transcribe_live(path, language):
    from backend.model_client import create_client
    from google.genai import types
    from backend import config
    from backend.live_relay import _live_config
    if not config.model_configured():
        raise ValueError("Configure a Gemini backend before using --live")
    samples=read_wav(path)
    client=create_client(live=True)
    transcript=[]; audio_bytes=0; first_audio=None; sent_at=None
    cfg=_live_config("You are a retail customer in a sales-practice session. Listen to the associate, then ask one brief product question in "+language+". Do not invent facts.")
    cfg.tools=None  # Acoustic replay must not wait for unrelated product tool calls.
    cfg.realtime_input_config=types.RealtimeInputConfig(automatic_activity_detection=types.AutomaticActivityDetection(disabled=True))
    async with client.aio.live.connect(model=config.LIVE_MODEL,config=cfg) as session:
        async def send():
            nonlocal sent_at
            await session.send_realtime_input(activity_start=types.ActivityStart())
            for pos in range(0,len(samples),1600):
                await session.send_realtime_input(audio=types.Blob(data=array("h",samples[pos:pos+1600]).tobytes(),mime_type="audio/pcm;rate=16000"))
                await asyncio.sleep(.1)
            sent_at=time.monotonic()
            await session.send_realtime_input(activity_end=types.ActivityEnd())
        async def receive():
            nonlocal audio_bytes,first_audio
            while True:
                async for msg in session.receive():
                    if msg.data:
                        audio_bytes+=len(msg.data)
                        if first_audio is None and sent_at is not None:first_audio=time.monotonic()-sent_at
                    sc=msg.server_content
                    if sc and sc.input_transcription and sc.input_transcription.text:
                        transcript.append(sc.input_transcription.text)
                    if sc and sc.turn_complete and sent_at is not None:return
        await asyncio.wait_for(asyncio.gather(send(),receive()),len(samples)/16000+35)
    await client.aio.aclose()
    return {"transcript":"".join(transcript),"customer_audio_bytes":audio_bytes,"first_response_seconds":round(first_audio,3) if first_audio is not None else None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--speech",type=Path,required=True)
    p.add_argument("--noise",type=Path,help="Consented real-store background noise WAV; otherwise seeded synthetic noise")
    p.add_argument("--reference",type=Path,help="UTF-8 expected speech transcript")
    p.add_argument("--language",default="English")
    p.add_argument("--snr",type=float,nargs="+",default=[20,10,0])
    p.add_argument("--out",type=Path,default=Path("artifacts/noise"))
    p.add_argument("--live",action="store_true",help="Calls the billable Gemini API for each case")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    speech=read_wav(a.speech)
    rng=random.Random(42)
    noise=read_wav(a.noise) if a.noise else [rng.uniform(-1,1) for _ in speech]
    reference=a.reference.read_text(encoding="utf-8") if a.reference else None
    cases=[("clean",None,speech)]+[("snr_"+str(snr).replace(".","_"),snr,mix_at_snr(speech,noise,snr)) for snr in a.snr]
    report={"noise_provenance":"recorded_store_noise" if a.noise else "synthetic_noise_not_real_store_evidence",
            "language":a.language,"live_run":a.live,"timing_basis":"Client activity_end to first returned audio, manual VAD; one sample per condition, not a latency percentile","cases":[]}
    if a.live:
        from backend import config
        report.update(model_backend=config.GEMINI_BACKEND,model=config.LIVE_MODEL,project=config.GOOGLE_CLOUD_PROJECT if config.GEMINI_BACKEND=="vertex" else None)
    for name,snr,samples in cases:
        dest=a.out/(name+".wav");write_wav(dest,samples)
        row={"name":name,"snr_db":snr,"seconds":len(samples)/16000,"peak":max(abs(v) for v in samples)}
        if a.live:
            try:
                row.update(asyncio.run(transcribe_live(dest,a.language)))
                if reference:row["word_error_rate"]=word_error_rate(reference,row["transcript"])
            except Exception as exc:
                row["error_type"]=type(exc).__name__
                row["error_code"]=getattr(exc,"code",None)
                from backend import config
                row["error_message"]=(str(exc).replace(config.GEMINI_API_KEY,"[redacted]") if config.GEMINI_API_KEY else str(exc))[:350]
        report["cases"].append(row)
    (a.out/"results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=True))


if __name__=="__main__":main()
