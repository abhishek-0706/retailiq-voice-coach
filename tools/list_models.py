"""List Gemini models available to your key. Usage: python -m tools.list_models (from project root)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from google import genai

from backend import config

if not config.GEMINI_API_KEY:
    sys.exit("Set GEMINI_API_KEY first (env var or .env file).")

client = genai.Client(api_key=config.GEMINI_API_KEY)
for m in client.models.list():
    actions = ",".join(m.supported_actions or [])
    if "gemini" in m.name:
        print(m.name, "|", actions)
