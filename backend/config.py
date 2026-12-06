"""Central config. Secrets come from environment variables or a git-ignored .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Hosted deployments use Vertex AI with the runtime service account. Local API-key
# development remains explicit and is never an automatic billing fallback.
GEMINI_BACKEND = os.environ.get("GEMINI_BACKEND", "developer").lower()
if GEMINI_BACKEND not in {"developer", "vertex"}:
    raise ValueError("GEMINI_BACKEND must be developer or vertex")
GOOGLE_CLOUD_PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "")
GOOGLE_CLOUD_LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
GOOGLE_CLOUD_LIVE_LOCATION = os.environ.get("GOOGLE_CLOUD_LIVE_LOCATION", "us-central1")


def model_configured():
    return bool(GOOGLE_CLOUD_PROJECT) if GEMINI_BACKEND == "vertex" else bool(GEMINI_API_KEY)


# Model IDs are overridable because Gemini names change often.
# Run tools/list_models.py to see what your key can actually use.
FACTS_MODEL = os.environ.get("FACTS_MODEL", "gemini-4-argon" if GEMINI_BACKEND == "vertex" else "gemini-3.5-flash-lite")
FEEDBACK_MODEL = os.environ.get("FEEDBACK_MODEL", "gemini-3.8-flash" if GEMINI_BACKEND == "vertex" else "gemini-3.5-flash-lite")
LIVE_MODEL = os.environ.get("LIVE_MODEL", "gemini-3.8-live" if GEMINI_BACKEND == "vertex" else "models/gemini-4-live")
LIVE_VOICE = os.environ.get("LIVE_VOICE", "Aoede" if GEMINI_BACKEND == "vertex" else "Fola")

DATA_DIR = Path(os.environ.get("RETAILIQ_DATA_DIR", str(ROOT / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
FLYER_DIR = DATA_DIR / "flyers"
FLYER_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_FLYER_DIR = ROOT / "flyers"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

MAX_SESSION_SECONDS = max(10, min(300, int(os.environ.get("MAX_SESSION_SECONDS", "90"))))
