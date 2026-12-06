"""One explicit model billing route for ingestion, feedback and live voice."""
from google import genai
from . import config


def create_client(*, live=False):
    if config.GEMINI_BACKEND == "vertex":
        if not config.GOOGLE_CLOUD_PROJECT:
            raise ValueError("Set GOOGLE_CLOUD_PROJECT for Vertex AI")
        return genai.Client(
            vertexai=True,
            project=config.GOOGLE_CLOUD_PROJECT,
            location=config.GOOGLE_CLOUD_LIVE_LOCATION if live else config.GOOGLE_CLOUD_LOCATION,
            http_options={"api_version": "v1beta1" if live else "v1"},
        )
    if not config.GEMINI_API_KEY:
        raise ValueError("Configure a Gemini model backend on the server")
    return genai.Client(vertexai=False, api_key=config.GEMINI_API_KEY,
                        http_options={"api_version": "v1beta" if live else "v1"})
