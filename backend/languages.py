"""One config table for all practice languages (no per-language code paths)."""

LANGUAGES = {
    "en": {"name": "English", "native": "English", "bcp47": "en-IN", "tier": "full"},
    "hi": {"name": "Hindi", "native": "हिन्दी", "bcp47": "hi-IN", "tier": "full"},
    "ta": {"name": "Tamil", "native": "தமிழ்", "bcp47": "ta-IN", "tier": "full"},
    "te": {"name": "Telugu", "native": "తెలుగు", "bcp47": "te-IN", "tier": "beta"},
    "mr": {"name": "Marathi", "native": "मराठी", "bcp47": "mr-IN", "tier": "beta"},
    "bn": {"name": "Bengali", "native": "বাংলা", "bcp47": "bn-IN", "tier": "beta"},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "bcp47": "kn-IN", "tier": "beta"},
}

# Text that must stay in its original (English) form in every language.
FIDELITY_RULE = (
    "Keep the brand name, product name, flavour name, numbers, units (g, kcal, ml), prices (Rs) "
    "and offer conditions exactly as written in the approved facts; do not translate or alter them."
)


def get_language(code: str) -> dict:
    if code not in LANGUAGES:
        raise ValueError(f"Unsupported language: {code}")
    return LANGUAGES[code]
