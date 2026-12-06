"""Central config. Secrets come from environment variables or a git-ignored .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Model IDs are overridable because Gemini names change often.
# Run tools/list_models.py to see what your key can actually use.
FACTS_MODEL = os.environ.get("FACTS_MODEL", "gemini-3.5-flash-lite")
FEEDBACK_MODEL = os.environ.get("FEEDBACK_MODEL", "gemini-3.5-flash-lite")
LIVE_MODEL = os.environ.get("LIVE_MODEL", "models/gemini-4-live")
LIVE_VOICE = os.environ.get("LIVE_VOICE", "Fola")

DATA_DIR = Path(os.environ.get("RETAILIQ_DATA_DIR", str(ROOT / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
FLYER_DIR = DATA_DIR / "flyers"
FLYER_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_FLYER_DIR = ROOT / "flyers"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

MAX_SESSION_SECONDS = max(10, min(300, int(os.environ.get("MAX_SESSION_SECONDS", "90"))))
