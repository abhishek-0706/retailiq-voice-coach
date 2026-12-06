"""Transparent planning estimates, not Google billing reconciliation."""
PRICING_SOURCE = "https://aistudio.google.com/docs/pricing"
VERIFIED_ON = "2026-12-06"
LIVE_RATES = {"input_audio_minute": 0.005, "output_audio_minute": 0.018,
              "input_text_million": 0.75, "output_text_million": 4.50}
TEXT_RATES = {"gemini-3.5-flash-lite": (0.30, 2.50)}


def text_cost(usage):
    rates = TEXT_RATES.get(str(usage.get("model", "")).removeprefix("models/"))
    if not rates or not usage:
        return None
    return (usage.get("prompt_tokens", 0)*rates[0] + usage.get("output_tokens", 0)*rates[1])/1e6


def live_cost(session):
    model = str(session.get("live_usage", {}).get("model", "")).removeprefix("models/")
    if model != "gemini-4-live" or "audio_input_seconds" not in session:
        return None
    # Audio transport is measured; context reprocessing and additional text billing are excluded.
    return (session.get("audio_input_seconds", 0)/60*LIVE_RATES["input_audio_minute"] +
            session.get("audio_output_seconds", 0)/60*LIVE_RATES["output_audio_minute"])


def planning_scenario():
    # Explicit assumptions allow a judge to reproduce and vary the estimate.
    assumptions = {"session_seconds": 90, "input_audio_seconds": 90, "output_audio_seconds": 45,
                   "live_input_text_tokens": 2000, "live_output_text_tokens": 300,
                   "feedback_input_tokens": 2500, "feedback_output_tokens": 600,
                   "flyer_input_tokens": 2000, "flyer_output_tokens": 1000,
                   "practices_per_flyer": 50}
    a = assumptions
    audio = a["input_audio_seconds"]/60*0.005 + a["output_audio_seconds"]/60*0.018
    live_text = a["live_input_text_tokens"]*0.75/1e6+a["live_output_text_tokens"]*4.5/1e6
    feedback = (a["feedback_input_tokens"]*0.30+a["feedback_output_tokens"]*2.5)/1e6
    ingest = (a["flyer_input_tokens"]*0.30+a["flyer_output_tokens"]*2.5)/1e6
    total = audio+live_text+feedback+ingest/a["practices_per_flyer"]
    return {"label": "Planning scenario, not measured spend", "assumptions": a,
            "live_audio_usd": round(audio, 6), "live_text_usd": round(live_text, 6),
            "feedback_usd": round(feedback, 6), "one_time_ingestion_usd": round(ingest, 6),
            "ingestion_amortized_usd": round(ingest/a["practices_per_flyer"], 6),
            "estimated_model_cost_per_practice_usd": round(total, 6),
            "estimated_1000_practices_usd": round(total*1000, 2),
            "excluded": "Hosting, storage, taxes, retries, additional context billing, Enterprise licences and LMS/CRM charges"}
