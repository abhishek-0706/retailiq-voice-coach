"""WebSocket relay: browser mic audio <-> Gemini Live customer. The API key stays on the server."""
import asyncio
import json
import logging
import time
from datetime import datetime, timezone

from pydantic import BaseModel, Field
from typing import Literal

from fastapi import WebSocket, WebSocketDisconnect
from .model_client import create_client
from google.genai import types

from . import config, facts_store
from .languages import LANGUAGES
from .persona import build_system_instruction, build_assist_instruction
from .actions import TOOL_DECLARATIONS, execute_tool


class PracticeStart(BaseModel):
    product_id: str
    language: str
    mode: Literal["practice", "assist"] = "practice"
    scenario: Literal["hurried", "price"] = "hurried"
    learner_id: str = Field(default="demo-associate", pattern=r"^[A-Za-z0-9_-]{1,64}$")
    environment: Literal["quiet", "simulated_noise", "real_store"] = "quiet"
    push_to_talk: bool = False


async def reject(ws, message):
    await ws.send_json({"type": "error", "message": message})
    await ws.close(code=1008)



def _live_config(system_instruction: str) -> types.LiveConnectConfig:
    return types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
        thinking_config=None if config.GEMINI_BACKEND == "vertex" else types.ThinkingConfig(thinking_level="MINIMAL"),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=config.LIVE_VOICE)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        context_window_compression=types.ContextWindowCompressionConfig(
            trigger_tokens=104857, sliding_window=types.SlidingWindow(target_tokens=52428)
        ),
        system_instruction=system_instruction,
    )


