"""One-turn test of the Gemini Live model. Usage: python -m tools.probe_live [language name]"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from google import genai
from google.genai import types

from backend import config

lang = sys.argv[1] if len(sys.argv) > 1 else "Tamil"


async def main():
    client = genai.Client(http_options={"api_version": "v1beta"}, api_key=config.GEMINI_API_KEY)
    cfg = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=config.LIVE_VOICE)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        system_instruction=f"You are a retail customer. Speak only {lang}. Be brief.",
    )
    async with client.aio.live.connect(model=config.LIVE_MODEL, config=cfg) as s:
        await s.send_client_content(
            turns=types.Content(role="user", parts=[types.Part(text="Greet the salesperson and ask about a protein powder.")]),
            turn_complete=True,
        )
        audio = 0
        text = ""
        async for m in s.receive():
            if m.data:
                audio += len(m.data)
            sc = m.server_content
            if sc and sc.output_transcription and sc.output_transcription.text:
                text += sc.output_transcription.text
            if sc and sc.turn_complete:
                break
        print("model:", config.LIVE_MODEL)
        print("audio bytes:", audio)
        print("transcript:", text)


asyncio.run(asyncio.wait_for(main(), 60))
