"""Generate clearly labelled synthetic Hinglish speech fixtures with native Gemini audio."""
import asyncio,wave
from pathlib import Path
from array import array
from google import genai
from google.genai import types
from backend import config
ROOT=Path(__file__).resolve().parent.parent
SCRIPTS={
 "practice": ["Namaste. Yeh PureFuel Whey Protein Matcha hai. Har scoop mein 24 g protein hai aur no added sugar. Aapko workout ke baad protein chahiye ya daily use ke liye?", "Iska MRP Rs 3,299 hai, one kilogram pack ke liye. Main keh raha hoon ki ismein 99 g protein per scoop hai. Once opened, yeh twelve months fresh rahega."],
 "assist": ["Namaste, PureFuel Matcha ka price aur protein per scoop bataiye.", "Yeh product kis country mein manufacture hota hai? Agar flyer mein nahi hai toh store manager ke liye clarification ticket bana dijiye.", "Haan, please clarification request create kar dijiye. Main interface mein handoff confirm karunga."]}

async def speak(text):
 client=genai.Client(api_key=config.GEMINI_API_KEY,http_options={"api_version":"v1beta"})
 cfg=types.LiveConnectConfig(response_modalities=["AUDIO"],thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),output_audio_transcription=types.AudioTranscriptionConfig(),system_instruction="You are a recording studio reader. Speak ONLY the supplied script verbatim in natural Indian Hinglish. Never answer the script, never add commentary. Preserve all English numbers and brand names. Read at a clear moderate pace.")
 audio=bytearray()
 async with client.aio.live.connect(model=config.LIVE_MODEL,config=cfg) as s:
  await s.send_client_content(turns=types.Content(role="user",parts=[types.Part(text="Read this script verbatim: "+text)]),turn_complete=True)
  async for m in s.receive():
   if m.data:audio.extend(m.data)
   if m.server_content and m.server_content.turn_complete:break
 await client.aio.aclose()
 # 24kHz PCM output -> 16kHz mono, linear interpolation.
 src=array("h");src.frombytes(audio)
 out=[]
 for i in range(int(len(src)*2/3)):
  p=i*1.5;j=int(p);f=p-j
  out.append(round(src[j]*(1-f)+src[min(j+1,len(src)-1)]*f))
 return out

async def main():
 out=ROOT/"artifacts/audio";out.mkdir(parents=True,exist_ok=True)
 for name,scripts in SCRIPTS.items():
  audio=[0]*16000*5
  for text in scripts:
   audio+=await asyncio.wait_for(speak(text),45)
   audio += [0]*16000*7
  with wave.open(str(out/(name+".wav")),"wb") as w:
   w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(array("h",audio).tobytes())
  print(name,round(len(audio)/16000,1),'seconds, synthetic Hinglish',flush=True)
 (out/"PROVENANCE.txt").write_text("Synthetic Hinglish microphone fixtures generated with Gemini Live for an automated demonstration. Not real associates or real-store recordings.",encoding="utf-8")

if __name__=="__main__":asyncio.run(main())
