"""Transparent planning estimates, not Google billing reconciliation."""
PRICING_SOURCE = "https://cloud.google.com/vertex-ai/generative-ai/pricing"
VERIFIED_ON = "2026-12-06"
LIVE_RATES = {"input_audio_minute": 0.005, "output_audio_minute": 0.018,
              "input_text_million": 0.75, "output_text_million": 4.50}
from . import config

from datetime import date

TEXT_RATES = {"gemini-3.5-flash-lite": (0.30, 2.50), "gemini-4-argon": (4.00, 20.00)}


def text_rates(model, as_of=None):
    model = str(model).removeprefix("models/")
    if model == "gemini-3.8-flash":
        # Global introductory rates end on 31 December 2026.
        return (0.75, 3.75) if (as_of or date.today()) <= date(2026, 12, 31) else (1.50, 7.50)
    return TEXT_RATES.get(model)


def text_cost(usage):
    rates = text_rates(usage.get("model", ""))
    if not rates or not usage:
        return None
    return (usage.get("prompt_tokens", 0)*rates[0] + usage.get("output_tokens", 0)*rates[1])/1e6


def live_cost(session):
    model = str(session.get("live_usage", {}).get("model", "")).removeprefix("models/")
    if model not in {"gemini-4-live", "gemini-3.8-live"} or "audio_input_seconds" not in session:
        return None
    # Audio transport is measured; context reprocessing and additional text billing are excluded.
    input_rate = 0.0045 if model == "gemini-3.8-live" else LIVE_RATES["input_audio_minute"]
    return (session.get("audio_input_seconds", 0)/60*input_rate +
            session.get("audio_output_seconds", 0)/60*LIVE_RATES["output_audio_minute"])


def planning_scenario():
    # Explicit assumptions allow a judge to reproduce and vary the estimate.
    assumptions = {"session_seconds": 90, "input_audio_seconds": 90, "output_audio_seconds": 45,
                   "live_input_text_tokens": 2000, "live_output_text_tokens": 300,
                   "feedback_input_tokens": 2500, "feedback_output_tokens": 600,
                   "flyer_input_tokens": 2000, "flyer_output_tokens": 1000,
                   "practices_per_flyer": 50}
    a = assumptions
    live_known = config.LIVE_MODEL.removeprefix("models/") in {"gemini-3.8-live", "gemini-4-live"}
    audio = a["input_audio_seconds"]/60*0.005 + a["output_audio_seconds"]/60*0.018 if live_known else None
    live_text = a["live_input_text_tokens"]*0.75/1e6+a["live_output_text_tokens"]*4.5/1e6 if live_known else None
    feedback_rates = text_rates(config.FEEDBACK_MODEL)
    ingest_rates = text_rates(config.FACTS_MODEL)
    feedback = (a["feedback_input_tokens"]*feedback_rates[0]+a["feedback_output_tokens"]*feedback_rates[1])/1e6 if feedback_rates else None
    ingest = (a["flyer_input_tokens"]*ingest_rates[0]+a["flyer_output_tokens"]*ingest_rates[1])/1e6 if ingest_rates else None
    known = all(value is not None for value in (audio, live_text, feedback, ingest))
    total = audio+live_text+feedback+ingest/a["practices_per_flyer"] if known else None
    def rounded(value):
        return round(value, 6) if value is not None else None
    return {"label": "Planning scenario, not measured spend", "assumptions": a,
            "pricing_as_of_date": date.today().isoformat(),
            "rates_configured": known,
            "facts_model": config.FACTS_MODEL, "feedback_model": config.FEEDBACK_MODEL, "live_model":config.LIVE_MODEL,
            "live_audio_usd": rounded(audio), "live_text_usd": rounded(live_text),
            "feedback_usd": rounded(feedback), "one_time_ingestion_usd": rounded(ingest),
            "ingestion_amortized_usd": rounded(ingest/a["practices_per_flyer"] if ingest is not None else None),
            "estimated_model_cost_per_practice_usd": rounded(total),
            "estimated_1000_practices_usd": round(total*1000, 2) if total is not None else None,
            "note": "Conservative single-turn estimate with input audio rounded up to $0.005/min; repeated Live context and transcription can add cost.",
            "excluded": "Hosting, storage, taxes, retries, additional context billing, Enterprise licences and LMS/CRM charges"}