async def practice_socket(ws: WebSocket) -> None:
    await ws.accept()
    try:
        start = PracticeStart.model_validate_json(await asyncio.wait_for(ws.receive_text(), 15))
        product_id, language, scenario = start.product_id, start.language, start.scenario
        rec = facts_store.load_pack(product_id)
        if not rec or not rec.get("approved"):
            await reject(ws, "Review and approve the fact pack before practising.")
            return
        if language not in LANGUAGES:
            await reject(ws, "Unsupported language.")
            return
        if not config.model_configured():
            await reject(ws, "Configure the Gemini model backend on the server to start live practice.")
            return
    except WebSocketDisconnect:
        return
    except (KeyError, ValueError, asyncio.TimeoutError):
        await reject(ws, "Invalid or missing session settings.")
        return

    client = None
    instruction = build_assist_instruction(rec["pack"], language) if start.mode=="assist" else build_system_instruction(rec["pack"], language, scenario)
    tool_context={"pack":rec["pack"],"product_id":product_id,"revision":rec.get("revision") or facts_store.revision(rec["pack"]),"learner_id":start.learner_id,"language":language,"mode":start.mode}
    actions=[]
    last_input_end=None
    response_latencies=[]
    client_latencies=[]
    waiting_for_response=False
    transcript: list[dict] = []
    usage: dict = {}
    audio_input_bytes = 0
    audio_output_bytes = 0
    connection_failed = False
    started = time.monotonic()
    stop = asyncio.Event()

    def add_turn(role: str, text: str) -> None:
        if transcript and transcript[-1]["role"] == role:
            transcript[-1]["text"] += text
        else:
            transcript.append({"role": role, "text": text})

    try:
        client = create_client(live=True)
        async with client.aio.live.connect(model=config.LIVE_MODEL, config=_live_config(instruction)) as session:
            await ws.send_json({"type": "ready", "max_seconds": config.MAX_SESSION_SECONDS})
            await session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part(text="Begin the conversation now as the customer.")]),
                turn_complete=True,
            )

            async def from_browser():
                nonlocal audio_input_bytes
                while not stop.is_set():
                    msg = await ws.receive()
                    if msg.get("type") == "websocket.disconnect":
                        stop.set()
                        return
                    if msg.get("bytes"):
                        if len(msg["bytes"]) > 64000 or len(msg["bytes"]) % 2:
                            raise ValueError("Invalid audio frame")
                        audio_input_bytes += len(msg["bytes"])
                        await session.send_realtime_input(
                            audio=types.Blob(data=msg["bytes"], mime_type="audio/pcm;rate=16000")
                        )
                    elif msg.get("text"):
                        event = json.loads(msg["text"])
                        if event.get("type") == "audio_stream_end":
                            await session.send_realtime_input(audio_stream_end=True)
                        if event.get("type") == "client_latency":
                            value = event.get("milliseconds")
                            method = event.get("measurement")
                            if (isinstance(value, (int,float)) and not isinstance(value,bool)
                                and 0 <= value <= 120000 and len(client_latencies) < 100
                                and method in {"ptt_release_to_scheduled_playback", "last_mic_activity_to_scheduled_playback"}):
                                client_latencies.append({"milliseconds":round(value),"measurement":method,"reported_by":"browser"})
                        if event.get("type") == "end":
                            stop.set()
                            return

            async def from_gemini():
                nonlocal usage, audio_output_bytes, last_input_end, waiting_for_response
                while not stop.is_set():
                    async for m in session.receive():
                        if m.data:
                            if waiting_for_response and last_input_end is not None:
                                latency=round((time.monotonic()-last_input_end)*1000)
                                response_latencies.append(latency)
                                await ws.send_json({"type":"latency","milliseconds":latency})
                                waiting_for_response=False
                            audio_output_bytes += len(m.data)
                            await ws.send_bytes(m.data)
                        sc = m.server_content
                        if sc:
                            if sc.input_transcription and sc.input_transcription.text:
                                last_input_end=time.monotonic()
                                waiting_for_response=True
                                add_turn("associate", sc.input_transcription.text)
                                await ws.send_json({"type": "transcript", "role": "associate", "text": sc.input_transcription.text})
                            if sc.output_transcription and sc.output_transcription.text:
                                add_turn("customer", sc.output_transcription.text)
                                await ws.send_json({"type": "transcript", "role": "customer", "text": sc.output_transcription.text})
                            if sc.interrupted:
                                await ws.send_json({"type": "interrupted"})
                            if sc.turn_complete:
                                await ws.send_json({"type":"customer_turn_complete"})
                        if m.tool_call:
                            responses=[]
                            for call in m.tool_call.function_calls:
                                result=execute_tool(call.name,call.args or {},tool_context)
                                actions.append({"name":call.name,"result":result})
                                await ws.send_json({"type":"action","name":call.name,"result":result})
                                responses.append(types.FunctionResponse(id=call.id,name=call.name,response=result))
                            await session.send_tool_response(function_responses=responses)
                        um = getattr(m, "usage_metadata", None)
                        if um:
                            usage = {
                                "prompt_tokens": getattr(um, "prompt_token_count", 0) or 0,
                                "output_tokens": getattr(um, "response_token_count", 0)
                                or getattr(um, "candidates_token_count", 0) or 0,
                                "total_tokens": getattr(um, "total_token_count", 0) or 0,
                                "prompt_tokens_details": [d.model_dump(mode="json") for d in (getattr(um, "prompt_tokens_details", None) or [])],
                                "response_tokens_details": [d.model_dump(mode="json") for d in (getattr(um, "response_tokens_details", None) or [])],
                                "cached_tokens": getattr(um, "cached_content_token_count", 0) or 0,
                            }
                        if stop.is_set():
                            break

            async def timer():
                try:
                    await asyncio.wait_for(stop.wait(), timeout=config.MAX_SESSION_SECONDS)
                except asyncio.TimeoutError:
                    stop.set()

            tasks = [asyncio.create_task(t()) for t in (from_browser, from_gemini, timer)]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    task.result()
            finally:
                stop.set()
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).error("Live relay failure: %s", str(exc).replace(config.GEMINI_API_KEY, "[redacted]") if config.GEMINI_API_KEY else str(exc))
        connection_failed = True
        try:
            await ws.send_json({"type": "error", "message": "Live connection failed. Check model access and API quota, then retry."})
        except Exception:  # noqa: BLE001
            pass

    finally:
        if client is not None:
            try:
                await client.aio.aclose()
            except Exception:
                logging.getLogger(__name__).warning("Live client cleanup failed", exc_info=True)

    session_rec = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "learner_id": start.learner_id,
        "mode": start.mode,
        "actions": actions,
        "response_latencies_ms": response_latencies,
        "response_latency_measurement": "server transcript fragment to first audio; diagnostic proxy",
        "client_response_latencies": client_latencies,
        "environment": start.environment,
        "push_to_talk": start.push_to_talk,
        "connection_failed": connection_failed,
        "fact_pack": rec["pack"],
        "fact_pack_revision": rec.get("revision") or facts_store.revision(rec["pack"]),
        "audio_input_seconds": round(audio_input_bytes / 32000, 3),
        "audio_output_seconds": round(audio_output_bytes / 48000, 3),
        "product_id": product_id,
        "language": language,
        "scenario": scenario,
        "duration_s": round(time.monotonic() - started, 1),
        "transcript": transcript,
        "model_backend": config.GEMINI_BACKEND,
        "model_project": config.GOOGLE_CLOUD_PROJECT if config.GEMINI_BACKEND == "vertex" else None,
        "live_usage": {"model": config.LIVE_MODEL, "backend": config.GEMINI_BACKEND, **usage},
    }
    sid = facts_store.save_session(session_rec)
    try:
        await ws.send_json({"type": "ended", "session_id": sid, "transcript": transcript, "mode": start.mode, "connection_failed": connection_failed})
        await ws.close()
    except Exception:  # noqa: BLE001
        pass
